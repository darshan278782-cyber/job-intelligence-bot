import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient

# Mark all tests in this file as async
pytestmark = pytest.mark.asyncio

async def test_full_resume_processing_workflow(client: AsyncClient):
    """
    Integration test for the complete resume processing workflow.
    
    Workflow:
    1. Upload a resume via POST /api/resume/upload-resume
    2. Extract the candidate profile via POST /api/resume/extract-profile
    3. Check the processing status via GET /api/resume/{resume_id}/status
    4. Retrieve the extracted profile via GET /api/resume/profile/{profile_id}
    
    Verifies:
    - End-to-end API communication.
    - Persistence of the resume and profile in the database.
    - Execution of the strict company validation rules during extraction,
      ensuring hallucinated companies are filtered out before saving.
    """
    
    # Define a realistic resume text
    resume_text = """
    DARSHAN AJIT BASALE
    Mechanical Design Engineer
    Email: darshan.basale@example.com | Phone: +91 98228 48813 | Pune, India
    
    EXPERIENCE
    - Software Engineer at Pratiti Technology, Pune (06/2025 - Present)
      Built engineering automation tools.
    - Application Engineer at Three M Software Private Ltd, Pune (10/2023 - 09/2024)
      Designed 2D/3D parts in Siemens NX.
    """
    
    # Define the mock AI output containing both valid and hallucinated companies
    mock_ai_output = {
        "name": "Darshan Basale",
        "email": "darshan.basale@example.com",
        "phone": "+91 98228 48813",
        "location": "Pune, India",
        "current_role": "Lead CAD Automation Engineer",  # Hallucination (wrong title)
        "current_company": "Tata Technologies",          # Hallucination (not in resume)
        "current_start_date": "2025-06",
        "current_end_date": "Present",
        "experience": [
            {
                "company": "Pratiti Technology",          # Valid (in resume)
                "role": "Software Engineer",
                "start_date": "2025-06",
                "end_date": "Present",
                "description": "Built engineering automation tools."
            },
            {
                "company": "Geometric Ltd",               # Hallucination (not in resume)
                "role": "CAD Engineer",
                "start_date": "2024-09",
                "end_date": "2025-05",
                "description": "Designed CAD templates."
            }
        ],
        "education": [],
        "skills": ["Python", "Siemens Rulestream", "NX"],
        "tools": ["Rulestream", "NX"],
        "domains": [],
        "certifications": []
    }
    
    # ─── STEP 1: Upload Resume ───
    # We upload the resume as a text file
    upload_response = await client.post(
        "/api/resume/upload-resume",
        files={"file": ("darshan_resume.txt", resume_text.encode("utf-8"), "text/plain")}
    )
    
    assert upload_response.status_code == 201
    upload_data = upload_response.json()
    assert upload_data["filename"] == "darshan_resume.txt"
    assert upload_data["parsing_status"] == "pending"
    
    resume_id = upload_data["id"]
    assert resume_id is not None

    # ─── STEP 2: Trigger Profile Extraction with Mocked AI ───
    # We mock the _call_llm_strict method to return our predefined JSON payload
    # which contains a mix of real and hallucinated details.
    extractor_path = "app.services.resume.profile_extractor.ResumeProfileExtractor._call_llm_strict"
    
    with patch(extractor_path, new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = mock_ai_output
        
        extract_response = await client.post(
            f"/api/resume/extract-profile?resume_id={resume_id}"
        )
        
        assert extract_response.status_code == 200
        extract_data = extract_response.json()
        assert extract_data["success"] is True
        
        profile_data = extract_data["data"]
        
        # Verify the validation rules were applied:
        # The hallucinated experience entry ("Geometric Ltd") and current company ("Tata Technologies")
        # must be skipped because they are not present in the resume text.
        experience_entries = profile_data["experience"]
        companies_saved = [exp["company"].lower() for exp in experience_entries]
        
        assert "pratiti technology" in companies_saved
        assert "tata technologies" not in companies_saved
        assert "geometric ltd" not in companies_saved
        
    # ─── STEP 3: Verify Processing Status ───
    status_response = await client.get(f"/api/resume/{resume_id}/status")
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["parsing_status"] == "completed"
    assert status_data["parsing_error"] is None

    # ─── STEP 4: Retrieve Extracted Profile ───
    profile_id = profile_data["id"]
    get_profile_response = await client.get(f"/api/resume/profile/{profile_id}")
    assert get_profile_response.status_code == 200
    
    get_profile_data = get_profile_response.json()
    assert get_profile_data["success"] is True
    
    saved_profile = get_profile_data["data"]
    assert saved_profile["name"] == "Darshan Basale"
    
    saved_experience = saved_profile["experience"]
    saved_companies = [exp["company"].lower() for exp in saved_experience]
    assert "pratiti technology" in saved_companies
    assert "tata technologies" not in saved_companies
    assert "geometric ltd" not in saved_companies
