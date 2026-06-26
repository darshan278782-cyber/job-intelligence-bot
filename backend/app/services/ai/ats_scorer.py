"""
ATS Scorer Service.

Calculates ATS compatibility scores and provides rich feedback, keyword analyses,
and formatting recommendations based on candidate resume and job description.
"""

from __future__ import annotations

import json
from typing import Any, Dict
from app.services.ai.client import get_ai_client
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class ATSScorer:
    """Performs ATS compatibility scoring and provides structural/content feedback."""

    def __init__(self):
        self.ai_client = get_ai_client()

    async def calculate_ats_score(self, resume_text: str, job_description: str) -> Dict[str, Any]:
        """
        Run LLM-based ATS analysis of candidate's resume text against a target job description.
        """
        logger.info("Starting ATS score calculation")
        
        prompt = (
            "You are an elite ATS (Applicant Tracking System) parser and professional resume architect.\n"
            "Analyze the candidate's resume text against the provided job description. "
            "Perform a rigorous analysis and generate a comprehensive ATS compatibility report.\n\n"
            "Resume Text:\n"
            f"{resume_text}\n\n"
            "Job Description:\n"
            f"{job_description}\n\n"
            "Provide a JSON response with the following keys:\n"
            "1. 'ats_score': An integer score from 0 to 100 indicating overall ATS compatibility.\n"
            "2. 'keyword_density': A dictionary of key technical terms (e.g. 'Python', 'Docker') "
            "with their percentage density/usage in the resume, formatted as {keyword: percentage_float}.\n"
            "3. 'missing_keywords': A list of highly critical keywords/skills present in the job description "
            "but entirely absent or highly under-represented in the resume.\n"
            "4. 'formatting_issues': A list of structural or formatting problems identified in the text "
            "(e.g., lack of clear section headers, tables that may confuse parsers, missing contact info, vague dates).\n"
            "5. 'recommendations': A list of 3 to 5 specific, highly actionable improvement recommendations "
            "to optimize this resume for this specific job description.\n\n"
            "Return ONLY the raw JSON object. Do not wrap the JSON in markdown code blocks or add any conversational text."
        )

        messages = [
            {"role": "system", "content": "You are a precise ATS compatibility validator that outputs only structured JSON."},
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
            logger.info("Successfully calculated ATS score", score=data.get("ats_score"))
            return data
            
        except Exception as e:
            logger.error("ATS scorer LLM call failed", error=str(e))
            # Fallback response
            return {
                "ats_score": 0,
                "keyword_density": {},
                "missing_keywords": ["Error during AI processing"],
                "formatting_issues": ["System temporary issue"],
                "recommendations": ["Please retry the analysis shortly."]
            }


# Global singleton instance
_ats_scorer = None

def get_ats_scorer() -> ATSScorer:
    """Get or create the global ATSScorer singleton."""
    global _ats_scorer
    if _ats_scorer is None:
        _ats_scorer = ATSScorer()
    return _ats_scorer
