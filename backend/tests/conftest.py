import asyncio
import os
import sys
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import AsyncGenerator
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Set environment variable before importing app modules
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_backend.db"
os.environ["MOCK_PROVIDERS"] = "true"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-purposes-only-32chars"

from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.user import User

from app.core import database as db_core
test_engine = db_core.engine
TestingSessionLocal = db_core.AsyncSessionLocal





@pytest_asyncio.fixture(scope="session", autouse=True)
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create fresh database tables for each test and yield session."""
    try:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception:
        await test_engine.dispose()
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    try:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    except Exception:
        await test_engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP async test client with database dependency override."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def admin_user(db_session: AsyncSession) -> User:
    """Fixture providing a verified admin user."""
    admin = User(
        role="admin",
        name="System Admin",
        email="admin@college.edu",
        password_hash=hash_password("adminpassword123"),
        status="active",
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    return admin


@pytest_asyncio.fixture(scope="function")
async def approved_faculty(db_session: AsyncSession) -> User:
    """Fixture providing an approved faculty user."""
    faculty = User(
        role="faculty",
        name="Prof. Sharma",
        email="sharma@college.edu",
        department="Computer Science",
        password_hash=hash_password("facultypassword123"),
        status="active",
    )
    db_session.add(faculty)
    await db_session.commit()
    await db_session.refresh(faculty)
    return faculty


@pytest_asyncio.fixture(scope="function")
async def pending_faculty(db_session: AsyncSession) -> User:
    """Fixture providing a pending faculty user awaiting approval."""
    faculty = User(
        role="faculty",
        name="Prof. Verma",
        email="verma@college.edu",
        department="Information Science",
        password_hash=hash_password("facultypassword123"),
        status="pending_approval",
    )
    db_session.add(faculty)
    await db_session.commit()
    await db_session.refresh(faculty)
    return faculty


@pytest_asyncio.fixture(scope="function")
async def active_student(db_session: AsyncSession) -> User:
    """Fixture providing an active student user."""
    student = User(
        role="student",
        name="Rahul Verma",
        usn="1MS21CS001",
        year=3,
        password_hash=hash_password("studentpassword123"),
        status="active",
    )
    db_session.add(student)
    await db_session.commit()
    await db_session.refresh(student)
    return student


@pytest_asyncio.fixture(scope="function")
def admin_auth_headers(admin_user: User) -> dict:
    token = create_access_token(str(admin_user.id), admin_user.role)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(scope="function")
def faculty_auth_headers(approved_faculty: User) -> dict:
    token = create_access_token(str(approved_faculty.id), approved_faculty.role)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(scope="function")
def student_auth_headers(active_student: User) -> dict:
    token = create_access_token(str(active_student.id), active_student.role)
    return {"Authorization": f"Bearer {token}"}
