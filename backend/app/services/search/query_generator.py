"""
Smart Search Query Generator.

Generates optimized job search queries by expanding job titles, locations,
and experience levels based on candidate profiles, utilizing pre-defined rules,
skill graph associations, and AI enrichment.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from app.services.ai.client import get_ai_client
from app.services.skills.graph import get_skill_graph
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)

# Pre-defined title synonym mappings for common tech roles
TITLE_SYNONYMS: Dict[str, List[str]] = {
    "software engineer": ["software developer", "full stack engineer", "backend engineer", "application developer"],
    "backend engineer": ["backend developer", "software engineer backend", "systems engineer", "python developer", "java developer"],
    "frontend engineer": ["frontend developer", "ui engineer", "web developer", "react developer", "javascript developer"],
    "data engineer": ["big data engineer", "data pipeline engineer", "etl developer", "database engineer"],
    "machine learning engineer": ["ml engineer", "ai engineer", "deep learning engineer", "data scientist"],
    "devops engineer": ["site reliability engineer", "sre", "cloud engineer", "infrastructure engineer", "systems administrator"],
    "product designer": ["ux designer", "ui/ux designer", "interaction designer", "product designer ui/ux"],
    "project manager": ["technical project manager", "scrum master", "agile project manager", "delivery manager"],
    "siemens rulestream engineer": ["rulestream developer", "rulestream engineer", "siemens rulestream", "kbe engineer", "cad automation engineer"]
}


class QueryGenerator:
    """Generates optimized query matrices for multi-source job search."""

    def __init__(self):
        self.graph = get_skill_graph()
        self.ai_client = get_ai_client()

    def generate_title_variations(self, current_title: str, skills: List[str]) -> List[str]:
        """
        Generate synonym and related job titles based on current title and key skills.
        """
        title_lower = current_title.lower().strip()
        variations: List[str] = [current_title]

        # 1. Check pre-defined synonyms
        for key, synonyms in TITLE_SYNONYMS.items():
            if key in title_lower or title_lower in key:
                for syn in synonyms:
                    if syn.title() not in variations:
                        variations.append(syn.title())

        # 2. Key skill-based additions
        skills_lower = [s.lower().strip() for s in skills]
        if "siemens rulestream" in skills_lower or "rulestream" in skills_lower:
            for title in TITLE_SYNONYMS["siemens rulestream engineer"]:
                if title.title() not in variations:
                    variations.append(title.title())
        if "data engineering" in skills_lower or "etl" in skills_lower:
            for title in TITLE_SYNONYMS["data engineer"]:
                if title.title() not in variations:
                    variations.append(title.title())
        if "machine learning" in skills_lower or "pytorch" in skills_lower or "tensorflow" in skills_lower:
            for title in TITLE_SYNONYMS["machine learning engineer"]:
                if title.title() not in variations:
                    variations.append(title.title())

        # Keep variations capped to a reasonable number to avoid search bloat
        return variations[:5]

    def generate_experience_keywords(self, years_of_experience: float) -> List[str]:
        """
        Generate experience-level keywords to refine search queries.
        """
        if years_of_experience < 2:
            return ["Junior", "Entry Level", "Associate"]
        elif years_of_experience < 5:
            return ["", "Intermediate"]  # Empty string means no prefix, which is common for mid-level
        elif years_of_experience < 8:
            return ["Senior", "Sr."]
        else:
            return ["Lead", "Principal", "Staff", "Director"]

    def generate_location_variations(self, target_location: str) -> List[str]:
        """
        Generate common location variations (e.g., abbreviations, regions).
        """
        loc_lower = target_location.lower().strip()
        variations = [target_location]

        # Common city expansions
        expansions = {
            "san francisco": ["San Francisco, CA", "SF", "San Francisco Bay Area"],
            "new york": ["New York, NY", "NYC", "New York City"],
            "seattle": ["Seattle, WA"],
            "boston": ["Boston, MA"],
            "austin": ["Austin, TX"],
            "los angeles": ["Los Angeles, CA", "LA"],
            "chicago": ["Chicago, IL"],
            "london": ["London, UK", "Greater London"],
            "bengaluru": ["Bengaluru, Karnataka", "Bangalore"],
            "pune": ["Pune, Maharashtra"],
            "mumbai": ["Mumbai, Maharashtra"]
        }

        for city, aliases in expansions.items():
            if city in loc_lower:
                for alias in aliases:
                    if alias not in variations:
                        variations.append(alias)
                break

        return variations[:3]

    async def generate_optimized_queries(
        self,
        current_title: str,
        skills: List[str],
        years_of_experience: float,
        target_location: str,
        use_ai: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate a list of structured query payloads for job search.
        
        Returns:
            List of dicts containing:
                "query": The search term (e.g., "Senior Software Engineer")
                "location": The search location (e.g., "San Francisco, CA")
                "priority": Priority rank (1-5, where 1 is highest)
        """
        logger.info(
            "Generating search queries",
            title=current_title,
            location=target_location,
            exp=years_of_experience
        )

        # Try AI generation first if enabled (provides extremely high-fidelity queries)
        if use_ai:
            try:
                ai_queries = await self._generate_queries_via_ai(
                    current_title, skills, years_of_experience, target_location
                )
                if ai_queries:
                    logger.info("Successfully generated search queries via AI", count=len(ai_queries))
                    return ai_queries
            except Exception as e:
                logger.error("AI query generation failed, falling back to rule-based", error=str(e))

        # Rule-based fallback
        titles = self.generate_title_variations(current_title, skills)
        exp_keywords = self.generate_experience_keywords(years_of_experience)
        locations = self.generate_location_variations(target_location)

        queries = []
        priority = 1
        
        # Primary Query: Match title + experience level + primary location
        primary_exp = exp_keywords[0] if exp_keywords else ""
        for title in titles[:2]:
            search_term = f"{primary_exp} {title}".strip() if primary_exp else title
            queries.append({
                "query": search_term,
                "location": locations[0],
                "priority": priority
            })
            priority += 1

        # Secondary Query: Core skills + primary location (for niche roles)
        if skills:
            niche_skills = [s for s in skills if s.lower() in ["siemens rulestream", "rulestream", "kbe", "cad automation"]]
            if niche_skills:
                queries.append({
                    "query": niche_skills[0],
                    "location": locations[0],
                    "priority": priority
                })
                priority += 1

        # Tertiary Query: Alternate titles + alternate locations
        if len(locations) > 1 and len(titles) > 1:
            queries.append({
                "query": titles[1],
                "location": locations[1],
                "priority": priority
            })
            priority += 1

        logger.info("Rule-based query generation complete", count=len(queries))
        return queries

    async def _generate_queries_via_ai(
        self,
        current_title: str,
        skills: List[str],
        years_of_experience: float,
        target_location: str
    ) -> List[Dict[str, Any]]:
        """Use LLM to generate highly targeted and optimized search query payloads."""
        prompt = (
            "You are an expert recruitment coordinator and data engineer.\n"
            "Your task is to generate 3 to 5 highly optimized search query payloads to search job boards "
            "(like Indeed, LinkedIn, Adzuna) for a candidate profile.\n"
            "The queries must be highly relevant, avoiding empty keywords, and tailored to the candidate's experience level.\n\n"
            "Candidate Profile:\n"
            f"- Current/Target Title: {current_title}\n"
            f"- Key Skills: {', '.join(skills[:10])}\n"
            f"- Years of Experience: {years_of_experience}\n"
            f"- Target Location: {target_location}\n\n"
            "Generate a list of search queries. Each query must contain:\n"
            "1. 'query': The exact search term string to enter into a search bar (e.g. 'Senior Rulestream Engineer' or 'CAD Automation Developer')\n"
            "2. 'location': The target location string to enter (e.g. 'San Francisco, CA' or 'Remote')\n"
            "3. 'priority': Integer from 1 to 5 (1 is highest priority, most relevant)\n\n"
            "Return ONLY a JSON object with a single key 'queries' containing the list. "
            "Do not include any conversational filler, markdown formatting, or code blocks outside the JSON."
        )

        messages = [
            {"role": "system", "content": "You are a precise data generator that outputs only structured JSON."},
            {"role": "user", "content": prompt}
        ]

        response_text = await self.ai_client.generate_chat_completion(
            messages=messages,
            json_mode=True,
            temperature=0.2
        )

        data = json.loads(response_text)
        queries = data.get("queries", [])
        
        # Validate and clean up
        cleaned_queries = []
        for q in queries:
            query_str = q.get("query")
            loc_str = q.get("location", target_location)
            priority_val = q.get("priority", 3)
            
            if not query_str:
                continue
                
            try:
                priority_val = int(priority_val)
            except ValueError:
                priority_val = 3
                
            cleaned_queries.append({
                "query": query_str.strip(),
                "location": loc_str.strip(),
                "priority": priority_val
            })
            
        return sorted(cleaned_queries, key=lambda x: x["priority"])


# Global singleton instance
_query_generator = None

def get_query_generator() -> QueryGenerator:
    """Get or create the global QueryGenerator singleton."""
    global _query_generator
    if _query_generator is None:
        _query_generator = QueryGenerator()
    return _query_generator
