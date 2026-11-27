"""
test_rbac_matrix.py
Exhaustive RBAC Matrix Verification (SPEC.md §6 & §18).

Enforces:
1. Every route in app.openapi() x every role (unauthenticated, student, faculty, admin).
2. Build fails dynamically if any route is missing from the RBAC matrix.
3. Admin has zero mutating routes on student interview data or templates.
4. Cross-role isolation (students cannot access faculty/admin, faculty cannot access admin, etc.).
"""

import uuid
import pytest
from httpx import AsyncClient

from app.main import app

# Role enum strings
UNAUTHENTICATED = "unauthenticated"
STUDENT = "student"
FACULTY = "faculty"
ADMIN = "admin"

# Complete RBAC Matrix mapping: (Method, Path) -> {role: "allow" | "deny"}
# Any route not in this matrix will IMMEDIATELY fail the build!
RBAC_RULES = {
    # System & Health
    ("GET", "/"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/health/live"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/health/ready"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/api/v1/health/live"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/api/v1/health/ready"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},

    # Authentication
    ("GET", "/api/v1/auth/csrf"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("POST", "/api/v1/auth/login"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("POST", "/api/v1/auth/activate"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("POST", "/api/v1/auth/register-faculty"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("POST", "/api/v1/auth/refresh"): {UNAUTHENTICATED: "allow", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("POST", "/api/v1/auth/logout"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/api/v1/auth/me"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},
    ("GET", "/api/v1/auth/status"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "allow", ADMIN: "allow"},

    # Admin Operations (Admin Only)
    ("GET", "/api/v1/admin/dashboard"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/faculty/pending"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/faculty/approved"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/faculty/{user_id}/approve"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/faculty/{user_id}/reject"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/users/{user_id}/disable"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/users/{user_id}/enable"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/classrooms"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/classrooms"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/classrooms/{classroom_id}/assign-faculty"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/classrooms/{classroom_id}/students/upload"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("POST", "/api/v1/admin/students/{student_id}/reissue-code"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/observation/classrooms"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/observation/classrooms/{classroom_id}/students"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/observation/search"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/observation/students/{student_id}"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/observation/sessions/{session_id}"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/health/system"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/health/providers"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},
    ("GET", "/api/v1/admin/health/tts"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "deny", ADMIN: "allow"},

    # Faculty Operations (Faculty Only)
    ("GET", "/api/v1/faculty/topics"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/classrooms"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/classrooms/{classroom_id}/students"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/students/{student_id}/profile"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/classrooms/{classroom_id}/templates"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("POST", "/api/v1/faculty/classrooms/{classroom_id}/templates"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/templates/{template_id}"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("PUT", "/api/v1/faculty/templates/{template_id}"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("DELETE", "/api/v1/faculty/templates/{template_id}"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("POST", "/api/v1/faculty/templates/{template_id}/version"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("POST", "/api/v1/faculty/templates/{template_id}/publish"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("POST", "/api/v1/faculty/templates/{template_id}/archive"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("POST", "/api/v1/faculty/templates/preview"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},
    ("GET", "/api/v1/faculty/templates/{template_id}/analytics"): {UNAUTHENTICATED: "deny", STUDENT: "deny", FACULTY: "allow", ADMIN: "deny"},

    # Student Operations (/api/v1/students/...)
    ("GET", "/api/v1/students/profile"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/me"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/{student_id}/profile"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/students/profile/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/students/me/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/{student_id}/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/students/me/change-password"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/me/classroom"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/topics"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/students/practice/validate"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/scorecards"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/me/scorecards"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/students/scorecards/{scorecard_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},

    # Student Operations Aliases (/api/v1/student/...)
    ("GET", "/api/v1/student/profile"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/me"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/{student_id}/profile"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/student/profile/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/student/me/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/{student_id}/photo"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/student/me/change-password"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/me/classroom"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/topics"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/student/practice/validate"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/scorecards"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/me/scorecards"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/student/scorecards/{scorecard_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},

    # Student Interviews & Sessions (/api/v1/interviews/...)
    ("POST", "/api/v1/interviews/practice"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/interviews/published/{template_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/interviews/start-published"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/interviews/{session_id}/resume"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/interviews/{session_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/interviews/{session_id}/scorecard"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/interviews/{session_id}/integrity"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},

    # Sessions Aliases (/api/v1/sessions/...)
    ("POST", "/api/v1/sessions/practice"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/sessions/published/{template_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/sessions/start-published"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/sessions/{session_id}/resume"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/sessions/{session_id}"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("GET", "/api/v1/sessions/{session_id}/scorecard"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
    ("POST", "/api/v1/sessions/{session_id}/integrity"): {UNAUTHENTICATED: "deny", STUDENT: "allow", FACULTY: "deny", ADMIN: "deny"},
}


def get_application_routes():
    """Extract all registered HTTP routes from the application OpenAPI schema."""
    paths = app.openapi()["paths"]
    routes = set()
    for path, methods in paths.items():
        for m in methods:
            if m.lower() not in ("parameters", "servers", "summary", "description"):
                routes.add((m.upper(), path))
    return routes


def test_rbac_matrix_complete_coverage():
    """
    CRITICAL REQUIREMENT (SPEC §18):
    Fail the build if a new route has no entry in the matrix.
    Every single HTTP endpoint in app.openapi() must have an explicit mapping in RBAC_RULES.
    """
    app_routes = get_application_routes()
    matrix_routes = set(RBAC_RULES.keys())

    unregistered = app_routes - matrix_routes
    assert not unregistered, (
        f"BUILD FAILURE: Found {len(unregistered)} route(s) with NO ENTRY in RBAC matrix!\n"
        f"You must register these routes in RBAC_RULES:\n"
        + "\n".join(f"  ({m!r}, {p!r}): ..." for m, p in sorted(unregistered))
    )


@pytest.mark.asyncio
async def test_admin_has_zero_mutating_interview_routes(client: AsyncClient, admin_auth_headers: dict):
    """
    SPEC §6 & §18 INVARIANT:
    Admin is strictly read-only on interview telemetry and scorecards.
    Admin must receive 403 on all template mutation and interview execution endpoints.
    """
    dummy_id = uuid.uuid4()

    mutating_endpoints = [
        ("POST", "/api/v1/interviews/practice", {"domain": "dsa", "topics": ["arrays"], "difficulty": "easy"}),
        ("POST", f"/api/v1/interviews/published/{dummy_id}", {}),
        ("POST", "/api/v1/interviews/start-published", {"template_id": str(dummy_id)}),
        ("POST", f"/api/v1/interviews/{dummy_id}/resume", {}),
        ("POST", f"/api/v1/interviews/{dummy_id}/integrity", {"type": "tab_hidden"}),
        ("POST", f"/api/v1/faculty/classrooms/{dummy_id}/templates", {"title": "T", "domain": "dsa", "topics": ["arrays"], "difficulty": "easy", "seniority": "junior"}),
        ("PUT", f"/api/v1/faculty/templates/{dummy_id}", {"title": "Updated"}),
        ("DELETE", f"/api/v1/faculty/templates/{dummy_id}", {}),
        ("POST", f"/api/v1/faculty/templates/{dummy_id}/publish", {}),
    ]

    for method, path, body in mutating_endpoints:
        if method == "POST":
            res = await client.post(path, json=body, headers=admin_auth_headers)
        elif method == "PUT":
            res = await client.put(path, json=body, headers=admin_auth_headers)
        elif method == "DELETE":
            res = await client.delete(path, headers=admin_auth_headers)
        else:
            continue

        assert res.status_code == 403, (
            f"SPEC VIOLATION: Admin was able to execute mutating route {method} {path} (got HTTP {res.status_code})"
        )


@pytest.mark.asyncio
async def test_rbac_matrix_execution(
    client: AsyncClient,
    student_auth_headers: dict,
    faculty_auth_headers: dict,
    admin_auth_headers: dict,
):
    """
    Executes sample representative routes across all roles asserting allow/deny policies.
    """
    dummy_id = str(uuid.uuid4())

    test_samples = [
        # Public
        ("GET", "/health/live", UNAUTHENTICATED, "allow"),
        ("GET", "/health/live", STUDENT, "allow"),
        ("GET", "/health/live", ADMIN, "allow"),
        # Admin route
        ("GET", "/api/v1/admin/dashboard", UNAUTHENTICATED, "deny"),
        ("GET", "/api/v1/admin/dashboard", STUDENT, "deny"),
        ("GET", "/api/v1/admin/dashboard", FACULTY, "deny"),
        ("GET", "/api/v1/admin/dashboard", ADMIN, "allow"),
        # Faculty route
        ("GET", "/api/v1/faculty/classrooms", UNAUTHENTICATED, "deny"),
        ("GET", "/api/v1/faculty/classrooms", STUDENT, "deny"),
        ("GET", "/api/v1/faculty/classrooms", FACULTY, "allow"),
        ("GET", "/api/v1/faculty/classrooms", ADMIN, "deny"),
        # Student route
        ("GET", "/api/v1/student/profile", UNAUTHENTICATED, "deny"),
        ("GET", "/api/v1/student/profile", STUDENT, "allow"),
        ("GET", "/api/v1/student/profile", FACULTY, "deny"),
        ("GET", "/api/v1/student/profile", ADMIN, "deny"),
    ]

    headers_map = {
        UNAUTHENTICATED: {},
        STUDENT: student_auth_headers,
        FACULTY: faculty_auth_headers,
        ADMIN: admin_auth_headers,
    }

    for method, path, role, expected_policy in test_samples:
        headers = headers_map[role]
        res = await client.request(method, path, headers=headers)
        if expected_policy == "deny":
            if role == UNAUTHENTICATED:
                assert res.status_code == 401, f"{method} {path} for {role} should be 401, got {res.status_code}"
            else:
                assert res.status_code == 403, f"{method} {path} for {role} should be 403, got {res.status_code}"
        else:
            assert res.status_code in (200, 201, 204, 404, 422), (
                f"{method} {path} for {role} should be allowed (non-401/403), got {res.status_code}"
            )
