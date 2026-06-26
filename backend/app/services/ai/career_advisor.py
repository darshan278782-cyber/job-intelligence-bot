"""
Career Advisor Service.

Generates highly personalized career trajectory roadmaps, industry trend analyses,
and upskilling advice based on candidate profiles.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List
from app.services.ai.client import get_ai_client
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class CareerAdvisor:
    """Provides strategic, personalized career guidance and upskilling roadmaps."""

    def __init__(self):
        self.ai_client = get_ai_client()

    async def generate_career_advice(
        self,
        current_title: str,
        skills: List[str],
        target_role: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate strategic career advising insights, market trends, and upskilling roadmaps.
        """
        logger.info("Starting career advice generation")
        
        prompt = (
            "You are a World-Class Executive Career Coach and Chief Talent Strategist.\n"
            "Your task is to analyze the candidate's current profile (title, skills) and target role (if specified), "
            "and provide a detailed, strategic career trajectory report.\n\n"
            f"Candidate Current Title: {current_title}\n"
            f"Candidate Skills: {', '.join(skills)}\n"
            f"Target Future Role (Optional): {target_role or 'Next logical career step'}\n\n"
            "Provide a JSON response with the following keys:\n"
            "1. 'target_roles': A list of 3 logical, high-impact next-step job titles the candidate should target "
            "over the next 1 to 3 years.\n"
            "2. 'market_trends': A list of 3 key industry or technology trends affecting their role, explaining "
            "opportunities or threats they should adapt to.\n"
            "3. 'upskilling_roadmap': A list of 3 sequential milestones (dicts) to transition or level up. Each milestone must have:\n"
            "   - 'milestone_title': e.g. 'Master Cloud Orchestration' or 'Acquire Enterprise KBE Architect credentials'.\n"
            "   - 'description': One-sentence explanation of what to accomplish.\n"
            "   - 'recommended_actions': A list of 2 concrete steps to achieve this milestone.\n"
            "   - 'timeframe': Estimated completion timeframe (e.g., '1-3 months', '6 months').\n"
            "4. 'executive_summary': A paragraph of professional, encouraging, yet highly strategic advice "
            "tailored to their unique positioning.\n\n"
            "Return ONLY the raw JSON object. Do not wrap the JSON in markdown code blocks or add any conversational text."
        )

        messages = [
            {"role": "system", "content": "You are a professional career growth counselor that outputs only JSON."},
            {"role": "user", "content": prompt}
        ]

        try:
            response_text = await self.ai_client.generate_chat_completion(
                messages=messages,
                json_mode=True,
                temperature=0.4
            )
            
            # Parse response
            data = json.loads(response_text)
            logger.info("Successfully generated career advice", target_roles=data.get("target_roles", []))
            return data
            
        except Exception as e:
            logger.error("Career advisor LLM call failed", error=str(e))
            # Fallback response
            return {
                "target_roles": ["Principal Engineer", "Technical Architect"],
                "market_trends": ["Increase in AI-driven workflows"],
                "upskilling_roadmap": [],
                "executive_summary": "Please retry the analysis shortly. System temporary issue."
            }


# Global singleton instance
_career_advisor = None

def get_career_advisor() -> CareerAdvisor:
    """Get or create the global CareerAdvisor singleton."""
    global _career_advisor
    if _career_advisor is None:
        _career_advisor = CareerAdvisor()
    return _career_advisor
