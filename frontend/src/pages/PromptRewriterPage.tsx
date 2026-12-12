import React, { useState } from 'react';
import {
  Wand2,
  Copy,
  Check,
  RefreshCw,
  Save,
  Sparkles,
  ArrowRight,
  CheckCircle2,
  Sliders,
} from 'lucide-react';
import {
  RewriteTone,
  RewriteGoal,
  RewriteAudience,
  OutputFormat,
  RewriteResult,
} from '../types';
import { aiService } from '../services/aiService';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/Toast';

export default function PromptRewriterPage() {
  const { user } = useAuth();
  const { toast, success, error } = useToast();

  const [prompt, setPrompt] = useState('');
  const [tone, setTone] = useState<RewriteTone>('Professional');
  const [goal, setGoal] = useState<RewriteGoal>('Maximize Clarity');
  const [audience, setAudience] = useState<RewriteAudience>('General');
  const [format, setFormat] = useState<OutputFormat>('Markdown');

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<RewriteResult | null>(null);
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);

  const samplePrompts = [
    'Tell my team about our new API changes and why we are deprecating the old authentication endpoints.',
    'Write a summary of quarterly revenue figures for our executive board meeting.',
    'Help me debug this memory leak in our React application when switching routes.',
  ];

  const handleRewrite = async () => {
    if (!prompt.trim()) {
      error('Please provide an initial prompt to rewrite');
      return;
    }

    setLoading(true);
    setSaved(false);
    try {
      const res = await aiService.rewritePrompt(prompt, tone, goal, audience, format);
      setResult(res);
      success('Prompt successfully re-engineered!');
    } catch (err: any) {
      error(err.message || 'Rewriting failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!result?.improved_prompt) return;
    navigator.clipboard.writeText(result.improved_prompt);
    setCopied(true);
    toast('Rewritten prompt copied to clipboard', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSave = async () => {
    if (!result || !user) return;
    try {
      await dbService.savePrompt({
        user_id: user.id,
        title: `Rewritten: ${prompt.slice(0, 30)}...`,
        prompt_text: result.improved_prompt,
        category: 'Rewritten',
        tags: [tone, format, goal],
        is_favorite: false,
      });
      setSaved(true);
      toast('Prompt saved to your custom prompt library', 'success');
    } catch (err) {
      error('Failed to save prompt');
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-indigo-100 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
            <Wand2 className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
            Prompt Engineering & Refactoring
          </span>
        </div>
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
          Prompt Rewriter
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-2xl">
          Calibrate tone, audience, goal, and output schema to transform informal or ambiguous drafts into authoritative directives.
        </p>
      </div>

      {/* Input & Parameters Card */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Preset Quick Starters:
            </label>
          </div>
          <div className="flex flex-wrap gap-2">
            {samplePrompts.map((s, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => setPrompt(s)}
                className="text-xs text-left px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 truncate max-w-xs transition-colors"
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        {/* Prompt Input */}
        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-900 dark:text-white">
            Original Draft Prompt
          </label>
          <textarea
            rows={4}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Type or paste the prompt you want to improve..."
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y leading-relaxed font-sans"
          />
        </div>

        {/* 4 Tuning Parameters Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1.5 flex items-center gap-1">
              <Sliders className="w-3.5 h-3.5 text-indigo-500" />
              Tone
            </label>
            <select
              value={tone}
              onChange={(e) => setTone(e.target.value as RewriteTone)}
              className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-indigo-500"
            >
              <option value="Professional">Professional</option>
              <option value="Academic">Academic / Scholarly</option>
              <option value="Persuasive">Persuasive / Sales</option>
              <option value="Casual">Casual & Conversational</option>
              <option value="Technical">Technical & Rigorous</option>
              <option value="Creative">Creative & Engaging</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1.5 flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5 text-purple-500" />
              Goal
            </label>
            <select
              value={goal}
              onChange={(e) => setGoal(e.target.value as RewriteGoal)}
              className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-indigo-500"
            >
              <option value="Maximize Clarity">Maximize Clarity</option>
              <option value="Deep & Comprehensive">Deep & Comprehensive</option>
              <option value="Concise & Direct">Concise & Direct</option>
              <option value="Step-by-Step">Step-by-Step Instructions</option>
              <option value="Action-Oriented">Action-Oriented Checklist</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1.5">
              Audience
            </label>
            <select
              value={audience}
              onChange={(e) => setAudience(e.target.value as RewriteAudience)}
              className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-indigo-500"
            >
              <option value="General">General Public</option>
              <option value="Senior Leadership">Senior Leadership / C-Suite</option>
              <option value="Software Engineers">Software Engineers</option>
              <option value="Students">Students & Beginners</option>
              <option value="Domain Experts">Domain Specialists</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1.5">
              Desired Output Format
            </label>
            <select
              value={format}
              onChange={(e) => setFormat(e.target.value as OutputFormat)}
              className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-indigo-500"
            >
              <option value="Markdown">Structured Markdown</option>
              <option value="Bullet Points">Bulleted Item List</option>
              <option value="Structured Guide">Step-by-Step Guide</option>
              <option value="JSON Output">JSON Data Object</option>
              <option value="Production Code">Production Source Code</option>
            </select>
          </div>
        </div>

        {/* Action Button */}
        <div className="flex justify-end pt-2">
          <button
            type="button"
            onClick={handleRewrite}
            disabled={loading || !prompt.trim()}
            className="w-full sm:w-auto px-7 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white font-semibold text-sm shadow-md shadow-indigo-500/20 hover:shadow-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Re-Engineering Prompt...</span>
              </>
            ) : (
              <>
                <Wand2 className="w-4 h-4" />
                <span>Rewrite Prompt</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Side-by-Side Results Card */}
      {result && (
        <div className="space-y-6 animate-in fade-in duration-300">
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                  Side-By-Side Comparison
                </span>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  Original vs Re-Engineered Prompt
                </h2>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleRewrite}
                  disabled={loading}
                  className="px-3.5 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1.5 transition-colors"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                  <span>Regenerate</span>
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
                  className="px-4 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs shadow-xs flex items-center gap-1.5 transition-all"
                >
                  {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
            </div>

            {/* Side-by-Side Panels */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Original Draft */}
              <div className="p-5 rounded-2xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Original Draft
                </span>
                <p className="text-xs md:text-sm text-slate-700 dark:text-slate-300 whitespace-pre-wrap font-sans leading-relaxed">
                  {result.original_prompt}
                </p>
              </div>

              {/* Improved Version */}
              <div className="p-5 rounded-2xl bg-purple-50/50 dark:bg-purple-950/20 border border-purple-200 dark:border-purple-900/60 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                    Engineered Version
                  </span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 font-semibold">
                    {result.tone} · {result.format}
                  </span>
                </div>
                <pre className="text-xs md:text-sm text-slate-900 dark:text-slate-100 whitespace-pre-wrap font-mono leading-relaxed overflow-x-auto">
                  {result.improved_prompt}
                </pre>
              </div>
            </div>

            {/* Main Improvements Highlighted */}
            <div className="pt-4 border-t border-slate-200 dark:border-slate-800">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">
                Key Re-Engineering Enhancements
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {result.key_improvements.map((imp, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                    <span>{imp}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
