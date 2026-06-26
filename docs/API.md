# AI Job Intelligence Bot - API Documentation

## Base URL

```
http://localhost:8000/api
```

## Authentication

Currently using session-based. JWT authentication will be added in future phases.

## Endpoints

### Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Full system health check |
| GET | `/health/ready` | Kubernetes readiness probe |
| GET | `/health/live` | Kubernetes liveness probe |

### Resume

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/resume/upload-resume` | Upload resume file (PDF/DOCX/TXT) |
| POST | `/resume/extract-profile` | Extract candidate profile from resume |
| GET | `/resume/profile/{id}` | Retrieve candidate profile details |

### Jobs

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/jobs/search` | Trigger parallel multi-source job search |
| GET | `/jobs/listings` | Get paginated, filterable job listings |
| POST | `/jobs/save` | Bookmark/save a job for the candidate |
| GET | `/jobs/saved` | List all bookmarked/saved jobs |
| POST | `/jobs/calculate-match` | Calculate compatibility scores for profile |

### AI Features

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ai/ats-score` | Perform resume ATS compliance audit |
| POST | `/ai/skill-gap` | Analyze skill gaps and suggest roadmaps |
| POST | `/ai/interview-questions` | Generate interview preparation Q&As |
| POST | `/ai/career-advice` | Provide career progression recommendations |
| POST | `/ai/cover-letter` | Generate customized cover letters |

### Exports

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/exports/excel` | Export profile and matches to Excel |
| GET | `/exports/pdf` | Export profile and matches to PDF |
| GET | `/exports/csv` | Export profile and matches to CSV |

## Error Response Format

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error description",
    "details": {}
  }
}
```

## Rate Limits

| Endpoint Category | Limit | Burst |
|-------------------|-------|-------|
| General API | 60/min | 10 |
| File Upload | 5/min | 2 |
| AI Features | 20/min | 5 |
| Job Search | 30/min | 5 |
