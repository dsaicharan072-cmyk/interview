import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../../api/client';
import { School, AlertCircle, CheckCircle2 } from 'lucide-react';

export const RegisterFacultyPage: React.FC = () => {
  const [name, setName] = useState<string>('');
  const [email, setEmail] = useState<string>('');
  const [department, setDepartment] = useState<string>('Computer Science');
  const [password, setPassword] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [isRegistered, setIsRegistered] = useState<boolean>(false);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await apiRequest('/auth/register-faculty', {
        method: 'POST',
        body: JSON.stringify({ name, email, department, password }),
      });
      setIsRegistered(true);
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isRegistered) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 p-4 text-slate-800">
        <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white/95 p-8 text-center shadow-xl shadow-sky-500/10 backdrop-blur-xl">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-200">
            <CheckCircle2 className="h-8 w-8" />
          </div>
          <h2 className="mt-4 text-xl font-bold text-slate-900">Registration Submitted</h2>
          <p className="mt-2 text-sm text-slate-600">
            Your registration is currently <strong className="text-amber-600 font-semibold">pending approval</strong> by the college administration.
          </p>
          <div className="mt-6">
            <Link
              to="/login"
              className="inline-block rounded-xl bg-sky-600 px-6 py-2.5 text-sm font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-500"
            >
              Back to Login
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 p-4 text-slate-800">
      <div className="w-full max-w-md rounded-3xl border border-sky-100 bg-white/95 p-8 shadow-xl shadow-sky-500/10 backdrop-blur-xl">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-lg shadow-sky-600/30">
            <School className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-2xl font-black tracking-tight text-slate-900">Faculty Registration</h2>
          <p className="mt-1 text-sm text-slate-500">Register with your institutional credentials</p>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-500" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleRegister} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700">Full Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Dr. Rajesh Sharma"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Institutional Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="professor@college.edu"
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Department</label>
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-sky-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            >
              <option value="Computer Science">Computer Science & Engineering</option>
              <option value="Information Science">Information Science & Engineering</option>
              <option value="Electronics">Electronics & Communication</option>
              <option value="AI & Data Science">AI & Data Science</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700">Password</label>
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

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-2.5 text-sm font-bold text-white shadow-lg shadow-sky-600/30 transition hover:bg-sky-500 disabled:opacity-50"
          >
            {isSubmitting ? 'Registering...' : 'Register Faculty Account'}
          </button>
        </form>

        <div className="mt-6 border-t border-sky-100 pt-5 text-center text-xs text-slate-500">
          Already registered?{' '}
          <Link to="/login" className="font-bold text-sky-600 hover:text-sky-700">
            Sign In here
          </Link>
        </div>
      </div>
    </div>
  );
};
export default RegisterFacultyPage;
