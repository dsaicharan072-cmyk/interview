import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { ConsentModal } from '../../components/interview/ConsentModal';
import { MicCheckModal } from '../../components/interview/MicCheckModal';
import {
  GraduationCap,
  Play,
  RotateCw,
  CheckCircle2,
  Clock,
  AlertCircle,
} from 'lucide-react';

interface ClassroomTemplate {
  id: string;
  title: string;
  domain: string;
  topics: string[];
  difficulty: string;
  seniority: string;
  question_budget: number;
  focus_notes?: string;
  version: number;
  status: 'not_started' | 'in_progress' | 'completed';
  can_resume: boolean;
  session_id?: string;
  scorecard_id?: string;
  overall_score?: number;
  overall_recommendation?: string;
  available_from?: string;
  available_until?: string;
  is_available_now: boolean;
}

interface ClassroomData {
  enrolled: boolean;
  classroom?: {
    id: string;
    name: string;
    year: number;
    section?: string;
    faculty: string[];
  };
  templates: ClassroomTemplate[];
}

export const StudentClassroomPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<ClassroomData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modal Flow
  const [selectedTemplate, setSelectedTemplate] = useState<ClassroomTemplate | null>(null);
  const [isConsentOpen, setIsConsentOpen] = useState(false);
  const [isMicCheckOpen, setIsMicCheckOpen] = useState(false);

  const fetchClassroom = async (silent = false) => {
    if (!silent) {
      setIsLoading(true);
      setError(null);
    }
    try {
      const res = await apiRequest<ClassroomData>('/students/me/classroom');
      setData(res);
    } catch (err: any) {
      if (!silent) setError(err?.message || 'Failed to load classroom assessments.');
    } finally {
      if (!silent) setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchClassroom();
    // Live connected polling: updates assessments as faculty publishes or updates templates
    const timer = setInterval(() => {
      fetchClassroom(true);
    }, 6000);
    return () => clearInterval(timer);
  }, []);

  const handleStart = (tpl: ClassroomTemplate) => {
    setSelectedTemplate(tpl);
    const consentKey = `interview_consent_given_${user?.id}`;
    const alreadyAgreed = localStorage.getItem(consentKey) === 'true';

    if (!alreadyAgreed) {
      setIsConsentOpen(true);
    } else {
      setIsMicCheckOpen(true);
    }
  };

  const handleConsentAgreed = () => {
    if (user?.id) {
      localStorage.setItem(`interview_consent_given_${user.id}`, 'true');
    }
    setIsConsentOpen(false);
    setIsMicCheckOpen(true);
  };

  const handleEnterInterview = async () => {
    if (!selectedTemplate) return;
    try {
      const res = await apiRequest<{ id: string; session_id?: string }>(
        `/sessions/published/${selectedTemplate.id}`,
        { method: 'POST' }
      );
      setIsMicCheckOpen(false);
      const activeSessionId = res.id || res.session_id;
      navigate(`/interview/${activeSessionId}`);
    } catch (err: any) {
      alert(err?.message || 'Could not start published assessment.');
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Classroom Banner */}
      <div className="rounded-3xl border border-sky-100 bg-white p-8 shadow-md shadow-sky-500/5">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700 border border-sky-200">
                <GraduationCap className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-sky-600">
                    Enrolled Classroom Cohort
                  </span>
                  <span className="flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-700 shadow-sm">
                    <span className="relative flex h-1.5 w-1.5">
                      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75"></span>
                      <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-emerald-500"></span>
                    </span>
                    Live Connected
                  </span>
                </div>
                <h1 className="text-2xl font-extrabold text-slate-900">
                  {data?.classroom?.name || 'Academic Classroom'}
                </h1>
              </div>
            </div>

            {data?.classroom && (
              <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                <span>
                  Year: <strong className="text-slate-800 font-semibold">{data.classroom.year}</strong>
                </span>
                {data.classroom.section && (
                  <span>
                    Section: <strong className="text-slate-800 font-semibold">{data.classroom.section}</strong>
                  </span>
                )}
                {data.classroom.faculty.length > 0 && (
                  <span>
                    Faculty Mentors:{' '}
                    <strong className="text-sky-700 font-semibold">{data.classroom.faculty.join(', ')}</strong>
                  </span>
                )}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-sky-100 bg-sky-50/60 px-5 py-3 text-right">
            <span className="text-[10px] uppercase tracking-wider text-slate-500 font-bold block">
              Official Assessments
            </span>
            <span className="text-2xl font-black text-sky-700">
              {data?.templates?.length || 0}
            </span>
          </div>
        </div>
      </div>

      {/* Published Templates List */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <span>Classroom Interview Assessments</span>
            <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-xs text-sky-800 font-medium border border-sky-200">
              Single Attempt Only
            </span>
          </h2>
        </div>

        {isLoading ? (
          <div className="flex h-48 items-center justify-center rounded-3xl border border-sky-100 bg-white shadow-sm">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-sky-600 border-t-transparent" />
          </div>
        ) : !data?.enrolled ? (
          <div className="rounded-3xl border border-sky-100 bg-white p-8 text-center text-slate-500 text-sm shadow-sm">
            You are not currently enrolled in any classroom. Please contact your college administration.
          </div>
        ) : data.templates.length === 0 ? (
          <div className="rounded-3xl border border-sky-100 bg-white p-8 text-center text-slate-500 text-sm shadow-sm">
            No published assessments found for your classroom.
          </div>
        ) : (
          <div className="space-y-4">
            {data.templates.map((tpl) => (
              <div
                key={tpl.id}
                className="overflow-hidden rounded-3xl border border-sky-100 bg-white p-6 shadow-sm transition hover:border-sky-300 hover:shadow-md"
              >
                <div className="flex flex-wrap items-start justify-between gap-6">
                  <div className="space-y-2.5 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-lg bg-sky-50 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-700 border border-sky-200">
                        {tpl.domain}
                      </span>
                      <span className="rounded-lg bg-emerald-50 px-2.5 py-0.5 text-[10px] font-semibold capitalize text-emerald-700 border border-emerald-200">
                        {tpl.difficulty}
                      </span>
                      <span className="rounded-lg bg-blue-50 px-2.5 py-0.5 text-[10px] font-semibold capitalize text-blue-700 border border-blue-200">
                        {tpl.seniority}
                      </span>
                      <span className="text-xs text-slate-500">• {tpl.question_budget} Questions</span>
                      <span className="text-xs text-slate-500">• v{tpl.version}</span>
                    </div>

                    <h3 className="text-lg font-bold text-slate-900">{tpl.title}</h3>

                    {tpl.focus_notes && (
                      <p className="text-xs text-slate-600 italic">
                        "{tpl.focus_notes}"
                      </p>
                    )}

                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {tpl.topics.map((t, i) => (
                        <span
                          key={i}
                          className="rounded-md bg-sky-50 px-2.5 py-1 text-[11px] text-slate-600 border border-sky-100"
                        >
                          {t}
                        </span>
                      ))}
                    </div>

                    {/* Availability window */}
                    {(tpl.available_from || tpl.available_until) && (
                      <div className="flex items-center gap-3 text-[11px] text-slate-500 pt-2">
                        <Clock className="h-3.5 w-3.5 text-sky-600" />
                        <span>
                          Window:{' '}
                          {tpl.available_from ? new Date(tpl.available_from).toLocaleDateString() : 'Now'}{' '}
                          —{' '}
                          {tpl.available_until ? new Date(tpl.available_until).toLocaleDateString() : 'Open indefinitely'}
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Right Actions */}
                  <div className="flex flex-col items-end gap-3 shrink-0">
                    {tpl.status === 'completed' ? (
                      <div className="flex flex-col items-end gap-2">
                        <div className="flex items-center gap-1.5 rounded-2xl bg-emerald-50 border border-emerald-200 px-4 py-2 text-xs font-semibold text-emerald-700">
                          <CheckCircle2 className="h-4 w-4" />
                          <span>Assessment Completed</span>
                        </div>
                        {tpl.overall_score !== undefined && (
                          <div className="flex items-center gap-2 text-xs">
                            <span className="text-slate-500 font-medium">{tpl.overall_recommendation}:</span>
                            <span className="rounded-xl bg-sky-100 border border-sky-200 px-3 py-1 font-extrabold text-sky-800">
                              {tpl.overall_score}/10
                            </span>
                          </div>
                        )}
                      </div>
                    ) : tpl.status === 'in_progress' ? (
                      <div className="space-y-2 text-right">
                        <button
                          onClick={() => handleStart(tpl)}
                          className="flex items-center gap-2 rounded-2xl bg-amber-500 px-5 py-2.5 text-xs font-bold text-white shadow-lg shadow-amber-500/20 transition hover:bg-amber-600"
                        >
                          <RotateCw className="h-4 w-4 animate-spin" />
                          Resume Active Attempt
                        </button>
                        <p className="text-[10px] text-amber-700">
                          Attempt active within 15-min window
                        </p>
                      </div>
                    ) : (
                      <button
                        onClick={() => handleStart(tpl)}
                        disabled={!tpl.is_available_now}
                        className="flex items-center gap-2 rounded-2xl bg-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-40"
                      >
                        <Play className="h-4 w-4 fill-current" />
                        Start Official Attempt
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Consent Screen Modal */}
      <ConsentModal
        isOpen={isConsentOpen}
        onAgree={handleConsentAgreed}
        onCancel={() => setIsConsentOpen(false)}
      />

      {/* Pre-Interview Mic Check Modal */}
      <MicCheckModal
        isOpen={isMicCheckOpen}
        onReady={handleEnterInterview}
        onCancel={() => setIsMicCheckOpen(false)}
        interviewTitle={selectedTemplate?.title || 'Classroom Interview'}
      />
    </div>
  );
};
export default StudentClassroomPage;
