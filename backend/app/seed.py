"""
Clean, comprehensive database seed and reset script for the AI Interview Platform.
Removes all random/dummy test data, sets up pristine classrooms and faculty,
enrolls verified students, populates the problem pool with diverse curated questions,
and configures published interview templates.
"""

import asyncio
from datetime import datetime, timedelta, timezone
import uuid
from sqlalchemy import and_, delete, select
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models import (
    AuditLog,
    Classroom,
    ClassroomFaculty,
    Enrollment,
    IntegrityEvent,
    InterviewSession,
    InterviewTemplate,
    Problem,
    Question,
    Scorecard,
    Submission,
    Turn,
    User,
)
from app.services.problems.curated_bank import CURATED_DSA_PROBLEMS, CURATED_WEB_TASKS
from app.services.problems.pool import problem_pool


async def reset_and_seed():
    print("🧹 Cleaning database of test-polluted records and stale sessions...")
    async with AsyncSessionLocal() as session:
        # Delete dependent session data
        await session.execute(delete(Submission))
        await session.execute(delete(Turn))
        await session.execute(delete(Scorecard))
        await session.execute(delete(Question))
        await session.execute(delete(IntegrityEvent))
        await session.execute(delete(InterviewSession))

        # Delete classrooms, enrollments, templates
        await session.execute(delete(Enrollment))
        await session.execute(delete(ClassroomFaculty))
        await session.execute(delete(InterviewTemplate))
        await session.execute(delete(Classroom))

        # Delete all existing problems to clear out duplicates
        await session.execute(delete(Problem))

        # Delete dummy/test users
        await session.execute(
            delete(User).where(
                User.email.like("dr.pending%")
                | User.email.like("faculty_%")
                | User.name.like("%Test%")
                | User.name.like("%WebSocket%")
                | (User.role == "student")
            )
        )
        await session.commit()
        print("  ✓ Database cleaned.")

        # ----------------------------------------------------------------------
        # 1. ADMIN USER
        # ----------------------------------------------------------------------
        admin = (await session.execute(select(User).where(User.email == "admin@college.edu"))).scalar_one_or_none()
        if not admin:
            admin = User(
                role="admin",
                name="Dean of Academics",
                email="admin@college.edu",
                password_hash=hash_password("Admin123!"),
                status="active",
            )
            session.add(admin)
            await session.flush()
        print("  ✓ Admin: admin@college.edu / Admin123!")

        # ----------------------------------------------------------------------
        # 2. FACULTY USERS
        # ----------------------------------------------------------------------
        f1 = (await session.execute(select(User).where(User.email == "dr.sharma@college.edu"))).scalar_one_or_none()
        if not f1:
            f1 = User(
                role="faculty",
                name="Dr. Rajesh Sharma",
                email="dr.sharma@college.edu",
                department="Computer Science & Engineering",
                password_hash=hash_password("Password123!"),
                status="active",
            )
            session.add(f1)
            await session.flush()

        f2 = (await session.execute(select(User).where(User.email == "prof.patel@college.edu"))).scalar_one_or_none()
        if not f2:
            f2 = User(
                role="faculty",
                name="Prof. Anita Patel",
                email="prof.patel@college.edu",
                department="Information Science & Engineering",
                password_hash=hash_password("Password123!"),
                status="active",
            )
            session.add(f2)
            await session.flush()
        print("  ✓ Faculty 1: dr.sharma@college.edu / Password123!")
        print("  ✓ Faculty 2: prof.patel@college.edu / Password123!")

        # ----------------------------------------------------------------------
        # 3. PRISTINE CLASSROOMS
        # ----------------------------------------------------------------------
        c1 = Classroom(
            name="CSE-2026-A",
            year=3,
            section="A",
            capacity=40,
            created_by=admin.id,
        )
        c2 = Classroom(
            name="CSE-2026-B",
            year=3,
            section="B",
            capacity=40,
            created_by=admin.id,
        )
        c3 = Classroom(
            name="ISE-2026-A",
            year=3,
            section="A",
            capacity=35,
            created_by=admin.id,
        )
        session.add_all([c1, c2, c3])
        await session.flush()

        # Assign Faculty Slots
        session.add(ClassroomFaculty(classroom_id=c1.id, faculty_id=f1.id, slot=1))
        session.add(ClassroomFaculty(classroom_id=c1.id, faculty_id=f2.id, slot=2))
        session.add(ClassroomFaculty(classroom_id=c2.id, faculty_id=f1.id, slot=1))
        session.add(ClassroomFaculty(classroom_id=c3.id, faculty_id=f2.id, slot=1))
        await session.flush()
        print(f"  ✓ Classrooms created: {c1.name}, {c2.name}, {c3.name}")

        # ----------------------------------------------------------------------
        # 4. STUDENTS & ENROLLMENTS
        # ----------------------------------------------------------------------
        student_specs = [
            ("1MS21CS001", "Aarav Sharma"),
            ("1MS21CS002", "Diya Rao"),
            ("1MS21CS003", "Rohan Verma"),
            ("1MS21CS004", "Ananya Iyer"),
            ("1MS21CS005", "Kavya Nair"),
            ("1MS21CS006", "Aditya Kulkarni"),
            ("1MS21CS007", "Sneha Reddy"),
            ("1MS21CS008", "Vikram Joshi"),
        ]

        students = []
        for usn, name in student_specs:
            s = (await session.execute(select(User).where(User.usn == usn))).scalar_one_or_none()
            if not s:
                s = User(
                    role="student",
                    usn=usn,
                    name=name,
                    year=3,
                    department="Computer Science & Engineering",
                    password_hash=hash_password("Password123!"),
                    status="active",
                )
                session.add(s)
                await session.flush()
            else:
                s.password_hash = hash_password("Password123!")
                s.name = name
                s.status = "active"
                await session.flush()

            # Enroll in CSE-2026-A
            session.add(Enrollment(classroom_id=c1.id, student_id=s.id))
            students.append(s)

        await session.flush()
        print(f"  ✓ {len(students)} Students enrolled in {c1.name} (USN 1MS21CS001-008, Password: Password123!)")

        # ----------------------------------------------------------------------
        # 5. DIVERSE PROBLEM POOL SEEDING
        # ----------------------------------------------------------------------
        print("🌱 Seeding Problem Pool with diverse DSA & Web questions from Curated Bank...")
        dsa_count = 0
        for category, diff_map in CURATED_DSA_PROBLEMS.items():
            for diff, prob in diff_map.items():
                await problem_pool.save_dsa_problem(session, prob, {"source": "curated_bank", "category": category})
                dsa_count += 1

        web_count = 0
        for key, task in CURATED_WEB_TASKS.items():
            await problem_pool.save_web_task(session, task, {"source": "curated_bank", "key": key})
            web_count += 1

        print(f"  ✓ Seeded {dsa_count} distinct DSA problems and {web_count} distinct Web tasks into Problem Pool.")

        # ----------------------------------------------------------------------
        # 6. INTERVIEW TEMPLATES
        # ----------------------------------------------------------------------
        # Published Template 1 (DSA Core)
        t1 = InterviewTemplate(
            classroom_id=c1.id,
            created_by=f1.id,
            title="DSA Core & Dynamic Programming",
            domain="dsa",
            topics=["two pointers & sliding window", "arrays & hashing", "dynamic programming (basics)", "trees & BST"],
            difficulty="medium",
            seniority="junior",
            question_budget=4,
            focus_notes="Focus on clean edge case handling, optimal space-time trade-offs, and clear communication.",
            status="published",
            published_at=datetime.now(timezone.utc) - timedelta(days=2),
            version=1,
        )
        session.add(t1)

        # Published Template 2 (Full-Stack Web)
        t2 = InterviewTemplate(
            classroom_id=c1.id,
            created_by=f2.id,
            title="Full-Stack Web (React & Node.js)",
            domain="web",
            topics=[
                "React (components, props/state, hooks, effects, rendering)",
                "Express (routing, middleware, REST design, JWT auth, error handling)",
                "CSS (flexbox, grid, responsive)",
                "HTML & semantic markup",
            ],
            difficulty="easy",
            seniority="fresher",
            question_budget=4,
            focus_notes="Emphasize responsive layout, component lifecycle, and secure authentication.",
            status="published",
            published_at=datetime.now(timezone.utc) - timedelta(days=1),
            version=1,
        )
        session.add(t2)

        # Draft Template 3 (System Coding)
        t3 = InterviewTemplate(
            classroom_id=c1.id,
            created_by=f1.id,
            title="Advanced Algorithms & System Coding",
            domain="dsa",
            topics=["graphs (BFS/DFS)", "heaps", "greedy"],
            difficulty="hard",
            seniority="mid",
            question_budget=3,
            focus_notes="In-depth graph traversal and algorithmic optimization.",
            status="draft",
            version=1,
        )
        session.add(t3)

        # Published Template in Classroom B
        t4 = InterviewTemplate(
            classroom_id=c2.id,
            created_by=f1.id,
            title="Backend Systems & Database Design",
            domain="web",
            topics=["Node.js", "Express", "MongoDB"],
            difficulty="medium",
            seniority="junior",
            question_budget=3,
            focus_notes="REST API architecture and database queries.",
            status="published",
            published_at=datetime.now(timezone.utc) - timedelta(hours=12),
            version=1,
        )
        session.add(t4)
        await session.flush()
        print(f"  ✓ Interview Templates seeded: '{t1.title}', '{t2.title}', '{t3.title}', '{t4.title}'")

        # ----------------------------------------------------------------------
        # 7. REALISTIC STUDENT INTERVIEW PERFORMANCE (Template 1)
        # ----------------------------------------------------------------------
        # Student 0 (Aarav): Completed, Strong (8.8/10)
        s0_sess = InterviewSession(
            student_id=students[0].id,
            template_id=t1.id,
            mode="published",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(days=1, hours=3),
            ended_at=datetime.now(timezone.utc) - timedelta(days=1, hours=2),
            config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
        )
        session.add(s0_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=s0_sess.id,
            overall_recommendation="Strong",
            scores={
                "overall": 8.8,
                "problem_solving": 9.0,
                "code_quality": 8.5,
                "communication": 9.0,
                "concept_knowledge": 8.5,
                "complexity_awareness": 9.0,
            },
            summary={
                "strengths": ["Optimal O(N) sliding window implementation", "Clear articulation of recurrence relations"],
                "improvement_areas": ["Could handle extreme edge cases slightly faster"],
            },
        ))

        # Student 1 (Diya): Completed, Good (7.6/10) with tab switch event
        s1_sess = InterviewSession(
            student_id=students[1].id,
            template_id=t1.id,
            mode="published",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(days=1, hours=5),
            ended_at=datetime.now(timezone.utc) - timedelta(days=1, hours=4),
            config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
        )
        session.add(s1_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=s1_sess.id,
            overall_recommendation="Good",
            scores={
                "overall": 7.6,
                "problem_solving": 8.0,
                "code_quality": 7.5,
                "communication": 7.5,
                "concept_knowledge": 7.5,
                "complexity_awareness": 7.5,
            },
            summary={
                "strengths": ["Clean two pointers code structure", "Handled duplicate elements correctly"],
                "improvement_areas": ["Slow to transition from brute force to optimal lookup"],
            },
        ))
        session.add(IntegrityEvent(
            session_id=s1_sess.id,
            type="tab_hidden",
            meta={"duration_seconds": 3},
            occurred_at=datetime.now(timezone.utc) - timedelta(days=1, hours=4, minutes=30),
        ))

        # Student 2 (Rohan): Completed, Borderline (6.4/10)
        s2_sess = InterviewSession(
            student_id=students[2].id,
            template_id=t1.id,
            mode="published",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(hours=18),
            ended_at=datetime.now(timezone.utc) - timedelta(hours=17),
            config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
        )
        session.add(s2_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=s2_sess.id,
            overall_recommendation="Borderline",
            scores={
                "overall": 6.4,
                "problem_solving": 6.0,
                "code_quality": 6.5,
                "communication": 6.5,
                "concept_knowledge": 6.5,
                "complexity_awareness": 6.5,
            },
            summary={
                "strengths": ["Good grasp of array indexing"],
                "improvement_areas": ["Struggled with tree traversal boundaries and recursion depth"],
            },
        ))

        # Student 3 (Ananya): Completed, Strong (9.2/10)
        s3_sess = InterviewSession(
            student_id=students[3].id,
            template_id=t1.id,
            mode="published",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(hours=12),
            ended_at=datetime.now(timezone.utc) - timedelta(hours=11),
            config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
        )
        session.add(s3_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=s3_sess.id,
            overall_recommendation="Strong",
            scores={
                "overall": 9.2,
                "problem_solving": 9.5,
                "code_quality": 9.0,
                "communication": 9.5,
                "concept_knowledge": 9.0,
                "complexity_awareness": 9.0,
            },
            summary={
                "strengths": ["Flawless BST validation logic", "Proactive time complexity analysis and memoization"],
                "improvement_areas": ["None significant"],
            },
        ))

        # Student 4 (Kavya): Completed, Good (7.8/10)
        s4_sess = InterviewSession(
            student_id=students[4].id,
            template_id=t1.id,
            mode="published",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(hours=8),
            ended_at=datetime.now(timezone.utc) - timedelta(hours=7),
            config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
        )
        session.add(s4_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=s4_sess.id,
            overall_recommendation="Good",
            scores={
                "overall": 7.8,
                "problem_solving": 8.0,
                "code_quality": 7.5,
                "communication": 8.0,
                "concept_knowledge": 7.5,
                "complexity_awareness": 8.0,
            },
            summary={
                "strengths": ["Solid explanation of BST properties and stack operations"],
                "improvement_areas": ["Needed minor hint for optimal coin change state transition"],
            },
        ))

        # Student 0 (Aarav) Practice Session
        prac_sess = InterviewSession(
            student_id=students[0].id,
            template_id=None,
            mode="practice",
            status="completed",
            started_at=datetime.now(timezone.utc) - timedelta(days=3),
            ended_at=datetime.now(timezone.utc) - timedelta(days=3, minutes=-35),
            config={"domain": "dsa", "difficulty": "easy", "question_budget": 2},
        )
        session.add(prac_sess)
        await session.flush()
        session.add(Scorecard(
            session_id=prac_sess.id,
            overall_recommendation="Good",
            scores={
                "overall": 8.0,
                "problem_solving": 8.0,
                "code_quality": 8.0,
                "communication": 8.0,
                "concept_knowledge": 8.0,
                "complexity_awareness": 8.0,
            },
            summary={"strengths": ["Comfortable with two-sum array problems", "Modular code style"]},
        ))

        await session.commit()
        print("\n✨ Database Reset & Seeding Complete!")
        print("===============================================================")
        print("  Classroom:       CSE-2026-A (Year 3, Section A)")
        print("  Faculty:         Dr. Rajesh Sharma (dr.sharma@college.edu)")
        print("                   Prof. Anita Patel (prof.patel@college.edu)")
        print("                   Password: Password123!")
        print("  Admin:           admin@college.edu / Admin123!")
        print("  Students:        1MS21CS001 to 1MS21CS008 / Password123!")
        print("  Problem Pool:    Seeded with diverse Curated Bank problems")
        print("===============================================================\n")


if __name__ == "__main__":
    asyncio.run(reset_and_seed())
