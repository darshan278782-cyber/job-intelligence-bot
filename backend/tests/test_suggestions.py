import pytest
from app.services.search.aggregator import get_job_aggregator
from app.services.resume.profile_extractor import get_resume_profile_extractor

def test_is_india_location():
    """
    Test that JobSearchAggregator correctly identifies India-based or remote/hybrid locations
    and rejects non-India locations.
    """
    aggregator = get_job_aggregator()
    
    # India locations
    assert aggregator._is_india_location("Pune") is True
    assert aggregator._is_india_location("Bangalore, India") is True
    assert aggregator._is_india_location("Mumbai") is True
    assert aggregator._is_india_location("Remote") is True
    assert aggregator._is_india_location("Hybrid - Pune") is True
    assert aggregator._is_india_location("Work From Home") is True
    assert aggregator._is_india_location("wfh") is True
    
    # Non-India locations
    assert aggregator._is_india_location("New York, USA") is False
    assert aggregator._is_india_location("London, UK") is False
    assert aggregator._is_india_location("Germany") is False
    assert aggregator._is_india_location("San Francisco, CA") is False
    assert aggregator._is_india_location("Singapore") is False
    
    # Edge cases
    assert aggregator._is_india_location(None) is False
    assert aggregator._is_india_location("") is False
    assert aggregator._is_india_location("Random Place") is False  # Reject unknown to be safe

def test_resume_company_validation():
    """
    Test that ResumeProfileExtractor correctly validates extracted company names
    against the actual resume text, preventing LLM hallucinations.
    """
    extractor = get_resume_profile_extractor()
    
    # Sample resume text
    resume_text = """
    DARSHAN AJIT BASALE
    Mechanical Design Engineer
    Experience:
    - Software Engineer at Pratiti Technology, Pune (06/2025 - Present)
    - Application Engineer at Three M Software Private Ltd, Pune
    """
    
    # 1. Test with valid companies that are in the resume
    valid_extraction = {
        "current_company": "Pratiti Technology",
        "current_role": "Software Engineer",
        "experience": [
            {
                "company": "Three M Software Private Ltd",
                "role": "Application Engineer"
            }
        ]
    }
    
    validated = extractor._validate_extraction(valid_extraction, resume_text)
    assert validated["current_company"] == "Pratiti Technology"
    assert len(validated["experience"]) == 1
    assert validated["experience"][0]["company"] == "Three M Software Private Ltd"
    
    # 2. Test with hallucinated/fake companies not in the resume text
    hallucinated_extraction = {
        "current_company": "Tata Technologies",  # Hallucination!
        "current_role": "Lead CAD Automation Engineer",
        "experience": [
            {
                "company": "Geometric Ltd",  # Hallucination!
                "role": "CAD Engineer"
            },
            {
                "company": "Three M Software Private Ltd",  # Valid
                "role": "Application Engineer"
            }
        ]
    }
    
    validated_hallucinated = extractor._validate_extraction(hallucinated_extraction, resume_text)
    
    # Hallucinated current company should be overridden with "NOT_FOUND"
    assert validated_hallucinated["current_company"] == "NOT_FOUND"
    assert validated_hallucinated["current_role"] == "NOT_FOUND"
    
    # Hallucinated experience company should be skipped entirely
    assert len(validated_hallucinated["experience"]) == 1
    assert validated_hallucinated["experience"][0]["company"] == "Three M Software Private Ltd"
