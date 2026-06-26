"""
Resume processing orchestrator.

Coordinates the full resume processing pipeline:
1. File upload handling and storage
2. Text extraction via parser
3. Field extraction via extractor
4. Database storage (CandidateProfile + related models)
5. Vector embedding generation

This is the main entry point for resume processing.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.candidate_profile import CandidateProfile
from app.models.education import Education
from app.models.experience import Experience
from app.models.project import Project
from app.models.resume import Resume
from app.models.skill import Skill
from app.services.resume.extractor import ResumeExtractor
from app.services.resume.parser import ResumeParser

logger = logging.getLogger(__name__)


class ResumeProcessor:
    """
    Orchestrates resume upload, parsing, extraction, and storage.

    Usage:
        processor = ResumeProcessor()
        resume = await processor.upload_and_store(db, user_id, file, filename)
        profile = await processor.process_resume(db, resume.id)
    """

    def __init__(self):
        self.parser = ResumeParser()
        self.extractor = ResumeExtractor()
        from app.services.resume.profile_extractor import get_resume_profile_extractor
        self.ai_extractor = get_resume_profile_extractor()

    async def upload_and_store(
        self,
        db: AsyncSession,
        user_id: int,
        file_content: bytes,
        filename: str,
    ) -> Resume:
        """
        Handle file upload: validate, store on disk, create DB record.

        Args:
            db: Database session.
            user_id: ID of the uploading user.
            file_content: Raw file bytes.
            filename: Original filename.

        Returns:
            Resume model instance.
        """
        # Validate file extension
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in settings.upload_allowed_extensions:
            raise ValueError(
                f"Unsupported file type: {ext}. "
                f"Allowed: {', '.join(settings.upload_allowed_extensions)}"
            )

        # Validate file size
        if len(file_content) > settings.upload_max_size_bytes:
            raise ValueError(
                f"File too large: {len(file_content) / (1024 * 1024):.1f}MB. "
                f"Maximum: {settings.upload_max_size_mb}MB"
            )

        # Compute file hash for deduplication
        file_hash = hashlib.sha256(file_content).hexdigest()

        # Check if this exact file was already uploaded by this user
        existing = await db.execute(
            select(Resume).where(
                Resume.user_id == user_id,
                Resume.file_hash == file_hash,
            )
        )
        existing_resume = existing.scalar_one_or_none()
        if existing_resume:
            logger.info(
                f"Duplicate resume detected for user {user_id}: {filename}"
            )
            return existing_resume

        # Store file on disk
        upload_dir = settings.upload_path / str(user_id)
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Generate unique filename
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_name = self._sanitize_filename(filename)
        stored_filename = f"{timestamp}_{safe_name}"
        file_path = upload_dir / stored_filename

        with open(file_path, "wb") as f:
            f.write(file_content)

        logger.info(f"Resume stored: {file_path}")

        # Create database record
        resume = Resume(
            user_id=user_id,
            filename=filename,
            file_path=str(file_path),
            file_type=ext,
            file_size=len(file_content),
            file_hash=file_hash,
            parsing_status="pending",
        )
        db.add(resume)
        await db.flush()
        await db.refresh(resume)

        logger.info(f"Resume record created: id={resume.id}, file={filename}")
        return resume

    async def process_resume(
        self,
        db: AsyncSession,
        resume_id: int,
    ) -> CandidateProfile:
        """
        Process an uploaded resume: parse → extract → store profile.

        Args:
            db: Database session.
            resume_id: ID of the resume to process.

        Returns:
            CandidateProfile model instance with all related data.
        """
        # Load resume record
        result = await db.execute(select(Resume).where(Resume.id == resume_id))
        resume = result.scalar_one_or_none()
        if not resume:
            raise ValueError(f"Resume not found: {resume_id}")

        if resume.parsing_status == "completed":
            # Return existing profile
            profile_result = await db.execute(
                select(CandidateProfile).where(
                    CandidateProfile.resume_id == resume_id
                )
            )
            existing_profile = profile_result.scalar_one_or_none()
            if existing_profile:
                logger.info(f"Resume {resume_id} already processed, returning existing profile")
                return existing_profile

        logger.info(f"Processing resume {resume_id}: {resume.filename}")

        # Update status to processing
        resume.parsing_status = "processing"
        await db.flush()

        try:
            # Step 1: Parse file to raw text
            parsed = self.parser.parse(resume.file_path, resume.file_type)
            raw_text = parsed["raw_text"]
            sections = parsed.get("sections", {})

            # Store raw text and parsed data
            resume.raw_text = raw_text
            resume.parsed_data = {
                "sections": list(sections.keys()),
                "metadata": parsed.get("metadata", {}),
                "tables_count": len(parsed.get("tables", [])),
            }

            # Step 2: Extract structured fields using both heuristics and strict LLM validation
            extracted = self.extractor.extract(raw_text, sections)
            try:
                ai_extracted = await self.ai_extractor.extract_profile(raw_text)
                if ai_extracted:
                    for k, v in ai_extracted.items():
                        if v and v != "NOT_FOUND":
                            extracted[k] = v
            except Exception as ai_err:
                logger.warning(f"Strict AI profile extraction failed, falling back to heuristics: {ai_err}")

            # Step 3: Create CandidateProfile
            profile = await self._create_profile(db, resume, extracted)

            # Step 4: Create related records
            await self._create_skills(db, profile.id, extracted)
            await self._create_experience(db, profile.id, extracted, raw_text)
            await self._create_education(db, profile.id, extracted)
            await self._create_projects(db, profile.id, extracted)

            # Update resume status
            resume.parsing_status = "completed"
            resume.processed_at = datetime.now(timezone.utc)
            resume.parsing_error = None

            await db.flush()
            await db.refresh(profile)

            logger.info(
                f"Resume {resume_id} processed successfully. "
                f"Profile: {profile.name}, Skills: {len(extracted.get('skills', []))}"
            )

            return profile

        except Exception as e:
            logger.error(f"Resume processing failed for {resume_id}: {e}")
            resume.parsing_status = "failed"
            resume.parsing_error = str(e)[:1000]
            await db.flush()
            raise

    async def _create_profile(
        self,
        db: AsyncSession,
        resume: Resume,
        extracted: dict,
    ) -> CandidateProfile:
        """Create the main candidate profile record."""
        # Delete existing profile if re-processing
        existing_result = await db.execute(
            select(CandidateProfile).where(
                CandidateProfile.resume_id == resume.id
            )
        )
        existing = existing_result.scalar_one_or_none()
        if existing:
            await db.delete(existing)
            await db.flush()

        profile = CandidateProfile(
            resume_id=resume.id,
            name=extracted.get("name"),
            email=extracted.get("email"),
            phone=extracted.get("phone"),
            linkedin_url=extracted.get("linkedin_url"),
            github_url=extracted.get("github_url"),
            portfolio_url=extracted.get("portfolio_url"),
            location=extracted.get("location"),
            current_title=extracted.get("current_title"),
            summary=extracted.get("summary"),
            total_experience_years=extracted.get("total_experience_years"),
            salary_expectation=extracted.get("salary_expectation"),
            all_skills=extracted.get("skills", []),
            all_titles=extracted.get("past_titles", []),
            keywords=extracted.get("keywords", []),
            domains=extracted.get("domains", []),
            tools=extracted.get("tools", []),
            certifications=extracted.get("certifications", []),
        )
        db.add(profile)
        await db.flush()
        await db.refresh(profile)
        return profile

    async def _create_skills(
        self,
        db: AsyncSession,
        profile_id: int,
        extracted: dict,
    ) -> list[Skill]:
        """Create Skill records from extracted data."""
        skills = []
        seen_names = set()

        # Categorize skills
        all_skills = extracted.get("skills", [])
        tools = set(s.lower() for s in extracted.get("tools", []))
        technologies = set(s.lower() for s in extracted.get("technologies", []))

        for skill_name in all_skills:
            name_lower = skill_name.lower()
            if name_lower in seen_names:
                continue
            seen_names.add(name_lower)

            # Determine category
            if name_lower in ResumeExtractor.PROGRAMMING_LANGUAGES:
                category = "programming_language"
            elif name_lower in ResumeExtractor.FRAMEWORKS_AND_LIBRARIES:
                category = "framework"
            elif name_lower in tools or name_lower in ResumeExtractor.TOOLS_AND_PLATFORMS:
                category = "tool"
            elif name_lower in ResumeExtractor.SOFT_SKILLS:
                category = "soft_skill"
            else:
                category = "other"

            skill = Skill(
                profile_id=profile_id,
                name=skill_name,
                category=category,
                is_inferred=False,
                source="resume",
                confidence_score=1.0,
            )
            db.add(skill)
            skills.append(skill)

        await db.flush()
        return skills

    async def _create_experience(
        self,
        db: AsyncSession,
        profile_id: int,
        extracted: dict,
        raw_text: str = "",
    ) -> list[Experience]:
        """Create Experience records from extracted data with strict company validation."""
        entries = extracted.get("experience", [])
        records = []
        resume_lower = raw_text.lower() if raw_text else ""

        for entry in entries:
            if not entry.get("title") and not entry.get("company"):
                continue

            # ✅ STRICT VALIDATION: Verify extracted company name is in actual resume text
            company = entry.get("company", "")
            if company and resume_lower:
                if company.lower() not in resume_lower:
                    logger.warning(f"HALLUCINATION DETECTED: Experience company '{company}' not found in resume text. Skipping.")
                    continue

            # Parse dates
            start_date, end_date, is_current = self._parse_date_range(
                entry.get("dates", "")
            )

            record = Experience(
                profile_id=profile_id,
                company=entry.get("company", "Unknown"),
                title=entry.get("title", "Unknown"),
                location=entry.get("location"),
                start_date=start_date,
                end_date=end_date,
                is_current=is_current,
                description=entry.get("description"),
                responsibilities=entry.get("responsibilities", []),
                technologies_used=entry.get("technologies", []),
            )
            db.add(record)
            records.append(record)

        await db.flush()
        return records

    async def _create_education(
        self,
        db: AsyncSession,
        profile_id: int,
        extracted: dict,
    ) -> list[Education]:
        """Create Education records from extracted data."""
        entries = extracted.get("education", [])
        records = []

        for entry in entries:
            if not entry.get("degree") and not entry.get("institution"):
                continue

            # Parse dates
            start_date, end_date, _ = self._parse_date_range(
                entry.get("dates", "")
            )

            record = Education(
                profile_id=profile_id,
                institution=entry.get("institution", "Unknown"),
                degree=entry.get("degree"),
                field_of_study=entry.get("field"),
                start_date=start_date,
                end_date=end_date,
                gpa=entry.get("gpa"),
            )
            db.add(record)
            records.append(record)

        await db.flush()
        return records

    async def _create_projects(
        self,
        db: AsyncSession,
        profile_id: int,
        extracted: dict,
    ) -> list[Project]:
        """Create Project records from extracted data."""
        entries = extracted.get("projects", [])
        records = []

        for entry in entries:
            if not entry.get("name"):
                continue

            record = Project(
                profile_id=profile_id,
                name=entry["name"],
                description=entry.get("description"),
                technologies=entry.get("technologies", []),
                url=entry.get("url"),
            )
            db.add(record)
            records.append(record)

        await db.flush()
        return records

    def _parse_date_range(
        self, date_str: str
    ) -> tuple[Optional[object], Optional[object], bool]:
        """
        Parse a date range string into start_date, end_date, is_current.

        Handles: "2020 - Present", "Jan 2019 - Dec 2021", "2018 - 2023"
        """
        import re
        from datetime import date

        if not date_str:
            return None, None, False

        is_current = bool(
            re.search(r"(?i)present|current|now|ongoing", date_str)
        )

        # Extract years
        years = re.findall(r"\b(19|20)\d{2}\b", date_str)

        if len(years) >= 2:
            try:
                start_date = date(int(years[0]), 1, 1)
                end_date = None if is_current else date(int(years[1]), 12, 31)
                return start_date, end_date, is_current
            except ValueError:
                pass
        elif len(years) == 1:
            try:
                start_date = date(int(years[0]), 1, 1)
                return start_date, None, is_current
            except ValueError:
                pass

        return None, None, is_current

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """Sanitize filename for safe storage."""
        import re
        # Remove path separators and dangerous characters
        name = filename.replace("/", "_").replace("\\", "_").replace("\0", "")
        name = name.lstrip(".")
        name = re.sub(r"[^\w\-.]", "_", name)
        name = re.sub(r"_{2,}", "_", name)
        return name[:200]
