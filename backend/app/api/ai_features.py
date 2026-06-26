"""
AI Features API Router.

Exposes endpoints for ATS scoring, skill gap analysis, interview preparation,
career coaching roadmaps, and cover letter generation.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.services.ai.ats_scorer import get_ats_scorer
from app.services.ai.skill_gap import get_skill_gap_analyzer
from app.services.ai.interview import get_interview_generator
from app.services.ai.career_advisor import get_career_advisor
from app.services.ai.cover_letter import get_cover_letter_generator
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/ai")





# ─── Request Schemas ─────────────────────────────────

class ATSScoreRequest(BaseModel):
    profile_id: int
    job_id: Optional[int] = None
    custom_job_description: Optional[str] = None


class SkillGapRequest(BaseModel):
    profile_id: int
    job_id: Optional[int] = None
    custom_job_description: Optional[str] = None


class InterviewPrepRequest(BaseModel):
    profile_id: int
    job_id: Optional[int] = None
    custom_job_description: Optional[str] = None
    difficulty: str = Field("intermediate", description="easy, intermediate, hard")


class CareerAdviceRequest(BaseModel):
    profile_id: int
    target_role: Optional[str] = None


class CoverLetterRequest(BaseModel):
    profile_id: int
    job_id: Optional[int] = None
    custom_company_name: Optional[str] = None
    custom_job_title: Optional[str] = None
    custom_job_description: Optional[str] = None
    tone: str = Field("professional", description="professional, enthusiastic, confident")


# Helper to retrieve job description from job_id or custom text
async def _get_job_details(
    job_id: Optional[int],
    custom_desc: Optional[str],
    db: AsyncSession
) -> tuple[str, str, str]:
    """Returns (company_name, job_title, job_description)"""
    if job_id:
        job_res = await db.execute(select(Job).where(Job.id == job_id))
        job = job_res.scalar_one_or_none()
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job listing with ID {job_id} not found"
            )
        return job.company, job.title, job.description or ""
        
    if not custom_desc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either job_id or custom_job_description must be provided."
        )
    return "Target Company", "Target Position", custom_desc


# ─── API Endpoints ───────────────────────────────────

@router.post("/ats-score", status_code=status.HTTP_200_OK)
async def get_ats_compatibility_score(
    request: ATSScoreRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate ATS compatibility score and get actionable resume formatting feedback.
    """
    # Fetch profile — eagerly load `skills` to avoid MissingGreenlet on async session.
    result = await db.execute(
        select(CandidateProfile)
        .options(selectinload(CandidateProfile.skills))
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {request.profile_id} not found"
        )
        
    # Get resume text (we fallback to candidate summary + skills + experience if raw text is empty)
    resume_text = ""
    if profile.resume:
        # Load resume relationship if needed
        await db.refresh(profile, ["resume"])
        if profile.resume:
            resume_text = profile.resume.raw_text or ""
            
    if not resume_text:
        # Construct summary text
        skills_str = ", ".join([s.name for s in profile.skills])
        resume_text = f"Name: {profile.name}\nTitle: {profile.current_title}\nSummary: {profile.summary}\nSkills: {skills_str}"

    _, _, job_desc = await _get_job_details(request.job_id, request.custom_job_description, db)
    
    scorer = get_ats_scorer()
    report = await scorer.calculate_ats_score(resume_text, job_desc)
    return report


@router.post("/skill-gap", status_code=status.HTTP_200_OK)
async def get_skill_gap_analysis(
    request: SkillGapRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Perform technical skill gap analysis and generate a personalized upskilling curriculum.
    """
    # Fetch profile — eagerly load `skills` to avoid MissingGreenlet on async session.
    result = await db.execute(
        select(CandidateProfile)
        .options(selectinload(CandidateProfile.skills))
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {request.profile_id} not found"
        )

    skills_list = [s.name for s in profile.skills]
    _, _, job_desc = await _get_job_details(request.job_id, request.custom_job_description, db)
    
    analyzer = get_skill_gap_analyzer()
    analysis = await analyzer.analyze_skill_gap(skills_list, job_desc)
    return analysis


@router.post("/interview-questions", status_code=status.HTTP_200_OK)
async def get_interview_prep(
    request: InterviewPrepRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate tailored interview preparation Q&A cards based on profile and job.
    """
    # Fetch profile — skills are not accessed here, but load consistently for safety.
    result = await db.execute(
        select(CandidateProfile)
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {request.profile_id} not found"
        )

    _, _, job_desc = await _get_job_details(request.job_id, request.custom_job_description, db)
    
    generator = get_interview_generator()
    questions = await generator.generate_interview_questions(
        candidate_title=profile.current_title or "Software Engineer",
        job_description=job_desc,
        difficulty=request.difficulty
    )
    return {"success": True, "questions": questions}


@router.post("/career-advice", status_code=status.HTTP_200_OK)
async def get_career_coaching(
    request: CareerAdviceRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate personalized career path recommendations and upskilling roadmaps.
    """
    # Fetch profile — eagerly load `skills` to avoid MissingGreenlet on async session.
    result = await db.execute(
        select(CandidateProfile)
        .options(selectinload(CandidateProfile.skills))
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {request.profile_id} not found"
        )

    skills_list = [s.name for s in profile.skills]
    
    advisor = get_career_advisor()
    roadmap = await advisor.generate_career_advice(
        current_title=profile.current_title or "Software Engineer",
        skills=skills_list,
        target_role=request.target_role
    )
    return roadmap


@router.post("/cover-letter", status_code=status.HTTP_200_OK)
async def generate_tailored_cover_letter(
    request: CoverLetterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate a beautifully structured, highly personalized job cover letter.
    """
    # Fetch profile — eagerly load `skills` to avoid MissingGreenlet on async session.
    result = await db.execute(
        select(CandidateProfile)
        .options(selectinload(CandidateProfile.skills))
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {request.profile_id} not found"
        )

    skills_list = [s.name for s in profile.skills]
    
    # Resolve company, title, and desc
    if request.job_id:
        company_name, job_title, job_desc = await _get_job_details(request.job_id, None, db)
    else:
        if not request.custom_company_name or not request.custom_job_title or not request.custom_job_description:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="If job_id is not specified, custom_company_name, custom_job_title, and custom_job_description must be provided."
            )
        company_name = request.custom_company_name
        job_title = request.custom_job_title
        job_desc = request.custom_job_description

    generator = get_cover_letter_generator()
    cover_letter = await generator.generate_cover_letter(
        candidate_name=profile.name,
        current_title=profile.current_title or "Software Engineer",
        skills=skills_list,
        company_name=company_name,
        job_title=job_title,
        job_description=job_desc,
        tone=request.tone
    )
    return {"success": True, "cover_letter": cover_letter}
