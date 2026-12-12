import React, { useState } from 'react';
import {
  Briefcase,
  Upload,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Lightbulb,
  Save,
  Check,
  RefreshCw,
  Sparkles,
  Info,
  ShieldCheck,
  FileCheck,
} from 'lucide-react';
import { aiService } from '../services/aiService';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/Toast';
import { ScoreRing } from '../components/ScoreRing';

export default function ResumeAnalyzerPage() {
  const { user } = useAuth();
  const { toast, success, error } = useToast();

  const [resumeText, setResumeText] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState(false);

  const [result, setResult] = useState<{
    match_score: number;
    matched_keywords: string[];
    missing_keywords: string[];
    skills_identified: string[];
    suggestions: string[];
    alignment_tips: string[];
    disclaimer: string;
  } | null>(null);

  const sampleResume = `ALEX CHEN
Full Stack AI Engineer | San Francisco, CA | alex@example.com
github.com/alexchen | linkedin.com/in/alexchen

PROFESSIONAL SUMMARY
Senior Full Stack & AI Applications Engineer with 6+ years of experience architecting React, TypeScript, Python Flask, and LLM applications. Specialized in prompt optimization, RAG pipelines, and high-performance PostgreSQL databases.

CORE COMPETENCIES
- Frontend: React, TypeScript, Vite, Tailwind CSS, Next.js, Recharts, State Management
- Backend & Cloud: Python, Flask, Node.js, PostgreSQL, Supabase, Redis, REST APIs, Docker
- AI & LLM: Prompt Engineering, Groq API, OpenAI SDK, Semantic Search, Few-Shot Prompting

WORK EXPERIENCE
Senior AI Engineer | NeuralScale Inc. | 2022 - Present
- Architected enterprise prompt evaluation microservices reducing LLM token costs by 42%.
- Designed responsive React/TypeScript interfaces integrated with real-time streaming endpoints.
- Implemented PostgreSQL Row Level Security (RLS) policies for multi-tenant data isolation.

Full Stack Developer | CloudVenture Labs | 2019 - 2022
- Built scalable web applications with React, Node.js, and Python services.
- Maintained 99.9% uptime across production Kubernetes clusters and CI/CD pipelines.

EDUCATION
B.S. in Computer Science | University of California, Berkeley | 2015 - 2019`;

  const sampleJob = `Job Title: Senior AI Application Engineer (Full-Stack)
Company: NextGen AI Platform

We are seeking a Senior AI Application Engineer to lead the development of our prompt intelligence and document analytics platform.

Key Requirements:
- 5+ years building production applications with React, TypeScript, and modern CSS (Tailwind CSS).
- Strong proficiency in Python, Flask, or Node.js backend microservices.
- Experience with Supabase, PostgreSQL database design, and Row Level Security (RLS).
- Direct experience integrating LLM APIs (Groq, OpenAI) and architecting prompt engineering systems.
- Familiarity with ATS algorithms, data visualization (Recharts), and containerization (Docker, Kubernetes).
- Excellent communication and architectural problem-solving skills.`;

  const handleLoadSample = () => {
    setResumeText(sampleResume);
    setJobDescription(sampleJob);
    setResult(null);
    setSaved(false);
  };

  const handleAnalyze = async () => {
    if (!resumeText.trim() || !jobDescription.trim()) {
      error('Please provide both your resume content and the target job description');
      return;
    }

    setLoading(true);
    setSaved(false);
    try {
      const res = await aiService.analyzeResume(resumeText, jobDescription);
      setResult(res);
      success('Resume alignment and ATS keyword matching completed');
    } catch (err: any) {
      error(err.message || 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveToHistory = async () => {
    if (!result || !user) return;
    try {
      await dbService.saveResumeAnalysis({
        user_id: user.id,
        title: `Job Match: ${jobDescription.slice(0, 30)}...`,
        resume_text: resumeText,
        job_description: jobDescription,
        match_score: result.match_score,
        matched_keywords: result.matched_keywords,
        missing_keywords: result.missing_keywords,
        skills_identified: result.skills_identified,
        suggestions: result.suggestions,
        alignment_tips: result.alignment_tips,
        disclaimer: result.disclaimer,
      });
      setSaved(true);
      toast('Resume match report saved to your database', 'success');
    } catch (err) {
      error('Failed to save report');
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-amber-100 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400">
            <Briefcase className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400">
            Career & ATS Intelligence
          </span>
        </div>
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
          Resume Analyzer & Job Matcher
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-2xl">
          Evaluate how closely your resume aligns with a specific job description. Identify keyword gaps, extract competencies, and receive targeted alignment tips.
        </p>
      </div>

      {/* Preset 1-Click Sample Button */}
      <div className="flex items-center justify-between p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-amber-600 dark:text-amber-400" />
          <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
            First time? Pre-fill a sample resume and senior AI job description with 1 click.
          </span>
        </div>
        <button
          type="button"
          onClick={handleLoadSample}
          className="text-xs font-semibold text-amber-600 dark:text-amber-400 hover:underline"
        >
          Load Sample Match Pair
        </button>
      </div>

      {/* Dual Inputs Card */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Resume Input */}
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
              1. Resume Content (or Paste Text)
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {resumeText.split(/\s+/).filter(Boolean).length} words
            </span>
          </div>
          <textarea
            rows={10}
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
            placeholder="Paste your full resume text here (Summary, Experience, Skills, Education)..."
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-xs md:text-sm focus:ring-2 focus:ring-amber-500 focus:outline-none resize-y leading-relaxed font-sans"
          />
        </div>

        {/* Job Description Input */}
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
              2. Target Job Description
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {jobDescription.split(/\s+/).filter(Boolean).length} words
            </span>
          </div>
          <textarea
            rows={10}
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste the target job description, requirements, and responsibilities here..."
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-xs md:text-sm focus:ring-2 focus:ring-amber-500 focus:outline-none resize-y leading-relaxed font-sans"
          />
        </div>
      </div>

      {/* Action Button */}
      <div className="flex justify-center">
        <button
          type="button"
          onClick={handleAnalyze}
          disabled={loading || !resumeText.trim() || !jobDescription.trim()}
          className="px-8 py-3.5 rounded-2xl bg-gradient-to-r from-amber-600 via-orange-600 to-amber-700 hover:from-amber-700 hover:to-orange-700 text-white font-semibold text-sm shadow-md shadow-amber-500/20 hover:shadow-lg transition-all flex items-center gap-2 disabled:opacity-50"
        >
          {loading ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              <span>Evaluating Keyword Coverage...</span>
            </>
          ) : (
            <>
              <FileCheck className="w-4 h-4" />
              <span>Analyze Resume Alignment</span>
            </>
          )}
        </button>
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-8 animate-in fade-in duration-300">
          {/* Top Score & Disclaimer */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400">
                  ATS Match Assessment
                </span>
                <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                  Keyword Coverage & Alignment Score
                </h2>
              </div>

              <button
                type="button"
                onClick={handleSaveToHistory}
                disabled={saved}
                className={`px-3.5 py-1.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  saved
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-300 dark:border-emerald-800'
                    : 'border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {saved ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Save className="w-3.5 h-3.5" />}
                <span>{saved ? 'Saved' : 'Save Report'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-8 items-center">
              <div className="md:col-span-1 flex flex-col items-center justify-center p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800">
                <ScoreRing score={result.match_score} size="lg" label="Keyword Fit Score" />
              </div>

              <div className="md:col-span-3 space-y-4">
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1.5">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                    <Info className="w-3.5 h-3.5" />
                    Transparent Evaluation Methodology & Disclaimer
                  </span>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    {result.disclaimer}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60">
                    <span className="block font-bold text-emerald-800 dark:text-emerald-300">
                      {result.matched_keywords.length} Matched Competencies
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 text-[11px]">Directly found in your resume</span>
                  </div>
                  <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60">
                    <span className="block font-bold text-amber-800 dark:text-amber-300">
                      {result.missing_keywords.length} Target Keywords Missing
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 text-[11px]">Recommended for inclusion</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Keywords Breakdown (Matched vs Missing) */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Matched Keywords */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                Matched Job Requirements ({result.matched_keywords.length})
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                These terms from the job posting are verified in your resume:
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                {result.matched_keywords.map((term, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-1 rounded-xl text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                  >
                    ✓ {term}
                  </span>
                ))}
              </div>
            </div>

            {/* Missing Keywords */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <XCircle className="w-4 h-4 text-amber-500" />
                Missing Target Keywords ({result.missing_keywords.length})
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Consider highlighting these competencies if you possess relevant experience:
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                {result.missing_keywords.map((term, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-1 rounded-xl text-xs font-semibold bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800"
                  >
                    + {term}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Suggestions & Alignment Tips */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-purple-500" />
                Resume Improvement Suggestions
              </h3>
              <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                {result.suggestions.map((s, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-purple-500 mt-1.5 shrink-0" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-indigo-500" />
                ATS Alignment Protocols
              </h3>
              <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                {result.alignment_tips.map((tip, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                    <span>{tip}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
