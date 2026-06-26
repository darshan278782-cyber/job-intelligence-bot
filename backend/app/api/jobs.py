"""
Job API Endpoints.

Handles job searches, listings, bookmarks (saving jobs), and matching triggers.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.job_source import JobSource
from app.models.saved_job import SavedJob
from app.models.job_match import JobMatch
from app.schemas.job import JobSearchRequest, JobResponse, SaveJobRequest, SavedJobResponse, MatchCalculateRequest, JobMatchResponse
from app.services.search.aggregator import get_job_aggregator
from app.services.search.query_generator import get_query_generator
from app.services.matching.ranker import get_job_ranker
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/jobs")





@router.post("/search", response_model=List[JobResponse], status_code=status.HTTP_200_OK)
async def search_jobs(
    request: JobSearchRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger a parallel multi-source job search.
    If no keywords or location are provided, it automatically generates optimized
    search queries using the candidate's profile (skills, title, experience).
    """
    # 1. Fetch the candidate profile
    result = await db.execute(
        select(CandidateProfile)
        .where(CandidateProfile.id == request.profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile with ID {request.profile_id} not found"
        )

    # 2. Extract profile details
    skills_list = [s.name for s in profile.skills]
    target_loc = request.location or profile.location or "United States"
    
    # Calculate years of experience (approximate from experience table)
    years_exp = 5.0  # Default baseline
    
    # 3. Generate search query matrix
    search_queries = []
    if request.keywords:
        # If keywords are explicitly provided, search them
        for kw in request.keywords:
            search_queries.append({
                "query": kw,
                "location": target_loc,
                "priority": 1
            })
    else:
        # Generate smart queries based on profile
        q_gen = get_query_generator()
        search_queries = await q_gen.generate_optimized_queries(
            current_title=profile.current_title or "Software Engineer",
            skills=skills_list,
            years_of_experience=years_exp,
            target_location=target_loc,
            use_ai=True
        )

    if not search_queries:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not generate search queries for candidate profile"
        )

    # 4. Execute parallel search using the aggregator
    aggregator = get_job_aggregator()
    all_jobs: List[Job] = []
    
    # We run the top 2 highest priority queries to avoid rate limits and keep response times fast
    # While still offering highly relevant results!
    target_queries = search_queries[:2]
    logger.info("Executing top generated queries", queries=target_queries)
    
    # Run the searches in parallel
    search_tasks = []
    for q_payload in target_queries:
        search_tasks.append(
            aggregator.search_all_sources(
                query=q_payload["query"],
                location=q_payload["location"],
                db=db,
                sources=request.sources,
                limit_per_source=request.max_results // len(target_queries) if request.max_results else 20
            )
        )
        
    task_results = await asyncio.gather(*search_tasks, return_exceptions=True)
    
    # Gather successfully fetched jobs
    seen_ids = set()
    for res in task_results:
        if isinstance(res, list):
            for job in res:
                if job.id not in seen_ids:
                    seen_ids.add(job.id)
                    all_jobs.append(job)
        elif isinstance(res, Exception):
            logger.error("Search query thread failed", error=str(res))

    # Clean and convert to schema-compliant response list
    response_jobs = []
    for j in all_jobs:
        # Map source name
        source_name = "Unknown"
        if j.source:
            source_name = j.source.name
            
        response_jobs.append(
            JobResponse(
                id=j.id,
                title=j.title,
                company=j.company,
                location=j.location,
                work_mode=j.work_mode,
                salary_min=j.salary_min,
                salary_max=j.salary_max,
                salary_currency=j.salary_currency,
                salary_display=j.salary_display,
                experience_required=j.experience_required,
                employment_type=j.employment_type,
                seniority_level=j.seniority_level,
                description_summary=j.description_summary,
                required_skills=j.required_skills or [],
                apply_url=j.apply_url,
                company_logo=j.company_logo,
                posted_at=j.posted_at,
                source_name=source_name,
                is_active=j.is_active
            )
        )

    return response_jobs


@router.get("/listings", response_model=Dict[str, Any])
async def list_job_listings(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    source: Optional[str] = None,
    location: Optional[str] = None,
    work_mode: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a paginated, filterable list of all fetched job listings in the database.
    """
    stmt = select(Job).where(Job.is_active == True)
    
    # Apply filters
    if source:
        stmt = stmt.join(Job.source).where(func.lower(JobSource.name) == source.lower())
    if location:
        stmt = stmt.where(Job.location.ilike(f"%{location}%"))
    if work_mode:
        stmt = stmt.where(Job.work_mode == work_mode)
        
    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar_one()
    
    # Paginated select
    stmt = stmt.order_by(Job.posted_at.desc().nulls_last()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    
    response_jobs = []
    for j in jobs:
        response_jobs.append(
            JobResponse(
                id=j.id,
                title=j.title,
                company=j.company,
                location=j.location,
                work_mode=j.work_mode,
                salary_min=j.salary_min,
                salary_max=j.salary_max,
                salary_currency=j.salary_currency,
                salary_display=j.salary_display,
                experience_required=j.experience_required,
                employment_type=j.employment_type,
                seniority_level=j.seniority_level,
                description_summary=j.description_summary,
                required_skills=j.required_skills or [],
                apply_url=j.apply_url,
                company_logo=j.company_logo,
                posted_at=j.posted_at,
                source_name=j.source.name if j.source else "Unknown",
                is_active=j.is_active
            )
        )
        
    total_pages = (total + page_size - 1) // page_size
    
    return {
        "success": True,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "jobs": response_jobs
    }


@router.post("/save", response_model=SavedJobResponse, status_code=status.HTTP_201_CREATED)
async def save_job(
    request: SaveJobRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Bookmark/save a job for the candidate.
    """
    # Check if job exists
    job_res = await db.execute(select(Job).where(Job.id == request.job_id))
    job = job_res.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with ID {request.job_id} not found"
        )
        
    # Check if already saved (default user_id = 1 for MVP)
    user_id = 1
    existing_res = await db.execute(
        select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == request.job_id)
    )
    existing = existing_res.scalar_one_or_none()
    
    if existing:
        existing.notes = request.notes
        db.add(existing)
        await db.commit()
        await db.refresh(existing)
        saved = existing
    else:
        saved = SavedJob(
            user_id=user_id,
            job_id=request.job_id,
            notes=request.notes,
            status="saved"
        )
        db.add(saved)
        await db.commit()
        await db.refresh(saved)
        
    # Format response
    return SavedJobResponse(
        id=saved.id,
        notes=saved.notes,
        status=saved.status,
        saved_at=saved.saved_at,
        applied_at=saved.applied_at,
        job=JobResponse(
            id=job.id,
            title=job.title,
            company=job.company,
            location=job.location,
            work_mode=job.work_mode,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            salary_currency=job.salary_currency,
            salary_display=job.salary_display,
            experience_required=job.experience_required,
            employment_type=job.employment_type,
            seniority_level=job.seniority_level,
            description_summary=job.description_summary,
            required_skills=job.required_skills or [],
            apply_url=job.apply_url,
            company_logo=job.company_logo,
            posted_at=job.posted_at,
            source_name=job.source.name if job.source else "Unknown",
            is_active=job.is_active
        )
    )


@router.get("/saved", response_model=List[SavedJobResponse])
async def list_saved_jobs(db: AsyncSession = Depends(get_db)):
    """
    Get all bookmarked jobs for the user.
    """
    user_id = 1  # Default user for MVP
    # Eagerly load `job` and `job.source` to prevent MissingGreenlet errors
    # on async sessions which do not support lazy loading.
    stmt = (
        select(SavedJob)
        .options(selectinload(SavedJob.job).selectinload(Job.source))
        .where(SavedJob.user_id == user_id)
        .order_by(SavedJob.saved_at.desc())
    )
    result = await db.execute(stmt)
    saved_list = result.scalars().all()
    
    response_list = []
    for s in saved_list:
        j = s.job
        response_list.append(
            SavedJobResponse(
                id=s.id,
                notes=s.notes,
                status=s.status,
                saved_at=s.saved_at,
                applied_at=s.applied_at,
                job=JobResponse(
                    id=j.id,
                    title=j.title,
                    company=j.company,
                    location=j.location,
                    work_mode=j.work_mode,
                    salary_min=j.salary_min,
                    salary_max=j.salary_max,
                    salary_currency=j.salary_currency,
                    salary_display=j.salary_display,
                    experience_required=j.experience_required,
                    employment_type=j.employment_type,
                    seniority_level=j.seniority_level,
                    description_summary=j.description_summary,
                    required_skills=j.required_skills or [],
                    apply_url=j.apply_url,
                    company_logo=j.company_logo,
                    posted_at=j.posted_at,
                    source_name=j.source.name if j.source else "Unknown",
                    is_active=j.is_active
                )
            )
        )
    return response_list


@router.post("/calculate-match", response_model=List[JobMatchResponse], status_code=status.HTTP_200_OK)
async def calculate_match(
    request: MatchCalculateRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger and run match calculations for a candidate profile against job listings.
    Returns a sorted list of matching results with granular component scores.
    """
    try:
        ranker = get_job_ranker()
        matches = await ranker.rank_jobs_for_profile(
            profile_id=request.profile_id,
            db=db,
            job_ids=request.job_ids
        )
        
        # Format response
        response_matches = []
        for m in matches:
            j = m.job
            response_matches.append(
                JobMatchResponse(
                    id=m.id,
                    total_score=m.total_score,
                    classification=m.classification,
                    skills_score=m.skills_score,
                    experience_score=m.experience_score,
                    title_score=m.title_score,
                    domain_score=m.domain_score,
                    salary_score=m.salary_score,
                    location_score=m.location_score,
                    matched_skills=m.matched_skills or [],
                    missing_skills=m.missing_skills or [],
                    bonus_skills=m.bonus_skills or [],
                    calculated_at=m.calculated_at,
                    job=JobResponse(
                        id=j.id,
                        title=j.title,
                        company=j.company,
                        location=j.location,
                        work_mode=j.work_mode,
                        salary_min=j.salary_min,
                        salary_max=j.salary_max,
                        salary_currency=j.salary_currency,
                        salary_display=j.salary_display,
                        experience_required=j.experience_required,
                        employment_type=j.employment_type,
                        seniority_level=j.seniority_level,
                        description_summary=j.description_summary,
                        required_skills=j.required_skills or [],
                        apply_url=j.apply_url,
                        company_logo=j.company_logo,
                        posted_at=j.posted_at,
                        source_name=j.source.name if j.source else "Unknown",
                        is_active=j.is_active
                    )
                )
            )
        return response_matches
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(ve)
        )
    except Exception as e:
        logger.error("Match calculation failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate match scores: {str(e)}"
        )
