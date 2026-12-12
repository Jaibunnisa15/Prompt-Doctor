import React, { useState } from 'react';
import { Sparkles, Cpu, Settings, X, CheckCircle2 } from 'lucide-react';
import { getAIStatus } from '../services/aiService';
import { isSupabaseConfigured } from '../lib/supabase';
import { SettingsModal } from './SettingsModal';

export const StatusBanner: React.FC = () => {
  const [dismissed, setDismissed] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  const aiStatus = getAIStatus();
  const hasSupabase = isSupabaseConfigured();

  if (dismissed) return null;

  return (
    <>
      <div
        className={`w-full py-2 px-4 border-b text-xs transition-colors flex items-center justify-between ${
          aiStatus.isLive
            ? 'bg-emerald-50/80 dark:bg-emerald-950/40 border-emerald-200/80 dark:border-emerald-900/60 text-emerald-900 dark:text-emerald-200'
            : 'bg-gradient-to-r from-amber-50 via-purple-50 to-indigo-50 dark:from-amber-950/30 dark:via-purple-950/30 dark:to-indigo-950/30 border-amber-200/60 dark:border-purple-900/40 text-slate-800 dark:text-slate-200'
        }`}
      >
        <div className="flex items-center gap-2 overflow-hidden mx-auto max-w-7xl w-full">
          {aiStatus.isLive ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
          ) : (
            <Cpu className="w-4 h-4 text-purple-600 dark:text-purple-400 shrink-0 animate-pulse" />
          )}

          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-semibold">
              {aiStatus.isLive ? '🟢 Live AI Mode Connected:' : '⚡ Interactive Demo Mode Active:'}
            </span>
            <span className="text-slate-600 dark:text-slate-300">
              {aiStatus.isLive
                ? `Running live inference via Groq (${aiStatus.model}).`
                : 'Using local prompt diagnostic heuristics and sample responses.'}
            </span>
            <span className="text-slate-400 dark:text-slate-500">|</span>
            <span className="text-slate-600 dark:text-slate-300">
              Database: <strong className="font-medium">{hasSupabase ? 'Supabase PostgreSQL' : 'Local Storage Engine'}</strong>
            </span>
          </div>

          <div className="flex items-center gap-3 shrink-0 ml-auto">
            <button
              onClick={() => setIsSettingsOpen(true)}
              className="font-medium underline hover:text-purple-600 dark:hover:text-purple-400 flex items-center gap-1"
            >
              <Settings className="w-3.5 h-3.5" />
              Configure
            </button>
            <button
              onClick={() => setDismissed(true)}
              className="p-1 rounded-md opacity-60 hover:opacity-100"
              title="Dismiss banner"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      <SettingsModal isOpen={isSettingsOpen} onClose={() => setIsSettingsOpen(false)} />
    </>
  );
};
