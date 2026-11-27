import csv
import io
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import generate_activation_code
from app.models.classroom import Classroom
from app.models.enrollment import Enrollment
from app.models.user import User
from app.schemas.student import ActivationCodeItem, CSVUploadResult


async def process_student_csv(
    db: AsyncSession,
    classroom_id: uuid.UUID,
    csv_content: str,
) -> CSVUploadResult:
    """
    Validates and ingests student cohort from CSV.
    Headers: usn, name, year, section.
    Enforces regex, duplicate checks, existing enrollment checks, and strict capacity limits.
    If rows exceed remaining capacity, rolls back and reports the overflow without partial import.
    """
    # 1. Fetch classroom and verify existence
    classroom_stmt = select(Classroom).where(Classroom.id == classroom_id)
    classroom_res = await db.execute(classroom_stmt)
    classroom = classroom_res.scalar_one_or_none()
    if not classroom:
        return CSVUploadResult(
            total_rows=0,
            imported_count=0,
            errors=["Classroom not found."],
        )

    # 2. Count existing enrollments
    count_stmt = select(func.count(Enrollment.id)).where(Enrollment.classroom_id == classroom_id)
    enrolled_count = (await db.execute(count_stmt)).scalar() or 0
    remaining_capacity = classroom.capacity - enrolled_count

    # 3. Parse CSV rows
    reader = csv.DictReader(io.StringIO(csv_content.strip()))
    if not reader.fieldnames:
        return CSVUploadResult(
            total_rows=0,
            imported_count=0,
            errors=["Empty or invalid CSV file format."],
        )

    # Normalize header names (lowercase, stripped)
    field_map = {f.strip().lower(): f for f in reader.fieldnames}
    required = ["usn", "name"]
    missing = [r for r in required if r not in field_map]
    if missing:
        return CSVUploadResult(
            total_rows=0,
            imported_count=0,
            errors=[f"Missing required CSV column(s): {', '.join(missing)}"],
        )

    usn_col = field_map["usn"]
    name_col = field_map["name"]
    year_col = field_map.get("year")
    section_col = field_map.get("section")

    usn_pattern = re.compile(settings.USN_REGEX, re.IGNORECASE)

    raw_rows = []
    seen_in_file = set()
    errors: List[str] = []

    row_index = 1
    for row in reader:
        row_index += 1
        raw_usn = (row.get(usn_col) or "").strip().upper()
        raw_name = (row.get(name_col) or "").strip()
        raw_year = (row.get(year_col) or "").strip() if year_col else ""
        raw_section = (row.get(section_col) or "").strip() if section_col else ""

        if not raw_usn:
            errors.append(f"Row {row_index}: Missing USN.")
            continue
        if not raw_name:
            errors.append(f"Row {row_index}: Missing student name.")
            continue

        # Regex check
        if not usn_pattern.match(raw_usn):
            errors.append(f"Row {row_index}: USN '{raw_usn}' does not match institutional format ({settings.USN_REGEX}).")
            continue

        # Intra-file duplicate check
        if raw_usn in seen_in_file:
            errors.append(f"Row {row_index}: Duplicate USN '{raw_usn}' inside uploaded file.")
            continue
        seen_in_file.add(raw_usn)

        # Parse year
        parsed_year = classroom.year
        if raw_year:
            try:
                y = int(raw_year)
                if 1 <= y <= 4:
                    parsed_year = y
            except ValueError:
                pass

        raw_rows.append({
            "usn": raw_usn,
            "name": raw_name,
            "year": parsed_year,
            "section": raw_section or classroom.section,
        })

    # If there are formatting/duplicate errors, abort before DB queries
    if errors:
        return CSVUploadResult(
            total_rows=len(raw_rows) + len(errors),
            imported_count=0,
            errors=errors,
        )

    # 4. Check if any student USN is already in another classroom or in database
    if raw_rows:
        all_usns = [r["usn"] for r in raw_rows]
        existing_stmt = select(User.usn).where(User.usn.in_(all_usns))
        existing_usns = set((await db.execute(existing_stmt)).scalars().all())
        for r in raw_rows:
            if r["usn"] in existing_usns:
                errors.append(f"Student with USN '{r['usn']}' already exists in system.")

    if errors:
        return CSVUploadResult(
            total_rows=len(raw_rows),
            imported_count=0,
            errors=errors,
        )

    # 5. Capacity Check: If row count exceeds remaining capacity, report overflow
    if len(raw_rows) > remaining_capacity:
        overflow_count = len(raw_rows) - remaining_capacity
        return CSVUploadResult(
            total_rows=len(raw_rows),
            imported_count=0,
            over_capacity=True,
            errors=[
                f"Classroom capacity overflow: classroom has capacity {classroom.capacity} with {enrolled_count} already enrolled. "
                f"Attempting to import {len(raw_rows)} rows exceeds available capacity by {overflow_count}."
            ],
        )

    # 6. Ingest students and generate one-time activation codes
    codes: List[ActivationCodeItem] = []
    expiry = datetime.now(timezone.utc) + timedelta(days=14)

    for item in raw_rows:
        plain_code, hashed_code = generate_activation_code()

        user = User(
            role="student",
            name=item["name"],
            usn=item["usn"],
            status="awaiting_activation",
            year=item["year"],
            activation_code_hash=hashed_code,
            activation_expires_at=expiry,
        )
        db.add(user)
        await db.flush()  # populate user.id

        enrollment = Enrollment(
            classroom_id=classroom_id,
            student_id=user.id,
        )
        db.add(enrollment)

        codes.append(
            ActivationCodeItem(
                usn=item["usn"],
                name=item["name"],
                activation_code=plain_code,
            )
        )

    await db.commit()

    return CSVUploadResult(
        total_rows=len(raw_rows),
        imported_count=len(raw_rows),
        over_capacity=False,
        codes=codes,
    )
