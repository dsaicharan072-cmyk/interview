import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import {
  Users,
  GraduationCap,
  Activity,
  Clock,
  ArrowRight,
  Server,
  Zap,
  AlertTriangle,
  Eye,
} from 'lucide-react';

interface TTSStatus {
  configured_provider: string;
  active_mode: string;
  latency_budget_ms: number;
  last_latency_ms: number;
  model_version: string;
  degradation_count: number;
  last_degradation_reason?: string | null;
  cache?: {
    hits: number;
    misses: number;
    hit_rate_pct: number;
    item_count: number;
  };
  voice_pack_clips_loaded: number;
}

interface DashboardStats {
  pending_faculty: number;
  classrooms: number;
  students: number;
  active_sessions: number;
  completed_today: number;
  tts_status?: TTSStatus;
}

export const AdminDashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const statsData = await apiRequest<DashboardStats>('/admin/dashboard');
      setStats(statsData);
    } catch (err: any) {
      setError(err?.message || 'Failed to load dashboard data.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  return (
    <div className="space-y-8 text-slate-800">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Administrator Overview</h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor system metrics, review pending faculty, and manage academic classrooms.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/admin/observation"
            className="inline-flex items-center gap-2 rounded-2xl border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-700 transition hover:bg-sky-100"
          >
            <Eye className="h-4 w-4 text-sky-600" />
            <span>Observation Portal</span>
          </Link>
          <Link
            to="/admin/health"
            className="inline-flex items-center gap-2 rounded-2xl border border-blue-200 bg-blue-50 px-4 py-2 text-xs font-semibold text-blue-700 transition hover:bg-blue-100"
          >
            <Activity className="h-4 w-4 text-blue-600" />
            <span>System Health</span>
          </Link>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {/* Pending Faculty */}
        <div className="relative overflow-hidden rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Pending Faculty
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-600 border border-amber-200">
              <Clock className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-slate-900">
              {isLoading ? '...' : stats?.pending_faculty ?? 0}
            </span>
            <span className="text-xs text-slate-500">awaiting review</span>
          </div>
          <div className="mt-4">
            <Link
              to="/admin/faculty"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-sky-600 transition hover:text-sky-700"
            >
              Review queue <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>

        {/* Classrooms */}
        <div className="relative overflow-hidden rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Classrooms
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-700 border border-sky-200">
              <GraduationCap className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-slate-900">
              {isLoading ? '...' : stats?.classrooms ?? 0}
            </span>
            <span className="text-xs text-slate-500">active cohorts</span>
          </div>
          <div className="mt-4">
            <Link
              to="/admin/classrooms"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-sky-600 transition hover:text-sky-700"
            >
              Manage cohorts <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>

        {/* Enrolled Students */}
        <div className="relative overflow-hidden rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Enrolled Students
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-200">
              <Users className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-slate-900">
              {isLoading ? '...' : stats?.students ?? 0}
            </span>
            <span className="text-xs text-slate-500">total accounts</span>
          </div>
          <div className="mt-4">
            <span className="text-xs text-slate-500">Via CSV bulk ingestion</span>
          </div>
        </div>

        {/* Active Sessions */}
        <div className="relative overflow-hidden rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Active Interviews
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-50 text-blue-600 border border-blue-200">
              <Activity className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-4 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-slate-900">
              {isLoading ? '...' : stats?.active_sessions ?? 0}
            </span>
            <span className="text-xs text-slate-500">live now</span>
          </div>
          <div className="mt-4">
            <span className="text-xs text-slate-500">
              {stats?.completed_today ?? 0} completed today
            </span>
          </div>
        </div>
      </div>

      {/* Provider & Architecture Status */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* System & Engine Tier */}
        <div className="rounded-2xl border border-sky-100 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-700 border border-sky-100">
              <Server className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">Platform Services Status</h2>
              <p className="text-xs text-slate-500">Zero-cost infrastructure tier</p>
            </div>
          </div>

          <div className="mt-6 space-y-3">
            <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <div className="flex items-center gap-3">
                <span className="flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
                <span className="text-sm font-medium text-slate-800">Database Engine</span>
              </div>
              <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 border border-emerald-200">
                PostgreSQL / SQLite Ready
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <div className="flex items-center gap-3">
                <span className="flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
                <span className="text-sm font-medium text-slate-800">Execution Sandbox</span>
              </div>
              <span className="rounded-md bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-800 border border-sky-200">
                Judge0 Community / Mock Ready
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <div className="flex items-center gap-3">
                <span className={`flex h-2.5 w-2.5 rounded-full ${
                  stats?.tts_status?.active_mode === 'stock_fallback' ? 'bg-amber-500 animate-pulse' :
                  stats?.tts_status?.active_mode === 'text_only' ? 'bg-slate-400' : 'bg-emerald-500'
                }`} />
                <div>
                  <span className="text-sm font-medium text-slate-800">Voice Synthesis (TTS)</span>
                  {stats?.tts_status?.cache && (
                    <p className="text-[10px] text-slate-500">
                      Cache: {stats.tts_status.cache.hit_rate_pct}% hits ({stats.tts_status.voice_pack_clips_loaded} pack clips)
                    </p>
                  )}
                </div>
              </div>
              <span className={`rounded-md px-2 py-0.5 text-xs font-semibold border ${
                stats?.tts_status?.active_mode === 'cloned' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' :
                stats?.tts_status?.active_mode === 'stock_fallback' ? 'bg-amber-50 text-amber-700 border-amber-200' :
                stats?.tts_status?.active_mode === 'text_only' ? 'bg-slate-100 text-slate-600 border-slate-200' :
                'bg-sky-50 text-sky-800 border-sky-200'
              }`}>
                {stats?.tts_status?.active_mode === 'cloned' ? 'Cloned Voice (F5-TTS)' :
                 stats?.tts_status?.active_mode === 'stock_fallback' ? 'Stock Voice Fallback' :
                 stats?.tts_status?.active_mode === 'text_only' ? 'Text-Only Mode' :
                 stats?.tts_status?.active_mode === 'mock' ? 'Mock Voice Engine' :
                 'Cloned Neural / Stock Ready'}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <div className="flex items-center gap-3">
                <span className="flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
                <span className="text-sm font-medium text-slate-800">Speech Recognition (STT)</span>
              </div>
              <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 border border-emerald-200">
                Web Speech API / Groq Whisper Free
              </span>
            </div>
          </div>
        </div>

        {/* Security & Access Summary */}
        <div className="rounded-2xl border border-sky-100 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-700 border border-sky-100">
              <Zap className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">Compliance & Governance</h2>
              <p className="text-xs text-slate-500">Strict SPEC §6 & §16 guarantees</p>
            </div>
          </div>

          <div className="mt-6 space-y-3">
            <div className="rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <p className="text-xs font-semibold text-slate-800">Read-Only Telemetry for Admins</p>
              <p className="mt-1 text-xs text-slate-500">
                Admins have no mutating routes on student scorecards, interview turns, code submissions, or templates.
              </p>
            </div>

            <div className="rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <p className="text-xs font-semibold text-slate-800">Zero Audio Storage Policy</p>
              <p className="mt-1 text-xs text-slate-500">
                Raw audio buffers are discarded immediately after transcription. No audio files are ever written to disk.
              </p>
            </div>

            <div className="rounded-xl border border-sky-100 bg-sky-50/40 p-3.5">
              <p className="text-xs font-semibold text-slate-800">Single Published Attempt Enforcement</p>
              <p className="mt-1 text-xs text-slate-500">
                Database-level partial unique index prevents any student from attempting a published interview template more than once.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
export default AdminDashboard;
