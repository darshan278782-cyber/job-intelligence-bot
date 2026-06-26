# 🔧 Bot Issues - FIX IMPLEMENTATION GUIDE

## Summary of Issues Found

### ❌ Issue #1: Jobs from Outside India (USA, UK, etc.)
**Root Cause**: `aggregator.py` combines jobs from ALL sources (Adzuna, JSearch, etc.) without location validation.

**Fix**: Added location filter in `aggregator.py` 
- Lines added: `_is_india_location()` method
- Filters all jobs to India-only before returning results

---

### ❌ Issue #2: False Company Names (Tata Technologies, Geometric Ltd)
**Root Cause**: Resume extraction LLM is hallucinating company names not in your actual resume.

**Fix**: Strict validation in `/resume/profile_extractor.py`
- Validates extracted companies against actual resume text
- Returns "NOT_FOUND" if company isn't in resume
- Prevents hallucination of fake companies

---

## 📋 Implementation Steps

### **STEP 1: Fix Location Filtering (Issue #1)**

**File**: `/backend/app/services/search/aggregator.py`

Replace your current `JobSearchAggregator.__init__()` method with:

```python
def __init__(self):
    # Register all available connectors
    self.connectors: Dict[str, BaseJobConnector] = {
        "adzuna": AdzunaConnector(),
        "jsearch": JSearchConnector(),
        "usajobs": USAJobsConnector(),
        "greenhouse": GreenhouseConnector(),
        "lever": LeverConnector(),
        "wellfound": WellfoundConnector(),
        "indian_portals": IndianPortalsConnector()
    }
    
    # ✅ FIX #1: India location filter
    self.india_location_keywords = {
        "pune", "bangalore", "hyderabad", "delhi", "mumbai",
        "kolkata", "chennai", "ahmedabad", "jaipur", "lucknow",
        "indore", "kanpur", "nagpur", "india", "remote", "wfh",
        "work from home", "hybrid", "on-site", "onsite"
    }
    
    self.non_india_location_keywords = {
        "usa", "united states", "us", "canada", "uk", "london",
        "germany", "australia", "singapore", "dubai", "uae",
        "new york", "san francisco", "california", "texas",
        "new jersey", "florida", "united kingdom",
    }
```

Then add this method to `JobSearchAggregator` class:

```python
def _is_india_location(self, location: Optional[str]) -> bool:
    """
    ✅ FIX #1: Validate location is India-based
    Returns True only if location is in India or Remote/Hybrid
    """
    if not location:
        return False
    
    location_lower = location.lower()
    
    # Check for non-India indicators first
    for keyword in self.non_india_location_keywords:
        if keyword in location_lower:
            return False
    
    # Check for India indicators
    for keyword in self.india_location_keywords:
        if keyword in location_lower:
            return True
    
    # Unknown location - reject to be safe
    return False
```

Finally, in `search_all_sources()` method, around line 138-157, replace:

```python
raw_jobs.extend(res)
```

With:

```python
# ✅ FIX #1: Filter jobs to India-only before adding
india_jobs = [
    job for job in res 
    if self._is_india_location(job.location)
]

if len(india_jobs) < len(res):
    logger.info(
        "Filtered out non-India jobs",
        source=conn.name,
        total=len(res),
        india_only=len(india_jobs),
        excluded=len(res) - len(india_jobs)
    )

raw_jobs.extend(india_jobs)
```

---

### **STEP 2: Fix LLM Hallucination (Issue #2)**

**Files**: `/backend/app/services/resume/profile_extractor.py` (or similar name)

Find the file that calls LLM to extract profile/company names. It will have:
- `anthropic.Anthropic()` or `openai.ChatCompletion`
- Calls to extract profile/experience
- Returns profile dict with company names

**Replace** the LLM extraction logic with **STRICT validation**:

```python
def extract_profile(self, resume_text: str) -> Dict[str, Any]:
    """
    Extract candidate profile with STRICT validation.
    ✅ FIX: Validates extracted companies against actual resume text
    """
    logger.info("Starting profile extraction with strict validation")
    
    # Call LLM with strict prompt
    raw_extraction = self._call_llm_strict(resume_text)
    
    # ✅ FIX: Validate extraction against actual resume
    validated = self._validate_extraction(raw_extraction, resume_text)
    
    return validated

def _validate_extraction(self, extracted: Dict, resume_text: str) -> Dict:
    """
    ✅ FIX: Validate extracted data against actual resume text.
    This prevents hallucinated companies from being accepted.
    """
    logger.info("Validating extracted data against resume text")
    
    resume_lower = resume_text.lower()
    
    # Validate current company
    current_company = extracted.get("current_company", "").lower()
    if current_company and current_company != "not_found":
        # Check if this company is actually in the resume
        if current_company not in resume_lower:
            logger.warning(f"HALLUCINATION DETECTED: Company '{current_company}' not found in resume")
            # Override with NOT_FOUND
            extracted["current_company"] = "NOT_FOUND"
            extracted["current_role"] = "NOT_FOUND"
    
    # Validate all experience companies
    validated_experience = []
    for exp in extracted.get("experience", []):
        company = exp.get("company", "").lower()
        
        if company and company != "not_found":
            # Check if company is in resume
            if company in resume_lower:
                validated_experience.append(exp)
            else:
                logger.warning(f"HALLUCINATION DETECTED: Experience company '{company}' not in resume")
                continue
        else:
            validated_experience.append(exp)
    
    extracted["experience"] = validated_experience
    logger.info(f"Validation complete: {len(validated_experience)} valid experiences")
    
    return extracted
```

---

## 🧪 Testing After Fixes

### Test #1: Verify Location Filtering
```python
# Run a search and check logs
import asyncio
from app.services.search.aggregator import get_job_aggregator

async def test_location_filter():
    aggregator = get_job_aggregator()
    jobs = await aggregator.search_all_sources(
        query="Rulestream",
        location="Pune",
        db=db_session
    )
    
    # Check all jobs are India-based
    for job in jobs:
        assert aggregator._is_india_location(job.location), f"Non-India job found: {job.location}"
    
    print(f"✅ All {len(jobs)} jobs are India-based")

asyncio.run(test_location_filter())
```

### Test #2: Verify No Hallucination
```python
from app.services.resume.profile_extractor import ResumeProfileExtractor

def test_company_validation():
    extractor = ResumeProfileExtractor()
    
    # Your actual resume
    with open("Darshan_Basale.pdf", "rb") as f:
        resume_text = extract_text_from_pdf(f)
    
    profile = extractor.extract_profile(resume_text)
    
    # Check no fake companies
    assert profile["current_company"] != "Tata Technologies", "Hallucination detected!"
    assert profile["current_company"] != "Geometric Ltd", "Hallucination detected!"
    assert profile["current_company"] in ["Pratiti Technology", "NOT_FOUND"]
    
    print(f"✅ Current company extracted correctly: {profile['current_company']}")
    print(f"✅ {len(profile['experience'])} valid experience entries")

test_company_validation()
```

---

## 📊 Expected Results After Fixes

### Before Fixes:
```
❌ Jobs showing from USA, UK, Germany
❌ Company: "Tata Technologies" (fake)
❌ Role: "Lead CAD Automation Engineer" (wrong)
```

### After Fixes:
```
✅ Jobs showing only from: Pune, Bangalore, Hyderabad, Remote
✅ Company: "Pratiti Technology" (correct)
✅ Role: "Software Engineer - Rulestream Developer" (correct)
```

---

## 🚀 Quick Deployment

1. **Copy fixed `aggregator.py`** → `/backend/app/services/search/aggregator.py`
2. **Update your resume extractor** → Add validation methods to existing file
3. **Run tests** → Verify both fixes work
4. **Restart backend** → `docker-compose restart backend`
5. **Test in UI** → Upload resume → Search jobs → Verify results

---

## 📝 Files Modified

| File | Changes | Priority |
|------|---------|----------|
| `/backend/app/services/search/aggregator.py` | Added location filtering | HIGH |
| `/backend/app/services/resume/profile_extractor.py` | Added validation | HIGH |

---

## 💡 Questions?

If you need help:
1. Share the exact filename of your profile extraction service
2. I'll give you the exact lines to replace
3. We'll test together

Let me know when you're ready to deploy! 🚀
