import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react';

export const ActivateStudentPage: React.FC = () => {
  const [usn, setUsn] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [confirmPassword, setConfirmPassword] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const auth = useAuth();
  const navigate = useNavigate();

  const handleActivate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }

    setIsSubmitting(true);
    try {
      if (auth && typeof auth.activate === 'function') {
        await auth.activate(usn, password);
      } else {
        await apiRequest('/auth/activate', {
          method: 'POST',
          body: JSON.stringify({
            usn: usn.trim().toUpperCase(),
            password,
          }),
        });
        if (auth && typeof auth.checkAuth === 'function') {
          await auth.checkAuth();
        }
      }
      navigate('/student/dashboard');
    } catch (err: any) {
      const msg = (err && typeof err.message === 'string' && err.message !== '[object Object]')
        ? err.message
        : (err?.detail?.message || 'Unable to complete sign up. Please check your USN and password.');
      setError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 p-4 text-slate-800">
      <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white/95 p-8 shadow-xl shadow-sky-500/10 backdrop-blur-xl">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-lg shadow-sky-600/30">
            <Sparkles className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-2xl font-black tracking-tight text-slate-900">Student Account Activation</h2>
          <p className="mt-1 text-sm text-slate-500">Sign up or set your password using your University Seat Number (USN)</p>
        </div>

        {error && (
          <div className="mt-5 flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleActivate} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700">University Seat Number (USN)</label>
            <input
              type="text"
              required
              value={usn}
              onChange={(e) => setUsn(e.target.value)}
              placeholder="e.g. 1MS21CS001"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm uppercase text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Set Account Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Confirm Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Confirm password"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-600/30 transition hover:bg-sky-500 disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            {isSubmitting ? 'Entering Portal...' : 'Sign Up / Activate & Enter Portal'}
          </button>
        </form>

        <div className="mt-6 border-t border-sky-100 pt-5 text-center text-xs text-slate-500">
          Already have an account?{' '}
          <Link to="/login" className="font-bold text-sky-600 hover:text-sky-700">
            Sign In here
          </Link>
        </div>
      </div>
    </div>
  );
};
export default ActivateStudentPage;
