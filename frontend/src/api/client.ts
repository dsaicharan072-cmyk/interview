// Cookie helper to retrieve CSRF token
export function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp('(^|;\\s*)(' + name + ')=([^;]*)'));
  return match ? decodeURIComponent(match[3]) : null;
}

const API_BASE = '/api/v1';

// Client-side offline mock database for GitHub Pages & standalone demos
const MOCK_STORAGE_KEY = 'interview_platform_mock_state_v1';

interface MockDB {
  currentUser: any | null;
  users: any[];
  classrooms: any[];
  interviews: any[];
  scorecards: any[];
  templates: any[];
}

export function getMockDB(): MockDB {
  const defaultDB: MockDB = {
    currentUser: {
      id: 'demo-student-01',
      role: 'student',
      name: 'Charan (Demo Student)',
      email: 'charan.student@college.edu',
      usn: '1MS21CS001',
      status: 'active',
      department: 'Computer Science',
      year: 4,
    },
    users: [
      {
        id: 'demo-student-01',
        role: 'student',
        name: 'Charan (Demo Student)',
        email: 'charan.student@college.edu',
        usn: '1MS21CS001',
        status: 'active',
        department: 'Computer Science',
        year: 4,
      },
      {
        id: 'demo-faculty-01',
        role: 'faculty',
        name: 'Dr. Robert Smith',
        email: 'professor@college.edu',
        status: 'active',
        department: 'Computer Science',
      },
      {
        id: 'demo-admin-01',
        role: 'admin',
        name: 'Admin User',
        email: 'admin@college.edu',
        status: 'active',
      }
    ],
    classrooms: [
      {
        id: 'cls-cs401',
        name: 'CS401 - System Architecture & Distributed Systems',
        code: 'CS401',
        department: 'Computer Science',
        faculty_name: 'Dr. Robert Smith',
        student_count: 42,
      }
    ],
    interviews: [],
    scorecards: [
      {
        id: 'sc-demo-01',
        title: 'Full Stack & Data Structures Mock Assessment',
        interview_title: 'Full Stack & Data Structures Mock Assessment',
        type: 'practice',
        mode: 'practice',
        date: new Date(Date.now() - 86400000 * 2).toLocaleDateString(),
        created_at: new Date(Date.now() - 86400000 * 2).toISOString(),
        score: 92,
        overall_score: 92,
        duration: '28 mins',
        domain: 'Data Structures & Algorithms',
        status: 'completed',
        metrics: {
          problem_solving: 94,
          communication: 88,
          technical_accuracy: 95,
          code_quality: 90
        },
        feedback: 'Demonstrated deep understanding of optimal time complexity, hash tables, and system design trade-offs. Clear communication throughout the interview session.',
      }
    ],
    templates: [
      {
        id: 'tpl-dsa-1',
        title: 'Algorithms & LeetCode Assessment',
        role: 'Software Development Engineer',
        difficulty: 'Medium',
        status: 'published',
        questions_count: 5,
      }
    ]
  };

  try {
    const raw = localStorage.getItem(MOCK_STORAGE_KEY);
    if (!raw) {
      localStorage.setItem(MOCK_STORAGE_KEY, JSON.stringify(defaultDB));
      return defaultDB;
    }
    return JSON.parse(raw);
  } catch {
    return defaultDB;
  }
}

export function saveMockDB(db: MockDB) {
  try {
    localStorage.setItem(MOCK_STORAGE_KEY, JSON.stringify(db));
  } catch (err) {
    console.warn('Failed to save to localStorage:', err);
  }
}

function handleOfflineMockRequest<T = any>(endpoint: string, options: RequestInit = {}): T {
  const _method = (options.method || 'GET').toUpperCase();
  void _method;
  const db = getMockDB();
  let body: any = {};
  if (options.body && typeof options.body === 'string') {
    try {
      body = JSON.parse(options.body);
    } catch {
      body = {};
    }
  }

  // Auth: /auth/me
  if (endpoint === '/auth/me') {
    if (db.currentUser) return db.currentUser as T;
    // Default to student if not logged out
    const defaultStudent = db.users[0];
    db.currentUser = defaultStudent;
    saveMockDB(db);
    return defaultStudent as T;
  }

  // Auth: /auth/login
  if (endpoint === '/auth/login') {
    const identifier = (body.identifier || '').trim().toLowerCase();
    let found = db.users.find(
      (u) =>
        (u.email && u.email.toLowerCase() === identifier) ||
        (u.usn && u.usn.toLowerCase() === identifier)
    );
    if (!found) {
      // Auto-create/accept user in demo mode
      const isEmail = identifier.includes('@');
      found = {
        id: `user-${Date.now()}`,
        role: isEmail ? (identifier.includes('admin') ? 'admin' : 'faculty') : 'student',
        name: isEmail ? identifier.split('@')[0] : `Student (${identifier.toUpperCase()})`,
        email: isEmail ? identifier : `${identifier.toLowerCase()}@college.edu`,
        usn: isEmail ? undefined : identifier.toUpperCase(),
        status: 'active',
        department: 'Computer Science',
        year: 4,
      };
      db.users.push(found);
    }
    db.currentUser = found;
    saveMockDB(db);
    return found as T;
  }

  // Auth: /auth/activate (Student registration/activation)
  if (endpoint === '/auth/activate') {
    const usn = (body.usn || '1MS21CS001').trim().toUpperCase();
    let user = db.users.find((u) => u.usn === usn);
    if (!user) {
      user = {
        id: `student-${Date.now()}`,
        role: 'student',
        name: `Student (${usn})`,
        usn,
        email: `${usn.toLowerCase()}@college.edu`,
        status: 'active',
        department: 'Computer Science',
        year: 4,
      };
      db.users.push(user);
    } else {
      user.status = 'active';
    }
    db.currentUser = user;
    saveMockDB(db);
    return user as T;
  }

  // Auth: /auth/register-faculty
  if (endpoint === '/auth/register-faculty') {
    const facultyUser = {
      id: `faculty-${Date.now()}`,
      role: 'faculty',
      name: body.name || 'Professor',
      email: body.email || 'professor@college.edu',
      department: body.department || 'Computer Science',
      status: 'active',
    };
    db.users.push(facultyUser);
    db.currentUser = facultyUser;
    saveMockDB(db);
    return facultyUser as T;
  }

  // Auth: /auth/logout
  if (endpoint === '/auth/logout') {
    db.currentUser = null;
    saveMockDB(db);
    return { message: 'Logged out successfully' } as T;
  }

  // Student Classroom & Interiews
  if (endpoint === '/students/me/classroom' || endpoint === '/student/classrooms/interviews') {
    return {
      id: 'cls-cs401',
      name: 'CS401 - System Architecture & Distributed Systems',
      faculty_name: 'Dr. Robert Smith',
      upcoming_interviews: [
        {
          id: 'int-01',
          title: 'Distributed Systems & Microservices Mock',
          scheduled_at: new Date(Date.now() + 86400000).toISOString(),
          duration_mins: 45,
          status: 'upcoming',
        }
      ]
    } as T;
  }

  // Scorecards
  if (endpoint === '/students/me/scorecards' || endpoint === '/student/scorecards') {
    return db.scorecards as T;
  }

  if (endpoint.includes('/scorecard')) {
    return (db.scorecards[0] || {
      id: 'sc-default',
      overall_score: 90,
      metrics: { problem_solving: 90, communication: 90, code_quality: 90 },
      feedback: 'Excellent demonstration of concepts.',
    }) as T;
  }

  // Student Profile
  if (endpoint === '/students/me' || endpoint === '/student/profile') {
    return (db.currentUser || db.users[0]) as T;
  }

  // Topics
  if (endpoint === '/students/topics' || endpoint === '/faculty/topics') {
    return [
      { id: 'topic-dsa', name: 'Data Structures & Algorithms', count: 12 },
      { id: 'topic-sys', name: 'System Design & Distributed Systems', count: 8 },
      { id: 'topic-web', name: 'Full Stack Web Architecture', count: 10 },
      { id: 'topic-db', name: 'Database Engineering & Concurrency', count: 6 },
    ] as T;
  }

  // Practice setup & session initiation
  if (endpoint.includes('/practice') || endpoint.includes('/interviews') || endpoint.includes('/sessions/practice')) {
    // Handle GET /interviews/:id
    const idMatch = endpoint.match(/^\/interviews\/([^/]+)$/);
    if (idMatch && _method === 'GET') {
      const existing = (db.interviews || []).find((i: any) => i.id === idMatch[1] || i.session_id === idMatch[1]);
      if (existing) return existing as T;
    }

    const sid = `sess-${Date.now()}`;
    const session = {
      id: sid,
      session_id: sid,
      mode: 'practice',
      title: `${(body.domain || 'dsa').toUpperCase()} Practice Interview`,
      domain: body.domain || 'dsa',
      topics: Array.isArray(body.topics) ? body.topics : ['arrays', 'two pointers & sliding window'],
      difficulty: body.difficulty || 'medium',
      seniority: body.seniority || 'fresher',
      question_budget: body.question_budget || 4,
      status: 'active',
      started_at: new Date().toISOString(),
      room_url: '#',
    };
    db.interviews.push(session);
    saveMockDB(db);
    return session as T;
  }

  // Admin Dashboard & stats
  if (endpoint === '/admin/dashboard' || endpoint === '/admin/health/system') {
    return {
      total_students: 240,
      total_faculty: 18,
      interviews_conducted: 1350,
      average_score: 86.4,
      system_status: 'healthy',
      uptime: '99.98%',
    } as T;
  }

  // Admin / Faculty Classrooms
  if (endpoint === '/admin/classrooms' || endpoint === '/faculty/classrooms') {
    return db.classrooms as T;
  }

  // Fallback for any other endpoint
  return { success: true, message: 'Mock response OK' } as T;
}

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers || {});
  
  // Attach CSRF token on mutating requests if present in cookies
  if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(options.method?.toUpperCase() || 'GET')) {
    const csrfToken = getCookie('csrf_token');
    if (csrfToken && !headers.has('X-CSRF-Token')) {
      headers.set('X-CSRF-Token', csrfToken);
    }
  }

  // Ensure JSON content type unless body is FormData
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
      credentials: 'include', // Automatically sends and receives httpOnly auth cookies
    });
  } catch {
    // Network failure (e.g. static host without backend API server) -> run offline mock
    return handleOfflineMockRequest<T>(endpoint, options);
  }

  // If deployed statically on GitHub Pages or server returned 405 Method Not Allowed / 404
  if (response.status === 405 || (response.status === 404 && window.location.hostname.includes('github.io'))) {
    return handleOfflineMockRequest<T>(endpoint, options);
  }

  // If request failed with 401 Unauthorized, attempt transparent session refresh via refresh_token cookie
  if (
    response.status === 401 &&
    !endpoint.includes('/auth/login') &&
    !endpoint.includes('/auth/refresh') &&
    !endpoint.includes('/auth/logout')
  ) {
    try {
      const refreshResponse = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      });
      if (refreshResponse.ok) {
        // Token refreshed successfully; retry original request with updated cookies & CSRF
        const retryHeaders = new Headers(options.headers || {});
        const newCsrf = getCookie('csrf_token');
        if (newCsrf && ['POST', 'PUT', 'DELETE', 'PATCH'].includes(options.method?.toUpperCase() || 'GET')) {
          retryHeaders.set('X-CSRF-Token', newCsrf);
        }
        if (options.body && !(options.body instanceof FormData) && !retryHeaders.has('Content-Type')) {
          retryHeaders.set('Content-Type', 'application/json');
        }
        response = await fetch(`${API_BASE}${endpoint}`, {
          ...options,
          headers: retryHeaders,
          credentials: 'include',
        });
      }
    } catch {
      // If refresh attempt throws, proceed to normal error handling
    }
  }

  if (!response.ok) {
    // If running on github.io or static host and API is not present, gracefully fallback to mock
    if (window.location.hostname.includes('github.io') || window.location.hostname === 'localhost') {
      try {
        return handleOfflineMockRequest<T>(endpoint, options);
      } catch {
        // Fall through
      }
    }

    let errorDetail = 'An unexpected error occurred.';
    let parsedJson: any = null;
    try {
      parsedJson = await response.json();
      if (typeof parsedJson.detail === 'string') {
        errorDetail = parsedJson.detail;
      } else if (parsedJson.message) {
        errorDetail = parsedJson.message;
      } else if (parsedJson.detail?.message) {
        errorDetail = parsedJson.detail.message;
      } else if (parsedJson.detail?.errors && Array.isArray(parsedJson.detail.errors)) {
        errorDetail = parsedJson.detail.errors.join(', ');
      } else {
        errorDetail = JSON.stringify(parsedJson.detail || parsedJson);
      }
    } catch {
      errorDetail = `HTTP ${response.status}: ${response.statusText}`;
    }
    const err: any = new Error(errorDetail);
    err.status = response.status;
    if (parsedJson) {
      err.detail = parsedJson.detail;
      err.data = parsedJson;
    }
    throw err;
  }

  // If response is empty (e.g. 204 or logout)
  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    return (await response.json()) as T;
  }
  return (await response.text()) as unknown as T;
}
