"""
Interview Preparation Service.

Generates highly tailored, role-specific technical and behavioral interview questions
with complete answer guidelines, helping candidates prepare for target jobs.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List
from app.services.ai.client import get_ai_client
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class InterviewPrepGenerator:
    """Generates custom technical and behavioral interview prep questions and response templates."""

    def __init__(self):
        self.ai_client = get_ai_client()

    async def generate_interview_questions(
        self,
        candidate_title: str,
        job_description: str,
        difficulty: str = "intermediate"
    ) -> List[Dict[str, Any]]:
        """
        Generate a list of custom interview questions based on the candidate's profile and the job description.
        """
        logger.info("Starting interview question generation", difficulty=difficulty)
        
        prompt = (
            "You are a Principal Tech Lead and professional interviewer at a major technology firm.\n"
            "Your task is to generate a list of 5 highly targeted interview questions (3 technical, 2 behavioral) "
            "custom-tailored for a candidate with the current title of '{candidate_title}' applying to a job with the "
            "provided description. The questions should be at an '{difficulty}' level.\n\n"
            "Candidate Current Title: {candidate_title}\n"
            "Target Job Description:\n"
            f"{job_description}\n\n"
            "Provide a JSON response containing a single key 'questions' which maps to a list of dicts. "
            "Each question dict must contain the following keys:\n"
            "1. 'question': The exact question string to ask the candidate.\n"
            "2. 'type': The question type, either 'technical' or 'behavioral'.\n"
            "3. 'difficulty': The question difficulty, either 'easy', 'medium', or 'hard'.\n"
            "4. 'answer_guideline': A detailed 2-to-3 sentence guideline on how the candidate should structure "
            "their response (e.g., outlining the specific technical components to explain, or suggesting the "
            "STAR method (Situation, Task, Action, Result) for behavioral questions).\n"
            "5. 'ideal_answer': A concise example response or key bullet points representing a high-scoring answer.\n\n"
            "Return ONLY the raw JSON object. Do not wrap the JSON in markdown code blocks or add any conversational text."
        ).format(candidate_title=candidate_title, difficulty=difficulty)

        messages = [
            {"role": "system", "content": "You are a professional technical interviewer that outputs only JSON."},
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
            questions = data.get("questions", [])
            logger.info("Successfully generated interview questions", count=len(questions))
            return questions
            
        except Exception as e:
            logger.error("Interview generator LLM call failed", error=str(e))
            # Fallback response
            return [
                {
                    "question": "Error during question generation",
                    "type": "technical",
                    "difficulty": "medium",
                    "answer_guideline": "Please retry generating the interview preparation material.",
                    "ideal_answer": "System temporary issue."
                }
            ]


# Global singleton instance
_interview_generator = None

def get_interview_generator() -> InterviewPrepGenerator:
    """Get or create the global InterviewPrepGenerator singleton."""
    global _interview_generator
    if _interview_generator is None:
        _interview_generator = InterviewPrepGenerator()
    return _interview_generator
