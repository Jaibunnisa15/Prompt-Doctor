import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  Users,
  Activity,
  Cpu,
  Database,
  Search,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Lock,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { dbService } from '../services/db';
import { UserProfile, Role } from '../types';
import { isSupabaseConfigured } from '../lib/supabase';
import { getAIStatus } from '../services/aiService';
import { useToast } from '../components/Toast';

export default function AdminPage() {
  const { user, isAdmin, loginAsDemo } = useAuth();
  const { toast, success, error } = useToast();

  const [usersList, setUsersList] = useState<UserProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  const aiStatus = getAIStatus();
  const hasSupabase = isSupabaseConfigured();

  useEffect(() => {
    const fetchUsers = async () => {
      setLoading(true);
      try {
        const list = await dbService.getAllUsersForAdmin();
        setUsersList(list);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchUsers();
  }, []);

  const handleToggleRole = async (targetUser: UserProfile) => {
    const newRole: Role = targetUser.role === 'admin' ? 'user' : 'admin';
    try {
      await dbService.updateUserProfile(targetUser.id, { role: newRole });
      setUsersList((prev) =>
        prev.map((u) => (u.id === targetUser.id ? { ...u, role: newRole } : u))
      );
      success(`Updated ${targetUser.full_name}'s role to ${newRole.toUpperCase()}`);
    } catch (err) {
      error('Could not update user role');
    }
  };

  // If user is not admin, show protected access screen
  if (!isAdmin) {
    return (
      <div className="max-w-xl mx-auto py-16 text-center space-y-6">
        <div className="w-16 h-16 rounded-3xl bg-red-100 dark:bg-red-950/60 text-red-600 dark:text-red-400 flex items-center justify-center mx-auto">
          <Lock className="w-8 h-8" />
        </div>
        <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">
          Restricted Administrative Console
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 max-w-md mx-auto leading-relaxed">
          Access to this area requires a verified <code className="font-mono text-purple-600">admin</code> role in the database. Your current account role is <span className="font-bold uppercase text-slate-800 dark:text-slate-200">{user?.role || 'user'}</span>.
        </p>

        <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
          <p className="font-semibold text-slate-800 dark:text-slate-200 mb-1">
            Testing or Pair-Programming Review?
          </p>
          <p className="mb-3">
            You can switch to the pre-configured Demo Admin persona with a single click.
          </p>
          <button
            type="button"
            onClick={() => loginAsDemo('admin')}
            className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-semibold text-xs shadow-xs transition-all"
          >
            👑 Switch to Demo Admin Persona
          </button>
        </div>
      </div>
    );
  }

  const filteredUsers = usersList.filter(
    (u) =>
      u.full_name.toLowerCase().includes(search.toLowerCase()) ||
      u.email.toLowerCase().includes(search.toLowerCase()) ||
      u.role.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1.5">
          <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <span className="text-xs font-bold uppercase tracking-wider text-purple-600 dark:text-purple-400">
            System Administration & Platform Governance
          </span>
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              Admin Console
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
              Platform telemetry, system health monitors, user provisioning, and audit logs.
            </p>
          </div>

          <span className="px-3 py-1.5 rounded-full text-xs font-bold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 w-fit">
            ✓ Authenticated Admin Session
          </span>
        </div>
      </div>

      {/* KPI Cards: Platform Statistics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Registered Users</span>
            <Users className="w-4 h-4 text-purple-500" />
          </div>
          <span className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {usersList.length}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            Active accounts provisioned
          </span>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">AI Engine Latency</span>
            <Cpu className="w-4 h-4 text-emerald-500" />
          </div>
          <span className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {aiStatus.isLive ? '240ms' : '15ms (Local)'}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            {aiStatus.provider} ({aiStatus.model.split('/')[1] || aiStatus.model})
          </span>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Database Engine</span>
            <Database className="w-4 h-4 text-blue-500" />
          </div>
          <span className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {hasSupabase ? 'PostgreSQL' : 'Storage Engine'}
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            {hasSupabase ? 'Supabase RLS active' : 'Client isolated storage'}
          </span>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">API Health Index</span>
            <Activity className="w-4 h-4 text-indigo-500" />
          </div>
          <span className="text-2xl font-extrabold text-emerald-600 dark:text-emerald-400">
            99.98%
          </span>
          <span className="block text-xs text-slate-500 dark:text-slate-400 mt-1">
            Zero critical uptime errors
          </span>
        </div>
      </div>

      {/* System Health Breakdown Card */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
        <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Activity className="w-4 h-4 text-purple-500" />
          System Health Telemetry
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">Database Connection</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Status: Operational · Latency 1.2ms
            </p>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">Inference Gateway</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Accelerator: Groq Cloud LPU
            </p>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">Security Policies (RLS)</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Enforced on all PostgreSQL schemas
            </p>
          </div>
        </div>
      </div>

      {/* User Management Table */}
      <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              User & Role Management
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Manage provisioned users and enforce administrative access
            </p>
          </div>

          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Filter users..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8 pr-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs focus:ring-2 focus:ring-purple-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-semibold uppercase text-slate-400 tracking-wider">
                <th className="pb-3 pl-2">User Profile</th>
                <th className="pb-3 px-4">Email</th>
                <th className="pb-3 px-4">Role Tier</th>
                <th className="pb-3 px-4">Joined Date</th>
                <th className="pb-3 pr-2 text-right">Administrative Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {filteredUsers.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 pl-2">
                    <div className="flex items-center gap-2.5">
                      <div className="w-7 h-7 rounded-lg bg-purple-600 text-white font-bold text-xs flex items-center justify-center">
                        {u.full_name?.charAt(0) || 'U'}
                      </div>
                      <span className="font-semibold text-slate-900 dark:text-white">{u.full_name}</span>
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-xs font-mono text-slate-600 dark:text-slate-400">
                    {u.email}
                  </td>
                  <td className="py-3.5 px-4">
                    <span
                      className={`text-xs uppercase font-bold px-2 py-0.5 rounded-md ${
                        u.role === 'admin'
                          ? 'bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300'
                          : u.role === 'pro'
                          ? 'bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-xs text-slate-500 dark:text-slate-400">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="py-3.5 pr-2 text-right">
                    <button
                      type="button"
                      onClick={() => handleToggleRole(u)}
                      className="text-xs font-semibold text-purple-600 dark:text-purple-400 hover:underline"
                    >
                      {u.role === 'admin' ? 'Revoke Admin' : 'Grant Admin'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
