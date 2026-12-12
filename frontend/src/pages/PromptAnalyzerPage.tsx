import React, { useState } from 'react';
import {
  Stethoscope,
  Sparkles,
  Copy,
  Check,
  Save,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Lightbulb,
  FileCheck,
  RefreshCw,
  Zap,
} from 'lucide-react';
import { TaskCategory, PromptScoreBreakdown } from '../types';
import { aiService } from '../services/aiService';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/Toast';
import { ScoreRing } from '../components/ScoreRing';

export default function PromptAnalyzerPage() {
  const { user } = useAuth();
  const { toast, success, error } = useToast();

  const [promptText, setPromptText] = useState('');
  const [category, setCategory] = useState<TaskCategory>('general');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);

  // Analysis result state
  const [result, setResult] = useState<{
    overall_score: number;
    scores: PromptScoreBreakdown;
    strengths: string[];
    weaknesses: string[];
    missing_information: string[];
    suggestions: string[];
    diagnosis: string;
    improved_prompt: string;
    isLive?: boolean;
    latencyMs?: number;
  } | null>(null);

  const samplePrompts: Record<TaskCategory, string> = {
    general: 'Explain quantum computing in simple terms so anyone can understand.',
    writing: 'Write a blog post about productivity hacks for remote software developers.',
    coding: 'Write a python script to parse a csv file, calculate summary statistics, and handle missing values.',
    research: 'Analyze the trade-offs between monolithic architectures and event-driven microservices.',
    summarisation: 'Summarize the attached quarterly earnings report, highlighting revenue risks and net margin trends.',
    marketing: 'Write a high-converting landing page headline and 3 bullet points for an AI prompt doctor tool.',
  };

  const handleSelectSample = (cat: TaskCategory) => {
    setCategory(cat);
    setPromptText(samplePrompts[cat]);
    setResult(null);
    setSaved(false);
  };

  const handleAnalyze = async () => {
    if (!promptText.trim()) {
      error('Please enter a prompt to analyze');
      return;
    }

    setIsAnalyzing(true);
    setSaved(false);
    try {
      const res = await aiService.analyzePrompt(promptText, category);
      setResult(res);
      success('Prompt diagnostic analysis completed');
    } catch (err: any) {
      error(err.message || 'Analysis failed');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleCopy = () => {
    if (!result?.improved_prompt) return;
    navigator.clipboard.writeText(result.improved_prompt);
    setCopied(true);
    toast('Improved prompt copied to clipboard!', 'success');
    setTimeout(() => setCopied(false), 2500);
  };

  const handleSaveToHistory = async () => {
    if (!result || !user) return;
    try {
      await dbService.savePromptAnalysis({
        user_id: user.id,
        title: `${category.toUpperCase()}: ${promptText.slice(0, 35)}...`,
        prompt_text: promptText,
        task_category: category,
        overall_score: result.overall_score,
        scores: result.scores,
        strengths: result.strengths,
        weaknesses: result.weaknesses,
        missing_information: result.missing_information,
        suggestions: result.suggestions,
        diagnosis: result.diagnosis,
        improved_prompt: result.improved_prompt,
      });
      setSaved(true);
      toast('Analysis saved to your database history', 'success');
    } catch (err) {
      error('Failed to save to history');
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <Stethoscope className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            Clinical Prompt Diagnostics
          </span>
        </div>
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
          Prompt Quality Analyzer
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1 max-w-2xl">
          Evaluate clarity, specificity, context, constraints, and output schema. Identify vulnerabilities and receive an engineered production prompt.
        </p>
      </div>

      {/* Input Section Card */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
        {/* Sample Selectors */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Quick Load Preset Samples:
            </label>
          </div>
          <div className="flex flex-wrap gap-2">
            {(['general', 'writing', 'coding', 'research', 'summarisation', 'marketing'] as TaskCategory[]).map(
              (cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => handleSelectSample(cat)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium transition-all ${
                    category === cat
                      ? 'bg-purple-600 text-white shadow-xs'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                  }`}
                >
                  {cat.charAt(0).toUpperCase() + cat.slice(1)}
                </button>
              )
            )}
          </div>
        </div>

        {/* Textarea */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-sm font-bold text-slate-900 dark:text-white">
              Prompt Input
            </label>
            <span className="text-xs text-slate-400 font-mono">
              {promptText.trim().split(/\s+/).filter(Boolean).length} words · {promptText.length} chars
            </span>
          </div>

          <textarea
            rows={5}
            value={promptText}
            onChange={(e) => setPromptText(e.target.value)}
            placeholder="Paste your prompt here (e.g. 'Write a Python function to parse JSON with error handling...')"
            className="w-full p-4 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-950 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500 transition-all font-sans leading-relaxed resize-y"
          />
        </div>

        {/* Action Controls */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
          <div className="flex items-center gap-3 w-full sm:w-auto">
            <label className="text-xs font-semibold text-slate-600 dark:text-slate-400 whitespace-nowrap">
              Task Category:
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as TaskCategory)}
              className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-medium focus:ring-2 focus:ring-purple-500"
            >
              <option value="general">General Use</option>
              <option value="writing">Creative & Professional Writing</option>
              <option value="coding">Software & Coding</option>
              <option value="research">Academic & Market Research</option>
              <option value="summarisation">Document Summarization</option>
              <option value="marketing">Marketing & Growth</option>
            </select>
          </div>

          <button
            type="button"
            onClick={handleAnalyze}
            disabled={isAnalyzing || !promptText.trim()}
            className="w-full sm:w-auto px-6 py-3 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-semibold text-sm shadow-md shadow-purple-500/20 hover:shadow-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {isAnalyzing ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Running Diagnostics...</span>
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" />
                <span>Analyse Prompt</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-8 animate-in fade-in duration-300">
          {/* Top Overview: Overall Score + 5 Pillars */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
            <div className="flex items-center justify-between pb-6 border-b border-slate-200 dark:border-slate-800 mb-6">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
                  Diagnostic Report Card
                </span>
                <h2 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">
                  Multi-Dimensional Quality Assessment
                </h2>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleSaveToHistory}
                  disabled={saved}
                  className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 border transition-all ${
                    saved
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-300 dark:border-emerald-800'
                      : 'bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {saved ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Save className="w-3.5 h-3.5" />}
                  <span>{saved ? 'Saved to History' : 'Save Result'}</span>
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-8 items-center">
              {/* Overall Score Meter */}
              <div className="md:col-span-1 flex flex-col items-center justify-center p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800">
                <ScoreRing score={result.overall_score} size="lg" label="Overall Prompt Score" />
              </div>

              {/* 5 Sub-Pillars Linear Meters */}
              <div className="md:col-span-3 space-y-4">
                {[
                  { label: 'Clarity (Objective Precision)', score: result.scores.clarity, desc: 'Unambiguous goal statement' },
                  { label: 'Specificity (Domain Depth)', score: result.scores.specificity, desc: 'Terminology & concrete scope' },
                  { label: 'Context (Role Framing)', score: result.scores.context, desc: 'Persona & target audience' },
                  { label: 'Constraints (Boundaries)', score: result.scores.constraints, desc: 'Negative rules & limits' },
                  { label: 'Expected Output (Schema)', score: result.scores.expected_output, desc: 'Formatting blueprint' },
                ].map((item) => (
                  <div key={item.label} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">{item.label}</span>
                      <span className="font-mono font-bold text-slate-700 dark:text-slate-300">{item.score}/100</span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-700 ${
                          item.score >= 80
                            ? 'bg-emerald-500'
                            : item.score >= 60
                            ? 'bg-purple-500'
                            : 'bg-rose-500'
                        }`}
                        style={{ width: `${item.score}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Clinical Diagnosis Box: Why original prompt produces poor results */}
          <div className="p-6 md:p-8 rounded-3xl bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/60 shadow-xs">
            <div className="flex items-start gap-3">
              <div className="p-2.5 rounded-xl bg-amber-100 dark:bg-amber-900/60 text-amber-700 dark:text-amber-300 shrink-0 mt-0.5">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div className="space-y-1.5">
                <h3 className="text-base font-bold text-amber-950 dark:text-amber-100">
                  Clinical Diagnosis: Why the Original Prompt May Underperform
                </h3>
                <p className="text-sm text-amber-900/90 dark:text-amber-200/90 leading-relaxed">
                  {result.diagnosis}
                </p>
              </div>
            </div>
          </div>

          {/* Strengths, Weaknesses, Missing Info & Suggestions Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Strengths */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                Key Strengths ({result.strengths.length})
              </h3>
              <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                {result.strengths.map((str, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5 shrink-0" />
                    <span>{str}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Weaknesses */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <XCircle className="w-4 h-4 text-rose-500" />
                Vulnerabilities & Weaknesses ({result.weaknesses.length})
              </h3>
              <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                {result.weaknesses.map((w, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-rose-500 mt-1.5 shrink-0" />
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Missing Information */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                Missing Constraints & Scope ({result.missing_information.length})
              </h3>
              <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                {result.missing_information.map((m, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-500 mt-1.5 shrink-0" />
                    <span>{m}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Actionable Suggestions */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-purple-500" />
                Actionable Optimization Tips ({result.suggestions.length})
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
          </div>

          {/* Improved Prompt Version Card with Copy button */}
          <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-purple-200 dark:border-purple-900/60 shadow-lg space-y-4">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950 text-purple-600 dark:text-purple-400">
                  <Sparkles className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">
                    Engineered High-Performance Prompt
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Production-grade prompt structured with role authority, negative constraints, and output blueprint.
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={handleCopy}
                className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-semibold text-xs shadow-xs transition-all flex items-center gap-1.5"
              >
                {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                <span>{copied ? 'Copied to Clipboard!' : 'Copy Improved Prompt'}</span>
              </button>
            </div>

            <div className="relative">
              <pre className="p-4 md:p-6 rounded-2xl bg-slate-900 text-slate-100 text-xs md:text-sm font-mono overflow-x-auto whitespace-pre-wrap leading-relaxed border border-slate-800">
                {result.improved_prompt}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
