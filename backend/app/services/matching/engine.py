"""
Job Matching Engine.

Calculates weighted compatibility scores between candidate profiles and job listings,
analyzing skills, experience, job titles, domain relevance, salary, and locations.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from rapidfuzz import fuzz

from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.services.skills.graph import get_skill_graph
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class MatchEngine:
    """Calculates granular compatibility scores between a candidate and a job listing."""

    def __init__(self):
        self.graph = get_skill_graph()

    def _extract_skills_from_text(self, text: str) -> Set[str]:
        """Scan text using our taxonomy to find mentioned skills (lowercase canonical keys)."""
        text_lower = text.lower()
        found_skills = set()
        
        for skill_key, info in self.graph.taxonomy.items():
            canonical = info.get("name", skill_key).lower()
            if canonical in text_lower:
                found_skills.add(skill_key)
                continue
                
            for alias in info.get("aliases", []):
                if alias.lower() in text_lower:
                    found_skills.add(skill_key)
                    break
        return found_skills

    def _calculate_skills_score(
        self,
        candidate_skills: List[str],
        job_required_skills: List[str],
        job_description: str
    ) -> Tuple[float, List[str], List[str]]:
        """
        Calculate skill match score (0-100), matched skills, and missing skills.
        Uses graph canonical names to resolve aliases.
        """
        # 1. Resolve candidate skills to canonical keys
        cand_keys = {self.graph.resolve_skill(s) for s in candidate_skills}
        
        # 2. Resolve job skills to canonical keys
        job_keys = {self.graph.resolve_skill(s) for s in job_required_skills if s}
        
        # If job has no structured required skills, extract them from the job description
        if not job_keys and job_description:
            job_keys = self._extract_skills_from_text(job_description)
            
        if not job_keys:
            # If the job specifies no skills whatsoever, default to 100% skill match
            return 100.0, list(cand_keys), []

        # 3. Calculate match intersection
        matched_keys = cand_keys.intersection(job_keys)
        missing_keys = job_keys.difference(cand_keys)
        
        # Calculate base coverage score
        base_score = (len(matched_keys) / len(job_keys)) * 100.0
        
        # Add slight graph-based credit for missing skills that are related to what candidate has
        # E.g. Candidate has FastAPI and job requires Python. If candidate has the child, they know the parent.
        adjusted_score = base_score
        still_missing = list(missing_keys)
        newly_matched = []
        
        for missing in list(missing_keys):
            # Check if any candidate skill implies/infers this missing skill in our graph
            for cand_s in cand_keys:
                if self.graph.graph.has_edge(cand_s, missing):
                    # Direct inference! Give 50% credit for this skill
                    adjusted_score += (1.0 / len(job_keys)) * 50.0
                    still_missing.remove(missing)
                    newly_matched.append(missing)
                    break
                    
        # Cap score at 100.0
        final_score = min(100.0, round(adjusted_score, 1))
        
        # Map canonical keys back to display names
        matched_names = []
        for k in matched_keys:
            matched_names.append(self.graph.graph.nodes[k].get("name", k.title()))
        for k in newly_matched:
            matched_names.append(self.graph.graph.nodes[k].get("name", k.title()) + " (Related)")
            
        missing_names = []
        for k in still_missing:
            node_name = self.graph.graph.nodes[k].get("name", k.title()) if self.graph.graph.has_node(k) else k.title()
            missing_names.append(node_name)
            
        return final_score, matched_names, missing_names

    def _calculate_experience_years(self, profile: CandidateProfile) -> float:
        """Calculate total years of experience by summing durations of experience records."""
        total_days = 0
        experience = profile.experience
        
        if not experience:
            return 0.0
            
        for exp in experience:
            start = exp.start_date
            end = exp.end_date or datetime.now(timezone.utc).date()
            
            # Convert to datetime.date if they are datetime
            if isinstance(start, datetime):
                start = start.date()
            if isinstance(end, datetime):
                end = end.date()
                
            delta = end - start
            total_days += delta.days
            
        return round(total_days / 365.25, 1)

    def _parse_job_required_experience(self, exp_required_str: Optional[str], description: str) -> float:
        """Extract minimum years of experience required from string or description."""
        patterns = [
            r"(\d+)\s*\+?\s*years?",
            r"minimum\s*of\s*(\d+)\s*years?",
            r"at\s*least\s*(\d+)\s*years?",
            r"(\d+)-(\d+)\s*years?"
        ]
        
        # Check explicit column first
        if exp_required_str:
            for pat in patterns:
                match = re.search(pat, exp_required_str.lower())
                if match:
                    return float(match.group(1))
                    
        # Fallback: scan description
        if description:
            for pat in patterns:
                match = re.search(pat, description.lower())
                if match:
                    return float(match.group(1))
                    
        return 2.0  # Default baseline assumption if not specified

    def _calculate_experience_score(self, candidate_years: float, required_years: float) -> float:
        """Compare candidate's experience years to job requirements."""
        if required_years <= 0:
            return 100.0
            
        if candidate_years >= required_years:
            return 100.0
            
        # Partial credit
        ratio = (candidate_years / required_years) * 100.0
        return round(max(20.0, ratio), 1)  # Minimum 20% score for trying

    def _calculate_title_score(self, candidate_title: Optional[str], job_title: str) -> float:
        """Calculate fuzzy title match score using RapidFuzz."""
        if not candidate_title:
            return 50.0  # Neutral baseline
            
        # Clean titles
        cand_t = candidate_title.lower().strip()
        job_t = job_title.lower().strip()
        
        # Check token set ratio (great for 'Senior Python Engineer' vs 'Python Developer')
        score = fuzz.token_set_ratio(cand_t, job_t)
        return round(score, 1)

    def _calculate_domain_score(self, candidate_skills: List[str], job_title: str, job_desc: str) -> float:
        """Check if candidate's skills align with the job's technical domain."""
        cand_keys = {self.graph.resolve_skill(s) for s in candidate_skills}
        
        # Group candidate skills by category
        categories = {}
        for key in cand_keys:
            if self.graph.graph.has_node(key):
                cat = self.graph.graph.nodes[key].get("category", "unknown")
                categories[cat] = categories.get(cat, 0) + 1
                
        # Heuristic: Check if job description contains keywords relating to candidate's primary categories
        score = 60.0  # Baseline
        
        title_desc_lower = (job_title + " " + job_desc).lower()
        
        # Niche Check: CAD / PLM / ETO Automation
        is_cad_candidate = any(k in cand_keys for k in ["siemens rulestream", "nx", "teamcenter", "cad", "plm", "knowledge-based engineering"])
        is_cad_job = any(w in title_desc_lower for w in ["rulestream", "siemens", "cad", "plm", "kbe", "solidworks", "mechanical design", "nx", "teamcenter"])
        
        if is_cad_candidate and is_cad_job:
            score += 40.0
        elif is_cad_candidate != is_cad_job:
            score -= 20.0  # Penalize domain mismatch for highly specialized roles
            
        # Machine Learning / AI Check
        is_ai_candidate = any(k in cand_keys for k in ["machine learning", "deep learning", "pytorch", "tensorflow", "nlp", "llamaindex", "langchain"])
        is_ai_job = any(w in title_desc_lower for w in ["machine learning", "deep learning", "ai engineer", "data scientist", "nlp", "pytorch", "llm"])
        
        if is_ai_candidate and is_ai_job:
            score += 40.0
            
        return round(max(10.0, min(100.0, score)), 1)

    def _calculate_salary_score(self, candidate_expected: Optional[float], job_min: Optional[float], job_max: Optional[float]) -> float:
        """Calculate salary alignment score."""
        if not candidate_expected or candidate_expected <= 0:
            return 100.0  # Don't penalize if candidate hasn't set expectations
            
        if not job_max or job_max <= 0:
            return 100.0  # Don't penalize if job has no salary published
            
        if job_max >= candidate_expected or (job_min and job_min >= candidate_expected):
            return 100.0
            
        # Job pays less than expectation
        ratio = (job_max / candidate_expected) * 100.0
        return round(max(30.0, ratio), 1)  # Minimum 30% score

    def _calculate_location_score(self, candidate_location: Optional[str], job_location: Optional[str], work_mode: Optional[str]) -> float:
        """Calculate location compatibility."""
        if work_mode == "remote":
            return 100.0  # Remote jobs are fully compatible
            
        if not candidate_location or not job_location:
            return 100.0  # Neutral default
            
        cand_loc_lower = candidate_location.lower().strip()
        job_loc_lower = job_location.lower().strip()
        
        if cand_loc_lower in job_loc_lower or job_loc_lower in cand_loc_lower:
            return 100.0
            
        # Check city/state partial overlap
        cand_parts = [p.strip() for p in cand_loc_lower.split(",")]
        for part in cand_parts:
            if len(part) > 2 and part in job_loc_lower:
                return 90.0
                
        # Relocation potential or hybrid mismatch
        if work_mode == "hybrid":
            return 60.0
        return 40.0

    async def calculate_match_score(self, profile: CandidateProfile, job: Job) -> JobMatch:
        """
        Perform complete multi-criteria scoring and return a populated JobMatch ORM model.
        """
        logger.debug("Calculating match score", profile_id=profile.id, job_id=job.id)
        
        # 1. Gather Candidate Skills
        skills_list = [s.name for s in profile.skills]
        
        # 2. Component Calculations
        skills_score, matched, missing = self._calculate_skills_score(
            candidate_skills=skills_list,
            job_required_skills=job.required_skills or [],
            job_description=job.description or ""
        )
        
        cand_exp_years = self._calculate_experience_years(profile)
        req_exp_years = self._parse_job_required_experience(job.experience_required, job.description or "")
        experience_score = self._calculate_experience_score(cand_exp_years, req_exp_years)
        
        title_score = self._calculate_title_score(profile.current_title, job.title)
        
        domain_score = self._calculate_domain_score(skills_list, job.title, job.description or "")
        
        salary_score = self._calculate_salary_score(profile.salary_expectation, job.salary_min, job.salary_max)
        
        location_score = self._calculate_location_score(profile.location, job.location, job.work_mode)
        
        # 3. Calculate Weighted Sum
        # Weights: Skills 40%, Experience 25%, Title 15%, Domain 10%, Salary 5%, Location 5%
        total_score = (
            skills_score * 0.40 +
            experience_score * 0.25 +
            title_score * 0.15 +
            domain_score * 0.10 +
            salary_score * 0.05 +
            location_score * 0.05
        )
        total_score = round(total_score, 1)
        
        # 4. Determine Classification Tier
        # >= 90: Excellent, >= 75: Strong, >= 60: Good, Else: Partial
        if total_score >= 90.0:
            classification = "excellent"
        elif total_score >= 75.0:
            classification = "strong"
        elif total_score >= 60.0:
            classification = "good"
        else:
            classification = "partial"
            
        # 5. Create JobMatch model
        match = JobMatch(
            profile_id=profile.id,
            job_id=job.id,
            total_score=total_score,
            skills_score=skills_score,
            experience_score=experience_score,
            title_score=title_score,
            domain_score=domain_score,
            salary_score=salary_score,
            location_score=location_score,
            matched_skills=matched,
            missing_skills=missing,
            classification=classification
        )
        
        return match


# Global singleton instance
_match_engine = None

def get_match_engine() -> MatchEngine:
    """Get or create the global MatchEngine singleton."""
    global _match_engine
    if _match_engine is None:
        _match_engine = MatchEngine()
    return _match_engine
