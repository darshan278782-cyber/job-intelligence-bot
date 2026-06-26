"""
Skill Seeding & Verification Script.

Creates a test user and profile, runs the Skill Intelligence Engine
on sample skills, and demonstrates both graph-based and AI-based
skill inference, ensuring all database mappings work correctly.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Add backend to python path
backend_path = str(Path(__file__).parent.parent / "backend")
if backend_path not in sys.path:
    sys.path.append(backend_path)

from sqlalchemy import select
from app.config.settings import settings
from app.database.postgres import async_session_factory, engine, Base
from app.models.user import User
from app.models.candidate_profile import CandidateProfile
from app.models.skill import Skill
from app.services.skills.intelligence import get_skill_engine
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


async def verify_and_seed():
    """Verify database connection, seed a test profile, and run skill inference."""
    print("=" * 70)
    print("  AI Job Intelligence Bot — Skill Intelligence Verification")
    print("=" * 70)

    # Ensure database tables exist (convenience for local dev)
    print("\n1. Verifying database tables...")
    async with engine.begin() as conn:
        # This is safe to run; it won't drop existing tables
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tables verified.")

    async with async_session_factory() as db:
        # 2. Get or create a default test user
        print("\n2. Checking for test user...")
        result = await db.execute(select(User).where(User.email == "test.candidate@example.com"))
        user = result.scalar_one_or_none()
        
        if not user:
            print("Creating new test user...")
            user = User(
                email="test.candidate@example.com",
                name="Darshan Basale",
                is_active=True
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            print(f"✅ Created test user: {user.name} ({user.email})")
        else:
            print(f"✅ Found existing test user: {user.name} ({user.email})")

        # 3. Get or create a candidate profile
        print("\n3. Checking for candidate profile...")
        result = await db.execute(select(CandidateProfile).where(CandidateProfile.email == "test.candidate@example.com"))
        profile = result.scalar_one_or_none()
        
        if not profile:
            print("Creating new candidate profile...")
            profile = CandidateProfile(
                email="test.candidate@example.com",
                name="Darshan Basale",
                phone="+91 9876543210",
                location="San Francisco, CA",
                current_title="Senior Rulestream Engineer",
                summary="Experienced Engineer specializing in KBE, CAD Automation, and ETO systems.",
                salary_expectation=140000.0
            )
            db.add(profile)
            await db.commit()
            await db.refresh(profile)
            print(f"✅ Created candidate profile: ID {profile.id}")
        else:
            # Update title for our test case
            profile.current_title = "Senior Rulestream Engineer"
            db.add(profile)
            await db.commit()
            await db.refresh(profile)
            print(f"✅ Found existing candidate profile: ID {profile.id}")

        # 4. Run Skill Intelligence Engine
        print("\n4. Running Skill Intelligence Engine...")
        sample_explicit_skills = ["Siemens Rulestream", "NX", "Python", "FastAPI", "Docker"]
        print(f"Explicit skills from resume: {sample_explicit_skills}")
        
        engine_instance = get_skill_engine()
        
        # We'll run with use_ai=False first to show local graph speed,
        # then try with AI if OpenAI key is present.
        has_openai = bool(settings.openai_api_key)
        print(f"OpenAI Key Configured: {has_openai} (will use local graph + AI if true, otherwise local graph only)")
        
        print("\nProcessing skill extraction and inference...")
        skills = await engine_instance.infer_skills(
            explicit_skills=sample_explicit_skills,
            profile_id=profile.id,
            db=db,
            use_ai=has_openai
        )
        
        # 5. Display results
        print("\n" + "=" * 70)
        print(f"  SKILLS PROFILE FOR: {profile.name} (ID: {profile.id})")
        print("=" * 70)
        
        explicit = [s for s in skills if not s.is_inferred]
        inferred = [s for s in skills if s.is_inferred]
        
        print(f"\n[Explicit Skills] (Count: {len(explicit)})")
        for s in sorted(explicit, key=lambda x: x.name):
            print(f"  • {s.name:<25} | Category: {s.category:<20} | Confidence: {s.confidence_score:.2f} ({s.source})")
            
        print(f"\n[Inferred Skills] (Count: {len(inferred)})")
        for s in sorted(inferred, key=lambda x: -x.confidence_score):
            print(f"  • {s.name:<25} | Category: {s.category:<20} | Confidence: {s.confidence_score:.2f} ({s.source})")
            
        print("=" * 70)
        print("Skill seeding and verification completed successfully.")
        print("=" * 70)


if __name__ == "__main__":
    # Ensure env variables are loaded from .env if running directly
    from dotenv import load_dotenv
    load_dotenv()
    
    # Run async function
    asyncio.run(verify_and_seed())
