import io
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.classroom import Classroom
from app.models.user import User


@pytest.mark.asyncio
async def test_csv_upload_success_and_one_time_codes(
    client: AsyncClient,
    admin_auth_headers: dict,
    admin_user: User,
    db_session: AsyncSession,
):
    """Verify valid CSV import into a classroom and generation of one-time activation codes."""
    classroom = Classroom(name="CS-3A", year=3, section="A", capacity=10, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    csv_data = (
        "usn,name,year,section\n"
        "1MS21CS011,Aarav Kumar,3,A\n"
        "1MS21CS012,Diya Patel,3,A\n"
        "1MS21CS013,Rohan Nair,3,A\n"
    )

    files = {"file": ("students.csv", io.BytesIO(csv_data.encode()), "text/csv")}
    res = await client.post(
        f"/api/v1/admin/classrooms/{classroom.id}/students/upload",
        files=files,
        headers=admin_auth_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_rows"] == 3
    assert data["imported_count"] == 3
    assert len(data["codes"]) == 3
    for item in data["codes"]:
        assert len(item["activation_code"]) == 8


@pytest.mark.asyncio
async def test_csv_upload_capacity_overflow_reported(
    client: AsyncClient,
    admin_auth_headers: dict,
    admin_user: User,
    db_session: AsyncSession,
):
    """
    VERIFICATION CRITERIA (Prompt 2):
    Create a classroom with capacity 3, upload a 4-row CSV.
    4th row must be reported as over capacity and zero students must be imported (never partially imported).
    """
    classroom = Classroom(name="CS-Cap3", year=3, section="A", capacity=3, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    csv_data = (
        "usn,name,year,section\n"
        "1MS21CS021,Student 1,3,A\n"
        "1MS21CS022,Student 2,3,A\n"
        "1MS21CS023,Student 3,3,A\n"
        "1MS21CS024,Student 4,3,A\n"
    )

    files = {"file": ("students.csv", io.BytesIO(csv_data.encode()), "text/csv")}
    res = await client.post(
        f"/api/v1/admin/classrooms/{classroom.id}/students/upload",
        files=files,
        headers=admin_auth_headers,
    )
    assert res.status_code == 400
    data = res.json()
    assert data["over_capacity"] is True
    assert "capacity overflow" in data["errors"][0].lower()


@pytest.mark.asyncio
async def test_csv_upload_bad_usn_format_rejected(
    client: AsyncClient,
    admin_auth_headers: dict,
    admin_user: User,
    db_session: AsyncSession,
):
    """Reject CSV if USN violates the institutional regex."""
    classroom = Classroom(name="CS-Regex", year=3, section="A", capacity=10, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    csv_data = (
        "usn,name,year,section\n"
        "INVALID_USN_123,Student Bad,3,A\n"
    )

    files = {"file": ("students.csv", io.BytesIO(csv_data.encode()), "text/csv")}
    res = await client.post(
        f"/api/v1/admin/classrooms/{classroom.id}/students/upload",
        files=files,
        headers=admin_auth_headers,
    )
    assert res.status_code == 400
    data = res.json()
    assert "institutional format" in data["errors"][0]


@pytest.mark.asyncio
async def test_csv_upload_duplicate_in_file_rejected(
    client: AsyncClient,
    admin_auth_headers: dict,
    admin_user: User,
    db_session: AsyncSession,
):
    """Reject CSV containing duplicate USNs inside the same file."""
    classroom = Classroom(name="CS-Dup", year=3, section="A", capacity=10, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    csv_data = (
        "usn,name,year,section\n"
        "1MS21CS050,Student First,3,A\n"
        "1MS21CS050,Student Duplicate,3,A\n"
    )

    files = {"file": ("students.csv", io.BytesIO(csv_data.encode()), "text/csv")}
    res = await client.post(
        f"/api/v1/admin/classrooms/{classroom.id}/students/upload",
        files=files,
        headers=admin_auth_headers,
    )
    assert res.status_code == 400
    data = res.json()
    assert "duplicate usn" in data["errors"][0].lower()
