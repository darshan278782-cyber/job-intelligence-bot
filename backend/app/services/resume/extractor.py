"""
Resume field extractor.

Uses regex patterns and heuristics to extract structured candidate
information from raw resume text. Falls back to AI (OpenAI/Ollama)
for complex extractions when patterns fail.

Extracts all 18 required fields:
Name, Email, Phone, LinkedIn, GitHub, Portfolio, Location,
Current Title, Past Titles, Experience, Education, Skills,
Projects, Certifications, Tools, Technologies, Keywords, Salary
"""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ResumeExtractor:
    """
    Extracts structured candidate fields from resume text and sections.

    Uses a multi-layer approach:
    1. Regex patterns for structured data (email, phone, URLs)
    2. Section-based extraction for experience, education, projects
    3. Keyword matching for skills and technologies
    4. Heuristics for name, title, location
    """

    # ─── Common skill/technology keywords ────────────
    PROGRAMMING_LANGUAGES = {
        "python", "java", "javascript", "typescript", "c++", "c#", "c",
        "ruby", "go", "golang", "rust", "swift", "kotlin", "scala", "r",
        "php", "perl", "matlab", "julia", "dart", "lua", "haskell",
        "objective-c", "assembly", "vba", "groovy", "elixir", "clojure",
        "fortran", "cobol", "sql", "plsql", "t-sql", "bash", "shell",
        "powershell", "html", "css", "sass", "scss", "less",
    }

    FRAMEWORKS_AND_LIBRARIES = {
        "react", "angular", "vue", "vue.js", "svelte", "next.js", "nextjs",
        "nuxt", "gatsby", "django", "flask", "fastapi", "express", "express.js",
        "spring", "spring boot", "springboot", ".net", "asp.net", "rails",
        "ruby on rails", "laravel", "symfony", "gin", "fiber", "echo",
        "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn",
        "pandas", "numpy", "scipy", "matplotlib", "seaborn", "plotly",
        "opencv", "nltk", "spacy", "hugging face", "transformers",
        "langchain", "llamaindex", "streamlit", "gradio",
        "jquery", "bootstrap", "tailwind", "tailwindcss", "material-ui",
        "chakra ui", "ant design", "redux", "mobx", "zustand",
        "node.js", "nodejs", "deno", "bun", "nest.js", "nestjs",
        "electron", "react native", "flutter", "ionic", "xamarin",
    }

    TOOLS_AND_PLATFORMS = {
        "docker", "kubernetes", "k8s", "aws", "azure", "gcp",
        "google cloud", "heroku", "vercel", "netlify", "digitalocean",
        "jenkins", "github actions", "gitlab ci", "circleci", "travis ci",
        "terraform", "ansible", "puppet", "chef", "vagrant",
        "nginx", "apache", "caddy", "traefik",
        "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "cassandra", "dynamodb", "sqlite", "oracle", "sql server",
        "mssql", "mariadb", "couchdb", "neo4j", "influxdb",
        "kafka", "rabbitmq", "celery", "airflow",
        "git", "svn", "mercurial",
        "jira", "confluence", "slack", "trello", "asana", "notion",
        "figma", "sketch", "adobe xd", "invision",
        "postman", "swagger", "graphql", "rest", "grpc", "soap",
        "linux", "ubuntu", "centos", "windows server",
        "tableau", "power bi", "looker", "grafana", "kibana",
        "splunk", "datadog", "new relic", "prometheus",
        "s3", "ec2", "lambda", "ecs", "eks", "rds", "cloudfront",
        "sagemaker", "bigquery", "snowflake", "databricks", "spark",
        "hadoop", "hive", "presto", "dbt",
        # CAD/PLM/Engineering
        "siemens rulestream", "rulestream", "nx", "teamcenter",
        "solidworks", "catia", "creo", "autocad", "inventor",
        "ansys", "abaqus", "matlab", "simulink",
        "sap", "oracle erp", "salesforce",
    }

    SOFT_SKILLS = {
        "leadership", "communication", "teamwork", "problem solving",
        "problem-solving", "critical thinking", "time management",
        "project management", "agile", "scrum", "kanban",
        "mentoring", "coaching", "collaboration", "presentation",
        "strategic planning", "decision making", "negotiation",
        "stakeholder management", "cross-functional",
    }

    DEGREE_PATTERNS = [
        r"(?i)(ph\.?d\.?|doctor(?:ate)?)\s+(?:of|in)\s+(.+?)(?:\n|,|\(|$)",
        r"(?i)(m\.?s\.?|m\.?sc\.?|master(?:'?s)?)\s+(?:of|in)\s+(.+?)(?:\n|,|\(|$)",
        r"(?i)(m\.?b\.?a\.?)\b",
        r"(?i)(b\.?s\.?|b\.?sc\.?|b\.?tech\.?|b\.?e\.?|bachelor(?:'?s)?)\s+(?:of|in)\s+(.+?)(?:\n|,|\(|$)",
        r"(?i)(b\.?a\.?)\s+(?:in\s+)?(.+?)(?:\n|,|\(|$)",
        r"(?i)(associate(?:'?s)?)\s+(?:of|in)\s+(.+?)(?:\n|,|\(|$)",
        r"(?i)(diploma)\s+in\s+(.+?)(?:\n|,|\(|$)",
    ]

    CERTIFICATION_KEYWORDS = [
        "aws certified", "azure certified", "google cloud certified",
        "gcp certified", "pmp", "prince2", "itil", "cissp", "cism",
        "cisa", "ccna", "ccnp", "ccie", "comptia", "security+",
        "network+", "a+", "scrum master", "csm", "psm",
        "certified kubernetes", "cka", "ckad", "terraform associate",
        "data engineer", "machine learning", "deep learning",
        "professional engineer", "p.e.", "eit", "fe exam",
        "six sigma", "lean", "black belt", "green belt",
        "oracle certified", "microsoft certified", "salesforce certified",
    ]

    def extract(self, raw_text: str, sections: dict[str, str]) -> dict[str, Any]:
        """
        Extract all candidate fields from resume text.

        Args:
            raw_text: Full cleaned resume text.
            sections: Dict of identified sections {name: content}.

        Returns:
            Dict with all extracted candidate fields.
        """
        logger.info("Starting field extraction from resume text")

        result = {
            # Personal
            "name": self._extract_name(raw_text),
            "email": self._extract_email(raw_text),
            "phone": self._extract_phone(raw_text),
            "linkedin_url": self._extract_linkedin(raw_text),
            "github_url": self._extract_github(raw_text),
            "portfolio_url": self._extract_portfolio(raw_text),
            "location": self._extract_location(raw_text),

            # Professional
            "current_title": self._extract_current_title(raw_text, sections),
            "past_titles": self._extract_past_titles(sections),
            "summary": self._extract_summary(sections),
            "total_experience_years": self._extract_total_experience(raw_text, sections),
            "salary_expectation": self._extract_salary(raw_text),

            # Structured
            "experience": self._extract_experience(sections),
            "education": self._extract_education(raw_text, sections),
            "projects": self._extract_projects(sections),

            # Skills & Keywords
            "skills": self._extract_skills(raw_text, sections),
            "tools": self._extract_tools(raw_text),
            "technologies": self._extract_technologies(raw_text),
            "certifications": self._extract_certifications(raw_text),
            "keywords": self._extract_keywords(raw_text),
            "domains": self._extract_domains(raw_text),
        }

        # Count extracted fields
        filled = sum(1 for v in result.values() if v)
        logger.info(f"Extraction complete: {filled}/{len(result)} fields extracted")

        return result

    # ─── Personal Information Extractors ─────────────

    def _extract_name(self, text: str) -> Optional[str]:
        """
        Extract candidate name — typically the first substantial line of text.

        Heuristics:
        - First non-empty line that's not an email, phone, or URL
        - 2-5 words, each capitalized
        - Not a common section header
        """
        lines = text.strip().split("\n")
        section_headers = {
            "summary", "experience", "education", "skills", "projects",
            "certifications", "objective", "profile", "resume", "cv",
            "curriculum vitae", "about me", "contact",
        }

        for line in lines[:10]:  # Check first 10 lines
            line = line.strip()
            if not line or len(line) < 3:
                continue
            # Skip emails, phones, URLs
            if "@" in line or re.search(r"\d{3}[-.\s]?\d{3}", line):
                continue
            if line.lower().startswith(("http", "www.", "linkedin", "github")):
                continue
            # Skip section headers
            if line.lower().strip(": -") in section_headers:
                continue
            # Skip lines that are all caps and look like headers
            if line.isupper() and len(line.split()) > 5:
                continue

            # Check if it looks like a name (2-5 words, reasonably short)
            words = line.split()
            if 1 <= len(words) <= 5 and len(line) <= 60:
                # Each word should be mostly alphabetic
                if all(
                    re.match(r"^[A-Za-z\.\-\']+$", w) for w in words
                ):
                    return line.strip()

            # Also accept "FIRSTNAME LASTNAME" (all caps name)
            if line.isupper() and 2 <= len(words) <= 4 and len(line) <= 40:
                # Title case it
                return line.title()

        return None

    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email using RFC 5322 compatible regex."""
        pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
        match = re.search(pattern, text)
        return match.group(0).lower() if match else None

    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number supporting international formats."""
        patterns = [
            # International: +91-9876543210, +1 (555) 123-4567
            r"\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
            # US: (555) 123-4567
            r"\(\d{3}\)\s*\d{3}[-.\s]?\d{4}",
            # Simple: 555-123-4567
            r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b",
            # 10 digit: 5551234567
            r"\b\d{10}\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                phone = match.group(0).strip()
                # Validate length (7-15 digits)
                digits = re.sub(r"[^\d]", "", phone)
                if 7 <= len(digits) <= 15:
                    return phone
        return None

    def _extract_linkedin(self, text: str) -> Optional[str]:
        """Extract LinkedIn profile URL."""
        pattern = r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            url = match.group(0)
            if not url.startswith("http"):
                url = f"https://{url}"
            return url
        return None

    def _extract_github(self, text: str) -> Optional[str]:
        """Extract GitHub profile URL."""
        pattern = r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            url = match.group(0)
            if not url.startswith("http"):
                url = f"https://{url}"
            return url
        return None

    def _extract_portfolio(self, text: str) -> Optional[str]:
        """Extract portfolio/personal website URL."""
        # Look for URLs that aren't LinkedIn or GitHub
        url_pattern = r"https?://[^\s<>\"')\]]+[^\s<>\"')\].,;:!?]"
        urls = re.findall(url_pattern, text)
        for url in urls:
            url_lower = url.lower()
            if any(skip in url_lower for skip in [
                "linkedin.com", "github.com", "twitter.com", "x.com",
                "facebook.com", "instagram.com", "mailto:",
            ]):
                continue
            # Likely a portfolio or personal site
            return url
        return None

    def _extract_location(self, text: str) -> Optional[str]:
        """
        Extract location from resume.

        Looks for city, state patterns and common location indicators.
        """
        # Pattern: City, State (US)
        us_pattern = r"([A-Z][a-zA-Z\s]+),\s*([A-Z]{2})\b"
        match = re.search(us_pattern, text[:2000])  # Check first 2000 chars
        if match:
            city = match.group(1).strip()
            state = match.group(2).strip()
            # Validate it's not a section header
            if len(city) < 30 and city.lower() not in {"experience", "education", "summary"}:
                return f"{city}, {state}"

        # Pattern: City, State/Country (general)
        general_pattern = r"(?i)(?:location|based in|residing in|address)[:\s]+([^\n]+)"
        match = re.search(general_pattern, text[:2000])
        if match:
            return match.group(1).strip()[:100]

        # Pattern: City, Country
        city_country = r"([A-Z][a-zA-Z\s]+),\s*([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?)\b"
        # Only search the header area (first 500 chars)
        match = re.search(city_country, text[:500])
        if match:
            location = f"{match.group(1).strip()}, {match.group(2).strip()}"
            if len(location) < 50:
                return location

        return None

    # ─── Professional Information Extractors ─────────

    def _extract_current_title(self, text: str, sections: dict) -> Optional[str]:
        """
        Extract current job title.

        Sources:
        1. Title line right after name (common resume format)
        2. First title in experience section
        """
        lines = text.strip().split("\n")

        # Check lines 2-5 for a title-like string
        for line in lines[1:6]:
            line = line.strip()
            if not line or "@" in line or "http" in line.lower():
                continue
            if re.search(r"\d{3}", line):  # Skip phone numbers
                continue
            # Title indicators
            title_indicators = [
                "engineer", "developer", "manager", "architect", "designer",
                "analyst", "consultant", "director", "lead", "senior",
                "junior", "specialist", "coordinator", "administrator",
                "scientist", "researcher", "intern", "associate", "officer",
                "vp", "head of", "chief", "cto", "ceo", "cfo",
            ]
            if any(ind in line.lower() for ind in title_indicators):
                return line[:100]

        # Try experience section — first role title
        exp_section = sections.get("experience", "")
        if exp_section:
            # Look for title patterns: "Title at Company" or "Title - Company"
            title_pattern = r"^(.+?)\s+(?:at|@|-|–|—|,)\s+(.+?)(?:\s*\(|\s*\d|\n|$)"
            match = re.search(title_pattern, exp_section, re.MULTILINE)
            if match:
                return match.group(1).strip()[:100]

        return None

    def _extract_past_titles(self, sections: dict) -> list[str]:
        """Extract all job titles from experience section."""
        titles = []
        exp_section = sections.get("experience", "")
        if not exp_section:
            return titles

        lines = exp_section.split("\n")
        title_indicators = [
            "engineer", "developer", "manager", "architect", "designer",
            "analyst", "consultant", "director", "lead", "senior",
            "specialist", "coordinator", "scientist", "intern", "associate",
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Lines with title indicators and reasonable length
            if any(ind in line.lower() for ind in title_indicators) and len(line) < 100:
                # Extract just the title part (before "at" or company)
                title_match = re.match(
                    r"^(.+?)\s+(?:at|@|-|–|—|,)\s+", line
                )
                if title_match:
                    titles.append(title_match.group(1).strip())
                elif len(line.split()) <= 6:
                    titles.append(line)

        return list(dict.fromkeys(titles))[:10]  # Deduplicate, max 10

    def _extract_summary(self, sections: dict) -> Optional[str]:
        """Extract professional summary/objective."""
        for key in ["summary", "profile", "objective", "about_me"]:
            if key in sections:
                summary = sections[key].strip()
                # Take first paragraph if it's long
                paragraphs = summary.split("\n\n")
                return paragraphs[0].strip()[:1000]
        return None

    def _extract_total_experience(self, text: str, sections: dict) -> Optional[float]:
        """
        Calculate total years of experience.

        Methods:
        1. Explicit mention: "10+ years of experience"
        2. Calculate from date ranges in experience section
        """
        # Method 1: Explicit mention
        exp_pattern = r"(\d+\.?\d*)\s*\+?\s*years?\s+(?:of\s+)?(?:experience|exp)"
        match = re.search(exp_pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))

        # Method 2: Calculate from experience dates
        exp_section = sections.get("experience", "")
        if exp_section:
            years = self._calculate_years_from_dates(exp_section)
            if years:
                return years

        return None

    def _calculate_years_from_dates(self, text: str) -> Optional[float]:
        """Calculate total experience years from date ranges."""
        # Pattern: (Month Year) - (Month Year|Present)
        date_range_pattern = (
            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*"
            r"(\d{4})\s*[-–—]\s*"
            r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*"
            r"(\d{4})|[Pp]resent|[Cc]urrent|[Nn]ow)"
        )

        from datetime import datetime

        total_months = 0
        matches = re.finditer(date_range_pattern, text)

        for match in matches:
            try:
                start_year = int(match.group(1))
                if match.group(2):
                    end_year = int(match.group(2))
                else:
                    end_year = datetime.now().year

                years = end_year - start_year
                if 0 <= years <= 50:
                    total_months += max(years * 12, 1)
            except (ValueError, TypeError):
                continue

        if total_months > 0:
            return round(total_months / 12, 1)

        # Try simpler year-only pattern: 2018 - 2023
        year_pattern = r"(\d{4})\s*[-–—]\s*(\d{4}|[Pp]resent|[Cc]urrent|[Nn]ow)"
        for match in re.finditer(year_pattern, text):
            try:
                start = int(match.group(1))
                if match.group(2).isdigit():
                    end = int(match.group(2))
                else:
                    end = datetime.now().year
                years = end - start
                if 0 <= years <= 50:
                    total_months += max(years * 12, 1)
            except (ValueError, TypeError):
                continue

        return round(total_months / 12, 1) if total_months > 0 else None

    def _extract_salary(self, text: str) -> Optional[str]:
        """Extract salary expectation if mentioned."""
        patterns = [
            r"(?i)(?:salary|compensation|pay|ctc|expected|expectation)[:\s]*"
            r"[\$₹€£]?\s*(\d[\d,]+(?:\.\d+)?)\s*(?:[-–]\s*[\$₹€£]?\s*(\d[\d,]+(?:\.\d+)?))?"
            r"\s*(?:k|K|lpa|LPA|per\s*(?:year|annum|month))?",
            r"[\$₹€£]\s*(\d[\d,]+(?:\.\d+)?)\s*[-–]\s*[\$₹€£]?\s*(\d[\d,]+(?:\.\d+)?)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0).strip()[:100]
        return None

    # ─── Structured Section Extractors ───────────────

    def _extract_experience(self, sections: dict) -> list[dict]:
        """Extract structured work experience entries."""
        exp_section = sections.get("experience", "")
        if not exp_section:
            return []

        entries = []
        # Split by patterns that indicate a new entry
        # (date ranges, company names with titles)
        lines = exp_section.split("\n")
        current_entry = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if this line starts a new entry
            # Pattern: has a date range (2020 - Present, Jan 2019 - Dec 2021)
            has_dates = bool(re.search(
                r"\d{4}\s*[-–—]\s*(?:\d{4}|[Pp]resent|[Cc]urrent|[Nn]ow)", line
            ))

            # Pattern: Title at/- Company
            has_title = bool(re.search(
                r".+\s+(?:at|@)\s+.+|.+\s+[-–—]\s+.+", line
            ))

            if has_dates or (has_title and len(line) < 120):
                # Save previous entry
                if current_entry and current_entry.get("company"):
                    entries.append(current_entry)

                current_entry = {
                    "title": "",
                    "company": "",
                    "location": "",
                    "dates": "",
                    "description": "",
                    "responsibilities": [],
                }

                # Parse the entry header
                # Try: "Title at Company (dates)"
                title_match = re.match(
                    r"^(.+?)\s+(?:at|@)\s+(.+?)(?:\s*\((.+?)\))?$", line
                )
                if title_match:
                    current_entry["title"] = title_match.group(1).strip()
                    current_entry["company"] = title_match.group(2).strip()
                    if title_match.group(3):
                        current_entry["dates"] = title_match.group(3).strip()
                else:
                    current_entry["title"] = line[:100]

                # Extract dates from the line
                date_match = re.search(
                    r"(\w+\.?\s*\d{4}\s*[-–—]\s*(?:\w+\.?\s*\d{4}|[Pp]resent|[Cc]urrent|[Nn]ow))",
                    line,
                )
                if date_match:
                    current_entry["dates"] = date_match.group(1).strip()

            elif current_entry:
                # This is a bullet/description line for the current entry
                clean_line = re.sub(r"^[-•●◦▪►▶\*]\s*", "", line).strip()
                if clean_line:
                    current_entry["responsibilities"].append(clean_line)

        # Don't forget the last entry
        if current_entry and current_entry.get("title"):
            entries.append(current_entry)

        return entries[:20]  # Max 20 entries

    def _extract_education(self, text: str, sections: dict) -> list[dict]:
        """Extract structured education entries."""
        edu_section = sections.get("education", text)
        entries = []

        for pattern in self.DEGREE_PATTERNS:
            for match in re.finditer(pattern, edu_section):
                entry = {
                    "degree": match.group(1).strip(),
                    "field": match.group(2).strip() if len(match.groups()) > 1 else "",
                    "institution": "",
                    "dates": "",
                    "gpa": None,
                }

                # Look for institution name near the degree mention
                context_start = max(0, match.start() - 200)
                context_end = min(len(edu_section), match.end() + 200)
                context = edu_section[context_start:context_end]

                # GPA pattern
                gpa_match = re.search(
                    r"(?:GPA|CGPA|Grade)[:\s]*(\d+\.?\d*)\s*(?:/\s*(\d+\.?\d*))?",
                    context, re.IGNORECASE
                )
                if gpa_match:
                    entry["gpa"] = float(gpa_match.group(1))

                # Institution — look for university/college names
                inst_patterns = [
                    r"(?:University|College|Institute|School|Academy)\s+(?:of\s+)?[A-Z][^\n,]+",
                    r"[A-Z][A-Za-z\s]+(?:University|College|Institute|School|Academy)",
                ]
                for ip in inst_patterns:
                    inst_match = re.search(ip, context)
                    if inst_match:
                        entry["institution"] = inst_match.group(0).strip()[:200]
                        break

                # Dates
                date_match = re.search(r"(\d{4})\s*[-–—]\s*(\d{4})", context)
                if date_match:
                    entry["dates"] = f"{date_match.group(1)} - {date_match.group(2)}"

                entries.append(entry)

        return entries[:10]

    def _extract_projects(self, sections: dict) -> list[dict]:
        """Extract project entries."""
        proj_section = sections.get("projects", "")
        if not proj_section:
            return []

        entries = []
        lines = proj_section.split("\n")
        current_project = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Project name lines are usually short and may have a URL
            is_project_name = (
                len(line.split()) <= 10
                and not line.startswith(("-", "•", "*"))
                and len(line) < 100
            )

            if is_project_name and not current_project:
                current_project = {
                    "name": line,
                    "description": "",
                    "technologies": [],
                    "url": None,
                }
            elif is_project_name and current_project:
                entries.append(current_project)
                current_project = {
                    "name": line,
                    "description": "",
                    "technologies": [],
                    "url": None,
                }
            elif current_project:
                clean_line = re.sub(r"^[-•●◦▪►▶\*]\s*", "", line).strip()
                if clean_line:
                    # Check for URL
                    url_match = re.search(r"https?://\S+", clean_line)
                    if url_match:
                        current_project["url"] = url_match.group(0)

                    # Check for technology list
                    if re.match(
                        r"(?i)(?:tech|technologies|stack|tools|built with)[:\s]",
                        clean_line,
                    ):
                        tech_text = re.sub(
                            r"(?i)(?:tech|technologies|stack|tools|built with)[:\s]*",
                            "", clean_line
                        )
                        techs = [t.strip() for t in re.split(r"[,|/]", tech_text) if t.strip()]
                        current_project["technologies"] = techs
                    else:
                        if current_project["description"]:
                            current_project["description"] += " " + clean_line
                        else:
                            current_project["description"] = clean_line

        if current_project:
            entries.append(current_project)

        return entries[:15]

    # ─── Skills & Keywords Extractors ────────────────

    def _extract_skills(self, text: str, sections: dict) -> list[str]:
        """
        Extract skills from skills section and full text.

        Combines:
        1. Skills section parsing (comma/pipe/newline separated)
        2. Full text keyword matching against known taxonomies
        """
        found_skills = set()
        text_lower = text.lower()

        # 1. Parse skills section
        skills_section = sections.get("skills", "")
        if skills_section:
            # Split by common delimiters
            skill_tokens = re.split(r"[,|•●◦▪/\n]", skills_section)
            for token in skill_tokens:
                token = token.strip().strip("- ").strip()
                if token and 1 < len(token) < 50:
                    found_skills.add(token)

        # 2. Match against known skill taxonomies
        all_known = (
            self.PROGRAMMING_LANGUAGES
            | self.FRAMEWORKS_AND_LIBRARIES
            | self.TOOLS_AND_PLATFORMS
            | self.SOFT_SKILLS
        )

        for skill in all_known:
            # Word boundary matching to avoid partial matches
            pattern = r"\b" + re.escape(skill) + r"\b"
            if re.search(pattern, text_lower):
                found_skills.add(skill.title() if len(skill) > 3 else skill.upper())

        # 3. Parse tools section if separate
        tools_section = sections.get("tools", "")
        if tools_section:
            tool_tokens = re.split(r"[,|•●◦▪/\n]", tools_section)
            for token in tool_tokens:
                token = token.strip().strip("- ").strip()
                if token and 1 < len(token) < 50:
                    found_skills.add(token)

        return sorted(found_skills)

    def _extract_tools(self, text: str) -> list[str]:
        """Extract tools/platforms from text."""
        found = set()
        text_lower = text.lower()
        for tool in self.TOOLS_AND_PLATFORMS:
            if re.search(r"\b" + re.escape(tool) + r"\b", text_lower):
                found.add(tool.title() if len(tool) > 3 else tool.upper())
        return sorted(found)

    def _extract_technologies(self, text: str) -> list[str]:
        """Extract programming languages and frameworks."""
        found = set()
        text_lower = text.lower()
        for tech in self.PROGRAMMING_LANGUAGES | self.FRAMEWORKS_AND_LIBRARIES:
            if re.search(r"\b" + re.escape(tech) + r"\b", text_lower):
                found.add(tech.title() if len(tech) > 3 else tech.upper())
        return sorted(found)

    def _extract_certifications(self, text: str) -> list[str]:
        """Extract certifications from text."""
        found = []
        text_lower = text.lower()

        for cert_keyword in self.CERTIFICATION_KEYWORDS:
            if cert_keyword.lower() in text_lower:
                # Get the full line containing the certification
                for line in text.split("\n"):
                    if cert_keyword.lower() in line.lower():
                        clean_line = re.sub(r"^[-•●◦▪►▶\*]\s*", "", line).strip()
                        if clean_line and clean_line not in found:
                            found.append(clean_line[:200])
                            break

        return found[:20]

    def _extract_keywords(self, text: str) -> list[str]:
        """
        Extract important keywords from the resume.

        Combines skills, tools, technologies, and domain-specific terms.
        """
        all_keywords = set()
        text_lower = text.lower()

        # Add all found skills/tools/tech
        all_known = (
            self.PROGRAMMING_LANGUAGES
            | self.FRAMEWORKS_AND_LIBRARIES
            | self.TOOLS_AND_PLATFORMS
        )
        for kw in all_known:
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower):
                all_keywords.add(kw)

        return sorted(all_keywords)

    def _extract_domains(self, text: str) -> list[str]:
        """Extract industry/domain keywords."""
        domains = {
            "software engineering", "web development", "mobile development",
            "data science", "machine learning", "artificial intelligence",
            "cloud computing", "devops", "cybersecurity", "blockchain",
            "fintech", "healthcare", "e-commerce", "edtech",
            "automotive", "aerospace", "manufacturing", "robotics",
            "telecommunications", "media", "gaming", "iot",
            "enterprise software", "saas", "api development",
            "mechanical engineering", "electrical engineering",
            "civil engineering", "chemical engineering",
            "product management", "project management",
            "ui/ux design", "frontend", "backend", "full stack",
            "database administration", "system administration",
            "network engineering", "embedded systems",
            "quality assurance", "testing", "automation",
        }

        found = []
        text_lower = text.lower()
        for domain in domains:
            if domain in text_lower:
                found.append(domain.title())

        return sorted(found)
