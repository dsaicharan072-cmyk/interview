import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Clock, XCircle, Ban, RefreshCw, LogOut, ShieldAlert } from 'lucide-react';

export const AwaitingApprovalPage: React.FC = () => {
  const { user, checkAuth, logout } = useAuth();
  const navigate = useNavigate();
  const [isRefreshing, setIsRefreshing] = useState(false);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      await checkAuth();
      if (user?.status === 'active') {
        if (user.role === 'admin') navigate('/admin/dashboard');
        else if (user.role === 'faculty') navigate('/faculty/classrooms');
        else if (user.role === 'student') navigate('/student/dashboard');
      }
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isPending = user?.status === 'pending_approval';
  const isRejected = user?.status === 'rejected';
  const isDisabled = user?.status === 'disabled';

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 p-6 text-slate-800">
      <div className="relative w-full max-w-md overflow-hidden rounded-3xl border border-sky-100 bg-white/95 p-8 shadow-xl shadow-sky-500/10 backdrop-blur-xl">
        <div className="flex flex-col items-center text-center">
          {isPending && (
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-50 text-amber-600 ring-1 ring-amber-200">
              <Clock className="h-8 w-8 animate-pulse" />
            </div>
          )}
          {isRejected && (
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-rose-50 text-rose-600 ring-1 ring-rose-200">
              <XCircle className="h-8 w-8" />
            </div>
          )}
          {isDisabled && (
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-slate-100 text-slate-500 ring-1 ring-slate-200">
              <Ban className="h-8 w-8" />
            </div>
          )}

          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            {isPending && 'Approval Pending'}
            {isRejected && 'Registration Not Approved'}
            {isDisabled && 'Account Disabled'}
            {!isPending && !isRejected && !isDisabled && 'Account Restricted'}
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            {isPending &&
              'Your faculty account is pending review by an institution administrator. You will be able to access the classroom portal once approved.'}
            {isRejected &&
              'Your faculty registration request was reviewed and rejected. Please contact your department administrator if you believe this was in error.'}
            {isDisabled &&
              'This account has been disabled by an administrator. Please reach out to your institution support team.'}
          </p>

          <div className="mt-6 w-full rounded-2xl border border-sky-100 bg-sky-50/50 p-4 text-left">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
              <ShieldAlert className="h-3.5 w-3.5 text-sky-600" />
              Account Details
            </div>
            <div className="mt-2 space-y-1 text-xs">
              <p className="text-slate-700">
                <span className="text-slate-500 font-medium">Name:</span> {user?.name}
              </p>
              <p className="text-slate-700">
                <span className="text-slate-500 font-medium">Email:</span> {user?.email}
              </p>
              <p className="text-slate-700">
                <span className="text-slate-500 font-medium">Role:</span>{' '}
                <span className="capitalize font-semibold">{user?.role}</span>
              </p>
              <p className="text-slate-700">
                <span className="text-slate-500 font-medium">Current Status:</span>{' '}
                <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                  {user?.status}
                </span>
              </p>
            </div>
          </div>

          <div className="mt-6 flex w-full flex-col gap-3">
            {isPending && (
              <button
                type="button"
                onClick={handleRefresh}
                disabled={isRefreshing}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 px-4 py-2.5 text-sm font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500 disabled:opacity-50"
              >
                <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
                {isRefreshing ? 'Checking...' : 'Check Approval Status'}
              </button>
            )}

            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
export default AwaitingApprovalPage;
