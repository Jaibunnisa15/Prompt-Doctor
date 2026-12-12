export type Role = 'user' | 'pro' | 'admin';

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string;
  role: Role;
  created_at: string;
  updated_at?: string;
}

export type TaskCategory = 
  | 'writing' 
  | 'coding' 
  | 'research' 
  | 'summarisation' 
  | 'marketing' 
  | 'general';

export interface PromptScoreBreakdown {
  clarity: number;       // 0 - 100
  specificity: number;   // 0 - 100
  context: number;       // 0 - 100
  constraints: number;   // 0 - 100
  expected_output: number;// 0 - 100
}

export interface PromptAnalysisRecord {
  id: string;
  user_id: string;
  title: string;
  prompt_text: string;
  task_category: TaskCategory;
  overall_score: number;
  scores: PromptScoreBreakdown;
  strengths: string[];
  weaknesses: string[];
  missing_information: string[];
  suggestions: string[];
  diagnosis: string;
  improved_prompt: string;
  created_at: string;
}

export type RewriteTone = 
  | 'Professional' 
  | 'Academic' 
  | 'Persuasive' 
  | 'Casual' 
  | 'Technical' 
  | 'Creative';

export type RewriteGoal = 
  | 'Maximize Clarity' 
  | 'Deep & Comprehensive' 
  | 'Concise & Direct' 
  | 'Step-by-Step' 
  | 'Action-Oriented';

export type RewriteAudience = 
  | 'General' 
  | 'Senior Leadership' 
  | 'Software Engineers' 
  | 'Students' 
  | 'Domain Experts';

export type OutputFormat = 
  | 'Markdown' 
  | 'Bullet Points' 
  | 'Structured Guide' 
  | 'JSON Output' 
  | 'Production Code';

export interface RewriteResult {
  original_prompt: string;
  improved_prompt: string;
  tone: RewriteTone;
  goal: RewriteGoal;
  audience: RewriteAudience;
  format: OutputFormat;
  key_improvements: string[];
}

export interface DocumentAnalysisRecord {
  id: string;
  user_id: string;
  title: string;
  file_name?: string;
  file_type?: string;
  input_text: string;
  word_count: number;
  char_count: number;
  reading_time_mins: number;
  summary: string;
  sentiment: 'positive' | 'neutral' | 'negative' | 'analytical';
  tone: string;
  keywords: string[];
  doc_type: string;
  confidence_score: number;
  created_at: string;
}

export interface ResumeAnalysisRecord {
  id: string;
  user_id: string;
  title: string;
  resume_text: string;
  job_description: string;
  match_score: number; // 0 - 100
  matched_keywords: string[];
  missing_keywords: string[];
  skills_identified: string[];
  suggestions: string[];
  alignment_tips: string[];
  disclaimer: string;
  created_at: string;
}

export interface SavedPrompt {
  id: string;
  user_id: string;
  title: string;
  prompt_text: string;
  category: TaskCategory | string;
  tags: string[];
  is_favorite: boolean;
  created_at: string;
  updated_at?: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  user_id: string;
  sender: 'user' | 'assistant' | 'system';
  message: string;
  created_at: string;
}

export interface ChatConversation {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages?: ChatMessage[];
}

export interface ResumeData {
  personalInfo: {
    fullName: string;
    jobTitle: string;
    email: string;
    phone: string;
    location: string;
    website: string;
    linkedin: string;
    github: string;
  };
  summary: string;
  education: Array<{
    id: string;
    degree: string;
    institution: string;
    year: string;
    details: string;
  }>;
  experience: Array<{
    id: string;
    role: string;
    company: string;
    duration: string;
    location: string;
    highlights: string[];
  }>;
  skills: {
    languages: string[];
    frameworks: string[];
    tools: string[];
    softSkills: string[];
  };
  projects: Array<{
    id: string;
    title: string;
    tech: string;
    link: string;
    description: string;
  }>;
  certifications: string[];
  achievements: string[];
}

export interface DashboardStats {
  totalAnalyses: number;
  documentsAnalyzed: number;
  promptsImproved: number;
  resumeAnalyses: number;
  averagePromptScore: number;
}
