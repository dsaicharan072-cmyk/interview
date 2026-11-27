import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LoginPage } from '../pages/auth/LoginPage';
import { ActivateStudentPage } from '../pages/auth/ActivateStudentPage';
import { RegisterFacultyPage } from '../pages/auth/RegisterFacultyPage';
import { AwaitingApprovalPage } from '../pages/auth/AwaitingApprovalPage';
import { AuthProvider } from '../context/AuthContext';

// Mock the API client
vi.mock('../api/client', () => ({
  apiRequest: vi.fn().mockImplementation((path: string) => {
    if (path === '/auth/me') {
      return Promise.reject(new Error('Unauthenticated'));
    }
    return Promise.resolve({});
  }),
}));

describe('Auth Pages Render Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders LoginPage with inputs and action buttons', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('College Interview Portal')).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/1ms21cs001/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText('••••••••')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument();
    expect(screen.getByText(/activate with usn/i)).toBeInTheDocument();
  });

  it('renders ActivateStudentPage with USN and password fields', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <ActivateStudentPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Student Account Activation')).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/1ms21cs001/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/minimum 8 characters/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /activate & enter portal/i })).toBeInTheDocument();
  });

  it('renders RegisterFacultyPage with department and credentials', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <RegisterFacultyPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Faculty Registration')).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/rajesh sharma/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/professor@college\.edu/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /register faculty account/i })).toBeInTheDocument();
  });

  it('renders AwaitingApprovalPage with pending or restricted account view', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <AwaitingApprovalPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText(/account details/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign out/i })).toBeInTheDocument();
  });
});

describe('Admin Pages Render Tests', () => {
  it('renders AdminDashboard structure and metrics cards', async () => {
    const { AdminDashboard } = await import('../pages/admin/AdminDashboard');
    render(
      <MemoryRouter>
        <AuthProvider>
          <AdminDashboard />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Administrator Overview')).toBeInTheDocument();
    expect(screen.getByText('Pending Faculty')).toBeInTheDocument();
    expect(screen.getByText('Classrooms')).toBeInTheDocument();
  });

  it('renders ClassroomsPage with create button', async () => {
    const { ClassroomsPage } = await import('../pages/admin/ClassroomsPage');
    render(
      <MemoryRouter>
        <AuthProvider>
          <ClassroomsPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Classrooms & Rosters')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /create classroom/i })).toBeInTheDocument();
  });
});

describe('Faculty Phase 3 Pages Render Tests', () => {
  it('renders ClassroomLayoutView with smartboard and desk seating arrangement', async () => {
    const { ClassroomLayoutView } = await import('../pages/faculty/ClassroomLayoutView');
    const mockStudents = [
      {
        id: '1',
        name: 'Aarav Sharma',
        usn: '1MS21CS001',
        status: 'active',
        latest_interview_status: 'completed' as const,
        latest_score: 8.8,
        latest_recommendation: 'Strong',
      },
      {
        id: '2',
        name: 'Diya Rao',
        usn: '1MS21CS002',
        status: 'active',
        latest_interview_status: 'in progress' as const,
      },
    ];

    render(
      <ClassroomLayoutView
        classroomName="CSE-A-2026"
        year={3}
        section="A"
        students={mockStudents}
        onSelectStudent={() => {}}
      />
    );

    expect(screen.getByText(/Interactive Lecture Hall/i)).toBeInTheDocument();
    expect(screen.getByText(/Front Smartboard/i)).toBeInTheDocument();
    expect(screen.getByText('DESK #1')).toBeInTheDocument();
    expect(screen.getByText('Aarav Sharma')).toBeInTheDocument();
    expect(screen.getByText('1MS21CS001')).toBeInTheDocument();
    expect(screen.getByText('DESK #2')).toBeInTheDocument();
    expect(screen.getByText('Diya Rao')).toBeInTheDocument();
    expect(screen.getByText('8.8/10')).toBeInTheDocument();
  });

  it('renders FacultyDashboard header and the two paths', async () => {
    const { FacultyDashboard } = await import('../pages/faculty/FacultyDashboard');
    render(
      <MemoryRouter>
        <AuthProvider>
          <FacultyDashboard />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Faculty Classroom Portal')).toBeInTheDocument();
  });

  it('renders TemplatesPage header', async () => {
    const { TemplatesPage } = await import('../pages/faculty/TemplatesPage');
    render(
      <MemoryRouter>
        <AuthProvider>
          <TemplatesPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('All Classroom Templates')).toBeInTheDocument();
  });

  it('renders PublishConfirmDialog with single attempt warning and confirmation', async () => {
    const { PublishConfirmDialog } = await import('../pages/faculty/PublishConfirmDialog');
    const onConfirm = vi.fn();
    const onCancel = vi.fn();

    render(
      <PublishConfirmDialog
        templateTitle="Midterm DSA Assessment"
        classroomName="CSE-A-2026"
        onConfirm={onConfirm}
        onCancel={onCancel}
        isPublishing={false}
      />
    );

    expect(screen.getByText('Publish Assessment')).toBeInTheDocument();
    expect(screen.getByText(/Midterm DSA Assessment/i)).toBeInTheDocument();
    expect(screen.getByText(/Single Attempt:/i)).toBeInTheDocument();
    expect(screen.getByText(/Permanent Immutability:/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /confirm & publish/i })).toBeInTheDocument();
  });

  it('renders SampleQuestionModal with problem statement and code preview', async () => {
    const { SampleQuestionModal } = await import('../pages/faculty/SampleQuestionModal');
    const mockQuestion = {
      title: 'Reverse Linked List in K-Groups',
      domain: 'dsa',
      topic: 'Linked Lists',
      difficulty: 'medium',
      kind: 'coding',
      statement: 'Given the head of a linked list, reverse the nodes of the list k at a time.',
      examples: [{ input: 'head = [1,2,3,4,5], k = 2', output: '[2,1,4,3,5]' }],
      constraints: ['1 <= k <= n <= 5000'],
      starter_code: { python: 'def reverseKGroup(head, k):\n    pass' },
      rubric_snippet: { optimal: 'O(N) time and O(1) extra memory' },
    };

    render(
      <SampleQuestionModal
        question={mockQuestion}
        onClose={() => {}}
      />
    );

    expect(screen.getByText('Reverse Linked List in K-Groups')).toBeInTheDocument();
    expect(screen.getByText(/Problem Statement/i)).toBeInTheDocument();
    expect(screen.getByText(/reverse the nodes of the list k at a time/i)).toBeInTheDocument();
    expect(screen.getByText(/1 <= k <= n <= 5000/i)).toBeInTheDocument();
    expect(screen.getByText(/def reverseKGroup/i)).toBeInTheDocument();
  });
});

describe('Student Phase 4 Tests', () => {
  it('renders ConsentModal with mandatory disclosure text and agreement button', async () => {
    const { ConsentModal } = await import('../components/interview/ConsentModal');
    render(
      <ConsentModal
        isOpen={true}
        onAgree={() => {}}
        onCancel={() => {}}
      />
    );

    expect(screen.getByText('AI Processing & Data Privacy Disclosure')).toBeInTheDocument();
    expect(
      screen.getByText(/Transcripts and short audio clips are processed by third-party free-tier providers/i)
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /i understand & agree/i })
    ).toBeDisabled();
  });

  it('renders MicCheckModal with level meter and headphone recommendation', async () => {
    const { MicCheckModal } = await import('../components/interview/MicCheckModal');
    render(
      <MicCheckModal
        isOpen={true}
        onReady={() => {}}
        onCancel={() => {}}
        interviewTitle="Midterm DSA"
      />
    );

    expect(screen.getByText('Audio & Microphone Verification')).toBeInTheDocument();
    expect(screen.getByText(/Headphones Highly Recommended/i)).toBeInTheDocument();
    expect(screen.getByText(/Microphone Input Level/i)).toBeInTheDocument();
  });

  it('renders PracticeSetupPage with domain selection and parameter controls', async () => {
    const { PracticeSetupPage } = await import('../pages/student/PracticeSetupPage');
    render(
      <MemoryRouter>
        <AuthProvider>
          <PracticeSetupPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Configure Practice Interview')).toBeInTheDocument();
    expect(screen.getByText('Data Structures & Algorithms')).toBeInTheDocument();
    expect(screen.getByText('Full-Stack Web Development')).toBeInTheDocument();
    expect(screen.getByText(/Question Budget/i)).toBeInTheDocument();
  });

  it('renders StudentProfilePage with face card photo upload and password change', async () => {
    const { StudentProfilePage } = await import('../pages/student/StudentProfilePage');
    render(
      <MemoryRouter>
        <AuthProvider>
          <StudentProfilePage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('Candidate Profile & Settings')).toBeInTheDocument();
    expect(screen.getByText('Face Card Photo Upload')).toBeInTheDocument();
    expect(screen.getByText('Change Account Password')).toBeInTheDocument();
  });
});

describe('Student Phase 6 Interview Room Tests', () => {
  it('renders InterviewRoom with live indicator and connection setup', async () => {
    class MockWS {
      readyState = 1;
      send = vi.fn();
      close = vi.fn();
      onopen = vi.fn();
      onmessage = vi.fn();
      onerror = vi.fn();
      onclose = vi.fn();
    }
    vi.stubGlobal('WebSocket', MockWS);

    const { InterviewRoom } = await import('../pages/student/InterviewRoom');
    render(
      <MemoryRouter initialEntries={['/interview/11111111-2222-3333-4444-555555555555']}>
        <AuthProvider>
          <InterviewRoom />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText(/Connecting to Interview Room/i)).toBeInTheDocument();
  });
});



