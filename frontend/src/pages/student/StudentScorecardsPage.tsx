import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  Award,
  Calendar,
  ChevronRight,
  AlertCircle,
} from 'lucide-react';
import { ScorecardView, type ScorecardData } from '../../components/scorecard/ScorecardView';

interface ScorecardListItem {
  id: string;
  session_id: string;
  mode: string;
  template_title?: string;
  domain: string;
  overall_score?: number;
  overall_recommendation?: string;
  scores: Record<string, number>;
  summary: any;
  generated_at?: string;
}

export const StudentScorecardsPage: React.FC = () => {
  const [scorecards, setScorecards] = useState<ScorecardListItem[]>([]);
  const [filterMode, setFilterMode] = useState<'all' | 'published' | 'practice'>('all');
  const [selectedScorecard, setSelectedScorecard] = useState<ScorecardData | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchScorecards = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await apiRequest<ScorecardListItem[]>('/students/me/scorecards');
      setScorecards(res || []);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch scorecards.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchScorecards();
  }, []);

  const handleSelectScorecard = async (scId: string) => {
    setLoadingDetail(true);
    setError(null);
    try {
      const detail = await apiRequest<ScorecardData>(`/students/scorecards/${scId}`);
      setSelectedScorecard(detail);
    } catch (err: any) {
      setError(err?.message || 'Failed to load scorecard details.');
    } finally {
      setLoadingDetail(false);
    }
  };

  const filtered = scorecards.filter((sc) => {
    if (filterMode === 'all') return true;
    return sc.mode === filterMode;
  });

  if (selectedScorecard) {
    return (
      <ScorecardView
        scorecard={selectedScorecard}
        onBack={() => setSelectedScorecard(null)}
      />
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="rounded-3xl border border-sky-100 bg-white p-8 shadow-md shadow-sky-500/5">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700 border border-emerald-200">
              <Award className="h-5 w-5" />
            </div>
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700">
                Performance & Analytics
              </span>
              <h1 className="text-2xl font-extrabold text-slate-900">Scorecard History</h1>
            </div>
          </div>

          {/* Filter Pills */}
          <div className="flex rounded-2xl border border-sky-100 bg-sky-50/60 p-1">
            {(['all', 'published', 'practice'] as const).map((mode) => (
              <button
                key={mode}
                onClick={() => setFilterMode(mode)}
                className={`rounded-xl px-4 py-1.5 text-xs font-semibold capitalize transition ${
                  filterMode === mode
                    ? 'bg-sky-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {mode === 'all' ? 'All Scorecards' : `${mode} Mode`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {isLoading || loadingDetail ? (
        <div className="flex h-48 items-center justify-center rounded-3xl border border-sky-100 bg-white shadow-sm">
          <div className="flex flex-col items-center gap-3">
            <div className="h-7 w-7 animate-spin rounded-full border-2 border-sky-600 border-t-transparent" />
            <span className="text-xs text-slate-500">
              {loadingDetail ? 'Loading scorecard...' : 'Fetching your performance records...'}
            </span>
          </div>
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-3xl border border-sky-100 bg-white p-8 text-center text-slate-500 text-sm shadow-sm">
          No scorecards found under '{filterMode}' mode.
        </div>
      ) : (
        <div className="space-y-4">
          {filtered.map((sc) => {
            const rec = sc.overall_recommendation || 'Evaluated';
            const isStrong = rec === 'Strong';
            const isGood = rec === 'Good';

            return (
              <div
                key={sc.id}
                onClick={() => handleSelectScorecard(sc.id)}
                className="group cursor-pointer overflow-hidden rounded-3xl border border-sky-100 bg-white p-6 shadow-sm transition hover:border-sky-300 hover:shadow-md"
              >
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                          sc.mode === 'published'
                            ? 'bg-amber-50 text-amber-700 border border-amber-200'
                            : 'bg-sky-50 text-sky-700 border border-sky-200'
                        }`}
                      >
                        {sc.mode}
                      </span>
                      <span className="rounded bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold uppercase text-slate-700 border border-slate-200">
                        {sc.domain}
                      </span>
                      {sc.generated_at && (
                        <span className="text-[11px] text-slate-500 flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {new Date(sc.generated_at).toLocaleDateString()}
                        </span>
                      )}
                    </div>
                    <h3 className="text-base font-bold text-slate-900 group-hover:text-sky-600 transition">
                      {sc.template_title || `${sc.domain.toUpperCase()} Practice Session`}
                    </h3>
                  </div>

                  <div className="flex items-center gap-5">
                    <div className="text-right">
                      <span
                        className={`inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider mb-1 ${
                          isStrong
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : isGood
                            ? 'bg-sky-50 text-sky-700 border border-sky-200'
                            : 'bg-amber-50 text-amber-700 border border-amber-200'
                        }`}
                      >
                        {rec}
                      </span>
                      <div className="font-mono text-base font-extrabold text-slate-900">
                        {sc.overall_score !== undefined ? `${sc.overall_score} / 10` : '—'}
                      </div>
                    </div>

                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 transition group-hover:bg-sky-600 group-hover:text-white">
                      <ChevronRight className="h-4 w-4" />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
export default StudentScorecardsPage;
