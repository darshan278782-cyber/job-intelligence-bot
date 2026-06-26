"""
Exports API Router.

Handles generating and downloading CSV, Excel, and PDF reports for candidate job matches.
"""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.job_match import JobMatch
from app.models.job import Job
from app.services.exports.csv_export import export_matches_to_csv
from app.services.exports.excel import export_matches_to_excel
from app.services.exports.pdf import export_profile_report_to_pdf
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/exports")





async def _get_profile_and_matches(profile_id: int, db: AsyncSession) -> tuple[CandidateProfile, list[JobMatch]]:
    """Helper to fetch profile and matches with preloaded relationships."""
    # 1. Fetch profile
    profile_res = await db.execute(
        select(CandidateProfile)
        .where(CandidateProfile.id == profile_id)
        .options(
            selectinload(CandidateProfile.skills),
            selectinload(CandidateProfile.experience)
        )
    )
    profile = profile_res.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile ID {profile_id} not found"
        )
        
    # 2. Fetch matches sorted by score descending
    matches_res = await db.execute(
        select(JobMatch)
        .where(JobMatch.profile_id == profile_id)
        .options(selectinload(JobMatch.job).selectinload(Job.source))
        .order_by(JobMatch.total_score.desc())
    )
    matches = list(matches_res.scalars().all())
    
    if not matches:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No job matches found for this candidate profile. Please run match calculations first."
        )
        
    return profile, matches


# ─── Export Endpoints ────────────────────────────────

@router.get("/csv", status_code=status.HTTP_200_OK)
async def download_csv_report(
    profile_id: int = Query(..., description="ID of the candidate profile"),
    db: AsyncSession = Depends(get_db)
):
    """
    Download a CSV file containing all job match listings and scores.
    """
    _, matches = await _get_profile_and_matches(profile_id, db)
    
    try:
        csv_data = export_matches_to_csv(matches)
        
        # Return CSV response
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=job_matches_profile_{profile_id}.csv"
            }
        )
    except Exception as e:
        logger.error("CSV download failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate CSV: {str(e)}"
        )


@router.get("/excel", status_code=status.HTTP_200_OK)
async def download_excel_report(
    profile_id: int = Query(..., description="ID of the candidate profile"),
    db: AsyncSession = Depends(get_db)
):
    """
    Download a beautifully styled Excel workbook containing all job matches and details.
    """
    _, matches = await _get_profile_and_matches(profile_id, db)
    
    try:
        excel_bytes = export_matches_to_excel(matches)
        
        # Return Excel response
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=job_matches_profile_{profile_id}.xlsx"
            }
        )
    except Exception as e:
        logger.error("Excel download failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate Excel: {str(e)}"
        )


@router.get("/pdf", status_code=status.HTTP_200_OK)
async def download_pdf_report(
    profile_id: int = Query(..., description="ID of the candidate profile"),
    db: AsyncSession = Depends(get_db)
):
    """
    Download an executive PDF report containing profile summary, skills, and top job matches.
    """
    profile, matches = await _get_profile_and_matches(profile_id, db)
    
    try:
        pdf_bytes = export_profile_report_to_pdf(profile, matches)
        
        # Return PDF response
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=job_intelligence_report_profile_{profile_id}.pdf"
            }
        )
    except Exception as e:
        logger.error("PDF download failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}"
        )
