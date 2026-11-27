import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  X,
  User as UserIcon,
  Sparkles,
  ShieldAlert,
  Award,
  RefreshCw,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { ScorecardView, type ScorecardData } from '../../components/scorecard/ScorecardView';

interface ScoreTrendItem {
  date: string;
  mode: string;
  session_id: string;
  problem_solving?: number;
  code_quality?: number;
  communication?: number;
  concept_knowledge?: number;
  complexity_awareness?: number;
}

interface ScorecardDetail {
  overall_recommendation: string;
  scores: Record<string, number>;
  summary: {
    strengths?: string[];
    improvement_areas?: string[];
    study_suggestions?: string[];
  };
  integrity_summary?: any;
  generated_at?: string;
}

interface SessionHistoryItem {
  session_id: string;
  mode: string;
  status: string;
  domain: string;
  created_at: string;
  ended_at?: string;
  scorecard?: ScorecardDetail | null;
}

interface StudentProfileData {
  id: string;
  name: string;
  usn: string;
  email?: string;
  year?: number;
  photo_path?: string;
  classroom: {
    id: string;
    name: string;
    year: number;
    section?: string;
  };
  stats: {
    practice_sessions_count: number;
    published_sessions_count: number;
    total_integrity_flags: number;
    integrity_breakdown: Record<string, number>;
  };
  score_trends: ScoreTrendItem[];
  history: SessionHistoryItem[];
}

interface StudentProfileModalProps {
  studentId: string;
  onClose: () => void;
}

export const StudentProfileModal: React.FC<StudentProfileModalProps> = ({
  studentId,
  onClose,
}) => {
  const [data, setData] = useState<StudentProfileData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedSessionId, setExpandedSessionId] = useState<string | null>(null);
  const [viewingFullScorecard, setViewingFullScorecard] = useState<ScorecardData | null>(null);
  const [loadingScorecardId, setLoadingScorecardId] = useState<string | null>(null);

  const handleOpenFullScorecard = async (sessionId: string) => {
    setLoadingScorecardId(sessionId);
    try {
      const res = await apiRequest<ScorecardData>(`/interviews/${sessionId}/scorecard`);
      setViewingFullScorecard(res);
    } catch (err: any) {
      alert(err?.message || 'Failed to load full scorecard.');
    } finally {
      setLoadingScorecardId(null);
    }
  };

  useEffect(() => {
    const fetchProfile = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const res = await apiRequest<StudentProfileData>(`/faculty/students/${studentId}/profile`);
        setData(res);
      } catch (err: any) {
        setError(err?.message || 'Failed to load student profile.');
      } finally {
        setIsLoading(false);
      }
    };
    fetchProfile();
  }, [studentId]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm overflow-y-auto">
      <div className="my-8 w-full max-w-4xl overflow-hidden rounded-3xl border border-sky-100 bg-white shadow-2xl text-slate-800">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-sky-100 bg-sky-50/60 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
              <UserIcon className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Student Progress Profile</h2>
              <p className="text-xs text-slate-500">Classroom Performance & Telemetry</p>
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
        {viewingFullScorecard ? (
          <div className="max-h-[80vh] overflow-y-auto p-6">
            <ScorecardView
              scorecard={viewingFullScorecard}
              onBack={() => setViewingFullScorecard(null)}
            />
          </div>
        ) : (
          <div className="max-h-[80vh] overflow-y-auto p-6 space-y-6">
            {isLoading ? (
              <div className="flex h-64 items-center justify-center">
                <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
              </div>
            ) : error || !data ? (
              <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700">
                {error || 'Student not found.'}
              </div>
            ) : (
              <>
                {/* Profile Top Card */}
                <div className="flex flex-col gap-5 sm:flex-row sm:items-center justify-between rounded-2xl border border-sky-100 bg-sky-50/40 p-5">
                  <div className="flex items-center gap-4">
                    {data.photo_path ? (
                      <img
                        src={`/api/v1${data.photo_path}`}
                        alt={data.name}
                        className="h-16 w-16 rounded-2xl object-cover ring-2 ring-sky-200"
                      />
                    ) : (
                      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-sky-100 text-xl font-bold text-sky-700 border border-sky-200">
                        {data.name.charAt(0)}
                      </div>
                    )}
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-lg font-bold text-slate-900">{data.name}</h3>
                        <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800 border border-sky-200">
                          Year {data.year || 'N/A'}
                        </span>
                      </div>
                      <p className="mt-0.5 font-mono text-xs font-semibold text-sky-700">
                        USN: {data.usn}
                      </p>
                      {data.email && <p className="text-xs text-slate-500">{data.email}</p>}
                    </div>
                  </div>

                  <div className="text-left sm:text-right text-xs space-y-1">
                    <p className="text-slate-500">
                      Cohort:{' '}
                      <span className="font-semibold text-slate-800">
                        {data.classroom.name} {data.classroom.section ? `(${data.classroom.section})` : ''}
                      </span>
                    </p>
                  </div>
                </div>

                {/* Metrics Grid */}
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-xs text-slate-500">Published Assessments</span>
                      <Award className="h-4 w-4 text-emerald-600" />
                    </div>
                    <p className="mt-2 text-2xl font-extrabold text-slate-900">
                      {data.stats.published_sessions_count}
                    </p>
                    <p className="text-[11px] text-slate-400">Official college interviews</p>
                  </div>

                  <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-xs text-slate-500">Practice Activity</span>
                      <Sparkles className="h-4 w-4 text-sky-600" />
                    </div>
                    <p className="mt-2 text-2xl font-extrabold text-slate-900">
                      {data.stats.practice_sessions_count}
                    </p>
                    <p className="text-[11px] text-slate-400">Self-guided sessions</p>
                  </div>

                  <div className="rounded-2xl border border-sky-100 bg-white p-4 shadow-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-xs text-slate-500">Proctoring Flags</span>
                      <ShieldAlert
                        className={`h-4 w-4 ${
                          data.stats.total_integrity_flags > 0 ? 'text-amber-600' : 'text-slate-400'
                        }`}
                      />
                    </div>
                    <p className="mt-2 text-2xl font-extrabold text-slate-900">
                      {data.stats.total_integrity_flags}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      {data.stats.total_integrity_flags === 0
                        ? 'Clean integrity record'
                        : Object.entries(data.stats.integrity_breakdown)
                            .map(([k, v]) => `${k.replace('_', ' ')}: ${v}`)
                            .join(', ')}
                    </p>
                  </div>
                </div>

                {/* PROGRESS OVER TIME (RECHARTS) */}
                <div className="rounded-2xl border border-sky-100 bg-white p-5 shadow-sm">
                  <div className="mb-4">
                    <h4 className="text-sm font-bold text-slate-900">
                      Score Trends Per Technical Dimension Over Time
                    </h4>
                    <p className="text-xs text-slate-500">
                      Measured on 0-10 scale across problem solving, code quality, communication, and complexity awareness
                    </p>
                  </div>

                  {data.score_trends.length === 0 ? (
                    <div className="flex h-48 items-center justify-center text-xs text-slate-400">
                      No evaluated sessions recorded yet for score trend analysis.
                    </div>
                  ) : (
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart
                          data={data.score_trends}
                          margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                          <YAxis stroke="#64748b" fontSize={11} domain={[0, 10]} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: '#ffffff',
                              borderColor: '#e2e8f0',
                              borderRadius: '0.75rem',
                              fontSize: '12px',
                              boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                            }}
                          />
                          <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
                          <Line
                            type="monotone"
                            dataKey="problem_solving"
                            name="Problem Solving"
                            stroke="#0284c7"
                            strokeWidth={2}
                            dot={{ r: 4 }}
                          />
                          <Line
                            type="monotone"
                            dataKey="code_quality"
                            name="Code Quality"
                            stroke="#10b981"
                            strokeWidth={2}
                            dot={{ r: 4 }}
                          />
                          <Line
                            type="monotone"
                            dataKey="communication"
                            name="Communication"
                            stroke="#f59e0b"
                            strokeWidth={2}
                            dot={{ r: 4 }}
                          />
                          <Line
                            type="monotone"
                            dataKey="complexity_awareness"
                            name="Complexity"
                            stroke="#06b6d4"
                            strokeWidth={2}
                            dot={{ r: 4 }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>

                {/* SCORECARDS & INTERVIEW HISTORY */}
                <div className="space-y-3">
                  <h4 className="text-sm font-bold text-slate-900">Interview Evaluations & Scorecards</h4>

                  {data.history.length === 0 ? (
                    <div className="rounded-xl border border-sky-100 bg-sky-50/40 p-6 text-center text-xs text-slate-500">
                      No interview attempts on record.
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {data.history.map((item) => {
                        const isExpanded = expandedSessionId === item.session_id;
                        const sc = item.scorecard;

                        return (
                          <div
                            key={item.session_id}
                            className="overflow-hidden rounded-2xl border border-sky-100 bg-white shadow-sm transition hover:border-sky-300"
                          >
                            <div
                              onClick={() =>
                                setExpandedSessionId(isExpanded ? null : item.session_id)
                              }
                              className="flex cursor-pointer items-center justify-between p-4"
                            >
                              <div className="flex items-center gap-3">
                                <span
                                  className={`rounded-md px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                                    item.mode === 'published'
                                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                      : 'bg-sky-50 text-sky-700 border border-sky-200'
                                  }`}
                                >
                                  {item.mode}
                                </span>
                                <div>
                                  <h5 className="text-xs font-bold uppercase text-slate-900">
                                    {item.domain} Assessment
                                  </h5>
                                  <p className="text-[11px] text-slate-500">
                                    {new Date(item.created_at).toLocaleDateString()} • Status: {item.status}
                                  </p>
                                </div>
                              </div>

                              <div className="flex items-center gap-3">
                                {sc?.overall_recommendation && (
                                  <span
                                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                                      sc.overall_recommendation === 'Strong'
                                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                        : sc.overall_recommendation === 'Good'
                                        ? 'bg-sky-50 text-sky-700 border border-sky-200'
                                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                                    }`}
                                  >
                                    {sc.overall_recommendation}
                                  </span>
                                )}
                                {isExpanded ? (
                                  <ChevronUp className="h-4 w-4 text-slate-400" />
                                ) : (
                                  <ChevronDown className="h-4 w-4 text-slate-400" />
                                )}
                              </div>
                            </div>

                            {/* Expanded Scorecard Details */}
                            {isExpanded && sc && (
                              <div className="border-t border-sky-100 bg-sky-50/30 p-4 text-xs space-y-3">
                                <div className="grid grid-cols-2 gap-2 sm:grid-cols-5 text-center">
                                  {Object.entries(sc.scores || {}).map(([dim, score]) => (
                                    <div key={dim} className="rounded-xl bg-white p-2 border border-sky-100 shadow-sm">
                                      <p className="text-[10px] font-medium text-slate-500 capitalize">
                                        {dim.replace('_', ' ')}
                                      </p>
                                      <p className="mt-1 font-mono text-sm font-bold text-slate-900">
                                        {score} / 10
                                      </p>
                                    </div>
                                  ))}
                                </div>

                                {sc.summary?.strengths && sc.summary.strengths.length > 0 && (
                                  <div>
                                    <p className="font-semibold text-emerald-700">Strengths:</p>
                                    <ul className="mt-1 list-disc pl-4 text-slate-600 space-y-0.5">
                                      {sc.summary.strengths.map((str, i) => (
                                        <li key={i}>{str}</li>
                                      ))}
                                    </ul>
                                  </div>
                                )}

                                {sc.summary?.improvement_areas &&
                                  sc.summary.improvement_areas.length > 0 && (
                                    <div>
                                      <p className="font-semibold text-amber-700">Improvement Areas:</p>
                                      <ul className="mt-1 list-disc pl-4 text-slate-600 space-y-0.5">
                                        {sc.summary.improvement_areas.map((imp, i) => (
                                          <li key={i}>{imp}</li>
                                        ))}
                                      </ul>
                                    </div>
                                  )}

                                <div className="pt-3 border-t border-sky-100 flex justify-end">
                                  <button
                                    type="button"
                                    onClick={() => handleOpenFullScorecard(item.session_id)}
                                    disabled={loadingScorecardId === item.session_id}
                                    className="inline-flex items-center gap-1.5 rounded-xl bg-sky-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-md hover:bg-sky-500 disabled:opacity-50"
                                  >
                                    {loadingScorecardId === item.session_id ? 'Loading...' : 'View Full Scorecard'}
                                  </button>
                                </div>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        )}

        {/* Modal Footer */}
        <div className="flex justify-end border-t border-sky-100 bg-sky-50/60 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            Close Profile
          </button>
        </div>
      </div>
    </div>
  );
};
export default StudentProfileModal;
