"""
Skill Intelligence Engine.

Performs skill extraction, graph-based skill inference, and AI-powered
semantic skill enrichment to build complete candidate skill profiles.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Set
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.postgres import Base
from app.models.skill import Skill
from app.services.ai.client import get_ai_client
from app.services.skills.graph import get_skill_graph
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class SkillIntelligenceEngine:
    """Orchestrates skill extraction, local graph inference, and AI-powered skill enrichment."""

    def __init__(self):
        self.graph = get_skill_graph()
        self.ai_client = get_ai_client()

    def extract_explicit_skills_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Scan raw text to find explicit mentions of skills using the taxonomy database.
        
        Returns a list of dictionaries with skill info.
        """
        text_lower = text.lower()
        extracted: Dict[str, Dict[str, Any]] = {}

        # Scan through the taxonomy canonical keys and aliases
        for skill_key, info in self.graph.taxonomy.items():
            # Check for canonical name
            canonical_name = info.get("name", skill_key)
            name_pattern = rf"\b{canonical_name.lower()}\b"
            
            # Simple boundary check first, then exact word match
            if canonical_name.lower() in text_lower:
                # Add to extracted
                extracted[skill_key] = {
                    "name": canonical_name,
                    "category": info.get("category", "unknown"),
                    "confidence_score": 1.0,
                    "is_inferred": False,
                    "source": "resume"
                }
                continue

            # Check aliases
            for alias in info.get("aliases", []):
                if alias.lower() in text_lower:
                    extracted[skill_key] = {
                        "name": canonical_name,
                        "category": info.get("category", "unknown"),
                        "confidence_score": 1.0,
                        "is_inferred": False,
                        "source": "resume"
                    }
                    break

        return list(extracted.values())

    async def infer_skills(
        self,
        explicit_skills: List[str],
        profile_id: int,
        db: AsyncSession,
        use_ai: bool = True
    ) -> List[Skill]:
        """
        Infer secondary skills from a list of explicit skills using local graph and optional AI.
        Saves all skills (both explicit and inferred) to the database for the candidate profile.
        
        Args:
            explicit_skills: List of explicitly declared skills (from resume parser)
            profile_id: The ID of the CandidateProfile
            db: Async database session
            use_ai: If True, calls LLM for advanced semantic inferences
            
        Returns:
            List of SQLAlchemy Skill model instances saved to the database.
        """
        logger.info("Starting skill inference pipeline", profile_id=profile_id, explicit_count=len(explicit_skills))
        
        # 1. Resolve explicit skills and create list of explicit Skill objects
        resolved_explicit: Dict[str, Skill] = {}
        for skill_name in explicit_skills:
            canonical_key = self.graph.resolve_skill(skill_name)
            
            # Retrieve details from taxonomy if available
            taxonomy_info = self.graph.taxonomy.get(canonical_key, {})
            display_name = taxonomy_info.get("name", skill_name.strip())
            category = taxonomy_info.get("category", "unknown")
            
            resolved_explicit[canonical_key] = Skill(
                profile_id=profile_id,
                name=display_name,
                category=category,
                proficiency_level="intermediate",  # Default baseline
                confidence_score=1.0,
                is_inferred=False,
                source="resume"
            )

        # 2. Local graph-based inference
        inferred_skills_map: Dict[str, Dict[str, Any]] = {}
        try:
            inferred_skills_map = self.graph.get_inferred_skills(explicit_skills, max_depth=2)
            logger.info("Local graph inference complete", inferred_count=len(inferred_skills_map))
        except Exception as e:
            logger.error("Local graph inference failed", error=str(e))

        # 3. AI-powered semantic inference (if requested)
        ai_inferred_map: Dict[str, Dict[str, Any]] = {}
        if use_ai and explicit_skills:
            try:
                ai_inferred_map = await self._infer_skills_via_ai(explicit_skills)
                logger.info("AI skill inference complete", inferred_count=len(ai_inferred_map))
            except Exception as e:
                logger.error("AI skill inference failed", error=str(e))

        # 4. Merge inferences
        # Prefer graph inferences, but enrich/add with AI inferences
        merged_inferred: Dict[str, Skill] = {}
        
        # Add graph inferences
        for key, data in inferred_skills_map.items():
            if key in resolved_explicit:
                continue  # Skip if already explicit
                
            merged_inferred[key] = Skill(
                profile_id=profile_id,
                name=data["name"],
                category=data["category"],
                proficiency_level="beginner",  # Inferred skills start at beginner
                confidence_score=data["confidence_score"],
                is_inferred=True,
                source="graph_inference"
            )
            
        # Add AI inferences
        for key, data in ai_inferred_map.items():
            if key in resolved_explicit:
                continue
                
            # If already inferred by graph, average the confidence scores or keep the highest
            if key in merged_inferred:
                existing = merged_inferred[key]
                new_score = round((existing.confidence_score + data["confidence_score"]) / 2.0, 2)
                existing.confidence_score = new_score
                existing.source = "hybrid_inference"
            else:
                merged_inferred[key] = Skill(
                    profile_id=profile_id,
                    name=data["name"],
                    category=data["category"],
                    proficiency_level="beginner",
                    confidence_score=data["confidence_score"],
                    is_inferred=True,
                    source="ai_inference"
                )

        # 5. Clear any existing skills for this profile to prevent duplicates on re-processing
        try:
            await db.execute(delete(Skill).where(Skill.profile_id == profile_id))
            await db.commit()
        except Exception as e:
            logger.warning("Failed to clear existing skills, continuing", error=str(e))
            await db.rollback()

        # 6. Save all skills to database
        all_skills = list(resolved_explicit.values()) + list(merged_inferred.values())
        try:
            db.add_all(all_skills)
            await db.commit()
            
            # Refresh to get IDs
            for skill in all_skills:
                await db.refresh(skill)
                
            logger.info("Successfully saved all skills to database", profile_id=profile_id, total_count=len(all_skills))
            return all_skills
        except Exception as e:
            logger.error("Failed to save skills to database", error=str(e))
            await db.rollback()
            raise

    async def _infer_skills_via_ai(self, explicit_skills: List[str]) -> Dict[str, Dict[str, Any]]:
        """Call LLM to infer secondary skills and return structured mapping."""
        prompt = (
            "You are an expert ATS (Applicant Tracking System) and technical recruiter.\n"
            "Given a list of explicit skills of a candidate, infer a list of implicit, related technical skills, "
            "libraries, frameworks, tools, or domain concepts that the candidate is very likely to possess.\n"
            "For example, if they know 'React', they likely know 'HTML', 'CSS', and 'DOM'. If they know 'Siemens Rulestream', "
            "they likely know 'CAD Automation', 'KBE', and 'Product Configuration'.\n\n"
            "For each inferred skill, provide:\n"
            "- name: Canonical, clean display name of the skill\n"
            "- category: One of 'programming_language', 'framework', 'database', 'devops', 'tool', 'domain', 'soft_skill'\n"
            "- confidence_score: A float between 0.1 and 1.0 indicating strength of inference\n\n"
            "Return ONLY a JSON object with a single key 'inferred_skills' containing a list of these skills. "
            "Do not include any markdown styling, conversational filler, or code blocks outside the JSON.\n\n"
            f"Explicit Skills: {', '.join(explicit_skills)}"
        )

        messages = [
            {"role": "system", "content": "You are a precise technical data extractor that outputs only structured JSON."},
            {"role": "user", "content": prompt}
        ]

        try:
            response_text = await self.ai_client.generate_chat_completion(
                messages=messages,
                json_mode=True,
                temperature=0.3
            )
            
            # Parse response
            data = json.loads(response_text)
            inferred_list = data.get("inferred_skills", [])
            
            inferred_map: Dict[str, Dict[str, Any]] = {}
            for item in inferred_list:
                name = item.get("name")
                if not name:
                    continue
                
                key = self.graph.resolve_skill(name)
                category = item.get("category", "unknown")
                if category not in ["programming_language", "framework", "database", "devops", "tool", "domain", "soft_skill"]:
                    category = "unknown"
                    
                confidence = item.get("confidence_score", 0.5)
                try:
                    confidence = float(confidence)
                    confidence = max(0.1, min(1.0, confidence))
                except ValueError:
                    confidence = 0.5
                    
                inferred_map[key] = {
                    "name": name,
                    "category": category,
                    "confidence_score": round(confidence, 2)
                }
                
            return inferred_map
            
        except Exception as e:
            logger.error("AI skill inference call failed", error=str(e))
            return {}


# Global singleton instance
_skill_engine = None

def get_skill_engine() -> SkillIntelligenceEngine:
    """Get or create the global SkillIntelligenceEngine singleton."""
    global _skill_engine
    if _skill_engine is None:
        _skill_engine = SkillIntelligenceEngine()
    return _skill_engine
