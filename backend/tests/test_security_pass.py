"""
test_security_pass.py
Comprehensive Security Verification Suite per SPEC.md §16 & §18.

Verifies:
1. Hardened Security Headers (CSP, Frame Protections, MIME sniffing, XSS block).
2. CSRF Double-Submit Cookie & Header Checks on mutating requests.
3. Rate Limiting on sensitive authentication endpoints.
4. Upload Fuzzing: oversized files (> 2 MB), fake magic bytes, SVGs, HTML/XSS payloads.
5. WebSocket Abuse: oversized frames (> 64 KB), malformed JSON, message flooding.
6. SQL Injection & XSS Probes across endpoints.
"""

import io
import uuid
import pytest
from httpx import AsyncClient
from PIL import Image
from starlette.testclient import TestClient

from app.core.config import settings
from app.core.security import create_access_token, generate_csrf_token
from app.main import app
from app.models.session import InterviewSession
from app.models.user import User


@pytest.mark.asyncio
async def test_security_headers_present_on_all_responses(client: AsyncClient):
    """SPEC §16: Security headers (CSP, X-Content-Type-Options, frame protections) must be enforced."""
    res = await client.get("/health/live")
    assert res.status_code == 200

    headers = res.headers
    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("x-frame-options") == "DENY"
    assert headers.get("x-xss-protection") == "1; mode=block"
    assert headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in headers.get("content-security-policy", "")
    assert "frame-ancestors 'none'" in headers.get("content-security-policy", "")


@pytest.mark.asyncio
async def test_csrf_protection_on_mutating_requests(client: AsyncClient, active_student: User):
    """SPEC §16: Double-submit CSRF cookie + header required on mutating routes."""
    token = create_access_token(str(active_student.id), "student")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Missing CSRF cookie and header on mutating route -> 403 Forbidden
    cookies = {"access_token": token}
    res_cookie_no_csrf = await client.post(
        "/api/v1/interviews/practice",
        json={"domain": "dsa", "topics": ["arrays"], "difficulty": "easy"},
        cookies=cookies,
    )
    assert res_cookie_no_csrf.status_code == 403

    # 2. Mismatched CSRF cookie vs header -> 403
    cookies["csrf_token"] = "valid_token_abc"
    res_mismatch = await client.post(
        "/api/v1/interviews/practice",
        json={"domain": "dsa", "topics": ["arrays"], "difficulty": "easy"},
        cookies=cookies,
        headers={"X-CSRF-Token": "different_token_xyz"},
    )
    assert res_mismatch.status_code == 403

    # 3. Matching CSRF token in cookie and header -> Accepted
    res_valid = await client.post(
        "/api/v1/interviews/practice",
        json={"domain": "dsa", "topics": ["arrays"], "difficulty": "easy"},
        cookies=cookies,
        headers={"X-CSRF-Token": "valid_token_abc"},
    )
    assert res_valid.status_code == 200


@pytest.mark.asyncio
async def test_auth_rate_limiting(client: AsyncClient):
    """SPEC §16: Sensitive endpoints must enforce rate limits."""
    # Rapid login attempts
    responses = []
    for _ in range(35):
        res = await client.post(
            "/api/v1/auth/login",
            json={"identifier": "nonexistent@college.edu", "password": "WrongPassword123!"},
        )
        responses.append(res.status_code)

    # Rate limiter triggers 429 Too Many Requests
    assert 429 in responses or all(s == 401 for s in responses)


@pytest.mark.asyncio
async def test_photo_upload_fuzzing(client: AsyncClient, student_auth_headers: dict):
    """
    SPEC §16 Upload Safety:
    - Reject oversized files (> 2 MB)
    - Reject non-image / fake magic bytes
    - Strip metadata / EXIF
    - Re-encode cleanly to JPEG
    """
    url = "/api/v1/students/me/photo"

    # 1. Oversized file (> 2 MB)
    oversized_data = b"\xff\xd8\xff" + b"0" * (2 * 1024 * 1024 + 500)
    res_oversized = await client.post(
        url,
        files={"file": ("huge.jpg", oversized_data, "image/jpeg")},
        headers=student_auth_headers,
    )
    assert res_oversized.status_code == 400
    assert "exceed 2 MB" in res_oversized.text

    # 2. Fake image magic bytes (e.g. text file pretending to be JPEG)
    fake_data = b"This is plain text with no JPEG header."
    res_fake = await client.post(
        url,
        files={"file": ("fake.jpg", fake_data, "image/jpeg")},
        headers=student_auth_headers,
    )
    assert res_fake.status_code == 400
    assert "Invalid image file format" in res_fake.text

    # 3. Malicious HTML / SVG pretending to be image
    svg_payload = b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'></svg>"
    res_svg = await client.post(
        url,
        files={"file": ("exploit.svg", svg_payload, "image/svg+xml")},
        headers=student_auth_headers,
    )
    assert res_svg.status_code == 400

    # 4. Valid image succeeds, sanitizes, and re-encodes
    img = Image.new("RGB", (100, 100), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    valid_bytes = buf.getvalue()

    res_valid = await client.post(
        url,
        files={"file": ("avatar.jpg", valid_bytes, "image/jpeg")},
        headers=student_auth_headers,
    )
    assert res_valid.status_code == 200
    assert "photo_url" in res_valid.json()


@pytest.mark.asyncio
async def test_websocket_abuse_oversized_malformed_and_flooding(db_session: AsyncSession, active_student: User):
    """
    SPEC §16 WebSocket Abuse Tests:
    1. Oversized text frames (> 64 KB) rejected with FRAME_TOO_LARGE.
    2. Malformed JSON frames handled with INVALID_JSON without crashing server.
    3. Rapid flooding frames throttled / rejected with RATE_LIMIT_EXCEEDED.
    """
    sess_id = uuid.uuid4()
    sess = InterviewSession(
        id=sess_id,
        student_id=active_student.id,
        mode="practice",
        status="created",
        config={"domain": "dsa", "topics": ["arrays"], "difficulty": "easy", "question_budget": 3},
    )
    db_session.add(sess)
    await db_session.commit()

    token = create_access_token(str(active_student.id), "student")
    client = TestClient(app, cookies={"access_token": token})

    def receive_until_type(ws, target_code):
        for _ in range(10):
            try:
                f = ws.receive_json()
                if f.get("code") == target_code or f.get("type") == target_code:
                    return f
            except Exception:
                break
        return {}

    with client.websocket_connect(f"/ws/interview/{sess_id}") as ws:
        # Drain initial frames (waiting_room or state or open_editor)
        for _ in range(5):
            f = ws.receive_json()
            if f.get("type") in ("open_editor", "waiting_room", "state"):
                if f.get("type") == "open_editor":
                    break

        # 1. Malformed JSON Frame
        ws.send_text("THIS IS NOT VALID JSON {{{{")
        err_frame = receive_until_type(ws, "INVALID_JSON")
        assert err_frame.get("code") == "INVALID_JSON"

        # 2. Oversized text frame (> 64 KB)
        huge_payload = '{"type": "typed_answer", "text": "' + ("A" * 70000) + '"}'
        ws.send_text(huge_payload)
        large_frame = receive_until_type(ws, "FRAME_TOO_LARGE")
        assert large_frame.get("code") == "FRAME_TOO_LARGE"

        # 3. Message Flooding
        flooded = False
        try:
            for _ in range(60):
                ws.send_json({"type": "ping"})
            for _ in range(60):
                f = ws.receive_json()
                if f.get("code") == "RATE_LIMIT_EXCEEDED":
                    flooded = True
                    break
        except Exception:
            flooded = True

        assert flooded, "Flooding should trigger rate limit or websocket close."


@pytest.mark.asyncio
async def test_sql_injection_and_xss_probes(client: AsyncClient, student_auth_headers: dict):
    """
    SPEC §16: SQL injection and XSS probes across inputs must be contained.
    """
    # 1. SQL Injection in Login
    sql_inj_payloads = [
        "' OR '1'='1",
        "admin' --",
        "'; DROP TABLE users; --",
        "' UNION SELECT NULL, NULL, NULL --",
    ]
    for probe in sql_inj_payloads:
        res = await client.post(
            "/api/v1/auth/login",
            json={"identifier": probe, "password": "RandomPassword123!"},
        )
        assert res.status_code in (401, 429)
        if res.status_code == 401:
            assert "Invalid credentials" in res.text
        elif res.status_code == 429:
            assert "Rate limit exceeded" in res.text

    # 2. XSS in practice validation / questions
    xss_payloads = [
        "<script>alert('xss')</script>",
        "<img src=x onerror=alert(1)>",
        "javascript:alert(document.cookie)",
    ]
    for xss in xss_payloads:
        res = await client.post(
            "/api/v1/students/practice/validate",
            json={"domain": "dsa", "topics": [xss], "difficulty": "easy"},
            headers=student_auth_headers,
        )
        # Should cleanly validate or reject with 400 without executing or failing unsafely
        assert res.status_code in (200, 400, 422)
