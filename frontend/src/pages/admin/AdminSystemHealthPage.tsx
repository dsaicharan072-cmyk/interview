import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  Activity,
  Server,
  Volume2,
  Mic,
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  Gauge,
  ShieldAlert,
} from 'lucide-react';

interface SystemHealthData {
  read_only: boolean;
  date: string;
  concurrency: {
    active_interviews: number;
    max_concurrent: number;
    utilization_pct: number;
  };
  provider_usage: Array<{
    provider: string;
    kind: string;
    requests: number;
    errors: number;
    rate_limited: number;
  }>;
  services: {
    database: string;
    sandbox: {
      provider: string;
      url: string;
      status: string;
    };
    stt: {
      provider: string;
      model: string;
      status: string;
    };
    tts: {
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
    };
  };
  recent_errors: Array<{
    action: string;
    target: string;
    timestamp: string;
    meta?: any;
  }>;
}

export const AdminSystemHealthPage: React.FC = () => {
  const [data, setData] = useState<SystemHealthData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await apiRequest<SystemHealthData>('/admin/health/system');
      setData(res);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch system health status.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
    // Auto refresh every 15 seconds
    const interval = setInterval(fetchHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="mx-auto max-w-7xl space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm">
        <div className="flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-600 border border-sky-200">
            <Activity className="h-6 w-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-extrabold text-slate-900">System Health & Telemetry</h1>
              <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-[10px] font-bold uppercase text-sky-700 border border-sky-200">
                Read-only
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Real-time monitoring of AI provider limits, active interview concurrency, speech services, and sandbox runner.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={fetchHealth}
          disabled={isLoading}
          className="inline-flex items-center gap-2 rounded-2xl border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-700 transition hover:bg-sky-100 hover:text-sky-800 shadow-sm"
        >
          <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin text-sky-600' : ''}`} />
          <span>Refresh Metrics</span>
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {isLoading && !data ? (
        <div className="flex h-64 items-center justify-center rounded-3xl border border-sky-100 bg-white shadow-sm">
          <RefreshCw className="h-8 w-8 animate-spin text-sky-600" />
        </div>
      ) : data ? (
        <div className="space-y-6">
          {/* Top Metric Cards: Concurrency & Services Overview */}
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {/* Active Interviews Concurrency */}
            <div className="rounded-3xl border border-sky-100 bg-white p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Active Concurrency
                </span>
                <Gauge className="h-5 w-5 text-sky-600" />
              </div>
              <div className="flex items-baseline gap-2">
                <span className="font-mono text-3xl font-extrabold text-slate-900">
                  {data.concurrency.active_interviews}
                </span>
                <span className="text-xs text-slate-500">
                  / {data.concurrency.max_concurrent} limit
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-sky-100">
                <div
                  className="h-full bg-sky-600 transition-all duration-500"
                  style={{ width: `${Math.min(100, data.concurrency.utilization_pct)}%` }}
                />
              </div>
              <p className="text-[11px] text-slate-500">
                {data.concurrency.utilization_pct}% capacity utilized
              </p>
            </div>

            {/* Sandbox Runner */}
            <div className="rounded-3xl border border-sky-100 bg-white p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Execution Sandbox
                </span>
                <Server className="h-5 w-5 text-emerald-600" />
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                <span className="font-bold text-base text-slate-900 capitalize">
                  {data.services.sandbox.status}
                </span>
              </div>
              <p className="font-mono text-xs text-slate-600 truncate" title={data.services.sandbox.url}>
                {data.services.sandbox.provider} ({data.services.sandbox.url})
              </p>
              <p className="text-[11px] text-slate-400">Judge0 code execution cluster</p>
            </div>

            {/* STT Service Status */}
            <div className="rounded-3xl border border-sky-100 bg-white p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  STT Voice Ingestion
                </span>
                <Mic className="h-5 w-5 text-sky-600" />
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                <span className="font-bold text-base text-slate-900 capitalize">
                  {data.services.stt.status}
                </span>
              </div>
              <p className="font-mono text-xs text-slate-600">
                {data.services.stt.provider} • {data.services.stt.model}
              </p>
              <p className="text-[11px] text-slate-400">Zero audio written to disk (in-memory)</p>
            </div>

            {/* TTS Service & Active Mode */}
            <div className="rounded-3xl border border-sky-100 bg-white p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  TTS Voice Output
                </span>
                <Volume2 className="h-5 w-5 text-amber-600" />
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                    data.services.tts.active_mode === 'cloned'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : data.services.tts.active_mode === 'stock'
                      ? 'bg-amber-50 text-amber-700 border border-amber-200'
                      : 'bg-rose-50 text-rose-700 border border-rose-200'
                  }`}
                >
                  Mode: {data.services.tts.active_mode}
                </span>
              </div>
              <p className="text-xs text-slate-600">
                Latency: <span className="font-mono font-bold text-slate-900">{data.services.tts.last_latency_ms} ms</span> (budget: {data.services.tts.latency_budget_ms} ms)
              </p>
              <p className="text-[11px] text-slate-400">
                Degradations: {data.services.tts.degradation_count}
              </p>
            </div>
          </div>

          {/* Today's Provider Usage Table (SPEC §7.1) */}
          <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-slate-900">Daily AI Provider Quotas & Usage</h2>
                <p className="text-xs text-slate-500">
                  Track requests, errors, and rate limits for today ({data.date}).
                </p>
              </div>
              <span className="rounded-lg bg-sky-50 border border-sky-100 px-3 py-1 font-mono text-xs text-sky-700">
                {data.provider_usage.length} Provider tracked
              </span>
            </div>

            {data.provider_usage.length === 0 ? (
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-6 text-center text-xs text-slate-500">
                No provider requests recorded yet today.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-2xl border border-sky-100">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-sky-100 bg-sky-50/60 text-slate-600 uppercase text-[10px] font-bold">
                    <tr>
                      <th className="p-3.5 px-4">Provider</th>
                      <th className="p-3.5 px-4">Service Kind</th>
                      <th className="p-3.5 px-4">Total Requests</th>
                      <th className="p-3.5 px-4">Errors</th>
                      <th className="p-3.5 px-4">Rate Limits Encountered</th>
                      <th className="p-3.5 px-4">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sky-100 bg-white">
                    {data.provider_usage.map((u, i) => (
                      <tr key={i} className="hover:bg-sky-50/50">
                        <td className="p-3.5 px-4 font-mono font-bold text-slate-900 uppercase">
                          {u.provider}
                        </td>
                        <td className="p-3.5 px-4 text-slate-600 uppercase font-semibold text-[11px]">
                          {u.kind}
                        </td>
                        <td className="p-3.5 px-4 font-mono font-bold text-slate-800">
                          {u.requests}
                        </td>
                        <td className="p-3.5 px-4 font-mono">
                          <span
                            className={u.errors > 0 ? 'text-rose-600 font-bold' : 'text-slate-500'}
                          >
                            {u.errors}
                          </span>
                        </td>
                        <td className="p-3.5 px-4 font-mono">
                          <span
                            className={
                              u.rate_limited > 0 ? 'text-amber-600 font-bold' : 'text-slate-500'
                            }
                          >
                            {u.rate_limited}
                          </span>
                        </td>
                        <td className="p-3.5 px-4">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                              u.errors === 0
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-rose-50 text-rose-700 border border-rose-200'
                            }`}
                          >
                            {u.errors === 0 ? 'Operational' : 'Elevated Errors'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* TTS Cache & Subsystem Health */}
          {data.services.tts.cache && (
            <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm space-y-4">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Volume2 className="h-5 w-5 text-sky-600" />
                TTS Audio Cache & Pre-Recorded Voice Pack
              </h2>
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 text-center">
                <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Cache Hits</span>
                  <span className="font-mono text-xl font-bold text-emerald-600">
                    {data.services.tts.cache.hits}
                  </span>
                </div>
                <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Cache Misses</span>
                  <span className="font-mono text-xl font-bold text-slate-700">
                    {data.services.tts.cache.misses}
                  </span>
                </div>
                <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Hit Rate</span>
                  <span className="font-mono text-xl font-bold text-sky-600">
                    {data.services.tts.cache.hit_rate_pct}%
                  </span>
                </div>
                <div className="rounded-2xl border border-sky-100 bg-sky-50/40 p-4">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Clips Loaded</span>
                  <span className="font-mono text-xl font-bold text-slate-900">
                    {data.services.tts.voice_pack_clips_loaded}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Recent Errors Log */}
          <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm space-y-4">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-rose-600" />
              Recent System & Provider Errors
            </h2>

            {data.recent_errors.length === 0 ? (
              <div className="rounded-2xl border border-sky-100 bg-sky-50/30 p-6 text-center text-xs text-slate-500">
                Zero system errors recorded. Clean operations.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-2xl border border-sky-100">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-sky-100 bg-sky-50/60 text-slate-600 uppercase text-[10px] font-bold">
                    <tr>
                      <th className="p-3.5 px-4">Action</th>
                      <th className="p-3.5 px-4">Target</th>
                      <th className="p-3.5 px-4">Timestamp</th>
                      <th className="p-3.5 px-4">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sky-100 bg-white">
                    {data.recent_errors.map((err, i) => (
                      <tr key={i} className="hover:bg-sky-50/50">
                        <td className="p-3.5 px-4 font-mono font-bold text-rose-600">
                          {err.action}
                        </td>
                        <td className="p-3.5 px-4 font-mono text-slate-800">
                          {err.target}
                        </td>
                        <td className="p-3.5 px-4 text-slate-600">
                          {new Date(err.timestamp).toLocaleTimeString()}
                        </td>
                        <td className="p-3.5 px-4 font-mono text-[11px] text-slate-500">
                          {err.meta ? JSON.stringify(err.meta) : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
};
