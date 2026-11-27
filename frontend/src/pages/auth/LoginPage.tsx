import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ShieldCheck, GraduationCap, School, KeyRound, AlertCircle } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const [isStudent, setIsStudent] = useState<boolean>(true);
  const [identifier, setIdentifier] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const user = await login(identifier, password);
      if (user.role === 'admin') navigate('/admin/dashboard');
      else if (user.role === 'faculty') {
        if (user.status !== 'active') navigate('/status');
        else navigate('/faculty/classrooms');
      } else navigate('/student/dashboard');
    } catch (err: any) {
      setError(err.message || 'Invalid credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 p-4 text-slate-800">
      <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white/95 p-8 shadow-xl shadow-sky-500/10 backdrop-blur-xl">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-lg shadow-sky-600/30">
            <ShieldCheck className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-2xl font-black tracking-tight text-slate-900">College Interview Portal</h2>
          <p className="mt-1 text-sm text-slate-500">Sign in to access your technical interviews</p>
        </div>

        {/* Role Toggle Tabs */}
        <div className="mt-6 flex rounded-xl bg-sky-50/80 p-1 border border-sky-100">
          <button
            type="button"
            onClick={() => {
              setIsStudent(true);
              setError(null);
            }}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg py-2 text-xs font-bold transition ${
              isStudent
                ? 'bg-sky-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <GraduationCap className="h-4 w-4" />
            Student Login
          </button>
          <button
            type="button"
            onClick={() => {
              setIsStudent(false);
              setError(null);
            }}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg py-2 text-xs font-bold transition ${
              !isStudent
                ? 'bg-sky-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <School className="h-4 w-4" />
            Faculty / Admin
          </button>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700">
              {isStudent ? 'University Seat Number (USN)' : 'Institutional Email'}
            </label>
            <input
              type={isStudent ? 'text' : 'email'}
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={isStudent ? 'e.g. 1MS21CS001' : 'professor@college.edu'}
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-600/30 transition hover:bg-sky-500 disabled:opacity-50"
          >
            <KeyRound className="h-4 w-4" />
            {isSubmitting ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-6 flex flex-col gap-2.5 border-t border-sky-100 pt-5 text-center text-xs text-slate-500">
          {isStudent ? (
            <p>
              First time here or need an account?{' '}
              <Link to="/signup" className="font-bold text-sky-600 hover:text-sky-700">
                Sign Up / Activate with USN
              </Link>
            </p>
          ) : (
            <p>
              New faculty member?{' '}
              <Link to="/register-faculty" className="font-bold text-sky-600 hover:text-sky-700">
                Register for Approval
              </Link>
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
export default LoginPage;
