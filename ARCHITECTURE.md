# Job Intelligence Bot - System Architecture

This document describes the high-level architecture, technology stack, directory structure, and key data flows of the **Job Intelligence Bot** application.

---

## 1. System Overview

The Job Intelligence Bot is a full-stack, AI-powered career assistant and job application optimizer. It allows users to upload their resumes, parses them to extract a structured profile, matches them against current job openings using multi-dimensional scoring, and provides AI-driven tools (such as ATS scoring, skill gap analysis, interview preparation, and automated cover letter generation).

The application is structured as a client-server system with an asynchronous background task queue to handle compute-heavy or network-bound workloads (like resume parsing and web scraping).

```mermaid
graph TD
    %% Client Tier
    subgraph Client Tier ["Client Tier (Frontend)"]
        A[React SPA / TypeScript] -->|HTTPS / REST API| B(Axios API Client)
    end

    %% Application Tier
    subgraph Application Tier ["Application Tier (Backend)"]
        B -->|FastAPI Web Server| C[FastAPI App]
        C -->|Dependency Injection| D[SQLAlchemy ORM]
        C -->|Submit Async Tasks| E[Redis Task Broker]
        E -->|Consume Tasks| F[Celery Worker]
    end

    %% Data Tier
    subgraph Data Tier ["Data Tier"]
        D -->|Read/Write| G[(PostgreSQL Database)]
        F -->|Read/Write| G
        F -->|Semantic Query| H[(Vector DB / ChromaDB)]
    end

    %% External Tier
    subgraph External Services ["External Services"]
        F -->|Scrape Jobs| I[Job Search APIs / JSearch / Adzuna]
        F -->|AI Computations| J[LLM APIs / Gemini / OpenAI]
        C -->|AI Computations| J
    end

    classDef client fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef server fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#f8fafc;
    classDef db fill:#064e3b,stroke:#34d399,stroke-width:2px,color:#f8fafc;
    classDef ext fill:#7c2d12,stroke:#fb923c,stroke-width:2px,color:#f8fafc;

    class A,B client;
    class C,D,E,F server;
    class G,H db;
    class I,J ext;
```

---

## 2. Technology Stack

### Frontend (Client)
* **Core Framework**: React 18, TypeScript, Vite (build tool).
* **Routing**: React Router DOM v6.
* **Styling**: Vanilla CSS with a customized dark theme.
* **HTTP Client**: Axios (configured with automated mock data fallbacks for feature views, but propagates connection failures on profile retrieval to trigger the diagnostic system).

### Backend (Server)
* **API Framework**: FastAPI (Python 3.11+) - chosen for high performance, asynchronous request handling, and automatic OpenAPI documentation.
* **Task Queue**: Celery (distributed task queue) running with Redis as the message broker for background tasks.
* **Database**: PostgreSQL (managed via SQLAlchemy ORM).
* **Migrations**: Alembic.
* **Vector Store**: ChromaDB or pgvector (for semantic skill gap matching and resume-to-job vector queries).
* **AI Engine**: LangChain / Direct LLM integrations utilizing models like Google Gemini or OpenAI GPT.

---

## 3. Directory Structure and Modules

### Frontend Layout (`/frontend`)
* **`src/main.tsx`**: Entry point that mounts the React app onto the HTML shell.
* **`src/App.tsx`**: Sets up global navigation paths (using `BrowserRouter`) and holds shared context state (such as the currently selected job and the loaded candidate profile).
* **`src/types/index.ts`**: Contains all TypeScript interfaces modeling our domain data (e.g., `CandidateProfile`, `JobMatch`, `Skill`, `Experience`).
* **`src/services/api.ts`**: Axios client wrapping all backend endpoints. Implements a high-fidelity offline mode containing rich mock data.
* **`src/components/`**: Persistent layout and UI widgets:
  * `Sidebar.tsx`: Navigation panel.
  * `Header.tsx`: Context bar displaying the candidate's profile picture and summary.
  * `MatchGauge.tsx`: Visual SVG matching indicator.
  * `BackendOfflineView.tsx`: Diagnostic interface displayed when the backend is unreachable, featuring troubleshooting commands, checklists, and an interactive retry button.
* **`src/pages/`**:
  * `Dashboard.tsx`: Profile snapshot, quick stats, and activity summaries.
  * `UploadResume.tsx`: Handles file uploads and parses resume PDFs.
  * `JobMatches.tsx`: Lists matching jobs sorted by compatibility.
  * `SkillGap.tsx`: Displays missing skills and custom learning resources.
  * `ATSScore.tsx`: Audits the resume's text density, formatting, and layout.
  * `InterviewPrep.tsx`: Hosts tailored mock Q&As.
  * `CoverLetter.tsx`: Generates job-specific applications.
  * `SavedJobs.tsx` & `JobHistory.tsx`: Tracking suites for applications.

### Backend Layout (`/backend`)
* **`app/main.py`**: Entry point containing the FastAPI initialization, CORS middleware, and router registration.
* **`app/celery_app.py`**: Defines the Celery application, task registration, and broker configs.
* **`app/api/`**: API endpoints grouped by feature:
  * `resume.py`: Uploading and profile extraction endpoints.
  * `jobs.py`: Querying jobs, saving jobs, and requesting matching calculations.
  * `ai_features.py`: ATS scoring, interview prep, cover letters, and career roadmaps.
  * `exports.py`: PDF, CSV, and Excel document exporters.
* **`app/models/`**: SQLAlchemy models mapping database tables:
  * `candidate_profile.py`, `resume.py`, `skill.py`, `experience.py`, `education.py`, `project.py` (Candidate Profile system).
  * `job.py`, `saved_job.py`, `job_match.py`, `job_source.py` (Job matching and tracking system).
  * `user.py`, `search_history.py`, `alert.py` (Core users and configurations).
* **`app/services/`**: Encapsulated business logic:
  * `resume/`: Text extraction (from PDF/DOCX) and profile schema extraction. Integrates strict company-name validation against raw resume text to eliminate database hallucinations.
  * `ai/`: Prompt engineering and completions for career advice, cover letters, and mock interviews.
  * `matching/`: Multi-criteria weighting algorithms to calculate job compatibility scores.
  * `search/`: Scrapers/API integrations to aggregate live job feeds. Integrates India-only location filtering (Pune, Bangalore, Remote, etc.) to discard overseas listings.
  * `vector/`: Embedding generation and vector search indices.

---

## 4. Key Data Flows

### A. Resume Upload and Profile Extraction
1. **Upload**: The user uploads a PDF/DOCX resume via the `UploadResume` frontend page.
2. **Storage**: The backend (`api/resume.py`) saves the raw file and creates a `Resume` record in the database with status `pending`.
3. **Task Queue**: A Celery background task is dispatched to parse the resume.
4. **Parsing & AI Extraction**: 
   * The worker extracts raw text from the document.
   * The text is sent to an LLM service with structured schema guidelines.
   * The LLM responds with a JSON representing the candidate's skills, experience history, education, and projects.
5. **Strict Validation**: The experience creation pipeline passes the raw resume text to validate extracted company names, discarding entries that do not exist in the source document to prevent database hallucinations.
6. **Database Sync**: The worker writes the validated fields into `candidate_profiles`, `skills`, `experiences`, `educations`, and `projects` tables and marks the resume as `completed`.
6. **Frontend Update**: The frontend polls or receives the update, loading the new `CandidateProfile` into the React state.

```
[User Upload] ➔ [FastAPI Server] ➔ [Database (Status: Pending)]
                                         │
                                         ▼
                                 [Celery Task Queue]
                                         │
                                         ▼
                             [Extract Text from PDF]
                                         │
                                         ▼
                              [LLM Structured Parsing]
                                         │
                                         ▼
[React Profile State] ⇠ [FastAPI] ⇠ [Write to Database (Status: Completed)]
```

### B. Job Matching & Compatibility Calculation
1. **Triggers**: Triggered when a profile is loaded, or when the candidate searches for new jobs.
2. **Fetch & Filter Jobs**: The backend queries active jobs in the `jobs` table or pulls from external scrapers. All scraped jobs are filtered using a whitelist/blacklist keyword system (restricting results to India-based, remote, or hybrid postings) to discard overseas listings.
3. **Compatibility Processing**: The matching engine evaluates the candidate profile against each job description using a multi-dimensional formula:
   $$\text{Total Score} = w_1 S_{\text{skills}} + w_2 S_{\text{experience}} + w_3 S_{\text{title}} + w_4 S_{\text{domain}} + w_5 S_{\text{salary}} + w_6 S_{\text{location}}$$
   * **Skills Score**: Compares overlap between candidate skills and job requirements (partially powered by semantic vector similarities).
   * **Experience Score**: Evaluates duration and progression.
   * **Title & Domain Score**: Semantic matching of job titles and industries.
   * **Salary & Location Score**: Evaluates compatibility of work modes (remote/hybrid/onsite) and compensation scales.
4. **Output**: Produces a `JobMatch` record categorizing the match (Excellent, Strong, Good, Partial).

### C. Contextual AI Feature Generation (ATS, Interview Prep, Cover Letter)
1. **Context Sharing**: When a user selects a job from `JobMatches`, the frontend stores the job details in its global React context (`selectedJobId`, `selectedJobCompany`, etc.).
2. **Request**: When the user navigates to pages like `SkillGap`, `ATSScore`, `InterviewPrep`, or `CoverLetter`, the frontend requests analysis from the backend, sending the `profile_id` and the `job_id` (or a custom job description paste).
3. **LLM Generation**: The backend loads the full profile and the target job description, compiles a highly tailored prompt, and queries the LLM.
4. **Delivery**: The resulting structured JSON (e.g., learning roadmap, mock questions, ATS keyword analysis, or the raw formatted cover letter text) is returned and rendered in the respective view.

### D. Backend Unreachable & Diagnostic Flow
1. **Startup Connection Test**: On application mount, `App.tsx` dispatches an API request via `api.getProfile(1)` to fetch the candidate profile.
2. **Connection Failure Handling**:
   * Unlike other feature endpoints that utilize local mock fallbacks, the profile retrieval endpoint propagates connection errors to the calling hook.
   * If the FastAPI backend is offline or unreachable, the promise rejects. The `catch` block in `App.tsx` intercepts the error and updates the state `isBackendOffline` to `true`.
3. **Diagnostic Render**:
   * The routing switch detects the offline state and mounts the `BackendOfflineView` component in the main view area.
   * The component renders troubleshooting guides and actionable solutions, alongside an interactive "Retry Connection" action.
4. **Connection Restoration**: When the user starts the server and clicks "Retry Connection", a new connection test is fired. If successful, `isBackendOffline` is reset to `false`, the profile is loaded into React state, and the full application interface is unlocked.

---

## 5. Security & Deployment

* **Environment Configurations**: Environment variables (managed via `.env` files) configure database credentials, Redis connections, API base URLs, and LLM provider API keys.
* **Docker Containerization**: 
  * `docker-compose.yml` runs five core services:
    1. `frontend`: Node/Vite development server (or Nginx production build).
    2. `backend`: Uvicorn server running the FastAPI application.
    3. `db`: PostgreSQL container.
    4. `redis`: Redis broker container.
    5. `celery_worker`: Celery worker running the backend environment to execute background tasks.
