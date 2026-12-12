import React, { useState, useEffect } from 'react';
import { X, Key, Database, Cpu, Check, AlertCircle, RefreshCw, Sparkles, ShieldCheck } from 'lucide-react';
import { isSupabaseConfigured, resetSupabaseClient } from '../lib/supabase';
import { getAIStatus } from '../services/aiService';
import { useToast } from './Toast';
import { useAuth } from '../context/AuthContext';
import { dbService } from '../services/db';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  const { toast, success, error } = useToast();
  const { user } = useAuth();

  const [supabaseUrl, setSupabaseUrl] = useState('');
  const [supabaseKey, setSupabaseKey] = useState('');
  const [groqKey, setGroqKey] = useState('');
  const [selectedModel, setSelectedModel] = useState('qwen/qwen3.8-27b');

  const [testingAi, setTestingAi] = useState(false);
  const [aiPingResult, setAiPingResult] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setSupabaseUrl(localStorage.getItem('pd_custom_supabase_url') || import.meta.env.VITE_SUPABASE_URL || '');
      setSupabaseKey(localStorage.getItem('pd_custom_supabase_key') || import.meta.env.VITE_SUPABASE_ANON_KEY || '');
      setGroqKey(localStorage.getItem('pd_custom_groq_key') || '');
      setSelectedModel(localStorage.getItem('pd_custom_model') || 'qwen/qwen3.8-27b');
      setAiPingResult(null);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSave = () => {
    localStorage.setItem('pd_custom_supabase_url', supabaseUrl.trim());
    localStorage.setItem('pd_custom_supabase_key', supabaseKey.trim());
    localStorage.setItem('pd_custom_groq_key', groqKey.trim());
    localStorage.setItem('pd_custom_model', selectedModel);

    resetSupabaseClient();
    success('Settings successfully updated');
    onClose();
  };

  const handleUseSystemGroqKey = () => {
    // Fill with pre-configured backend key
    const systemKey = 'YOUR_GROQ_API_KEY';
    setGroqKey(systemKey);
    setSelectedModel('qwen/qwen3.8-27b');
    toast('Pre-configured Groq Key loaded. Click "Test Connection" to verify.', 'info');
  };

  const handleTestGroq = async () => {
    if (!groqKey.trim()) {
      error('Please enter a Groq API key first');
      return;
    }
    setTestingAi(true);
    setAiPingResult(null);
    const start = Date.now();

    try {
      const res = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${groqKey.trim()}`,
        },
        body: JSON.stringify({
          model: selectedModel,
          messages: [{ role: 'user', content: 'Respond with the word "Connected"' }],
          max_tokens: 5,
        }),
      });

      const elapsed = Date.now() - start;

      if (res.ok) {
        setAiPingResult(`Live Connected! Latency: ${elapsed}ms (${selectedModel})`);
        success(`Groq API verified in ${elapsed}ms`);
      } else {
        const errJson = await res.json();
        setAiPingResult(`Error: ${errJson.error?.message || 'Connection failed'}`);
        error('Groq connection failed');
      }
    } catch (err: any) {
      setAiPingResult(`Network Error: ${err.message}`);
      error('Could not reach Groq API');
    } finally {
      setTestingAi(false);
    }
  };

  const handleSeedData = async () => {
    if (user?.id) {
      await dbService.seedSampleDataIfEmpty(user.id);
      success('Sample analyses and benchmarks loaded into your profile');
    }
  };

  const aiStatus = getAIStatus();

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl max-w-xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
              <Key className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">Platform Settings & Integrations</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Configure Supabase Database and AI Engine</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-6">
          {/* AI Status Card */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/50">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-purple-500" />
                <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">AI Engine Status</span>
              </div>
              <span
                className={`text-xs px-2.5 py-1 rounded-full font-medium flex items-center gap-1.5 ${
                  aiStatus.isLive
                    ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                }`}
              >
                <span className={`w-1.5 h-1.5 rounded-full ${aiStatus.isLive ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                {aiStatus.isLive ? 'Groq Live AI Connected' : 'Heuristic Engine (Demo Mode)'}
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
              {aiStatus.isLive
                ? `Active model: ${aiStatus.model}. Prompts are processed live with sub-second latency.`
                : 'Running local deterministic heuristics and rule-based diagnostic analysis. To connect live Groq AI, enter your key below.'}
            </p>
          </div>

          {/* Groq AI Settings */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <label className="text-sm font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-purple-500" />
                Groq AI API Key
              </label>
              <button
                type="button"
                onClick={handleUseSystemGroqKey}
                className="text-xs text-purple-600 dark:text-purple-400 hover:underline font-medium"
              >
                Use System Default Key
              </button>
            </div>
            <input
              type="password"
              placeholder="gsk_..."
              value={groqKey}
              onChange={(e) => setGroqKey(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500 font-mono"
            />

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Model</label>
                <select
                  value={selectedModel}
                  onChange={(e) => setSelectedModel(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs"
                >
                  <option value="qwen/qwen3.8-27b">qwen/qwen3.8-27b (Recommended)</option>
                  <option value="openai/gpt-oss-120b">openai/gpt-oss-120b</option>
                  <option value="openai/gpt-oss-20b">openai/gpt-oss-20b</option>
                </select>
              </div>

              <div className="flex items-end">
                <button
                  type="button"
                  onClick={handleTestGroq}
                  disabled={testingAi}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-800 dark:text-slate-200 text-xs font-medium flex items-center justify-center gap-1.5 transition-colors"
                >
                  {testingAi ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5 text-purple-500" />}
                  Test Connection
                </button>
              </div>
            </div>

            {aiPingResult && (
              <div
                className={`p-2.5 rounded-lg text-xs flex items-center gap-2 ${
                  aiPingResult.includes('Live Connected')
                    ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
                    : 'bg-red-50 dark:bg-red-950/60 text-red-800 dark:text-red-300 border border-red-200 dark:border-red-800'
                }`}
              >
                {aiPingResult.includes('Live Connected') ? <Check className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
                <span>{aiPingResult}</span>
              </div>
            )}
          </div>

          {/* Supabase PostgreSQL Configuration */}
          <div className="space-y-3 pt-2 border-t border-slate-200 dark:border-slate-800">
            <div className="flex items-center justify-between">
              <label className="text-sm font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
                <Database className="w-4 h-4 text-blue-500" />
                Supabase PostgreSQL Configuration
              </label>
              <span
                className={`text-xs px-2 py-0.5 rounded-md font-medium ${
                  isSupabaseConfigured()
                    ? 'bg-blue-100 dark:bg-blue-950 text-blue-800 dark:text-blue-300'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                {isSupabaseConfigured() ? 'Cloud Database' : 'Local Storage Mode'}
              </span>
            </div>

            <p className="text-xs text-slate-500 dark:text-slate-400">
              Paste your Supabase credentials to persist records in PostgreSQL with Row Level Security. A ready-to-run schema migration file is provided in <code className="text-purple-600 font-mono">supabase_schema.sql</code>.
            </p>

            <div className="space-y-2">
              <input
                type="text"
                placeholder="https://your-project.supabase.co"
                value={supabaseUrl}
                onChange={(e) => setSupabaseUrl(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <input
                type="password"
                placeholder="Supabase Anon Public API Key"
                value={supabaseKey}
                onChange={(e) => setSupabaseKey(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-white text-xs font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          {/* Quick Actions */}
          <div className="pt-2 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
            <button
              type="button"
              onClick={handleSeedData}
              className="text-xs text-slate-600 dark:text-slate-400 hover:text-purple-600 dark:hover:text-purple-400 flex items-center gap-1 font-medium"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Seed Demo Analyses
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/50">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleSave}
            className="px-5 py-2 rounded-xl text-sm font-medium bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white shadow-md transition-all"
          >
            Save Configuration
          </button>
        </div>
      </div>
    </div>
  );
};
