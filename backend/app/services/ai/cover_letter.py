"""
Cover Letter Generator Service.

Generates highly personalized, persuasive, and job-specific cover letters
based on candidate profiles and job details.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from app.services.ai.client import get_ai_client
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class CoverLetterGenerator:
    """Generates highly customized and persuasive job-specific cover letters."""

    def __init__(self):
        self.ai_client = get_ai_client()

    async def generate_cover_letter(
        self,
        candidate_name: str,
        current_title: str,
        skills: List[str],
        company_name: str,
        job_title: str,
        job_description: str,
        tone: str = "professional"
    ) -> str:
        """
        Generate a beautifully written, highly personalized cover letter.
        
        Args:
            candidate_name: Candidate's full name
            current_title: Candidate's current professional title
            skills: List of candidate's skills
            company_name: Name of the hiring company
            job_title: Target job title
            job_description: Target job description
            tone: Tone of the letter ('professional', 'enthusiastic', 'confident')
            
        Returns:
            The plain text cover letter.
        """
        logger.info("Starting cover letter generation", company=company_name, job=job_title, tone=tone)
        
        prompt = (
            "You are a master of business communication, executive resume writer, and persuasive copywriter.\n"
            "Your task is to write a highly compelling, beautifully structured, and personalized cover letter "
            "for a candidate applying to a specific role. Avoid generic templates. The letter must feel organic, "
            "connecting the candidate's unique skills directly to the company's requirements and culture.\n\n"
            "Candidate Information:\n"
            f"- Full Name: {candidate_name}\n"
            f"- Current/Recent Title: {current_title}\n"
            f"- Core Skills: {', '.join(skills[:12])}\n\n"
            "Job Information:\n"
            f"- Company Name: {company_name}\n"
            f"- Position Title: {job_title}\n"
            f"- Job Description: {job_description}\n\n"
            f"Required Tone: {tone}\n\n"
            "Instructions:\n"
            "1. Address the cover letter professionally (use 'Dear Hiring Team at [Company Name]' or similar).\n"
            "2. Write a captivating hook introducing the candidate and their enthusiasm for the role.\n"
            "3. Connect the candidate's background and core skills directly to the key requirements of the job "
            "in a highly persuasive manner, showing how they can drive value.\n"
            "4. Express a clear alignment with the company's mission/industry.\n"
            "5. Conclude with a strong call-to-action (requesting an interview) and a professional sign-off.\n"
            "6. Keep the length under 400 words. Make it read like a real human wrote it.\n\n"
            "Return ONLY the plain text of the cover letter. Do not wrap the text in JSON, markdown code blocks, "
            "or include any conversational introductory/concluding filler."
        )

        messages = [
            {"role": "system", "content": "You are a master business copywriter who outputs only raw, beautifully formatted letters."},
            {"role": "user", "content": prompt}
        ]

        try:
            cover_letter = await self.ai_client.generate_chat_completion(
                messages=messages,
                json_mode=False,
                temperature=0.7,
                use_cache=False  # Do not cache cover letters to ensure freshness and custom variations!
            )
            
            logger.info("Successfully generated cover letter")
            return cover_letter.strip()
            
        except Exception as e:
            logger.error("Cover letter generator LLM call failed", error=str(e))
            # Fallback letter
            return (
                f"Dear Hiring Team at {company_name},\n\n"
                f"I am writing to express my strong interest in the {job_title} position. "
                f"As a {current_title} with skills in {', '.join(skills[:3])}, I am confident in my "
                f"ability to add immediate value to your team.\n\n"
                f"Thank you for your time and consideration. I look forward to discussing how my "
                f"background aligns with your needs.\n\n"
                f"Sincerely,\n"
                f"{candidate_name}"
            )


# Global singleton instance
_cover_letter_gen = None

def get_cover_letter_generator() -> CoverLetterGenerator:
    """Get or create the global CoverLetterGenerator singleton."""
    global _cover_letter_gen
    if _cover_letter_gen is None:
        _cover_letter_gen = CoverLetterGenerator()
    return _cover_letter_gen
