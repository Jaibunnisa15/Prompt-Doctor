import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Sparkles,
  Stethoscope,
  Wand2,
  FileText,
  Briefcase,
  MessageSquare,
  BarChart3,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ShieldCheck,
  Zap,
  Target,
  Layers,
  HelpCircle,
} from 'lucide-react';
import { Navbar } from '../components/Navbar';
import { useAuth } from '../context/AuthContext';

export default function HomePage() {
  const { user } = useAuth();
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  const features = [
    {
      title: 'Prompt Analyzer',
      description: 'Multi-dimensional quality scoring across clarity, specificity, context, constraints, and output schema.',
      icon: Stethoscope,
      path: '/analyzer',
      color: 'from-purple-500 to-indigo-600',
    },
    {
      title: 'Prompt Rewriter',
      description: 'Transform informal or vague prompts into high-performance, structured directives with tailored tone and audience.',
      icon: Wand2,
      path: '/rewriter',
      color: 'from-blue-500 to-cyan-600',
    },
    {
      title: 'Document Analyzer',
      description: 'Upload TXT, PDF, or DOCX files for instant summarization, sentiment scoring, and keyword taxonomy extraction.',
      icon: FileText,
      path: '/document-analyzer',
      color: 'from-emerald-500 to-teal-600',
    },
    {
      title: 'Resume & Job Matcher',
      description: 'ATS alignment scoring that maps resume keywords against target job descriptions with transparent coverage metrics.',
      icon: Briefcase,
      path: '/resume-analyzer',
      color: 'from-amber-500 to-orange-600',
    },
    {
      title: 'AI Chat Doctor',
      description: 'Conversational assistant dedicated to prompt engineering strategies, few-shot prompting, and schema design.',
      icon: MessageSquare,
      path: '/chat',
      color: 'from-pink-500 to-rose-600',
    },
    {
      title: 'Analytics Dashboard',
      description: 'Real-time performance trends, prompt score progressions, and historical analysis distribution charts.',
      icon: BarChart3,
      path: '/analytics',
      color: 'from-violet-500 to-purple-600',
    },
  ];

  const steps = [
    {
      number: '01',
      title: 'Analyse',
      subtitle: 'Input & Ingestion',
      description: 'Paste your prompt, upload a document, or submit your resume alongside a target job description. The engine parses syntax, structure, and intent.',
      icon: Target,
    },
    {
      number: '02',
      title: 'Diagnose',
      subtitle: 'Multi-Metric Evaluation',
      description: 'Receive an immediate breakdown of strengths, weaknesses, missing constraints, and an explanation of why the original input may cause hallucination or drift.',
      icon: Stethoscope,
    },
    {
      number: '03',
      title: 'Improve',
      subtitle: 'Engineered Precision',
      description: 'Copy perfected prompt templates, download structured document summaries, and export ATS-optimized resumes with 1-click execution.',
      icon: Zap,
    },
  ];

  const faqs = [
    {
      q: 'How does Prompt Doctor 2.0 calculate prompt quality scores?',
      a: 'The scoring engine evaluates prompts across five critical pillars: Clarity (objective precision), Specificity (domain constraints and examples), Context (role framing and background), Constraints (negative rules and word limits), and Expected Output (structured schema and format). Each pillar contributes to a weighted score out of 100.',
    },
    {
      q: 'Can I connect my own Groq AI or LLM API keys?',
      a: 'Yes. You can open the Platform Settings dialog anytime to enter your Groq API key (or use the built-in system key) to unlock real-time live LLM inference with sub-second latency. When an external key is not present, Prompt Doctor 2.0 runs in a high-fidelity intelligent Demo Mode using local deterministic heuristics.',
    },
    {
      q: 'How does the Resume Matcher calculate keyword coverage?',
      a: 'The analyzer extracts technical skills, methodologies, frameworks, and qualifications from the target job posting and evaluates whether they are explicitly or semantically present in your resume. It clearly labels this as textual keyword alignment, not human hiring probability.',
    },
    {
      q: 'Is my analysis history saved securely?',
      a: 'Yes. In production, Prompt Doctor 2.0 integrates with Supabase PostgreSQL using Row Level Security (RLS) policies, guaranteeing that each user can only read and write their own private records.',
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">
      <Navbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-12 pb-20 md:pt-20 md:pb-28">
        {/* Glow Gradients */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-purple-600/20 via-indigo-600/20 to-blue-600/10 blur-[100px] rounded-full pointer-events-none" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="text-center max-w-3xl mx-auto">
            {/* Pill */}
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-purple-100 dark:bg-purple-950/80 border border-purple-200 dark:border-purple-800 text-purple-700 dark:text-purple-300 text-xs font-semibold uppercase tracking-wider mb-6 animate-in fade-in">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Prompt Doctor 2.0 Architecture</span>
            </div>

            {/* Headline */}
            <h1 className="text-4xl sm:text-5xl md:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-[1.15] mb-6">
              Diagnose, Improve, and Perfect Your{' '}
              <span className="bg-gradient-to-r from-purple-600 via-indigo-600 to-blue-500 bg-clip-text text-transparent">
                Prompts & Documents.
              </span>
            </h1>

            {/* Tagline / Subtitle */}
            <p className="text-lg md:text-xl text-slate-600 dark:text-slate-300 mb-8 max-w-2xl mx-auto font-normal leading-relaxed">
              Stop guessing why your LLM responses hallucinate. Prompt Doctor 2.0 provides clinical diagnostics, multi-metric scoring, document intelligence, and ATS resume matching.
            </p>

            {/* CTA Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-3.5 mb-14">
              <Link
                to={user ? '/dashboard' : '/auth'}
                className="w-full sm:w-auto px-7 py-3.5 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-semibold text-base shadow-lg shadow-purple-500/25 hover:shadow-xl hover:shadow-purple-500/30 transition-all flex items-center justify-center gap-2"
              >
                <span>{user ? 'Open Dashboard' : 'Get Started Free'}</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/analyzer"
                className="w-full sm:w-auto px-7 py-3.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-800 dark:text-slate-200 font-semibold text-base shadow-xs transition-all flex items-center justify-center gap-2"
              >
                <Stethoscope className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                <span>Try Prompt Analyzer</span>
              </Link>
            </div>

            {/* Illustrative Metrics Banner */}
            <div className="pt-6 border-t border-slate-200 dark:border-slate-800/80">
              <p className="text-[11px] font-semibold tracking-wider uppercase text-slate-400 dark:text-slate-500 mb-4">
                Illustrative Benchmark Metrics · Continuous AI Evaluation
              </p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 max-w-4xl mx-auto">
                <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 shadow-xs">
                  <span className="block text-2xl md:text-3xl font-extrabold text-purple-600 dark:text-purple-400">94%</span>
                  <span className="text-xs text-slate-500 dark:text-slate-400">Prompt Clarity Gain</span>
                </div>
                <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 shadow-xs">
                  <span className="block text-2xl md:text-3xl font-extrabold text-indigo-600 dark:text-indigo-400">5 Pillars</span>
                  <span className="text-xs text-slate-500 dark:text-slate-400">Diagnostic Scoring</span>
                </div>
                <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 shadow-xs">
                  <span className="block text-2xl md:text-3xl font-extrabold text-blue-600 dark:text-blue-400">ATS Match</span>
                  <span className="text-xs text-slate-500 dark:text-slate-400">Keyword Alignment</span>
                </div>
                <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 shadow-xs">
                  <span className="block text-2xl md:text-3xl font-extrabold text-emerald-600 dark:text-emerald-400">&lt; 350ms</span>
                  <span className="text-xs text-slate-500 dark:text-slate-400">Groq LLM Latency</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid Section */}
      <section className="py-16 md:py-24 bg-white dark:bg-slate-900/40 border-y border-slate-200/80 dark:border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
              Modular Capabilities
            </span>
            <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 dark:text-white mt-2">
              Everything Needed for Modern Prompt Engineering
            </h2>
            <p className="text-slate-600 dark:text-slate-400 mt-3 text-sm md:text-base">
              Explore six specialized modules built to refine your prompts, documents, and resume credentials.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feat) => {
              const Icon = feat.icon;
              return (
                <Link
                  key={feat.title}
                  to={feat.path}
                  className="group p-6 rounded-2xl bg-slate-50 dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 hover:border-purple-500/50 dark:hover:border-purple-500/50 hover:shadow-xl transition-all flex flex-col justify-between"
                >
                  <div>
                    <div
                      className={`w-12 h-12 rounded-xl bg-gradient-to-tr ${feat.color} text-white flex items-center justify-center shadow-md mb-5 group-hover:scale-110 transition-transform`}
                    >
                      <Icon className="w-6 h-6" />
                    </div>
                    <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2 group-hover:text-purple-600 dark:group-hover:text-purple-400 transition-colors">
                      {feat.title}
                    </h3>
                    <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                      {feat.description}
                    </p>
                  </div>

                  <div className="mt-6 pt-4 border-t border-slate-200/60 dark:border-slate-800/60 flex items-center justify-between text-xs font-semibold text-purple-600 dark:text-purple-400">
                    <span>Launch Tool</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* How it works Section: Analyse -> Diagnose -> Improve */}
      <section className="py-16 md:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              The Diagnostic Methodology
            </span>
            <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 dark:text-white mt-2">
              Analyse → Diagnose → Improve
            </h2>
            <p className="text-slate-600 dark:text-slate-400 mt-3 text-sm md:text-base">
              A systematic clinical workflow that eliminates trial-and-error in prompt crafting.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {steps.map((st) => {
              const Icon = st.icon;
              return (
                <div
                  key={st.number}
                  className="relative p-8 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-6">
                      <span className="text-3xl font-black text-purple-600/30 dark:text-purple-400/20 font-mono">
                        {st.number}
                      </span>
                      <div className="p-3 rounded-xl bg-purple-50 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
                        <Icon className="w-5 h-5" />
                      </div>
                    </div>
                    <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                      {st.subtitle}
                    </span>
                    <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-1 mb-3">
                      {st.title}
                    </h3>
                    <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                      {st.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Benefits Section */}
      <section className="py-16 md:py-24 bg-gradient-to-b from-purple-50/50 to-white dark:from-purple-950/20 dark:to-slate-950 border-t border-slate-200/80 dark:border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                Why Prompt Doctor 2.0
              </span>
              <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 dark:text-white mt-2 mb-6">
                Engineered for Engineers, Researchers, & Professionals
              </h2>
              <p className="text-slate-600 dark:text-slate-300 text-base mb-8 leading-relaxed">
                Most prompt optimization tools only rephrase sentences with synonyms. Prompt Doctor 2.0 treats prompts as software specifications: setting preconditions, postconditions, failure boundaries, and exact formatting contracts.
              </p>

              <div className="space-y-4">
                {[
                  'Five-Pillar Assessment: Clarity, Specificity, Context, Constraints, & Output Schema',
                  'Side-by-side prompt diffing with instant copy and history persistence',
                  'Document text extraction supporting TXT, PDF, and DOCX formats',
                  'Transparent ATS keyword match calculations with textual alignment disclaimer',
                  'Supabase PostgreSQL storage with strict Row Level Security (RLS)',
                ].map((item, idx) => (
                  <div key={idx} className="flex items-start gap-3">
                    <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0 mt-0.5" />
                    <span className="text-sm font-medium text-slate-700 dark:text-slate-200">{item}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Interactive Preview Card */}
            <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-4">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-red-400" />
                  <span className="w-3 h-3 rounded-full bg-amber-400" />
                  <span className="w-3 h-3 rounded-full bg-emerald-400" />
                  <span className="ml-2 text-xs font-mono text-slate-400">prompt_diagnostic_report.json</span>
                </div>
                <span className="text-xs px-2.5 py-1 rounded-full font-bold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                  Overall Score: 92/100
                </span>
              </div>

              <div className="space-y-3 font-mono text-xs">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300">
                  <span className="text-purple-600 dark:text-purple-400 font-semibold">[DIAGNOSIS]:</span> Missing boundary constraints caused excessive verbosity in original prompt.
                </div>
                <div className="p-3 rounded-xl bg-purple-50/80 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 text-slate-800 dark:text-slate-200">
                  <span className="text-indigo-600 dark:text-indigo-400 font-semibold">[IMPROVED TEMPLATE]:</span> Role: Senior Software Architect | Schema: JSON with 'components' array | Negative Constraint: No external libraries.
                </div>
              </div>

              <div className="pt-2 flex justify-end">
                <Link
                  to="/analyzer"
                  className="text-xs font-bold text-purple-600 dark:text-purple-400 flex items-center gap-1 hover:underline"
                >
                  Test in Prompt Analyzer →
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="py-16 md:py-24 max-w-4xl mx-auto px-4 sm:px-6">
        <div className="text-center mb-12">
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            Frequently Asked Questions
          </span>
          <h2 className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2">
            Got Questions? We Have Answers.
          </h2>
        </div>

        <div className="space-y-4">
          {faqs.map((faq, index) => {
            const isOpen = openFaq === index;
            return (
              <div
                key={index}
                className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden transition-all"
              >
                <button
                  type="button"
                  onClick={() => setOpenFaq(isOpen ? null : index)}
                  className="w-full flex items-center justify-between p-5 text-left font-semibold text-slate-900 dark:text-white text-base"
                >
                  <span className="flex items-center gap-2.5">
                    <HelpCircle className="w-4 h-4 text-purple-500 shrink-0" />
                    {faq.q}
                  </span>
                  <ChevronDown
                    className={`w-4 h-4 text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`}
                  />
                </button>
                {isOpen && (
                  <div className="px-5 pb-5 text-sm text-slate-600 dark:text-slate-400 leading-relaxed border-t border-slate-100 dark:border-slate-800/60 pt-3">
                    {faq.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 py-12 transition-colors">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-purple-600 text-white flex items-center justify-center font-bold">
              <Sparkles className="w-4 h-4" />
            </div>
            <span className="font-bold text-slate-900 dark:text-white">Prompt Doctor 2.0</span>
            <span className="text-xs text-slate-400 ml-2">© 2026 Prompt Doctor Pro Team</span>
          </div>

          <div className="flex items-center gap-6 text-sm text-slate-500 dark:text-slate-400 flex-wrap justify-center">
            <Link to="/analyzer" className="hover:text-purple-600">Prompt Analyzer</Link>
            <Link to="/rewriter" className="hover:text-purple-600">Rewriter</Link>
            <Link to="/document-analyzer" className="hover:text-purple-600">Documents</Link>
            <Link to="/resume-analyzer" className="hover:text-purple-600">Resume Matcher</Link>
            <Link to="/analytics" className="hover:text-purple-600">Analytics</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
