import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  GraduationCap,
  Users,
  Search,
  Eye,
  Clock,
  ShieldAlert,
  Code2,
  MessageSquare,
  ChevronRight,
  ArrowLeft,
  AlertCircle,
  RefreshCw,
  User as UserIcon,
} from 'lucide-react';
import { ScorecardView, type ScorecardData } from '../../components/scorecard/ScorecardView';

interface ClassroomItem {
  id: string;
  name: string;
  academic_year?: number;
  year?: number;
  section?: string;
  student_count?: number;
  students_count?: number;
}

interface StudentSearchItem {
  id: string;
  name: string;
  usn: string;
  status: string;
  department?: string;
  year?: number;
  classroom?: {
    id: string;
    name: string;
    year: number;
    section?: string;
  } | null;
  sessions_count: number;
}

interface StudentProfileResponse {
  read_only: boolean;
  student: {
    id: string;
    name: string;
    usn: string;
    email?: string;
    department?: string;
    year?: number;
    status: string;
    photo_path?: string;
  };
  classroom?: {
    id: string;
    name: string;
    year: number;
    section?: string;
  } | null;
  sessions: Array<{
    id: string;
    mode: string;
    status: string;
    domain: string;
    template_title?: string;
    started_at?: string;
    ended_at?: string;
    overall_score?: number;
    overall_recommendation?: string;
    scorecard_id?: string;
  }>;
}

interface SessionDetailResponse {
  read_only: boolean;
  session: {
    id: string;
    student_id: string;
    template_id?: string;
    mode: string;
    status: string;
    domain: string;
    config?: any;
    started_at?: string;
    ended_at?: string;
  };
  student: {
    id: string;
    name: string;
    usn: string;
    department?: string;
    year?: number;
  };
  turns: Array<{
    idx: number;
    speaker: string;
    text: string;
    normalized_text?: string;
    language_detected?: string;
    stt_confidence?: number;
    created_at?: string;
  }>;
  submissions: Array<{
    id: string;
    language: string;
    code: string;
    kind: string;
    tests_passed: number;
    tests_total: number;
    ai_review?: any;
    created_at?: string;
  }>;
  scorecard?: ScorecardData | null;
  integrity_events?: Array<{
    type: string;
    meta?: any;
    occurred_at: string;
  }>;
}

export const AdminObservationPage: React.FC = () => {
  // Navigation drill-down state
  const [selectedClassroom, setSelectedClassroom] = useState<ClassroomItem | null>(null);
  const [classroomStudents, setClassroomStudents] = useState<StudentSearchItem[]>([]);
  const [selectedStudentId, setSelectedStudentId] = useState<string | null>(null);
  const [studentProfile, setStudentProfile] = useState<StudentProfileResponse | null>(null);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);
  const [sessionDetail, setSessionDetail] = useState<SessionDetailResponse | null>(null);

  // Global search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<StudentSearchItem[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  // Lists state
  const [classrooms, setClassrooms] = useState<ClassroomItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Active sub-tab in session detail
  const [sessionTab, setSessionTab] = useState<'scorecard' | 'transcript' | 'submissions' | 'integrity'>('scorecard');

  // Load classrooms on mount
  useEffect(() => {
    fetchClassrooms();
  }, []);

  const fetchClassrooms = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<ClassroomItem[]>('/admin/observation/classrooms');
      setClassrooms(data || []);
    } catch (err: any) {
      setError(err?.message || 'Failed to load classrooms.');
    } finally {
      setIsLoading(false);
    }
  };

  // Perform global student search
  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setIsSearching(true);
    setError(null);
    try {
      const data = await apiRequest<StudentSearchItem[]>(
        `/admin/observation/search?q=${encodeURIComponent(searchQuery.trim())}`
      );
      setSearchResults(data || []);
    } catch (err: any) {
      setError(err?.message || 'Search failed.');
    } finally {
      setIsSearching(false);
    }
  };

  // Select a classroom and load its students
  const handleSelectClassroom = async (classroom: ClassroomItem) => {
    setSelectedClassroom(classroom);
    setSelectedStudentId(null);
    setSelectedSessionId(null);
    setIsLoading(true);
    setError(null);
    try {
      const students = await apiRequest<StudentSearchItem[]>(
        `/admin/classrooms/${classroom.id}/students`
      );
      setClassroomStudents(students || []);
    } catch (err: any) {
      setError(err?.message || 'Failed to load classroom students.');
    } finally {
      setIsLoading(false);
    }
  };

  // Select a student and load profile & sessions
  const handleSelectStudent = async (studentId: string) => {
    setSelectedStudentId(studentId);
    setSelectedSessionId(null);
    setIsLoading(true);
    setError(null);
    try {
      const profile = await apiRequest<StudentProfileResponse>(
        `/admin/observation/students/${studentId}`
      );
      setStudentProfile(profile);
    } catch (err: any) {
      setError(err?.message || 'Failed to load student profile.');
    } finally {
      setIsLoading(false);
    }
  };

  // Select a session and load all session inspection telemetry
  const handleSelectSession = async (sessionId: string) => {
    setSelectedSessionId(sessionId);
    setIsLoading(true);
    setError(null);
    try {
      const detail = await apiRequest<SessionDetailResponse>(
        `/admin/observation/sessions/${sessionId}`
      );
      setSessionDetail(detail);
    } catch (err: any) {
      setError(err?.message || 'Failed to load session details.');
    } finally {
      setIsLoading(false);
    }
  };

  // Reset helpers
  const handleBackToClassrooms = () => {
    setSelectedClassroom(null);
    setClassroomStudents([]);
    setSelectedStudentId(null);
    setStudentProfile(null);
    setSelectedSessionId(null);
    setSessionDetail(null);
  };

  const handleBackToStudents = () => {
    setSelectedStudentId(null);
    setStudentProfile(null);
    setSelectedSessionId(null);
    setSessionDetail(null);
  };

  const handleBackToSessions = () => {
    setSelectedSessionId(null);
    setSessionDetail(null);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6 pb-12 text-slate-800">
      {/* Top Read-Only Assurance Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-sky-200 bg-sky-50 p-4 px-6 text-sky-900 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-sky-100 text-sky-700 border border-sky-200">
            <Eye className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-sky-700">
                Observation Portal
              </span>
              <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-bold uppercase text-sky-800 border border-sky-200">
                Read-only
              </span>
            </div>
            <p className="text-xs text-slate-600">
              Admin inspection mode. All reads are audited and recorded in the immutable audit log. Edit controls are strictly prohibited.
            </p>
          </div>
        </div>

        {/* Global Search Bar */}
        <form onSubmit={handleSearch} className="flex items-center gap-2 w-full sm:w-auto">
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search by USN or candidate name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-2xl border border-sky-200 bg-white pl-10 pr-4 py-2 text-xs text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={isSearching}
            className="rounded-2xl bg-sky-600 px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-sky-500 disabled:opacity-50"
          >
            {isSearching ? 'Searching...' : 'Search'}
          </button>
        </form>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Breadcrumb Trail */}
      <nav className="flex items-center gap-2 text-xs text-slate-500">
        <button
          type="button"
          onClick={handleBackToClassrooms}
          className="hover:text-slate-900 transition flex items-center gap-1 font-semibold"
        >
          <GraduationCap className="h-3.5 w-3.5" />
          <span>Classrooms</span>
        </button>
        {selectedClassroom && (
          <>
            <ChevronRight className="h-3 w-3 text-slate-400" />
            <button
              type="button"
              onClick={handleBackToStudents}
              className="hover:text-slate-900 transition font-semibold"
            >
              {selectedClassroom.name}
            </button>
          </>
        )}
        {studentProfile && (
          <>
            <ChevronRight className="h-3 w-3 text-slate-400" />
            <button
              type="button"
              onClick={handleBackToSessions}
              className="hover:text-slate-900 transition font-mono font-semibold"
            >
              {studentProfile.student.usn || studentProfile.student.name}
            </button>
          </>
        )}
        {selectedSessionId && (
          <>
            <ChevronRight className="h-3 w-3 text-slate-400" />
            <span className="text-slate-900 font-semibold">Session Inspection</span>
          </>
        )}
      </nav>

      {/* Global Search Results Drawer (if active) */}
      {searchResults.length > 0 && !selectedSessionId && !selectedStudentId && (
        <div className="rounded-3xl border border-sky-100 bg-white p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Search className="h-4 w-4 text-sky-600" />
              Search Results ({searchResults.length} candidate{searchResults.length > 1 ? 's' : ''})
            </h3>
            <button
              type="button"
              onClick={() => setSearchResults([])}
              className="text-xs text-slate-500 hover:text-slate-900"
            >
              Clear Results
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {searchResults.map((st) => (
              <div
                key={st.id}
                onClick={() => handleSelectStudent(st.id)}
                className="cursor-pointer rounded-2xl border border-sky-100 bg-sky-50/40 p-4 transition hover:border-sky-300 hover:bg-white shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-sky-700">{st.usn}</span>
                  <span className="rounded bg-white px-2 py-0.5 text-[10px] uppercase font-semibold text-slate-600 border border-sky-100">
                    {st.status}
                  </span>
                </div>
                <p className="mt-1 font-semibold text-sm text-slate-900">{st.name}</p>
                <p className="text-xs text-slate-500">
                  {st.classroom ? `${st.classroom.name}` : 'Unassigned'}
                </p>
                <div className="mt-3 flex items-center justify-between pt-2 border-t border-sky-100 text-[11px] text-slate-500">
                  <span>{st.sessions_count} sessions</span>
                  <span className="text-sky-600 flex items-center gap-1 font-semibold">
                    Inspect <ChevronRight className="h-3 w-3" />
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* LEVEL 4: SESSION DETAIL INSPECTION */}
      {selectedSessionId && sessionDetail ? (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={handleBackToSessions}
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Candidate Sessions</span>
            </button>
            <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-semibold text-sky-800 border border-sky-200">
              Read-only Session Inspection
            </span>
          </div>

          {/* Inspection Tabs */}
          <div className="flex rounded-2xl border border-sky-100 bg-sky-50/60 p-1.5 gap-1">
            <button
              type="button"
              onClick={() => setSessionTab('scorecard')}
              className={`flex-1 rounded-xl py-2 text-xs font-semibold capitalize transition ${
                sessionTab === 'scorecard'
                  ? 'bg-sky-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Scorecard & Rubric
            </button>
            <button
              type="button"
              onClick={() => setSessionTab('transcript')}
              className={`flex-1 rounded-xl py-2 text-xs font-semibold capitalize transition ${
                sessionTab === 'transcript'
                  ? 'bg-sky-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Transcript ({sessionDetail.turns.length})
            </button>
            <button
              type="button"
              onClick={() => setSessionTab('submissions')}
              className={`flex-1 rounded-xl py-2 text-xs font-semibold capitalize transition ${
                sessionTab === 'submissions'
                  ? 'bg-sky-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Code Submissions ({sessionDetail.submissions.length})
            </button>
            {sessionDetail.session.mode === 'published' && (
              <button
                type="button"
                onClick={() => setSessionTab('integrity')}
                className={`flex-1 rounded-xl py-2 text-xs font-semibold capitalize transition ${
                  sessionTab === 'integrity'
                    ? 'bg-sky-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Integrity Log ({(sessionDetail.integrity_events || []).length})
              </button>
            )}
          </div>

          {/* Sub-tab 1: Scorecard */}
          {sessionTab === 'scorecard' && (
            <div>
              {sessionDetail.scorecard ? (
                <ScorecardView
                  scorecard={{
                    ...sessionDetail.scorecard,
                    session_id: sessionDetail.session.id,
                    mode: sessionDetail.session.mode,
                    domain: sessionDetail.session.domain,
                    student: sessionDetail.student,
                    turns: sessionDetail.turns,
                  }}
                  readOnly={true}
                />
              ) : (
                <div className="rounded-3xl border border-sky-100 bg-white p-12 text-center text-slate-500 text-sm shadow-sm">
                  Scorecard not yet generated for this session.
                </div>
              )}
            </div>
          )}

          {/* Sub-tab 2: Full Transcript */}
          {sessionTab === 'transcript' && (
            <div className="rounded-3xl border border-sky-100 bg-white p-6 space-y-4 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <MessageSquare className="h-4 w-4 text-sky-600" />
                Raw Utterance Transcript
              </h3>
              <div className="space-y-3">
                {sessionDetail.turns.map((turn) => {
                  const isInterviewer = turn.speaker === 'interviewer';
                  return (
                    <div
                      key={turn.idx}
                      className={`rounded-2xl p-4 text-xs leading-relaxed ${
                        isInterviewer
                          ? 'border border-blue-200 bg-blue-50/80 text-slate-800 ml-6'
                          : 'border border-sky-200 bg-white text-slate-800 mr-6'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <span
                          className={`font-bold uppercase tracking-wider text-[10px] ${
                            isInterviewer ? 'text-sky-700' : 'text-emerald-700'
                          }`}
                        >
                          {isInterviewer ? 'AI Interviewer' : `${sessionDetail.student.name || 'Candidate'}`}
                        </span>
                        <div className="flex items-center gap-2">
                          {turn.language_detected && (
                            <span className="text-[10px] font-mono text-slate-500 uppercase bg-sky-50 px-2 py-0.5 rounded border border-sky-100">
                              [{turn.language_detected}]
                            </span>
                          )}
                          {turn.created_at && (
                            <span className="text-[10px] text-slate-400">
                              {new Date(turn.created_at).toLocaleTimeString()}
                            </span>
                          )}
                        </div>
                      </div>
                      <p>{turn.text}</p>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Sub-tab 3: Code Submissions */}
          {sessionTab === 'submissions' && (
            <div className="rounded-3xl border border-sky-100 bg-white p-6 space-y-6 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <Code2 className="h-4 w-4 text-sky-600" />
                Candidate Code Submissions & Test Runs
              </h3>
              {sessionDetail.submissions.length === 0 ? (
                <p className="text-xs text-slate-500">No code submissions recorded for this session.</p>
              ) : (
                sessionDetail.submissions.map((sub, idx) => (
                  <div
                    key={sub.id || idx}
                    className="rounded-2xl border border-sky-100 bg-sky-50/30 p-5 space-y-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-sky-700 uppercase">
                          {sub.language}
                        </span>
                        <span className="rounded bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600 border border-sky-100">
                          {sub.kind}
                        </span>
                      </div>
                      <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 font-mono text-xs font-bold text-emerald-700">
                        {sub.tests_passed} / {sub.tests_total} Tests Passed
                      </span>
                    </div>

                    <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 font-mono text-xs text-sky-300">
                      <code>{sub.code}</code>
                    </pre>

                    {sub.ai_review && (
                      <div className="pt-2 text-xs text-slate-600 border-t border-sky-100">
                        <span className="font-bold text-slate-800">Complexity Analysis: </span>
                        {typeof sub.ai_review === 'object'
                          ? sub.ai_review.complexity_analysis || JSON.stringify(sub.ai_review)
                          : String(sub.ai_review)}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}

          {/* Sub-tab 4: Integrity Log (Published only) */}
          {sessionTab === 'integrity' && sessionDetail.session.mode === 'published' && (
            <div className="rounded-3xl border border-sky-100 bg-white p-6 space-y-4 shadow-sm">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-amber-600" />
                <div>
                  <h3 className="text-sm font-bold text-slate-900">Immutable Proctoring Audit Trail</h3>
                  <p className="text-xs text-slate-500">
                    Client telemetry events captured during published examination.
                  </p>
                </div>
              </div>

              {(!sessionDetail.integrity_events || sessionDetail.integrity_events.length === 0) ? (
                <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-6 text-center text-xs text-slate-500">
                  Zero integrity flags recorded. Clean examination session.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-2xl border border-sky-100">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-sky-100 bg-sky-50 text-slate-600 uppercase text-[10px] font-bold">
                      <tr>
                        <th className="p-3 px-4">Event Type</th>
                        <th className="p-3 px-4">Timestamp</th>
                        <th className="p-3 px-4">Metadata</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-sky-100 bg-white">
                      {sessionDetail.integrity_events.map((ev, i) => (
                        <tr key={i} className="hover:bg-sky-50/40">
                          <td className="p-3 px-4 font-mono font-semibold text-amber-700">
                            {ev.type}
                          </td>
                          <td className="p-3 px-4 text-slate-500">
                            {new Date(ev.occurred_at).toLocaleTimeString()}
                          </td>
                          <td className="p-3 px-4 font-mono text-[11px] text-slate-700">
                            {ev.meta ? JSON.stringify(ev.meta) : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      ) : selectedStudentId && studentProfile ? (
        /* LEVEL 3: STUDENT PROFILE & SESSIONS HISTORY */
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={selectedClassroom ? handleBackToStudents : handleBackToClassrooms}
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back</span>
            </button>
            <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-semibold text-sky-800 border border-sky-200">
              Read-only Student Profile
            </span>
          </div>

          {/* Student Header Card */}
          <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm flex flex-col sm:flex-row items-center gap-6">
            <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-sky-100 text-sky-700 border border-sky-200 overflow-hidden">
              {studentProfile.student.photo_path ? (
                <img
                  src={`/api/v1${studentProfile.student.photo_path}`}
                  alt={studentProfile.student.name}
                  className="h-full w-full object-cover"
                />
              ) : (
                <UserIcon className="h-10 w-10" />
              )}
            </div>

            <div className="flex-1 space-y-1 text-center sm:text-left">
              <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                <span className="font-mono text-sm font-bold text-sky-700">
                  {studentProfile.student.usn}
                </span>
                <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-[10px] font-bold uppercase text-sky-800 border border-sky-200">
                  {studentProfile.student.status}
                </span>
                {studentProfile.classroom && (
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] text-slate-600 border border-slate-200">
                    {studentProfile.classroom.name}
                  </span>
                )}
              </div>
              <h2 className="text-2xl font-extrabold text-slate-900">{studentProfile.student.name}</h2>
              <p className="text-xs text-slate-500">
                {studentProfile.student.department || 'Computer Science'} • Year {studentProfile.student.year || 3}
              </p>
            </div>
          </div>

          {/* Candidate Sessions List */}
          <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-700">
              Interview History ({studentProfile.sessions.length})
            </h3>

            {studentProfile.sessions.length === 0 ? (
              <p className="text-xs text-slate-400 py-6 text-center">No interview sessions recorded.</p>
            ) : (
              <div className="space-y-3">
                {studentProfile.sessions.map((sess) => (
                  <div
                    key={sess.id}
                    onClick={() => handleSelectSession(sess.id)}
                    className="cursor-pointer rounded-2xl border border-sky-100 bg-sky-50/30 p-5 transition hover:border-sky-300 hover:bg-white shadow-sm flex flex-wrap items-center justify-between gap-4"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                            sess.mode === 'published'
                              ? 'bg-amber-50 text-amber-700 border border-amber-200'
                              : 'bg-sky-50 text-sky-700 border border-sky-200'
                          }`}
                        >
                          {sess.mode}
                        </span>
                        <span className="rounded bg-white px-2 py-0.5 text-[10px] uppercase font-semibold text-slate-600 border border-sky-100">
                          {sess.domain}
                        </span>
                        {sess.started_at && (
                          <span className="text-[11px] text-slate-500 flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {new Date(sess.started_at).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                      <h4 className="text-sm font-bold text-slate-900">
                        {sess.template_title || `${sess.domain.toUpperCase()} Technical Assessment`}
                      </h4>
                    </div>

                    <div className="flex items-center gap-5">
                      {sess.overall_recommendation && (
                        <div className="text-right">
                          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-500">
                            {sess.overall_recommendation}
                          </span>
                          <span className="font-mono text-base font-extrabold text-slate-900">
                            {sess.overall_score !== undefined ? `${sess.overall_score} / 10` : '—'}
                          </span>
                        </div>
                      )}
                      <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
                        <ChevronRight className="h-4 w-4" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : selectedClassroom ? (
        /* LEVEL 2: CLASSROOM STUDENTS LIST */
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={handleBackToClassrooms}
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Classrooms</span>
            </button>
            <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-semibold text-sky-800 border border-sky-200">
              Read-only Student Roster
            </span>
          </div>

          <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-extrabold text-slate-900">{selectedClassroom.name}</h2>
                <p className="text-xs text-slate-500">
                  Academic Year {selectedClassroom.academic_year || selectedClassroom.year || '3'} • Section {selectedClassroom.section || 'A'}
                </p>
              </div>
              <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-mono text-sky-800 border border-sky-200">
                {classroomStudents.length} Enrolled Students
              </span>
            </div>

            {isLoading ? (
              <div className="flex h-48 items-center justify-center">
                <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
              </div>
            ) : classroomStudents.length === 0 ? (
              <p className="text-xs text-slate-400 text-center py-8">No students enrolled in this classroom.</p>
            ) : (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {classroomStudents.map((st) => (
                  <div
                    key={st.id}
                    onClick={() => handleSelectStudent(st.id)}
                    className="cursor-pointer rounded-2xl border border-sky-100 bg-sky-50/40 p-5 transition hover:border-sky-300 hover:bg-white shadow-sm space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-sky-700">{st.usn}</span>
                      <span className="rounded bg-white px-2 py-0.5 text-[10px] uppercase font-semibold text-slate-600 border border-sky-100">
                        {st.status}
                      </span>
                    </div>
                    <p className="font-bold text-sm text-slate-900">{st.name}</p>
                    <div className="pt-2 border-t border-sky-100 flex items-center justify-between text-xs text-slate-500">
                      <span>{st.sessions_count || 0} session(s)</span>
                      <span className="text-sky-600 font-semibold flex items-center gap-1">
                        View <ChevronRight className="h-3 w-3" />
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        /* LEVEL 1: CLASSROOMS DIRECTORY */
        <div className="rounded-3xl border border-sky-100 bg-white p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-extrabold text-slate-900">Classrooms Directory</h2>
              <p className="text-xs text-slate-500">
                Select a classroom to inspect candidate progress, transcripts, and evaluation scorecards.
              </p>
            </div>
            <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-mono text-sky-800 border border-sky-200">
              {classrooms.length} Active Classrooms
            </span>
          </div>

          {isLoading ? (
            <div className="flex h-48 items-center justify-center">
              <RefreshCw className="h-6 w-6 animate-spin text-sky-600" />
            </div>
          ) : classrooms.length === 0 ? (
            <p className="text-xs text-slate-400 text-center py-8">No classrooms found in the directory.</p>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {classrooms.map((c) => (
                <div
                  key={c.id}
                  onClick={() => handleSelectClassroom(c)}
                  className="group cursor-pointer rounded-2xl border border-sky-100 bg-white p-6 transition hover:border-sky-300 hover:shadow-md shadow-sm space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-sky-700 group-hover:bg-sky-600 group-hover:text-white transition">
                      <GraduationCap className="h-5 w-5" />
                    </div>
                    <span className="rounded bg-sky-50 px-2 py-0.5 text-[10px] font-mono text-sky-700 border border-sky-100">
                      Section {c.section || 'A'}
                    </span>
                  </div>

                  <div>
                    <h3 className="font-bold text-base text-slate-900 group-hover:text-sky-600 transition">
                      {c.name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      Academic Year {c.academic_year || c.year || '3'}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-sky-100 flex items-center justify-between text-xs text-slate-500">
                    <span className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-slate-400" />
                      {c.student_count ?? c.students_count ?? 0} Students
                    </span>
                    <span className="text-sky-600 font-semibold flex items-center gap-1">
                      Inspect <ChevronRight className="h-3 w-3" />
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
export default AdminObservationPage;
