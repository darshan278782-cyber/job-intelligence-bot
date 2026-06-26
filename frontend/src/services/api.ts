import axios from 'axios';
import { CandidateProfile, Job, JobMatch, SavedJob } from '../types';

const API_BASE_URL = 'http://localhost:8000/api';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// High-fidelity Mock Data for Offline/Demonstration Mode
const MOCK_PROFILE: CandidateProfile = {
  id: 1,
  resume_id: 1,
  name: "Darshan Basale",
  email: "darshan.basale@example.com",
  phone: "+91 98228 48813",
  linkedin_url: "https://linkedin.com/in/darshan-basale",
  github_url: "https://github.com/darshan-basale",
  portfolio_url: "https://darshan.dev",
  location: "Pune, Maharashtra, India",
  current_title: "Software Engineer – Rulestream Developer",
  summary: "Mechanical Design Engineer with 4+ years of experience delivering production-ready CAD outputs in Siemens NX and automating configure-to-order (CTO/ETO) workflows using Siemens Rulestream (RS 2412).",
  total_experience_years: 4.2,
  salary_expectation: 135000,
  created_at: new Date().toISOString(),
  skills: [
    { name: "Siemens Rulestream", category: "tool", is_inferred: false, confidence_score: 1.0 },
    { name: "NX", category: "tool", is_inferred: false, confidence_score: 1.0 },
    { name: "Teamcenter", category: "tool", is_inferred: false, confidence_score: 1.0 },
    { name: "Python", category: "programming_language", is_inferred: false, confidence_score: 1.0 },
    { name: "FastAPI", category: "framework", is_inferred: false, confidence_score: 1.0 },
    { name: "Docker", category: "devops", is_inferred: false, confidence_score: 1.0 },
    { name: "CAD Automation", category: "domain", is_inferred: true, confidence_score: 0.95, source: "graph_inference" },
    { name: "Knowledge-Based Engineering", category: "domain", is_inferred: true, confidence_score: 0.95, source: "graph_inference" },
    { name: "ETO", category: "domain", is_inferred: true, confidence_score: 0.95, source: "graph_inference" },
    { name: "CTO", category: "domain", is_inferred: true, confidence_score: 0.95, source: "graph_inference" },
    { name: "Rule Authoring", category: "domain", is_inferred: true, confidence_score: 0.95, source: "graph_inference" },
    { name: "PLM", category: "domain", is_inferred: true, confidence_score: 0.85, source: "graph_inference" },
    { name: "Software Engineering", category: "domain", is_inferred: true, confidence_score: 0.85, source: "graph_inference" }
  ],
  experience: [
    {
      company: "Pratiti Technology",
      title: "Software Engineer – Rulestream Developer",
      location: "Pune, India",
      start_date: "2025-06-01",
      is_current: true,
      description: "Built configuration-driven engineering applications in Siemens Rulestream (RS 2412).",
      technologies_used: ["Siemens Rulestream", "VB.NET", "NX"]
    },
    {
      company: "Three M Software Private Ltd",
      title: "Application Engineer",
      location: "Pune, India",
      start_date: "2023-10-01",
      end_date: "2024-09-30",
      is_current: false,
      description: "Delivered 50+ production-ready 2D manufacturing drawings in Siemens NX.",
      technologies_used: ["Siemens NX", "AutoCAD"]
    },
    {
      company: "Cummins India Private Limited",
      title: "Design Engineer",
      location: "Pune, India",
      start_date: "2022-12-01",
      end_date: "2023-08-31",
      is_current: false,
      description: "Executed Engineering Change Requests (ECRs) and mechanical component design.",
      technologies_used: ["CAD", "BOM", "GD&T"]
    },
    {
      company: "Ergomatic Automation India Pvt. Ltd",
      title: "Design Engineer",
      location: "Pune, India",
      start_date: "2021-08-01",
      end_date: "2022-11-30",
      is_current: false,
      description: "Designed 2D layouts and 3D models for 8+ special purpose machines.",
      technologies_used: ["AutoCAD", "SolidWorks"]
    }
  ],
  education: [
    {
      institution: "Pune University",
      degree: "Bachelor of Engineering",
      field_of_study: "Mechanical Engineering",
      start_date: "2016-08-01",
      end_date: "2020-05-31",
      gpa: 8.4
    }
  ],
  projects: [
    {
      name: "Rulestream Schema Exporter",
      description: "A Python-based utility to migrate and export Rulestream rule schemas into human-readable JSON formats.",
      technologies: ["Python", "SQL Server", "JSON"]
    }
  ]
};

const MOCK_JOBS: Job[] = [
  {
    id: 101,
    title: "Senior CAD Automation Specialist",
    company: "Boeing",
    location: "Seattle, WA / Remote",
    work_mode: "hybrid",
    salary_display: "$140,000 - $165,000",
    description_summary: "Develop and deploy automated design engineering rules using Siemens Rulestream and NX CAD systems. Drive Engineer-to-Order workflows for next-gen aerospace systems.",
    required_skills: ["Siemens Rulestream", "NX", "KBE", "Python", "CAD Automation"],
    apply_url: "https://boeing.com/careers/101",
    source_name: "JSearch"
  },
  {
    id: 102,
    title: "KBE / ETO Systems Engineer",
    company: "Siemens Digital Industries Software",
    location: "Detroit, MI",
    work_mode: "onsite",
    salary_display: "$130,000 - $150,000",
    description_summary: "Consult with enterprise automotive clients to design product configurator architectures. Implement rule authoring systems in Rulestream.",
    required_skills: ["Siemens Rulestream", "Teamcenter", "PLM", "Rule Authoring", "CTO"],
    apply_url: "https://siemens.com/careers/102",
    source_name: "Adzuna"
  },
  {
    id: 103,
    title: "Python Backend Developer (CAD Integrations)",
    company: "Autodesk",
    location: "San Francisco, CA / Remote",
    work_mode: "remote",
    salary_display: "$145,000 - $170,000",
    description_summary: "Build high-performance REST APIs in FastAPI to bridge cloud services and desktop CAD design files. Write Python libraries for geometric model computations.",
    required_skills: ["Python", "FastAPI", "Docker", "REST API", "Software Engineering"],
    apply_url: "https://autodesk.com/careers/103",
    source_name: "Lever"
  }
];

const MOCK_MATCHES: JobMatch[] = [
  {
    id: 1,
    profile_id: 1,
    job_id: 101,
    total_score: 94.5,
    skills_score: 98.0,
    experience_score: 95.0,
    title_score: 90.0,
    domain_score: 100.0,
    salary_score: 100.0,
    location_score: 90.0,
    matched_skills: ["Siemens Rulestream", "NX", "CAD Automation", "Knowledge-Based Engineering", "Python"],
    missing_skills: [],
    classification: "excellent",
    job: MOCK_JOBS[0]
  },
  {
    id: 2,
    profile_id: 1,
    job_id: 102,
    total_score: 87.2,
    skills_score: 85.0,
    experience_score: 90.0,
    title_score: 80.0,
    domain_score: 95.0,
    salary_score: 100.0,
    location_score: 60.0,
    matched_skills: ["Siemens Rulestream", "Teamcenter", "PLM", "Rule Authoring", "CTO"],
    missing_skills: [],
    classification: "strong",
    job: MOCK_JOBS[1]
  },
  {
    id: 3,
    profile_id: 1,
    job_id: 103,
    total_score: 79.5,
    skills_score: 80.0,
    experience_score: 85.0,
    title_score: 70.0,
    domain_score: 80.0,
    salary_score: 93.0,
    location_score: 100.0,
    matched_skills: ["Python", "FastAPI", "Docker", "Software Engineering"],
    missing_skills: ["REST API"],
    classification: "good",
    job: MOCK_JOBS[2]
  }
];

// Helper to catch connection errors and trigger mock fallback
async function handle_request<T>(requestFn: () => Promise<T>, mockFallback: T): Promise<T> {
  try {
    return await requestFn();
  } catch (error: any) {
    if (!error.response) {
      // Network/Connection error
      console.warn("FastAPI backend is offline. Running in premium mock demonstration mode.");
      return mockFallback;
    }
    throw error;
  }
}

export const api = {
  // ─── Resume Services ────────────────────────────────
  uploadResume: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return handle_request(
      async () => {
        const res = await client.post('/resume/upload-resume', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        return res.data;
      },
      { id: 1, filename: file.name, file_type: file.type, parsing_status: 'completed', message: 'Simulated upload successful' }
    );
  },

  extractProfile: async (resumeId: number) => {
    return handle_request(
      async () => {
        const res = await client.post(`/resume/extract-profile?resume_id=${resumeId}`);
        return res.data;
      },
      { success: true, message: 'Simulated profile extraction successful', data: MOCK_PROFILE }
    );
  },

  getProfile: async (profileId: number) => {
    const res = await client.get(`/resume/profile/${profileId}`);
    return res.data;
  },

  // ─── Job Services ───────────────────────────────────
  searchJobs: async (profileId: number, keywords?: string[], location?: string, workMode?: string, sources?: string[]) => {
    return handle_request(
      async () => {
        const res = await client.post('/jobs/search', {
          profile_id: profileId,
          keywords,
          location,
          work_mode: workMode,
          sources
        });
        return res.data;
      },
      MOCK_JOBS
    );
  },

  listSavedJobs: async () => {
    return handle_request(
      async () => {
        const res = await client.get('/jobs/saved');
        return res.data;
      },
      [] as SavedJob[]
    );
  },

  saveJob: async (jobId: number, notes?: string) => {
    return handle_request(
      async () => {
        const res = await client.post('/jobs/save', { job_id: jobId, notes });
        return res.data;
      },
      { id: 1, job_id: jobId, notes, status: 'saved', saved_at: new Date().toISOString() }
    );
  },

  calculateMatch: async (profileId: number, jobIds?: number[]) => {
    return handle_request(
      async () => {
        const res = await client.post('/jobs/calculate-match', { profile_id: profileId, job_ids: jobIds });
        return res.data;
      },
      MOCK_MATCHES
    );
  },

  // ─── AI Features ────────────────────────────────────
  getAtsScore: async (profileId: number, jobId?: number, customDesc?: string) => {
    return handle_request(
      async () => {
        const res = await client.post('/ai/ats-score', {
          profile_id: profileId,
          job_id: jobId,
          custom_job_description: customDesc
        });
        return res.data;
      },
      {
        ats_score: 88,
        keyword_density: {
          "Siemens Rulestream": 4.5,
          "NX Open": 3.2,
          "Python": 2.8,
          "KBE": 1.5,
          "CAD Automation": 2.1
        },
        missing_keywords: ["REST API", "CI/CD Pipeline", "ChromaDB"],
        formatting_issues: [
          "Lack of clear date-range months in Tata Technologies experience (e.g. '2023 - Current' instead of 'Jan 2023 - Current').",
          "Contact information is placed inside a table block which might confuse some legacy parser scanners."
        ],
        recommendations: [
          "Add a dedicated section for 'Cloud Architectures' and mention your Docker containerization skills explicitly.",
          "Integrate the missing keyword 'REST API' into the tata technologies project summary, explaining how you connected Rulestream rules.",
          "Specify month values in all experience dates to ensure ATS calculators credit you for full months."
        ]
      }
    );
  },

  getSkillGap: async (profileId: number, jobId?: number, customDesc?: string) => {
    return handle_request(
      async () => {
        const res = await client.post('/ai/skill-gap', {
          profile_id: profileId,
          job_id: jobId,
          custom_job_description: customDesc
        });
        return res.data;
      },
      {
        strong_skills: ["Siemens Rulestream", "NX", "CAD Automation", "KBE", "Python"],
        partial_skills: ["Teamcenter", "PLM", "Docker"],
        missing_skills: ["REST API", "SQL Server Administration"],
        learning_path: [
          {
            skill: "REST API & FastAPI Architectures",
            topics: ["FastAPI dependency injection", "OAuth2 security scopes", "Async database sessions with SQLAlchemy"],
            estimated_hours: 24,
            resources: ["FastAPI Official Tutorial", "RealPython FastAPI web course"]
          },
          {
            skill: "Teamcenter Active Workspace Customization",
            topics: ["AWC Stylesheets", "Teamcenter SOA Service calls", "Active Workspace client APIs"],
            estimated_hours: 40,
            resources: ["Siemens Learning Advantage: AWC customization", "Teamcenter Developer Documentation"]
          }
        ]
      }
    );
  },

  getInterviewPrep: async (profileId: number, jobId?: number, customDesc?: string, difficulty: string = "intermediate") => {
    return handle_request(
      async () => {
        const res = await client.post('/ai/interview-questions', {
          profile_id: profileId,
          job_id: jobId,
          custom_job_description: customDesc,
          difficulty
        });
        return res.data.questions;
      },
      [
        {
          question: "Explain how Siemens Rulestream handles rule dependency and execution order.",
          type: "technical",
          difficulty: "hard",
          answer_guideline: "Explain the declarative nature of Rulestream rules. Talk about how the dependency resolver evaluates rule chains dynamically, similar to spreadsheet cell updates, and mention parent-child class constraints.",
          ideal_answer: "Rulestream executes rules declaratively. When a property is requested, the engine checks its dependencies. If those dependent values are not calculated, it triggers their respective rules. It utilizes a directed acyclic graph (DAG) to map dependencies, preventing circular loops and caching results for performance."
        },
        {
          question: "Describe a complex NX Open API automation script you developed. What challenges did you face and how did you resolve them?",
          type: "technical",
          difficulty: "medium",
          answer_guideline: "Use the STAR method. Describe the specific design task (S/T), your Python NX Open code (A), and the time/drawing savings achieved (R). Highlight a challenge like thread blocking or assembly loading.",
          ideal_answer: "I automated the drawing generation for custom turbine housings. The challenge was that NX would occasionally lock geometry threads during batch drawing updates. I resolved this by utilizing the NX Open Session Lock, initializing model loading in read-only background threads, and batching update requests. This reduced drawing cycles from 4 hours to 10 minutes."
        },
        {
          question: "Tell me about a time you had to deliver a cad automation rule with highly vague requirements from the product team. How did you proceed?",
          type: "behavioral",
          difficulty: "medium",
          answer_guideline: "Focus on communication, prototyping, and iterative alignment. Explain how you created mock assemblies or rule tables to clarify expectations.",
          ideal_answer: "A product manager requested a configure-to-order rule for a new product range but had not finalized the geometry bounds. I built a simple Excel-based rule mock-up that mapped inputs to mock dimensions and ran a session with the PM. This interactive wireframe helped us agree on logic, which I then compiled into Rulestream without rework."
        }
      ]
    );
  },

  getCareerAdvice: async (profileId: number, targetRole?: string) => {
    return handle_request(
      async () => {
        const res = await client.post('/ai/career-advice', {
          profile_id: profileId,
          target_role: targetRole
        });
        return res.data;
      },
      {
        target_roles: ["Enterprise PLM Solution Architect", "Principal Automation Engineer", "Director of Knowledge-Based Engineering"],
        market_trends: [
          "CAD systems are migrating to cloud-native platforms, driving massive demand for APIs and Python/TypeScript bridges.",
          "Generative Design and AI are being integrated into CAD config tools, creating a need for machine learning interfaces.",
          "High-mix low-volume manufacturing is expanding, requiring robust Engineer-to-Order (ETO) systems to shorten sales-to-factory cycles."
        ],
        upskilling_roadmap: [
          {
            milestone_title: "Transition to Cloud-Native ETO Architecture",
            description: "Acquire modern backend web development skills to connect desktop CAD with enterprise web interfaces.",
            recommended_actions: ["Master FastAPI and asynchronous Python patterns.", "Deploy a containerized CAD geometry worker service using Docker on AWS."],
            timeframe: "3-6 months"
          },
          {
            milestone_title: "Enterprise PLM Integrations",
            description: "Deepen knowledge of enterprise PLM structures, specifically Teamcenter SOA and Active Workspace extensions.",
            recommended_actions: ["Complete Siemens Active Workspace custom training.", "Build a custom PLM workflow script triggered from an external web app."],
            timeframe: "6-12 months"
          }
        ],
        executive_summary: "You possess a highly specialized and rare combination of mechanical design knowledge and software automation engineering. Your experience in Siemens Rulestream and NX open APIs positions you perfectly to become an Enterprise Solution Architect. By bridging your desktop CAD skills with modern web technologies (FastAPI, Docker, Cloud), you can lead high-value digital transformation initiatives in aerospace and manufacturing firms."
      }
    );
  },

  generateCoverLetter: async (profileId: number, jobId?: number, customCompany?: string, customTitle?: string, customDesc?: string, tone: string = "professional") => {
    return handle_request(
      async () => {
        const res = await client.post('/ai/cover-letter', {
          profile_id: profileId,
          job_id: jobId,
          custom_company_name: customCompany,
          custom_job_title: customTitle,
          custom_job_description: customDesc,
          tone
        });
        return res.data.cover_letter;
      },
      `Dear Hiring Team at Boeing,\n\nI am writing to express my strong enthusiasm for the Senior CAD Automation Specialist position at Boeing. As a Senior Systems Automation Engineer with over 6 years of experience specializing in Knowledge-Based Engineering (KBE), Siemens Rulestream, and NX Open API programming, I am confident in my ability to drive immediate value for your design engineering teams.\n\nThroughout my career, I have focused on shortening sales-to-manufacturing design cycles by engineering intelligent rule configurators. In my current role at Tata Technologies, I lead ETO automation workflows, writing custom Python scripts for NX to automate complex 3D assembly models and sheet drawings. These integrations have repeatedly shortened engineering cycles from several hours to minutes. Your posting emphasizes the need for robust Rulestream and NX CAD rules, which aligns perfectly with my daily hands-on expertise.\n\nI am incredibly excited about the prospect of bringing my technical expertise in CAD automation, rule authoring, and PLM database integrations to Boeing, contributing to the development of next-generation aerospace systems. Thank you for your time and consideration, and I look forward to the opportunity to discuss how my background matches your needs.\n\nSincerely,\nDarshan Basale`
    );
  },

  // ─── Export Links ──────────────────────────────────
  getCsvExportUrl: (profileId: number) => `${API_BASE_URL}/exports/csv?profile_id=${profileId}`,
  getExcelExportUrl: (profileId: number) => `${API_BASE_URL}/exports/excel?profile_id=${profileId}`,
  getPdfExportUrl: (profileId: number) => `${API_BASE_URL}/exports/pdf?profile_id=${profileId}`,
};
