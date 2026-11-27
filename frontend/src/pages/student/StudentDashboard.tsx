import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import {
  Sparkles,
  Camera,
  CheckCircle2,
  AlertCircle,
  Play,
  RotateCw,
  RefreshCw,
} from 'lucide-react';

interface ClassroomInfo {
  id: string;
  name: string;
  year: number;
  section?: string;
}

interface StudentProfile {
  id: string;
  name: string;
  usn: string;
  email?: string;
  year?: number;
  photo_path?: string;
  classroom?: ClassroomInfo;
}

interface ClassroomInterview {
  template_id: string;
  title: string;
  domain: string;
  topics: string[];
  difficulty: string;
  seniority: string;
  question_budget: number;
  status: 'not started' | 'in progress – resume' | 'completed';
  session_id?: string;
}

interface ScorecardItem {
  session_id: string;
  mode: string;
  domain: string;
  overall_recommendation: string;
  scores: Record<string, number>;
  summary: string;
  generated_at: string;
}

export const StudentDashboard: React.FC = () => {
  const { user, checkAuth } = useAuth();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [interviews, setInterviews] = useState<ClassroomInterview[]>([]);
  const [scorecards, setScorecards] = useState<ScorecardItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploadingPhoto, setIsUploadingPhoto] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const fetchStudentData = async () => {
    setIsLoading(true);
    setFeedback(null);
    try {
      const [profData, intData, scData] = await Promise.all([
        apiRequest<StudentProfile>('/student/profile'),
        apiRequest<ClassroomInterview[]>('/student/classrooms/interviews').catch(() => []),
        apiRequest<ScorecardItem[]>('/student/scorecards').catch(() => []),
      ]);
      setProfile(profData);
      setInterviews(intData);
      setScorecards(scData);
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to load profile data.' });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchStudentData();
  }, []);

  const handlePhotoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 2 * 1024 * 1024) {
      setFeedback({ type: 'error', message: 'Photo size must be 2MB or less.' });
      return;
    }

    setIsUploadingPhoto(true);
    setFeedback(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await apiRequest<{ photo_path: string }>('/student/profile/photo', {
        method: 'POST',
        body: formData,
      });
      if (profile) {
        setProfile({ ...profile, photo_path: res.photo_path });
      }
      await checkAuth();
      setFeedback({ type: 'success', message: 'Profile photo updated and sanitized successfully.' });
    } catch (err: any) {
      setFeedback({ type: 'error', message: err?.message || 'Failed to upload photo.' });
    } finally {
      setIsUploadingPhoto(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-slate-800 bg-slate-900/40">
        <div className="flex items-center gap-3 text-slate-400">
          <RefreshCw className="h-5 w-5 animate-spin text-indigo-400" />
          <span className="text-sm">Loading your student portal...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">Student Dashboard</h1>
        <p className="mt-1 text-sm text-slate-400">
          Welcome back, {user?.name}. Prepare for technical interviews, practice questions, and track scorecards.
        </p>
      </div>

      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border p-4 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-300'
              : 'border-rose-500/20 bg-rose-500/10 text-rose-300'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="h-4 w-4 shrink-0" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* Profile & Enrolled Classroom Card */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Profile Card */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm lg:col-span-2">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
            {/* Avatar & Photo Upload */}
            <div className="relative group self-center sm:self-start">
              {profile?.photo_path ? (
                <img
                  src={`/api/v1${profile.photo_path}`}
                  alt={profile.name}
                  className="h-24 w-24 rounded-2xl object-cover ring-2 ring-indigo-500/50 shadow-md"
                />
              ) : (
                <div className="flex h-24 w-24 items-center justify-center rounded-2xl bg-indigo-600/20 text-2xl font-bold text-indigo-400 border border-indigo-500/30">
                  {profile?.name ? profile.name.charAt(0) : 'S'}
                </div>
              )}

              <label
                htmlFor="photo-upload"
                className="absolute inset-0 flex cursor-pointer items-center justify-center rounded-2xl bg-slate-950/70 text-white opacity-0 transition group-hover:opacity-100"
              >
                <Camera className="h-6 w-6" />
                <input
                  id="photo-upload"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={handlePhotoUpload}
                  disabled={isUploadingPhoto}
                />
              </label>
            </div>

            {/* Profile Info */}
            <div className="flex-1 space-y-2">
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="text-xl font-bold text-white">{profile?.name || user?.name}</h2>
                <span className="rounded-md bg-indigo-500/10 px-2.5 py-0.5 text-xs font-semibold text-indigo-400 border border-indigo-500/20">
                  Active Student
                </span>
              </div>
              <p className="font-mono text-sm text-indigo-300">USN: {profile?.usn || user?.usn}</p>

              <div className="flex flex-wrap gap-4 pt-2 text-xs text-slate-400">
                <div>
                  <span className="text-slate-500">Year:</span>{' '}
                  <span className="text-slate-300 font-medium">{profile?.year || 'N/A'}</span>
                </div>
                <div>
                  <span className="text-slate-500">Classroom:</span>{' '}
                  <span className="text-slate-300 font-medium">
                    {profile?.classroom ? profile.classroom.name : 'Unassigned'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Practice Mode Promo Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-950/40 via-slate-900/60 to-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
          <div>
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30">
              <Sparkles className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-base font-bold text-white">Unlimited Practice Mode</h3>
            <p className="mt-1 text-xs text-slate-400">
              Practice DSA and Full-Stack Web problems with zero stress. Practice attempts do not impact your classroom scorecard.
            </p>
          </div>

          <div className="mt-6">
            <button
              onClick={() => {
                alert('Practice session launcher will be available in Phase 3!');
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-indigo-600/30 transition hover:bg-indigo-500"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              Launch Practice Interview
            </button>
          </div>
        </div>
      </div>

      {/* Classroom Assigned Interviews */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-white">Classroom Technical Interviews</h2>
            <p className="text-xs text-slate-400">
              Published assessments for your classroom cohort. Strictly 1 official attempt permitted.
            </p>
          </div>
        </div>

        {interviews.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-8 text-center text-xs text-slate-500">
            No published interviews available for your classroom at this time.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {interviews.map((item) => (
              <div
                key={item.template_id}
                className="flex flex-col justify-between rounded-2xl border border-slate-800 bg-slate-900/60 p-5 shadow-lg backdrop-blur-sm"
              >
                <div>
                  <div className="flex items-start justify-between">
                    <span className="rounded-md bg-indigo-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-indigo-400 border border-indigo-500/20">
                      {item.domain}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        item.status === 'completed'
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                          : item.status === 'in progress – resume'
                          ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                          : 'bg-slate-800 text-slate-400 border border-slate-700'
                      }`}
                    >
                      {item.status}
                    </span>
                  </div>

                  <h3 className="mt-3 text-base font-bold text-white">{item.title}</h3>
                  <p className="mt-1 text-xs text-slate-400">
                    Difficulty: <span className="capitalize text-slate-300">{item.difficulty}</span> •{' '}
                    {item.question_budget} Questions
                  </p>

                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {item.topics.map((t, idx) => (
                      <span
                        key={idx}
                        className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-5 border-t border-slate-800/80 pt-3">
                  {item.status === 'not started' && (
                    <button
                      onClick={() => alert('Interview session starts in Phase 4!')}
                      className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white shadow-md shadow-indigo-600/20 transition hover:bg-indigo-500"
                    >
                      <Play className="h-3 w-3 fill-current" />
                      Begin Interview
                    </button>
                  )}
                  {item.status === 'in progress – resume' && (
                    <button
                      onClick={() => alert('Resuming interview session in Phase 4!')}
                      className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-amber-600 px-3 py-2 text-xs font-semibold text-white shadow-md shadow-amber-600/20 transition hover:bg-amber-500"
                    >
                      <RotateCw className="h-3 w-3" />
                      Resume Session
                    </button>
                  )}
                  {item.status === 'completed' && (
                    <span className="flex w-full items-center justify-center gap-1 rounded-xl bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-400">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      Submitted (Attempt Used)
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Scorecards History */}
      <div className="space-y-4">
        <div>
          <h2 className="text-lg font-bold text-white">My Scorecard History</h2>
          <p className="text-xs text-slate-400">
            Past evaluations across algorithm proficiency, communication, code quality, and problem solving.
          </p>
        </div>

        {scorecards.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-8 text-center text-xs text-slate-500">
            No completed scorecards yet. Your evaluations will appear here after completing an interview.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {scorecards.map((sc, idx) => (
              <div
                key={idx}
                className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 shadow-lg backdrop-blur-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm capitalize text-white">
                    {sc.domain} ({sc.mode})
                  </span>
                  <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-bold text-emerald-400 border border-emerald-500/20">
                    {sc.overall_recommendation}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-400">{sc.summary}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
