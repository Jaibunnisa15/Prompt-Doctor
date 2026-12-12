import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Stethoscope,
  Wand2,
  Sparkles,
  GitCompare,
  FileText,
  Briefcase,
  FileEdit,
  MessageSquare,
  BarChart3,
  ShieldAlert,
  ChevronRight,
  PlusCircle,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface SidebarProps {
  className?: string;
  onNavigate?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ className = '', onNavigate }) => {
  const { user, isAdmin } = useAuth();

  const navGroups = [
    {
      group: 'Diagnostic Tools',
      items: [
        { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
        { label: 'Prompt Analyzer', path: '/analyzer', icon: Stethoscope },
        { label: 'Prompt Rewriter', path: '/rewriter', icon: Wand2 },
        { label: 'Prompt Generator', path: '/generator', icon: Sparkles },
        { label: 'Prompt Comparison', path: '/comparison', icon: GitCompare },
      ],
    },
    {
      group: 'Document & Career',
      items: [
        { label: 'Document Analyzer', path: '/document-analyzer', icon: FileText },
        { label: 'Resume Matcher', path: '/resume-analyzer', icon: Briefcase },
        { label: 'Resume Builder', path: '/resume-builder', icon: FileEdit },
      ],
    },
    {
      group: 'Assistant & Metrics',
      items: [
        { label: 'AI Chat Doctor', path: '/chat', icon: MessageSquare },
        { label: 'Analytics Dashboard', path: '/analytics', icon: BarChart3 },
        ...(isAdmin
          ? [{ label: 'Admin Console', path: '/admin', icon: ShieldAlert, badge: 'Staff' }]
          : []),
      ],
    },
  ];

  return (
    <aside
      className={`w-64 shrink-0 flex flex-col justify-between border-r border-slate-200/80 dark:border-slate-800/80 bg-white/70 dark:bg-slate-900/70 backdrop-blur-md p-4 min-h-[calc(100vh-4rem)] ${className}`}
    >
      <div className="space-y-6">
        {/* Quick Diagnostic Action */}
        <div>
          <NavLink
            to="/analyzer"
            onClick={onNavigate}
            className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-medium text-sm shadow-md shadow-purple-500/20 transition-all hover:shadow-lg hover:shadow-purple-500/25"
          >
            <PlusCircle className="w-4 h-4" />
            <span>New Prompt Diagnosis</span>
          </NavLink>
        </div>

        {/* Navigation Sections */}
        <nav className="space-y-5">
          {navGroups.map((grp) => (
            <div key={grp.group} className="space-y-1">
              <span className="px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {grp.group}
              </span>
              <div className="space-y-0.5 pt-1">
                {grp.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        `flex items-center justify-between px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                          isActive
                            ? 'bg-purple-50 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300 font-semibold shadow-xs'
                            : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-slate-200'
                        }`
                      }
                    >
                      <div className="flex items-center gap-3">
                        <Icon className="w-4 h-4 shrink-0" />
                        <span>{item.label}</span>
                      </div>
                      {item.badge && (
                        <span className="text-[10px] px-1.5 py-0.5 font-bold rounded-md bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300">
                          {item.badge}
                        </span>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
      </div>

      {/* User Status Card */}
      {user && (
        <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-xl bg-purple-600 text-white flex items-center justify-center font-bold text-xs shrink-0">
                {user.full_name?.charAt(0) || 'U'}
              </div>
              <div className="overflow-hidden">
                <p className="text-xs font-bold text-slate-900 dark:text-white truncate">{user.full_name}</p>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">{user.email}</p>
              </div>
            </div>
            <NavLink to="/profile" title="View Profile" className="text-slate-400 hover:text-purple-600">
              <ChevronRight className="w-4 h-4" />
            </NavLink>
          </div>
        </div>
      )}
    </aside>
  );
};
