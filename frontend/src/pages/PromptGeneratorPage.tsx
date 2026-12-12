import React, { useState } from 'react';
import {
  Sparkles,
  Copy,
  Check,
  Save,
  RefreshCw,
  Send,
  Layers,
  ArrowRight,
  Stethoscope,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { aiService } from '../services/aiService';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/Toast';

export default function PromptGeneratorPage() {
  const { user } = useAuth();
  const { toast, success, error } = useToast();
  const navigate = useNavigate();

  const [task, setTask] = useState('');
  const [context, setContext] = useState('');
  const [audience, setAudience] = useState('Senior Software Engineers & Architects');
  const [tone, setTone] = useState('Objective, concise, and technically rigorous');
  const [constraints, setConstraints] = useState('No conversational greetings or unverified assumptions; adhere strictly to schema.');
  const [format, setFormat] = useState('Structured Markdown with headers and bullet points');

  const [loading, setLoading] = useState(false);
  const [generatedPrompt, setGeneratedPrompt] = useState('');
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);

  const templates = [
    {
      name: 'Code Review & Security Audit',
      task: 'Conduct a thorough code review identifying security vulnerabilities, edge cases, and performance bottlenecks.',
      context: 'Production fintech microservice handling authenticated transaction payloads.',
      audience: 'Senior Backend Engineers',
      tone: 'Direct, constructive, and security-conscious',
      constraints: 'Follow OWASP Top 10 guidelines; cite line references for every identified issue.',
      format: 'Markdown report with severity badges (Critical, High, Medium) and remediation code snippets.',
    },
    {
      name: 'System Architecture Design Doc',
      task: 'Design a scalable multi-tenant document processing pipeline.',
      context: 'High-throughput SaaS expecting 50,000 document extractions per day.',
      audience: 'Principal Cloud Architects',
      tone: 'Strategic, authoritative, and exhaustive',
      constraints: 'Account for rate limits, queue back-pressure, and zero data loss guarantees.',
      format: 'Architecture decision record (ADR) with component diagram specification in ASCII/Mermaid.',
    },
    {
      name: 'Executive KPI Summary',
      task: 'Synthesize quarterly revenue metrics and customer churn rates into a high-level briefing.',
      context: 'Q3 Board of Directors strategic review meeting.',
      audience: 'C-Suite Executives & Investors',
      tone: 'Crisp, data-driven, and forward-looking',
      constraints: 'Limit total text to under 350 words; highlight EBITDA margin deviations explicitly.',
      format: 'Three bulleted executive takeaways followed by a key metrics table.',
    },
  ];

  const handleApplyTemplate = (tpl: typeof templates[0]) => {
    setTask(tpl.task);
    setContext(tpl.context);
    setAudience(tpl.audience);
    setTone(tpl.tone);
    setConstraints(tpl.constraints);
    setFormat(tpl.format);
    setGeneratedPrompt('');
    setSaved(false);
  };

  const handleGenerate = async () => {
    if (!task.trim()) {
      error('Please specify what task you want to accomplish');
      return;
    }

    setLoading(true);
    setSaved(false);
    try {
      const res = await aiService.generatePrompt({
        task,
        context,
        audience,
        tone,
        constraints,
        format,
      });
      setGeneratedPrompt(res.prompt);
      success('Master prompt generated successfully!');
    } catch (err: any) {
      error(err.message || 'Generation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!generatedPrompt) return;
    navigator.clipboard.writeText(generatedPrompt);
    setCopied(true);
    toast('Generated prompt copied to clipboard', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSave = async () => {
    if (!generatedPrompt || !user) return;
    try {
      await dbService.savePrompt({
        user_id: user.id,
        title: `Generator: ${task.slice(0, 32)}...`,
        prompt_text: generatedPrompt,
        category: 'Generated',
        tags: ['Engineered', 'Generator'],
        is_favorite: true,
      });
      setSaved(true);
      toast('Prompt saved to your private library', 'success');
    } catch (err) {
      error('Failed to save prompt');
    }
  };

  const handleSendToAnalyzer = () => {
    if (!generatedPrompt) return;
    navigate('/analyzer', { state: { prefill: generatedPrompt } });
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <Sparkles className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            Modular Blueprint Builder
          </span>
        </div>
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
          Prompt Generator
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-2xl">
          Construct production-ready system prompts from intent parameters. Define persona, context, rules, and output schemas with zero ambiguity.
        </p>
      </div>

      {/* Preset Blueprint Templates */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
        <label className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Load Pre-Configured Blueprint Archetypes:
        </label>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {templates.map((tpl) => (
            <button
              key={tpl.name}
              type="button"
              onClick={() => handleApplyTemplate(tpl)}
              className="p-3.5 rounded-2xl border border-slate-200 dark:border-slate-800 hover:border-purple-500/50 dark:hover:border-purple-500/50 hover:bg-slate-50 dark:hover:bg-slate-800/60 text-left transition-all"
            >
              <h4 className="text-xs font-bold text-slate-900 dark:text-white mb-1">{tpl.name}</h4>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-2">{tpl.task}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Generator Form */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-5">
        {/* Task (Primary Objective) */}
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
            1. Primary Objective / Task <span className="text-purple-600">*</span>
          </label>
          <textarea
            rows={2}
            value={task}
            onChange={(e) => setTask(e.target.value)}
            placeholder="What should the AI accomplish? (e.g. 'Draft a technical proposal for migrating our database to PostgreSQL')"
            className="w-full p-3.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-sm focus:ring-2 focus:ring-purple-500 focus:outline-none"
          />
        </div>

        {/* Context & Background */}
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
            2. Context & Background
          </label>
          <textarea
            rows={2}
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="Provide operational scenario or background details..."
            className="w-full p-3.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-sm focus:ring-2 focus:ring-purple-500 focus:outline-none"
          />
        </div>

        {/* Audience & Tone (2 columns) */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
              3. Target Audience
            </label>
            <input
              type="text"
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              placeholder="e.g. Senior Developers, Beginners, Investors"
              className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
              4. Desired Tone & Register
            </label>
            <input
              type="text"
              value={tone}
              onChange={(e) => setTone(e.target.value)}
              placeholder="e.g. Authoritative, direct, encouraging"
              className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
          </div>
        </div>

        {/* Constraints & Output Format (2 columns) */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
              5. Negative Constraints & Boundaries
            </label>
            <textarea
              rows={2}
              value={constraints}
              onChange={(e) => setConstraints(e.target.value)}
              placeholder="What to strictly avoid or restrict..."
              className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-1.5">
              6. Expected Output Format & Blueprint
            </label>
            <textarea
              rows={2}
              value={format}
              onChange={(e) => setFormat(e.target.value)}
              placeholder="e.g. Markdown headers, JSON schema, bulleted list"
              className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
          </div>
        </div>

        {/* Generate Button */}
        <div className="flex justify-end pt-3">
          <button
            type="button"
            onClick={handleGenerate}
            disabled={loading || !task.trim()}
            className="w-full sm:w-auto px-7 py-3 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-semibold text-sm shadow-md shadow-purple-500/20 hover:shadow-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Assembling Blueprint...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Generate Master Prompt</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Generated Output Preview & Live Editor */}
      {generatedPrompt && (
        <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-purple-200 dark:border-purple-900/60 shadow-xl space-y-4 animate-in fade-in duration-300">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                Generated Specification
              </span>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                Live Editable Prompt Blueprint
              </h3>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleSendToAnalyzer}
                className="px-3.5 py-1.5 rounded-xl border border-purple-200 dark:border-purple-800 text-xs font-semibold text-purple-700 dark:text-purple-300 hover:bg-purple-50 dark:hover:bg-purple-950/60 flex items-center gap-1.5 transition-colors"
                title="Send this prompt into the Prompt Analyzer tool"
              >
                <Stethoscope className="w-3.5 h-3.5" />
                <span>Score in Analyzer</span>
              </button>

              <button
                type="button"
                onClick={handleSave}
                disabled={saved}
                className={`px-3.5 py-1.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                  saved
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-300 dark:border-emerald-800'
                    : 'border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {saved ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Save className="w-3.5 h-3.5" />}
                <span>{saved ? 'Saved' : 'Save'}</span>
              </button>

              <button
                type="button"
                onClick={handleCopy}
                className="px-4 py-1.5 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-semibold text-xs shadow-xs flex items-center gap-1.5 transition-all"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
          </div>

          <textarea
            rows={12}
            value={generatedPrompt}
            onChange={(e) => setGeneratedPrompt(e.target.value)}
            className="w-full p-4 md:p-6 rounded-2xl bg-slate-900 text-slate-100 text-xs md:text-sm font-mono leading-relaxed border border-slate-800 focus:outline-none focus:ring-2 focus:ring-purple-500 resize-y"
          />
        </div>
      )}
    </div>
  );
}
