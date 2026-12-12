import React, { useState } from 'react';
import {
  GitCompare,
  Trophy,
  Sparkles,
  ArrowRight,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Zap,
} from 'lucide-react';
import { aiService } from '../services/aiService';
import { useToast } from '../components/Toast';
import { ScoreRing } from '../components/ScoreRing';

export default function PromptComparisonPage() {
  const { toast, success, error } = useToast();

  const [promptA, setPromptA] = useState('');
  const [promptB, setPromptB] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const sampleComparison = {
    a: 'Write a blog post about remote work tips for software engineers.',
    b: `Act as a Senior Developer Advocate. Write a 800-word tactical guide on "High-Velocity Async Collaboration for Remote Engineers".
Audience: Mid to Senior Full-Stack Developers.
Tone: Pragmatic, opinionated, and engineering-focused.
Constraints: Avoid platitudes like "take breaks" or "have a desk"; focus on git commit hygiene, async design docs (RFCs), and Slack SLA agreements.
Format:
- 1. Executive Thesis
- 2. Three High-Impact Async Protocols (with concrete code/tool examples)
- 3. Actionable Checklist for Monday morning.`,
  };

  const handleLoadSample = () => {
    setPromptA(sampleComparison.a);
    setPromptB(sampleComparison.b);
    setResult(null);
  };

  const handleCompare = async () => {
    if (!promptA.trim() || !promptB.trim()) {
      error('Please enter both Prompt A and Prompt B to run comparative analysis');
      return;
    }

    setLoading(true);
    try {
      const res = await aiService.comparePrompts(promptA, promptB);
      setResult(res);
      success('Comparative analysis completed');
    } catch (err: any) {
      error(err.message || 'Comparison failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <GitCompare className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            Head-to-Head Comparative Benchmarking
          </span>
        </div>
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
          Prompt Comparison
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-2xl">
          Evaluate two prompts side-by-side. Benchmark clarity, specificity, context, and structural constraints to determine which prompt delivers superior model execution.
        </p>
      </div>

      {/* Preset Comparison Bar */}
      <div className="flex items-center justify-between p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-purple-600 dark:text-purple-400" />
          <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
            Compare a standard vague prompt against an engineered specification
          </span>
        </div>
        <button
          type="button"
          onClick={handleLoadSample}
          className="text-xs font-semibold text-purple-600 dark:text-purple-400 hover:underline"
        >
          Load Vague vs Engineered Sample
        </button>
      </div>

      {/* Inputs Side-by-Side Card */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Prompt A */}
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              Prompt A
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {promptA.split(/\s+/).filter(Boolean).length} words
            </span>
          </div>
          <textarea
            rows={8}
            value={promptA}
            onChange={(e) => setPromptA(e.target.value)}
            placeholder="Enter first prompt here..."
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-xs md:text-sm focus:ring-2 focus:ring-purple-500 focus:outline-none resize-y font-sans leading-relaxed"
          />
        </div>

        {/* Prompt B */}
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
              Prompt B
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {promptB.split(/\s+/).filter(Boolean).length} words
            </span>
          </div>
          <textarea
            rows={8}
            value={promptB}
            onChange={(e) => setPromptB(e.target.value)}
            placeholder="Enter second prompt here..."
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-xs md:text-sm focus:ring-2 focus:ring-purple-500 focus:outline-none resize-y font-sans leading-relaxed"
          />
        </div>
      </div>

      {/* Compare Action Button */}
      <div className="flex justify-center">
        <button
          type="button"
          onClick={handleCompare}
          disabled={loading || !promptA.trim() || !promptB.trim()}
          className="px-8 py-3.5 rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-semibold text-sm shadow-md shadow-purple-500/20 hover:shadow-lg transition-all flex items-center gap-2 disabled:opacity-50"
        >
          {loading ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              <span>Analyzing Differences...</span>
            </>
          ) : (
            <>
              <GitCompare className="w-4 h-4" />
              <span>Run Head-to-Head Comparison</span>
            </>
          )}
        </button>
      </div>

      {/* Comparison Results Card */}
      {result && (
        <div className="space-y-8 animate-in fade-in duration-300">
          {/* Winner Verdict Banner */}
          <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-purple-900/10 via-indigo-900/10 to-blue-900/10 dark:from-purple-950/40 dark:via-indigo-950/30 dark:to-blue-950/20 border border-purple-200 dark:border-purple-800/40 shadow-md">
            <div className="flex items-start gap-4">
              <div className="p-3 rounded-2xl bg-gradient-to-tr from-purple-600 to-indigo-600 text-white shadow-md shadow-purple-500/20 shrink-0">
                <Trophy className="w-6 h-6" />
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                    Comparative Verdict
                  </span>
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-extrabold bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300">
                    Winner: {result.winner}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                  {result.verdict}
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  <strong>Recommendation:</strong> {result.recommendation}
                </p>
              </div>
            </div>
          </div>

          {/* Metric Comparison Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Prompt A Metrics Card */}
            <div className={`p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border shadow-xs space-y-6 ${result.winner === 'Prompt A' ? 'ring-2 ring-purple-500 border-purple-300' : 'border-slate-200 dark:border-slate-800'}`}>
              <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">Prompt A Analysis</h3>
                  <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Original Baseline</span>
                </div>
                <ScoreRing score={result.promptA.score} size="sm" showGrade={false} />
              </div>

              {/* Sub metrics */}
              <div className="space-y-3">
                {[
                  { label: 'Clarity', val: result.promptA.clarity },
                  { label: 'Specificity', val: result.promptA.specificity },
                  { label: 'Context', val: result.promptA.context },
                  { label: 'Structure', val: result.promptA.structure },
                ].map((m) => (
                  <div key={m.label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-slate-600 dark:text-slate-400">{m.label}</span>
                      <span className="font-bold text-slate-800 dark:text-slate-200">{m.val}/100</span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${m.val}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              {/* Strengths & Weaknesses */}
              <div className="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
                <h4 className="text-xs font-bold uppercase text-slate-400">Strengths & Deficits</h4>
                <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-400">
                  {result.promptA.strengths.slice(0, 2).map((s: string, idx: number) => (
                    <li key={idx} className="flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400">
                      <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                      <span>{s}</span>
                    </li>
                  ))}
                  {result.promptA.weaknesses.slice(0, 2).map((w: string, idx: number) => (
                    <li key={idx} className="flex items-center gap-1.5 text-rose-500">
                      <XCircle className="w-3.5 h-3.5 shrink-0" />
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Prompt B Metrics Card */}
            <div className={`p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border shadow-xs space-y-6 ${result.winner === 'Prompt B' ? 'ring-2 ring-purple-500 border-purple-300' : 'border-slate-200 dark:border-slate-800'}`}>
              <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">Prompt B Analysis</h3>
                  <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Challenger / Engineered</span>
                </div>
                <ScoreRing score={result.promptB.score} size="sm" showGrade={false} />
              </div>

              {/* Sub metrics */}
              <div className="space-y-3">
                {[
                  { label: 'Clarity', val: result.promptB.clarity },
                  { label: 'Specificity', val: result.promptB.specificity },
                  { label: 'Context', val: result.promptB.context },
                  { label: 'Structure', val: result.promptB.structure },
                ].map((m) => (
                  <div key={m.label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-slate-600 dark:text-slate-400">{m.label}</span>
                      <span className="font-bold text-slate-800 dark:text-slate-200">{m.val}/100</span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div className="h-full bg-purple-500 rounded-full" style={{ width: `${m.val}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              {/* Strengths & Weaknesses */}
              <div className="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
                <h4 className="text-xs font-bold uppercase text-slate-400">Strengths & Deficits</h4>
                <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-400">
                  {result.promptB.strengths.slice(0, 2).map((s: string, idx: number) => (
                    <li key={idx} className="flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400">
                      <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                      <span>{s}</span>
                    </li>
                  ))}
                  {result.promptB.weaknesses.slice(0, 2).map((w: string, idx: number) => (
                    <li key={idx} className="flex items-center gap-1.5 text-rose-500">
                      <XCircle className="w-3.5 h-3.5 shrink-0" />
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
