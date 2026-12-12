import React from 'react';

interface ScoreRingProps {
  score: number;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
  showGrade?: boolean;
}

export const ScoreRing: React.FC<ScoreRingProps> = ({
  score,
  size = 'md',
  label,
  showGrade = true,
}) => {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));

  // Determine color theme
  let strokeColor = '#10b981'; // emerald
  let textColor = 'text-emerald-600 dark:text-emerald-400';
  let bgColor = 'bg-emerald-50 dark:bg-emerald-950/40';
  let grade = 'A+';
  let qualityText = 'Excellent';

  if (clamped < 50) {
    strokeColor = '#f43f5e'; // rose-500
    textColor = 'text-rose-600 dark:text-rose-400';
    bgColor = 'bg-rose-50 dark:bg-rose-950/40';
    grade = 'D';
    qualityText = 'Needs Work';
  } else if (clamped < 70) {
    strokeColor = '#f59e0b'; // amber-500
    textColor = 'text-amber-600 dark:text-amber-400';
    bgColor = 'bg-amber-50 dark:bg-amber-950/40';
    grade = 'C';
    qualityText = 'Average';
  } else if (clamped < 85) {
    strokeColor = '#6366f1'; // indigo-500
    textColor = 'text-indigo-600 dark:text-indigo-400';
    bgColor = 'bg-indigo-50 dark:bg-indigo-950/40';
    grade = 'B+';
    qualityText = 'Strong';
  }

  // Dimensions
  const dim = size === 'sm' ? 64 : size === 'lg' ? 128 : 96;
  const strokeWidth = size === 'sm' ? 6 : size === 'lg' ? 10 : 8;
  const radius = (dim - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center text-center">
      <div className="relative inline-flex items-center justify-center" style={{ width: dim, height: dim }}>
        <svg width={dim} height={dim} className="transform -rotate-90">
          <circle
            cx={dim / 2}
            cy={dim / 2}
            r={radius}
            stroke="currentColor"
            strokeWidth={strokeWidth}
            className="text-slate-200 dark:text-slate-800"
            fill="transparent"
          />
          <circle
            cx={dim / 2}
            cy={dim / 2}
            r={radius}
            stroke={strokeColor}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            className="transition-all duration-1000 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`font-bold ${size === 'sm' ? 'text-base' : size === 'lg' ? 'text-3xl' : 'text-2xl'} ${textColor}`}>
            {clamped}
          </span>
          {size !== 'sm' && (
            <span className="text-[10px] uppercase font-semibold tracking-wider text-slate-400">
              / 100
            </span>
          )}
        </div>
      </div>

      {label && <span className="mt-2 text-xs font-medium text-slate-600 dark:text-slate-400">{label}</span>}
      {showGrade && (
        <span className={`mt-1 text-xs px-2 py-0.5 rounded-full font-medium ${bgColor} ${textColor}`}>
          Grade {grade} · {qualityText}
        </span>
      )}
    </div>
  );
};
