import React, { useState, useEffect } from 'react';
import {
  BarChart3,
  TrendingUp,
  Calendar,
  Filter,
  Activity,
  Layers,
  FileText,
  Briefcase,
  Stethoscope,
  RefreshCw,
  Search,
} from 'lucide-react';
import {
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts';
import { dbService } from '../services/db';
import { useAuth } from '../context/AuthContext';
import { EmptyState } from '../components/EmptyState';
import { useToast } from '../components/Toast';

export default function AnalyticsPage() {
  const { user } = useAuth();
  const { success } = useToast();

  const [dateRange, setDateRange] = useState<'7d' | '30d' | 'all'>('7d');
  const [filterType, setFilterType] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [activities, setActivities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [promptRecords, setPromptRecords] = useState<any[]>([]);
  const [docRecords, setDocRecords] = useState<any[]>([]);
  const [resumeRecords, setResumeRecords] = useState<any[]>([]);

  const loadData = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const allActivities = await dbService.getRecentActivities(user.id, 50);
      setActivities(allActivities);

      const prompts = await dbService.getPromptAnalyses(user.id);
      const docs = await dbService.getDocumentAnalyses(user.id);
      const resumes = await dbService.getResumeAnalyses(user.id);

      setPromptRecords(prompts);
      setDocRecords(docs);
      setResumeRecords(resumes);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  const handleSeed = async () => {
    if (!user) return;
    await dbService.seedSampleDataIfEmpty(user.id);
    await loadData();
    success('Sample analytics records generated');
  };

  // Filter activities
  const filteredActivities = activities.filter((act) => {
    const matchesType = filterType === 'all' || act.type.toLowerCase().includes(filterType.toLowerCase());
    const matchesSearch =
      act.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      act.snippet.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesType && matchesSearch;
  });

  // Trend data for prompt scores
  const scoreTrendData = promptRecords.slice(0, 10).reverse().map((p, idx) => ({
    name: `#${idx + 1}`,
    score: p.overall_score,
    clarity: p.scores.clarity,
    specificity: p.scores.specificity,
  }));

  // Fallback trend if empty
  const displayScoreTrend = scoreTrendData.length > 0
    ? scoreTrendData
    : [
        { name: 'Run 1', score: 65, clarity: 70, specificity: 60 },
        { name: 'Run 2', score: 72, clarity: 75, specificity: 70 },
        { name: 'Run 3', score: 81, clarity: 85, specificity: 78 },
        { name: 'Run 4', score: 88, clarity: 90, specificity: 86 },
        { name: 'Run 5', score: 92, clarity: 95, specificity: 90 },
      ];

  const distribution = [
    { name: 'Prompt Diagnostics', value: Math.max(promptRecords.length, 1), color: '#8b5cf6' },
    { name: 'Document Summaries', value: Math.max(docRecords.length, 1), color: '#3b82f6' },
    { name: 'Resume Match Reports', value: Math.max(resumeRecords.length, 1), color: '#10b981' },
  ];

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <BarChart3 className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            Telemetry & Quality Analytics
          </span>
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              Analytics Dashboard
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
              Track prompt quality progressions, document taxonomy metrics, and historical keyword coverage across your analyses.
            </p>
          </div>

          {/* Date range filter pills */}
          <div className="flex rounded-xl p-1 bg-slate-100 dark:bg-slate-800/80 w-fit">
            {(['7d', '30d', 'all'] as const).map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setDateRange(r)}
                className={`px-3 py-1.5 text-xs font-bold rounded-lg transition-all ${
                  dateRange === r
                    ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-xs'
                    : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                {r === '7d' ? 'Last 7 Days' : r === '30d' ? 'Last 30 Days' : 'All Time'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 3 Metric Summary Banner */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Prompt Analyses Stored
            </span>
            <Stethoscope className="w-4 h-4 text-purple-500" />
          </div>
          <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
            {promptRecords.length}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            5-pillar diagnostic evaluations
          </span>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Documents Ingested
            </span>
            <FileText className="w-4 h-4 text-blue-500" />
          </div>
          <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
            {docRecords.length}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            TXT, PDF, and DOCX extractions
          </span>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
              ATS Matches Completed
            </span>
            <Briefcase className="w-4 h-4 text-emerald-500" />
          </div>
          <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
            {resumeRecords.length}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            Keyword coverage benchmarks
          </span>
        </div>
      </div>

      {/* 2 Analytical Visualizations Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Score Progression Trend Line Chart */}
        <div className="lg:col-span-2 p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-purple-500" />
                Prompt Score Quality Trends
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Progression of overall, clarity, and specificity scores across analyses
              </p>
            </div>
            {promptRecords.length === 0 && (
              <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300">
                Sample Trend Preview
              </span>
            )}
          </div>

          <div className="h-64 w-full pt-4">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={displayScoreTrend} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px',
                  }}
                />
                <Legend
                  verticalAlign="top"
                  height={36}
                  formatter={(v) => <span className="text-xs font-medium text-slate-600 dark:text-slate-300">{v}</span>}
                />
                <Line type="monotone" dataKey="score" name="Overall Score" stroke="#8b5cf6" strokeWidth={3} dot={{ r: 4 }} />
                <Line type="monotone" dataKey="clarity" name="Clarity" stroke="#3b82f6" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 3 }} />
                <Line type="monotone" dataKey="specificity" name="Specificity" stroke="#10b981" strokeWidth={2} strokeDasharray="2 2" dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pipeline Distribution Donut Chart */}
        <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-500" />
              Analysis Breakdown
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Distribution of operations across pipelines
            </p>

            <div className="h-56 w-full pt-4">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distribution}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {distribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      borderRadius: '8px',
                      color: '#fff',
                      fontSize: '12px',
                    }}
                  />
                  <Legend
                    verticalAlign="bottom"
                    iconType="circle"
                    formatter={(val) => <span className="text-xs text-slate-600 dark:text-slate-400">{val}</span>}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 text-center">
            <button
              type="button"
              onClick={handleSeed}
              className="text-xs text-purple-600 dark:text-purple-400 hover:underline font-semibold flex items-center justify-center gap-1 mx-auto"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Load Sample Telemetry Data
            </button>
          </div>
        </div>
      </div>

      {/* Detailed Activity Table with Search & Filter */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              Historical Activity Log
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Query and filter all stored analyses in your account
            </p>
          </div>

          {/* Search & Filter Controls */}
          <div className="flex items-center gap-3 flex-wrap">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search records..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8 pr-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs font-medium"
            >
              <option value="all">All Pipelines</option>
              <option value="prompt">Prompt Analyses</option>
              <option value="document">Document Analyses</option>
              <option value="resume">Resume Matches</option>
            </select>
          </div>
        </div>

        {filteredActivities.length === 0 ? (
          <EmptyState
            title="No records matching filter"
            description="Clear your filter criteria or execute an analysis to log new activity records."
            actionLabel="Reset Filter"
            onAction={() => {
              setFilterType('all');
              setSearchQuery('');
            }}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-semibold uppercase text-slate-400 tracking-wider">
                  <th className="pb-3 pl-2">Title</th>
                  <th className="pb-3 px-4">Pipeline</th>
                  <th className="pb-3 px-4">Quality Score</th>
                  <th className="pb-3 px-4">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                {filteredActivities.map((act) => (
                  <tr key={act.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 pl-2">
                      <p className="font-semibold text-slate-900 dark:text-white truncate max-w-sm">{act.title}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400 truncate max-w-md">{act.snippet}</p>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                        {act.type}
                      </span>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span
                        className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                          act.score >= 80
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                            : act.score >= 60
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                            : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                        }`}
                      >
                        {act.score}/100
                      </span>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap text-xs text-slate-500 dark:text-slate-400">
                      {new Date(act.date).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
