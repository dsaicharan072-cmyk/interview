import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { ConsentModal } from '../../components/interview/ConsentModal';
import { MicCheckModal } from '../../components/interview/MicCheckModal';
import {
  Sparkles,
  GraduationCap,
  Play,
  RotateCw,
  Award,
  Clock,
  ArrowRight,
  CheckCircle2,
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

interface ScorecardItem {
  id: string;
  session_id: string;
  mode: string;
  template_title?: string;
  domain: string;
  overall_score?: number;
  overall_recommendation?: string;
  scores: Record<string, number>;
  summary: Record<string, any>;
  generated_at?: string;
}

export const StudentHome: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [classroomData, setClassroomData] = useState<ClassroomData | null>(null);
  const [scorecards, setScorecards] = useState<ScorecardItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Interview Launch Modals
  const [selectedTemplate, setSelectedTemplate] = useState<ClassroomTemplate | null>(null);
  const [isConsentOpen, setIsConsentOpen] = useState(false);
  const [isMicCheckOpen, setIsMicCheckOpen] = useState(false);

  const fetchData = async (silent = false) => {
    if (!silent) {
      setIsLoading(true);
      setError(null);
    }
    try {
      const [classRes, scRes] = await Promise.all([
        apiRequest<ClassroomData>('/students/me/classroom').catch(() => null),
        apiRequest<ScorecardItem[]>('/students/me/scorecards').catch(() => []),
      ]);
      setClassroomData(classRes);
      setScorecards(scRes || []);
    } catch (err: any) {
      if (!silent) setError(err?.message || 'Failed to load dashboard data.');
    } finally {
      if (!silent) setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Live connected polling: periodically sync published classroom templates and scorecards
    const timer = setInterval(() => {
      fetchData(true);
    }, 6000);
    return () => clearInterval(timer);
  }, []);

  const handleStartPublished = (tpl: ClassroomTemplate) => {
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
      const res = await apiRequest<{ id: string; session_id?: string; mode: string }>(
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
    <div className="mx-auto max-w-6xl space-y-8">
      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Hero Welcome Banner */}
      <div className="relative overflow-hidden rounded-3xl border border-sky-200 bg-gradient-to-r from-sky-600 via-blue-600 to-sky-700 p-8 shadow-xl shadow-sky-600/10 text-white">
        <div className="relative z-10 flex flex-wrap items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-white/20 backdrop-blur-md px-3 py-1 text-xs font-semibold text-white border border-white/30">
                Candidate Portal
              </span>
              <span className="flex items-center gap-1.5 rounded-full bg-emerald-500/25 backdrop-blur-md px-3 py-1 text-xs font-semibold text-emerald-100 border border-emerald-300/40">
                <span className="relative flex h-2 w-2">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-300 opacity-75"></span>
                  <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400"></span>
                </span>
                Live Connected
              </span>
              {classroomData?.classroom && (
                <span className="rounded-full bg-sky-900/40 px-3 py-1 text-xs font-medium text-sky-100 border border-sky-300/30">
                  {classroomData.classroom.name} (Year {classroomData.classroom.year}
                  {classroomData.classroom.section ? ` - Sec ${classroomData.classroom.section}` : ''})
                </span>
              )}
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight text-white md:text-3xl">
              Welcome back, {user?.name || 'Student'}! 👋
            </h1>
            <p className="text-sm text-sky-100">
              USN: <span className="font-mono font-semibold text-white">{user?.usn || 'N/A'}</span> • Department: {user?.department || 'Engineering'}
            </p>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => navigate('/student/practice')}
              className="flex items-center gap-2 rounded-2xl bg-white px-5 py-3 text-sm font-bold text-sky-700 shadow-md shadow-sky-900/10 transition hover:bg-sky-50 hover:scale-[1.02]"
            >
              <Sparkles className="h-4 w-4 text-sky-600" />
              Practice Interview
            </button>
            <button
              onClick={() => navigate('/student/classroom')}
              className="flex items-center gap-2 rounded-2xl border border-white/40 bg-white/10 backdrop-blur-md px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/20"
            >
              <GraduationCap className="h-4 w-4" />
              My Classroom
            </button>
          </div>
        </div>
      </div>

      {/* Grid: Published Assessments & Scorecards */}
      <div className="grid gap-8 lg:grid-cols-3">
        {/* Left 2 Cols: Official Published Assessments */}
        <div className="space-y-4 lg:col-span-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-100 text-sky-700 border border-sky-200">
                <GraduationCap className="h-4 w-4" />
              </div>
              <h2 className="text-lg font-bold text-slate-900">Classroom Official Assessments</h2>
            </div>
            <button
              onClick={() => navigate('/student/classroom')}
              className="text-xs font-semibold text-sky-600 hover:text-sky-700 flex items-center gap-1"
            >
              View All <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {isLoading ? (
            <div className="flex h-40 items-center justify-center rounded-2xl border border-sky-100 bg-white shadow-sm">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-sky-600 border-t-transparent" />
            </div>
          ) : !classroomData?.enrolled ? (
            <div className="rounded-2xl border border-sky-100 bg-white p-6 text-center text-slate-500 text-xs shadow-sm">
              You are not currently enrolled in any classroom cohort. Contact your college administrator.
            </div>
          ) : classroomData.templates.length === 0 ? (
            <div className="rounded-2xl border border-sky-100 bg-white p-6 text-center text-slate-500 text-xs shadow-sm">
              No official interview assessments have been published by your faculty yet. Check back soon!
            </div>
          ) : (
            <div className="space-y-3">
              {classroomData.templates.map((tpl) => (
                <div
                  key={tpl.id}
                  className="group rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="space-y-1.5">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-sky-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-700 border border-sky-200">
                          {tpl.domain}
                        </span>
                        <span className="rounded bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold capitalize text-emerald-700 border border-emerald-200">
                          {tpl.difficulty}
                        </span>
                        <span className="text-xs text-slate-500">• {tpl.question_budget} Questions</span>
                      </div>
                      <h3 className="text-base font-bold text-slate-900 group-hover:text-sky-600 transition">
                        {tpl.title}
                      </h3>
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {tpl.topics.map((t, idx) => (
                          <span
                            key={idx}
                            className="rounded-md bg-sky-50 px-2 py-0.5 text-[10px] text-slate-600 border border-sky-100"
                          >
                            {t}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-2">
                      {tpl.status === 'completed' ? (
                        <div className="flex items-center gap-2">
                          <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 border border-emerald-200">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Completed
                          </span>
                          {tpl.overall_score !== undefined && (
                            <span className="rounded-full bg-sky-100 px-2.5 py-1 text-xs font-bold text-sky-800 border border-sky-200">
                              {tpl.overall_score}/10
                            </span>
                          )}
                        </div>
                      ) : tpl.status === 'in_progress' ? (
                        <button
                          onClick={() => handleStartPublished(tpl)}
                          className="flex items-center gap-1.5 rounded-xl bg-amber-500 px-3.5 py-1.5 text-xs font-bold text-white shadow-md shadow-amber-500/20 transition hover:bg-amber-600"
                        >
                          <RotateCw className="h-3.5 w-3.5 animate-spin" />
                          Resume Attempt
                        </button>
                      ) : (
                        <button
                          onClick={() => handleStartPublished(tpl)}
                          disabled={!tpl.is_available_now}
                          className="flex items-center gap-1.5 rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-40"
                        >
                          <Play className="h-3.5 w-3.5 fill-current" />
                          Start Official Attempt
                        </button>
                      )}

                      {tpl.available_until && (
                        <span className="text-[10px] text-slate-500 flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          Closes: {new Date(tpl.available_until).toLocaleDateString()}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Col: Recent Scorecard Summary */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700 border border-emerald-200">
                <Award className="h-4 w-4" />
              </div>
              <h2 className="text-lg font-bold text-slate-900">Recent Scorecards</h2>
            </div>
            <button
              onClick={() => navigate('/student/scorecards')}
              className="text-xs font-semibold text-sky-600 hover:text-sky-700 flex items-center gap-1"
            >
              History <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {scorecards.length === 0 ? (
            <div className="rounded-2xl border border-sky-100 bg-white p-6 text-center text-slate-500 text-xs shadow-sm">
              No interview scorecards yet. Take an official assessment or launch a practice interview!
            </div>
          ) : (
            <div className="space-y-3">
              {scorecards.slice(0, 4).map((sc) => (
                <div
                  key={sc.id}
                  onClick={() => navigate('/student/scorecards')}
                  className="cursor-pointer rounded-2xl border border-sky-100 bg-white p-4 shadow-sm transition hover:border-sky-300 hover:shadow-md"
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`rounded px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider ${
                        sc.mode === 'published'
                          ? 'bg-amber-50 text-amber-700 border border-amber-200'
                          : 'bg-sky-50 text-sky-700 border border-sky-200'
                      }`}
                    >
                      {sc.mode}
                    </span>
                    <span className="text-[10px] text-slate-500">
                      {sc.generated_at ? new Date(sc.generated_at).toLocaleDateString() : 'Recent'}
                    </span>
                  </div>

                  <h4 className="mt-2 text-sm font-bold text-slate-900 truncate">
                    {sc.template_title || `${sc.domain.toUpperCase()} Practice Session`}
                  </h4>

                  <div className="mt-2 flex items-center justify-between">
                    <span className="text-xs font-semibold text-emerald-600">
                      {sc.overall_recommendation || 'Evaluated'}
                    </span>
                    <span className="text-xs font-extrabold text-slate-900">
                      {sc.overall_score !== undefined ? `${sc.overall_score}/10` : '—'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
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
        interviewTitle={selectedTemplate?.title || 'Technical Interview'}
      />
    </div>
  );
};
export default StudentHome;
