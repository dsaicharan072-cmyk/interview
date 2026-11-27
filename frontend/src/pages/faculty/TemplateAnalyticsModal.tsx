import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  X,
  BarChart3,
  Users,
  CheckCircle2,
  TrendingDown,
  ShieldAlert,
  Search,
  RefreshCw,
  Award,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';

interface StudentResultItem {
  student_id: string;
  student_name: string;
  student_usn: string;
  photo_path?: string;
  status: string;
  session_id?: string;
  overall_score?: number;
  recommendation?: string;
  scores?: Record<string, number>;
  integrity_flags: number;
  integrity_breakdown: Record<string, number>;
  completed_at?: string;
}

interface TemplateAnalyticsData {
  template: {
    id: string;
    title: string;
    domain: string;
    difficulty: string;
    status: string;
    version: number;
  };
  total_enrolled: number;
  completed_count: number;
  in_progress_count: number;
  not_started_count: number;
  completion_rate: number;
  average_score?: number;
  dimension_averages: Record<string, number>;
  weakest_topics: Array<{ topic: string; average_score: number; struggle_rate: string }>;
  integrity_flag_summary: Record<string, number>;
  results: StudentResultItem[];
}

interface TemplateAnalyticsModalProps {
  templateId: string;
  onClose: () => void;
}

export const TemplateAnalyticsModal: React.FC<TemplateAnalyticsModalProps> = ({
  templateId,
  onClose,
}) => {
  const [data, setData] = useState<TemplateAnalyticsData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  const fetchAnalytics = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await apiRequest<TemplateAnalyticsData>(`/faculty/templates/${templateId}/analytics`);
      setData(res);
    } catch (err: any) {
      setError(err?.message || 'Failed to load template analytics.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, [templateId]);

  const filteredResults = (data?.results || []).filter(
    (r) =>
      r.student_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.student_usn.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const dimensionChartData = data?.dimension_averages
    ? Object.entries(data.dimension_averages).map(([dim, val]) => ({
        dimension: dim.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
        score: val,
      }))
    : [];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm overflow-y-auto">
      <div className="my-8 w-full max-w-5xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl text-slate-800">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-sky-100 bg-sky-50/60 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
              <BarChart3 className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-800 border border-sky-200">
                  Cohort Results & Analytics
                </span>
                <span className="text-xs text-slate-500">
                  {data?.template.domain.toUpperCase()} • v{data?.template.version}
                </span>
              </div>
              <h2 className="text-lg font-bold text-slate-900">
                {data ? data.template.title : 'Assessment Performance'}
              </h2>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-sky-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="max-h-[80vh] overflow-y-auto p-6 space-y-6">
          {isLoading ? (
            <div className="flex h-64 items-center justify-center">
              <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
            </div>
          ) : error || !data ? (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700">
              {error || 'Analytics not available.'}
            </div>
          ) : (
            <>
              {/* Summary Metric Cards */}
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500">Total Enrolled</span>
                    <Users className="h-4 w-4 text-slate-400" />
                  </div>
                  <p className="mt-2 text-2xl font-extrabold text-slate-900">{data.total_enrolled}</p>
                  <p className="text-[11px] text-slate-400">Students in cohort</p>
                </div>

                <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500">Completed</span>
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  </div>
                  <p className="mt-2 text-2xl font-extrabold text-emerald-600">
                    {data.completed_count}
                  </p>
                  <p className="text-[11px] text-slate-400">{data.completion_rate}% completion</p>
                </div>

                <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500">Class Average</span>
                    <Award className="h-4 w-4 text-sky-600" />
                  </div>
                  <p className="mt-2 text-2xl font-extrabold text-slate-900">
                    {data.average_score !== null && data.average_score !== undefined
                      ? `${data.average_score} / 10`
                      : 'N/A'}
                  </p>
                  <p className="text-[11px] text-slate-400">Across completed attempts</p>
                </div>

                <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500">Total Proctoring Flags</span>
                    <ShieldAlert
                      className={`h-4 w-4 ${
                        Object.keys(data.integrity_flag_summary).length > 0
                          ? 'text-amber-600'
                          : 'text-slate-400'
                      }`}
                    />
                  </div>
                  <p className="mt-2 text-2xl font-extrabold text-slate-900">
                    {Object.values(data.integrity_flag_summary).reduce((a, b) => a + b, 0)}
                  </p>
                  <p className="text-[11px] text-slate-400">Tab switches & blur events</p>
                </div>
              </div>

              {/* Charts & Weakest Topics Row */}
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                {/* Dimension Averages BarChart */}
                <div className="rounded-2xl border border-sky-100 bg-white p-5 shadow-sm">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-1">
                    Class Dimension Averages (0-10 Scale)
                  </h4>
                  <p className="text-[11px] text-slate-500 mb-4">
                    Performance breakdown across core competency rubrics
                  </p>

                  <div className="h-56 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={dimensionChartData} margin={{ top: 10, right: 10, left: -20, bottom: 25 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis
                          dataKey="dimension"
                          stroke="#64748b"
                          fontSize={10}
                          interval={0}
                          angle={-15}
                          textAnchor="end"
                        />
                        <YAxis stroke="#64748b" fontSize={10} domain={[0, 10]} />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#ffffff',
                            borderColor: '#e2e8f0',
                            borderRadius: '0.75rem',
                            fontSize: '11px',
                            boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                          }}
                        />
                        <Bar dataKey="score" name="Cohort Average" radius={[6, 6, 0, 0]}>
                          {dimensionChartData.map((entry, index) => (
                            <Cell
                              key={`cell-${index}`}
                              fill={entry.score >= 8.0 ? '#10b981' : entry.score >= 6.5 ? '#0284c7' : '#f59e0b'}
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Weakest Topics Callout */}
                <div className="rounded-2xl border border-amber-200 bg-amber-50/30 p-5 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-800 mb-1">
                      <TrendingDown className="h-4 w-4 text-amber-600" />
                      Identified Knowledge Gaps (Weakest Topics)
                    </div>
                    <p className="text-[11px] text-slate-500 mb-4">
                      Topics where students experienced the highest rate of hints or low scores
                    </p>

                    <div className="space-y-3">
                      {data.weakest_topics.map((item, idx) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between rounded-xl border border-amber-200/60 bg-white p-3 shadow-sm"
                        >
                          <div>
                            <p className="text-xs font-bold text-slate-900 capitalize">{item.topic}</p>
                            <p className="text-[10px] text-slate-500">
                              Estimated Cohort Mastery: {item.average_score} / 10
                            </p>
                          </div>
                          <span className="rounded-md bg-amber-50 px-2 py-1 text-[11px] font-bold text-amber-700 border border-amber-200">
                            {item.struggle_rate} struggle rate
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <p className="text-[11px] text-slate-500 border-t border-amber-200/60 pt-3 mt-4">
                    💡 Faculty recommendation: Review these concepts in upcoming lecture problem-solving sessions.
                  </p>
                </div>
              </div>

              {/* Roster Results Table */}
              <div className="space-y-3">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                    Student Assessment Results ({filteredResults.length} / {data.total_enrolled})
                  </h4>

                  {/* Search Bar */}
                  <div className="relative w-full sm:w-64">
                    <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
                    <input
                      type="text"
                      placeholder="Search student or USN..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="w-full rounded-xl border border-sky-200 bg-white pl-8 pr-3 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="overflow-hidden rounded-2xl border border-sky-100 bg-white shadow-sm">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-sky-100 bg-sky-50 text-slate-700 font-semibold">
                      <tr>
                        <th className="p-3.5">Student</th>
                        <th className="p-3.5">USN</th>
                        <th className="p-3.5">Attempt Status</th>
                        <th className="p-3.5">Score</th>
                        <th className="p-3.5">Recommendation</th>
                        <th className="p-3.5">Proctoring Flags</th>
                        <th className="p-3.5">Completed Date</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-sky-100">
                      {filteredResults.map((r) => (
                        <tr key={r.student_id} className="hover:bg-sky-50/40">
                          <td className="p-3.5 font-bold text-slate-900">{r.student_name}</td>
                          <td className="p-3.5 font-mono text-sky-700 font-semibold">{r.student_usn}</td>
                          <td className="p-3.5">
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                r.status === 'completed'
                                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                  : r.status === 'in_progress'
                                  ? 'bg-amber-50 text-amber-700 border border-amber-200'
                                  : 'bg-slate-100 text-slate-600 border border-slate-200'
                              }`}
                            >
                              {r.status.replace('_', ' ')}
                            </span>
                          </td>
                          <td className="p-3.5 font-mono font-bold text-slate-900">
                            {r.overall_score !== null && r.overall_score !== undefined
                              ? `${r.overall_score} / 10`
                              : '—'}
                          </td>
                          <td className="p-3.5">
                            {r.recommendation ? (
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                                  r.recommendation === 'Strong'
                                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                    : r.recommendation === 'Good'
                                    ? 'bg-sky-50 text-sky-700 border border-sky-200'
                                    : 'bg-amber-50 text-amber-700 border border-amber-200'
                                }`}
                              >
                                {r.recommendation}
                              </span>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                          <td className="p-3.5">
                            {r.integrity_flags > 0 ? (
                              <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                                <ShieldAlert className="h-3.5 w-3.5 text-amber-500" />
                                {r.integrity_flags} flags
                              </span>
                            ) : (
                              <span className="text-slate-400">None</span>
                            )}
                          </td>
                          <td className="p-3.5 text-slate-500">
                            {r.completed_at
                              ? new Date(r.completed_at).toLocaleDateString()
                              : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end border-t border-sky-100 bg-sky-50/60 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            Close Analytics
          </button>
        </div>
      </div>
    </div>
  );
};
export default TemplateAnalyticsModal;
