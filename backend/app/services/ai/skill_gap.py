"""
Skill Gap Analyzer Service.

Compares candidate skills with job descriptions to identify missing skills,
partial matches, and strong matches, and generates a structured, actionable learning path.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List
from app.services.ai.client import get_ai_client
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class SkillGapAnalyzer:
    """Analyzes technical skill gaps and designs personalized learning paths/curriculums."""

    def __init__(self):
        self.ai_client = get_ai_client()

    async def analyze_skill_gap(self, candidate_skills: List[str], job_description: str) -> Dict[str, Any]:
        """
        Analyze the gap between candidate skills and job description requirements.
        Generates lists of missing, partial, and strong skills along with a structured learning roadmap.
        """
        logger.info("Starting skill gap analysis")
        
        prompt = (
            "You are a Senior Technical Curriculum Developer and engineering mentor.\n"
            "Your task is to compare a candidate's current skills with a target job description "
            "to perform a gap analysis and generate a structured upskilling roadmap.\n\n"
            "Candidate Skills:\n"
            f"{', '.join(candidate_skills)}\n\n"
            "Job Description:\n"
            f"{job_description}\n\n"
            "Provide a JSON response with the following keys:\n"
            "1. 'strong_skills': A list of skills from the job description that the candidate is strong in.\n"
            "2. 'partial_skills': A list of skills where the candidate has some baseline knowledge but requires more depth "
            "to meet the job's expectations.\n"
            "3. 'missing_skills': A list of critical skills required by the job that the candidate lacks entirely.\n"
            "4. 'learning_path': A list of learning modules (dicts) targeting their missing or partial skills. "
            "Each module must have the following keys:\n"
            "   - 'skill': The name of the skill being targeted.\n"
            "   - 'topics': A list of 3 specific technical sub-topics to learn (e.g. ['FastAPI dependency injection', 'Pydantic schemas']).\n"
            "   - 'estimated_hours': An integer representing the estimated study hours required.\n"
            "   - 'resources': A list of 2 high-quality recommended learning resources "
            "(e.g. ['Official FastAPI Tutorial', 'RealPython FastAPI Course']).\n\n"
            "Return ONLY the raw JSON object. Do not wrap the JSON in markdown code blocks or add any conversational text."
        )

        messages = [
            {"role": "system", "content": "You are a structured technical advisor that outputs only JSON."},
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
            logger.info("Successfully analyzed skill gap", missing_count=len(data.get("missing_skills", [])))
            return data
            
        except Exception as e:
            logger.error("Skill gap analyzer LLM call failed", error=str(e))
            # Fallback response
            return {
                "strong_skills": [],
                "partial_skills": [],
                "missing_skills": ["Error during AI processing"],
                "learning_path": []
            }


# Global singleton instance
_skill_gap = None

def get_skill_gap_analyzer() -> SkillGapAnalyzer:
    """Get or create the global SkillGapAnalyzer singleton."""
    global _skill_gap
    if _skill_gap is None:
        _skill_gap = SkillGapAnalyzer()
    return _skill_gap
