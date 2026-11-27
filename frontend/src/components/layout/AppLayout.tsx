import React from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  BookOpen,
  LogOut,
  ShieldCheck,
  User as UserIcon,
  Sparkles,
  Eye,
  Activity,
} from 'lucide-react';

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navItems = {
    admin: [
      { name: 'Dashboard', path: '/admin/dashboard', icon: LayoutDashboard },
      { name: 'Observation Portal', path: '/admin/observation', icon: Eye },
      { name: 'Faculty Approvals', path: '/admin/faculty', icon: Users },
      { name: 'Classrooms', path: '/admin/classrooms', icon: GraduationCap },
      { name: 'System Health', path: '/admin/health', icon: Activity },
    ],
    faculty: [
      { name: 'My Classrooms', path: '/faculty/classrooms', icon: GraduationCap },
      { name: 'Templates', path: '/faculty/templates', icon: BookOpen },
    ],
    student: [
      { name: 'Dashboard', path: '/student/dashboard', icon: LayoutDashboard },
      { name: 'My Classroom', path: '/student/classroom', icon: GraduationCap },
      { name: 'Practice Setup', path: '/student/practice', icon: Sparkles },
      { name: 'Scorecards', path: '/student/scorecards', icon: BookOpen },
      { name: 'My Profile', path: '/student/profile', icon: UserIcon },
    ],
  };

  const currentNav = user ? navItems[user.role] || [] : [];

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-gradient-to-br from-sky-50/50 via-white to-blue-50/30 text-slate-800">
      {/* Sidebar */}
      <aside className="flex w-64 flex-col border-r border-sky-100 bg-white/95 backdrop-blur-md shadow-sm">
        <div className="flex h-16 items-center gap-3 border-b border-sky-100 px-6">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600 text-white shadow-md shadow-sky-600/20">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-sky-950">Interview AI</h1>
            <p className="text-xs text-sky-600 font-medium capitalize">{user?.role} Portal</p>
          </div>
        </div>

        <nav className="flex-1 space-y-1.5 p-4">
          {currentNav.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-sky-600 text-white shadow-md shadow-sky-600/20 font-semibold'
                    : 'text-slate-600 hover:bg-sky-50 hover:text-sky-700'
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.name}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-sky-100 bg-sky-50/40 p-4">
          <div className="mb-3 flex items-center gap-3 px-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-sky-100 text-xs font-bold text-sky-800 border border-sky-200">
              {user?.name?.charAt(0) || 'U'}
            </div>
            <div className="flex-1 overflow-hidden">
              <p className="truncate text-xs font-semibold text-slate-800">{user?.name}</p>
              <p className="truncate text-xs text-slate-500">{user?.email || user?.usn}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-rose-600 transition hover:bg-rose-50"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto bg-slate-50/50 p-8">
        <Outlet />
      </main>
    </div>
  );
};
