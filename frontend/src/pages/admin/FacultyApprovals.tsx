import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api/client';
import {
  CheckCircle,
  AlertCircle,
  RefreshCw,
  Mail,
  Building,
  Check,
  X,
} from 'lucide-react';

interface PendingFaculty {
  id: string;
  name: string;
  email: string;
  department?: string;
  role: string;
  status: string;
  created_at?: string;
}

export const FacultyApprovals: React.FC = () => {
  const [facultyList, setFacultyList] = useState<PendingFaculty[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [actionLoadingId, setActionLoadingId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const fetchPendingFaculty = async () => {
    setIsLoading(true);
    setFeedback(null);
    try {
      const data = await apiRequest<PendingFaculty[]>('/admin/faculty/pending');
      setFacultyList(data);
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message: err?.message || 'Failed to fetch pending faculty members.',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPendingFaculty();
  }, []);

  const handleApprove = async (id: string, name: string) => {
    setActionLoadingId(id);
    setFeedback(null);
    try {
      await apiRequest(`/admin/faculty/${id}/approve`, { method: 'POST' });
      setFacultyList((prev) => prev.filter((f) => f.id !== id));
      setFeedback({
        type: 'success',
        message: `Approved ${name}. They can now log in and manage classrooms.`,
      });
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message: err?.message || `Failed to approve ${name}.`,
      });
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleReject = async (id: string, name: string) => {
    setActionLoadingId(id);
    setFeedback(null);
    try {
      await apiRequest(`/admin/faculty/${id}/reject`, { method: 'POST' });
      setFacultyList((prev) => prev.filter((f) => f.id !== id));
      setFeedback({
        type: 'success',
        message: `Rejected application for ${name}.`,
      });
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message: err?.message || `Failed to reject ${name}.`,
      });
    } finally {
      setActionLoadingId(null);
    }
  };

  return (
    <div className="space-y-6 text-slate-800">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Faculty Approvals</h1>
          <p className="mt-1 text-sm text-slate-500">
            Review self-registered faculty accounts. Approved members can be assigned to classroom slots.
          </p>
        </div>

        <button
          onClick={fetchPendingFaculty}
          disabled={isLoading}
          className="flex items-center gap-2 self-start rounded-xl border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-700 transition hover:bg-sky-100 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Feedback banner */}
      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border p-4 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle className="h-4 w-4 shrink-0 text-emerald-500" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* Main List */}
      {isLoading ? (
        <div className="flex h-64 items-center justify-center rounded-2xl border border-sky-100 bg-white shadow-sm">
          <div className="flex items-center gap-3 text-slate-500">
            <RefreshCw className="h-5 w-5 animate-spin text-sky-600" />
            <span className="text-sm">Loading pending faculty...</span>
          </div>
        </div>
      ) : facultyList.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-sky-200 bg-sky-50/30 p-8 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-200">
            <CheckCircle className="h-6 w-6" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-slate-900">No Pending Approvals</h3>
          <p className="mt-1 text-xs text-slate-500">
            All registered faculty members have been reviewed.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {facultyList.map((faculty) => {
            const isProcessing = actionLoadingId === faculty.id;
            return (
              <div
                key={faculty.id}
                className="flex flex-col justify-between rounded-2xl border border-sky-100 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-100 font-bold text-sky-700 border border-sky-200">
                        {faculty.name.charAt(0)}
                      </div>
                      <div>
                        <h3 className="text-base font-semibold text-slate-900">{faculty.name}</h3>
                        <div className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-500">
                          <Mail className="h-3.5 w-3.5 text-slate-400" />
                          <span>{faculty.email}</span>
                        </div>
                      </div>
                    </div>
                    <span className="inline-flex items-center rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700 border border-amber-200">
                      Pending
                    </span>
                  </div>

                  <div className="mt-4 flex flex-wrap gap-4 border-t border-sky-100 pt-3 text-xs text-slate-500">
                    <div className="flex items-center gap-1.5">
                      <Building className="h-3.5 w-3.5 text-sky-600" />
                      <span>{faculty.department || 'General Faculty'}</span>
                    </div>
                  </div>
                </div>

                <div className="mt-6 flex items-center gap-3 border-t border-sky-100 pt-4">
                  <button
                    onClick={() => handleApprove(faculty.id, faculty.name)}
                    disabled={isProcessing}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-semibold text-white shadow-md shadow-emerald-600/20 transition hover:bg-emerald-500 disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Approve
                  </button>

                  <button
                    onClick={() => handleReject(faculty.id, faculty.name)}
                    disabled={isProcessing}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50"
                  >
                    <X className="h-3.5 w-3.5" />
                    Reject
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
export default FacultyApprovals;
