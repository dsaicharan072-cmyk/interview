import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { AppLayout } from './components/layout/AppLayout';

// Auth Pages
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterFacultyPage } from './pages/auth/RegisterFacultyPage';
import { ActivateStudentPage } from './pages/auth/ActivateStudentPage';
import { AwaitingApprovalPage } from './pages/auth/AwaitingApprovalPage';

// Admin Pages
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { FacultyApprovals } from './pages/admin/FacultyApprovals';
import { ClassroomsPage } from './pages/admin/ClassroomsPage';
import { AdminObservationPage } from './pages/admin/AdminObservationPage';
import { AdminSystemHealthPage } from './pages/admin/AdminSystemHealthPage';

// Faculty Pages
import { FacultyDashboard } from './pages/faculty/FacultyDashboard';
import { TemplatesPage } from './pages/faculty/TemplatesPage';

// Student Pages
import { StudentHome } from './pages/student/StudentHome';
import { StudentClassroomPage } from './pages/student/StudentClassroomPage';
import { PracticeSetupPage } from './pages/student/PracticeSetupPage';
import { StudentScorecardsPage } from './pages/student/StudentScorecardsPage';
import { StudentProfilePage } from './pages/student/StudentProfilePage';
import { InterviewRoom } from './pages/student/InterviewRoom';


const RootRedirect: React.FC = () => {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-gradient-to-br from-sky-50 via-white to-blue-50 text-slate-900">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-sky-600 border-t-transparent" />
          <p className="text-sm font-medium text-sky-800">Loading Interview AI...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role === 'faculty' && user.status !== 'active') {
    return <Navigate to="/status" replace />;
  }

  if (user.role === 'admin') return <Navigate to="/admin/dashboard" replace />;
  if (user.role === 'faculty') return <Navigate to="/faculty/classrooms" replace />;
  if (user.role === 'student') return <Navigate to="/student/dashboard" replace />;

  return <Navigate to="/login" replace />;
};

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public Auth Routes */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterFacultyPage />} />
          <Route path="/register-faculty" element={<RegisterFacultyPage />} />
          <Route path="/activate" element={<ActivateStudentPage />} />
          <Route path="/signup" element={<ActivateStudentPage />} />
          <Route path="/sign-up" element={<ActivateStudentPage />} />
          <Route path="/status" element={<AwaitingApprovalPage />} />

          {/* Root dynamic redirect */}
          <Route path="/" element={<RootRedirect />} />

          {/* Admin Protected Routes */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/admin/dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboard />} />
            <Route path="observation" element={<AdminObservationPage />} />
            <Route path="faculty" element={<FacultyApprovals />} />
            <Route path="classrooms" element={<ClassroomsPage />} />
            <Route path="health" element={<AdminSystemHealthPage />} />
          </Route>

          {/* Faculty Protected Routes */}
          <Route
            path="/faculty"
            element={
              <ProtectedRoute allowedRoles={['faculty']}>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/faculty/classrooms" replace />} />
            <Route path="classrooms" element={<FacultyDashboard />} />
            <Route path="templates" element={<TemplatesPage />} />
          </Route>

          {/* Student Protected Routes */}
          <Route
            path="/student"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/student/dashboard" replace />} />
            <Route path="dashboard" element={<StudentHome />} />
            <Route path="classroom" element={<StudentClassroomPage />} />
            <Route path="practice" element={<PracticeSetupPage />} />
            <Route path="scorecards" element={<StudentScorecardsPage />} />
            <Route path="profile" element={<StudentProfilePage />} />
          </Route>

          {/* Dedicated Full-Screen Immersive Interview Room */}
          <Route
            path="/interview/:sessionId"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <InterviewRoom />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/interview/:sessionId"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <InterviewRoom />
              </ProtectedRoute>
            }
          />

          {/* Fallback route */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;
