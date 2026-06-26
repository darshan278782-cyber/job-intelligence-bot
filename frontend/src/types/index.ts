export interface User {
  id: number;
  email: string;
  name: string;
  is_active: boolean;
  created_at: string;
}

export interface Resume {
  id: number;
  filename: string;
  file_type: string;
  file_size: number;
  parsing_status: 'pending' | 'parsing' | 'completed' | 'failed';
  parsing_error?: string;
  uploaded_at: string;
  processed_at?: string;
}

export interface Skill {
  id?: number;
  name: string;
  category: string;
  proficiency_level?: string;
  confidence_score?: number;
  is_inferred: boolean;
  source?: string;
}

export interface Experience {
  id?: number;
  company: string;
  title: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  is_current: boolean;
  description?: string;
  responsibilities?: string[];
  technologies_used?: string[];
}

export interface Education {
  id?: number;
  institution: string;
  degree?: string;
  field_of_study?: string;
  start_date?: string;
  end_date?: string;
  gpa?: number;
}

export interface Project {
  id?: number;
  name: string;
  description?: string;
  technologies?: string[];
  url?: string;
}

export interface CandidateProfile {
  id: number;
  resume_id?: number;
  name: string;
  email: string;
  phone?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  location?: string;
  current_title?: string;
  summary?: string;
  total_experience_years?: number;
  salary_expectation?: number;
  skills: Skill[];
  experience: Experience[];
  education: Education[];
  projects: Project[];
  created_at: string;
}

export interface JobSource {
  id: number;
  name: string;
  api_type: string;
  base_url: string;
  is_active: boolean;
}

export interface Job {
  id: number;
  title: string;
  company: string;
  location?: string;
  work_mode?: 'remote' | 'onsite' | 'hybrid';
  salary_min?: number;
  salary_max?: number;
  salary_currency?: string;
  salary_period?: string;
  salary_display?: string;
  description?: string;
  description_summary?: string;
  required_skills: string[];
  apply_url?: string;
  company_logo?: string;
  posted_at?: string;
  source_name?: string;
}

export interface JobMatch {
  id: number;
  profile_id: number;
  job_id: number;
  total_score: number;
  skills_score: number;
  experience_score: number;
  title_score: number;
  domain_score: number;
  salary_score: number;
  location_score: number;
  matched_skills: string[];
  missing_skills: string[];
  classification: 'excellent' | 'strong' | 'good' | 'partial';
  calculated_at?: string;
  job: Job;
}

export interface SavedJob {
  id: number;
  notes?: string;
  status: string;
  saved_at: string;
  applied_at?: string;
  job: Job;
}

export interface SearchHistory {
  id: number;
  query: string;
  filters?: Record<string, any>;
  sources_used: string[];
  results_count: number;
  execution_time_ms?: number;
  status: string;
  searched_at: string;
}
