import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import getpass
import sys
import uuid
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.integrity import IntegrityEvent
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.template import InterviewTemplate
from app.models.turn import Turn
from app.models.user import User


async def create_admin(email: str, name: str, password: str):
    """Create an administrator account directly in the database."""
    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.email == email.strip().lower())
        existing = (await session.execute(stmt)).scalar_one_or_none()
        if existing:
            print(f"Error: User with email '{email}' already exists.")
            sys.exit(1)

        admin = User(
            role="admin",
            name=name.strip(),
            email=email.strip().lower(),
            password_hash=hash_password(password),
            status="active",
        )
        session.add(admin)
        await session.commit()
        print(f"Successfully created admin account: {admin.email} (ID: {admin.id})")


async def seed_demo():
    """Seed comprehensive demo data for reviewing Phase 3 faculty and student portals."""
    async with AsyncSessionLocal() as session:
        print("🌱 Seeding Demo College Environment for Phase 3...")

        # 1. Admin
        admin_email = "admin@college.edu"
        admin = (await session.execute(select(User).where(User.email == admin_email))).scalar_one_or_none()
        if not admin:
            admin = User(
                role="admin",
                name="Dean of Academics",
                email=admin_email,
                password_hash=hash_password("Admin123!"),
                status="active",
            )
            session.add(admin)
            await session.flush()
            print(f"  ✓ Admin created: {admin_email} / Admin123!")

        # 2. Two Approved Faculty (Slot 1 and Slot 2)
        f1_email = "dr.sharma@college.edu"
        f1 = (await session.execute(select(User).where(User.email == f1_email))).scalar_one_or_none()
        if not f1:
            f1 = User(
                role="faculty",
                name="Dr. Rajesh Sharma",
                email=f1_email,
                department="Computer Science & Engineering",
                password_hash=hash_password("Password123!"),
                status="active",
            )
            session.add(f1)
            await session.flush()
            print(f"  ✓ Faculty 1 (Slot 1) created: {f1_email} / Password123!")

        f2_email = "prof.patel@college.edu"
        f2 = (await session.execute(select(User).where(User.email == f2_email))).scalar_one_or_none()
        if not f2:
            f2 = User(
                role="faculty",
                name="Prof. Anita Patel",
                email=f2_email,
                department="Information Science & Engineering",
                password_hash=hash_password("Password123!"),
                status="active",
            )
            session.add(f2)
            await session.flush()
            print(f"  ✓ Faculty 2 (Slot 2) created: {f2_email} / Password123!")

        # 3. Demo Classroom
        c_stmt = select(Classroom).where(Classroom.name == "CSE-A-2026", Classroom.year == 3, Classroom.section == "A")
        classroom = (await session.execute(c_stmt)).scalar_one_or_none()
        if not classroom:
            classroom = Classroom(
                name="CSE-A-2026",
                year=3,
                section="A",
                capacity=40,
                created_by=admin.id,
            )
            session.add(classroom)
            await session.flush()
            print(f"  ✓ Classroom created: {classroom.name} (Capacity: 40)")

        # Assign Faculty Slots
        slot1_stmt = select(ClassroomFaculty).where(ClassroomFaculty.classroom_id == classroom.id, ClassroomFaculty.slot == 1)
        if not (await session.execute(slot1_stmt)).scalar_one_or_none():
            session.add(ClassroomFaculty(classroom_id=classroom.id, faculty_id=f1.id, slot=1))
        slot2_stmt = select(ClassroomFaculty).where(ClassroomFaculty.classroom_id == classroom.id, ClassroomFaculty.slot == 2)
        if not (await session.execute(slot2_stmt)).scalar_one_or_none():
            session.add(ClassroomFaculty(classroom_id=classroom.id, faculty_id=f2.id, slot=2))
        await session.flush()
        print("  ✓ Faculty Slot 1 & Slot 2 assigned to classroom")

        # 4. 8 Students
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
            s_stmt = select(User).where(User.usn == usn)
            student = (await session.execute(s_stmt)).scalar_one_or_none()
            if not student:
                student = User(
                    role="student",
                    usn=usn,
                    name=name,
                    year=3,
                    password_hash=hash_password("Password123!"),
                    status="active",
                )
                session.add(student)
                await session.flush()
                # Enroll in classroom
                session.add(Enrollment(classroom_id=classroom.id, student_id=student.id))
            students.append(student)
        await session.flush()
        print(f"  ✓ 8 Students created & enrolled (USN: 1MS21CS001-008, Password: Password123!)")

        # 5. Published Interview Template
        tpl_stmt = select(InterviewTemplate).where(
            InterviewTemplate.classroom_id == classroom.id,
            InterviewTemplate.title == "DSA Core & Dynamic Programming",
        )
        pub_template = (await session.execute(tpl_stmt)).scalar_one_or_none()
        if not pub_template:
            pub_template = InterviewTemplate(
                classroom_id=classroom.id,
                created_by=f1.id,
                title="DSA Core & Dynamic Programming",
                domain="dsa",
                topics=["arrays", "two pointers & sliding window", "dynamic programming (basics)", "trees & BST"],
                difficulty="medium",
                seniority="junior",
                question_budget=4,
                focus_notes="Focus on clean edge case handling and time complexity trade-offs.",
                status="published",
                published_at=datetime.now(timezone.utc) - timedelta(days=2),
                version=1,
            )
            session.add(pub_template)
            await session.flush()
            print("  ✓ Published Template: 'DSA Core & Dynamic Programming' created")

        # 6. Draft Interview Template
        draft_stmt = select(InterviewTemplate).where(
            InterviewTemplate.classroom_id == classroom.id,
            InterviewTemplate.title == "Full-Stack Web (React & Node.js)",
        )
        if not (await session.execute(draft_stmt)).scalar_one_or_none():
            draft_template = InterviewTemplate(
                classroom_id=classroom.id,
                created_by=f2.id,
                title="Full-Stack Web (React & Node.js)",
                domain="web",
                topics=[
                    "HTML & semantic markup",
                    "CSS (flexbox, grid, responsive)",
                    "React (components, props/state, hooks, effects, rendering)",
                    "Express (routing, middleware, REST design, JWT auth, error handling)",
                ],
                difficulty="easy",
                seniority="fresher",
                question_budget=4,
                focus_notes="Emphasize responsive layout and component lifecycle.",
                status="draft",
                version=1,
            )
            session.add(draft_template)
            await session.flush()
            print("  ✓ Draft Template: 'Full-Stack Web (React & Node.js)' created")

        # 7. Seed Student Interview Sessions & Scorecards for Published Template
        # Student 0 (Aarav): Completed, Strong (Score: 8.8)
        s0_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[0].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s0_sess:
            s0_sess = InterviewSession(
                student_id=students[0].id,
                template_id=pub_template.id,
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
                    "problem_solving": 9.0,
                    "code_quality": 8.5,
                    "communication": 9.0,
                    "concept_knowledge": 8.5,
                    "complexity_awareness": 9.0,
                },
                summary={
                    "strengths": ["Excellent recursive reasoning", "Clear explanation of O(N) space trade-off"],
                    "improvement_areas": ["Could optimize base case check earlier"],
                },
            ))

        # Student 1 (Diya): Completed, Good (Score: 7.6) with integrity event
        s1_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[1].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s1_sess:
            s1_sess = InterviewSession(
                student_id=students[1].id,
                template_id=pub_template.id,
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
                    "problem_solving": 8.0,
                    "code_quality": 7.5,
                    "communication": 7.0,
                    "concept_knowledge": 8.0,
                    "complexity_awareness": 7.5,
                },
                summary={
                    "strengths": ["Clean two pointers implementation", "Handled edge cases"],
                    "improvement_areas": ["Slow to identify sliding window invariant"],
                },
            ))
            session.add(IntegrityEvent(
                session_id=s1_sess.id,
                type="tab_hidden",
                meta={"duration_seconds": 4},
                occurred_at=datetime.now(timezone.utc) - timedelta(days=1, hours=4, minutes=30),
            ))

        # Student 2 (Rohan): Completed, Borderline (Score: 6.2)
        s2_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[2].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s2_sess:
            s2_sess = InterviewSession(
                student_id=students[2].id,
                template_id=pub_template.id,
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
                    "problem_solving": 6.0,
                    "code_quality": 6.5,
                    "communication": 6.5,
                    "concept_knowledge": 6.0,
                    "complexity_awareness": 6.0,
                },
                summary={
                    "strengths": ["Understood array traversal"],
                    "improvement_areas": ["Struggled with DP memoization table initialization"],
                },
            ))

        # Student 3 (Ananya): Completed, Strong (Score: 9.2)
        s3_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[3].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s3_sess:
            s3_sess = InterviewSession(
                student_id=students[3].id,
                template_id=pub_template.id,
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
                    "problem_solving": 9.5,
                    "code_quality": 9.0,
                    "communication": 9.5,
                    "concept_knowledge": 9.0,
                    "complexity_awareness": 9.0,
                },
                summary={
                    "strengths": ["Flawless BST validation logic", "Proactive complexity analysis"],
                    "improvement_areas": ["None significant"],
                },
            ))

        # Student 4 (Kavya): Completed, Good (Score: 7.8)
        s4_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[4].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s4_sess:
            s4_sess = InterviewSession(
                student_id=students[4].id,
                template_id=pub_template.id,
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
                    "problem_solving": 8.0,
                    "code_quality": 7.5,
                    "communication": 8.0,
                    "concept_knowledge": 7.5,
                    "complexity_awareness": 8.0,
                },
                summary={
                    "strengths": ["Solid explanation of BST properties"],
                    "improvement_areas": ["Needed hint for optimal DP transition"],
                },
            ))

        # Student 5 (Aditya): In Progress
        s5_sess = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[5].id, InterviewSession.template_id == pub_template.id
        ))).scalar_one_or_none()
        if not s5_sess:
            s5_sess = InterviewSession(
                student_id=students[5].id,
                template_id=pub_template.id,
                mode="published",
                status="in_progress",
                started_at=datetime.now(timezone.utc) - timedelta(minutes=25),
                config={"domain": "dsa", "difficulty": "medium", "question_budget": 4},
            )
            session.add(s5_sess)

        # 8. Practice Sessions for Student 0 (Aarav) so trends can be plotted
        prac1 = (await session.execute(select(InterviewSession).where(
            InterviewSession.student_id == students[0].id, InterviewSession.mode == "practice"
        ))).first()
        if not prac1:
            prac_sess = InterviewSession(
                student_id=students[0].id,
                template_id=None,
                mode="practice",
                status="completed",
                started_at=datetime.now(timezone.utc) - timedelta(days=5),
                ended_at=datetime.now(timezone.utc) - timedelta(days=5, minutes=-40),
                config={"domain": "dsa", "difficulty": "easy", "question_budget": 3},
            )
            session.add(prac_sess)
            await session.flush()
            session.add(Scorecard(
                session_id=prac_sess.id,
                overall_recommendation="Good",
                scores={
                    "problem_solving": 8.0,
                    "code_quality": 7.5,
                    "communication": 8.0,
                    "concept_knowledge": 8.0,
                    "complexity_awareness": 7.5,
                },
                summary={"strengths": ["Initial practice run", "Comfortable with arrays"]},
            ))

        await session.commit()
        print("\n✨ Demo Environment Successfully Seeded!")
        print("---------------------------------------------------------------")
        print("  Faculty Slot 1:  dr.sharma@college.edu  /  Password123!")
        print("  Faculty Slot 2:  prof.patel@college.edu /  Password123!")
        print("  Admin Login:     admin@college.edu      /  Admin123!")
        print("  Students:        1MS21CS001 - 008       /  Password123!")
        print("  Classroom:       CSE-A-2026 (Year 3, Section A)")
        print("---------------------------------------------------------------\n")


async def generate_problem_pool(domain: str, topic: str, difficulty: str, count: int, resume: bool):
    """Generate and validate problems via ProblemGenerator, persisting them to the database pool."""
    from app.services.problems import problem_generator, problem_pool

    print(f"🚀 Generating problem pool for Domain='{domain}', Topic='{topic}', Difficulty='{difficulty}', Count={count}...")
    async with AsyncSessionLocal() as session:
        for i in range(1, count + 1):
            print(f"[{i}/{count}] Generating and validating problem...")
            if domain == "dsa":
                prob = await problem_generator.generate_dsa_problem(topic=topic, difficulty=difficulty, db=session)
                print(f"  ✓ Validated DSA Problem: '{prob.title}'")
                print(f"    - Constraints: {prob.constraints}")
                print(f"    - Visible Tests: {len(prob.visible_tests)}")
                print(f"    - Test Inputs Executed & Validated: {len(prob.test_inputs)}")
            else:
                prob = await problem_generator.generate_web_task(kind="web_node_express", topic=topic, difficulty=difficulty, db=session)
                print(f"  ✓ Validated Web Task: '{prob.title}'")

        counts = await problem_pool.count_pool(session)
        print(f"\n📊 Updated Problem Pool Status: {counts}")


async def test_judge0(language: str = "cpp", source: str = None):
    """Run a test program through Judge0 execution sandbox."""
    from app.services.execution import judge0_provider

    print(f"⚡ Testing Judge0 execution for language: '{language}'...")
    if not source:
        if language in ("cpp", "c++"):
            source = (
                "#include <iostream>\n"
                "#include <vector>\n"
                "#include <numeric>\n"
                "using namespace std;\n\n"
                "int main() {\n"
                "    int n;\n"
                "    if (cin >> n) {\n"
                "        vector<long long> v(n);\n"
                "        for (int i = 0; i < n; ++i) cin >> v[i];\n"
                "        long long sum = 0;\n"
                "        for (long long x : v) sum += x;\n"
                "        cout << \"Sum: \" << sum << endl;\n"
                "    }\n"
                "    return 0;\n"
                "}\n"
            )
            stdin = "5\n10 20 30 40 50\n"
        elif language == "python":
            source = (
                "import sys\n\n"
                "data = sys.stdin.read().split()\n"
                "if data:\n"
                "    nums = [int(x) for x in data[1:]]\n"
                "    print('Sum:', sum(nums))\n"
            )
            stdin = "5 10 20 30 40 50\n"
        elif language in ("javascript", "js"):
            source = (
                "const fs = require('fs');\n"
                "const data = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/);\n"
                "if (data.length > 1) {\n"
                "    const sum = data.slice(1).reduce((acc, x) => acc + parseInt(x), 0);\n"
                "    console.log('Sum:', sum);\n"
                "}\n"
            )
            stdin = "5 10 20 30 40 50\n"
        else:
            source = "int main() { return 0; }"
            stdin = ""
    else:
        stdin = "5\n10 20 30 40 50\n"

    result = await judge0_provider.run(language=language, source=source, stdin=stdin)
    print(f"Result Status:      {result.status}")
    print(f"Execution Time:     {result.time_s:.4f}s")
    print(f"Memory Used:        {result.memory_kb} KB")
    print(f"Exit Code:          {result.exit_code}")
    if result.compile_output:
        print(f"Compile Output:     {result.compile_output}")
    print(f"Stdout:\n{result.stdout}")
    if result.stderr:
        print(f"Stderr:\n{result.stderr}")


async def export_transcripts(output_path: str):
    """
    Offline data export CLI per SPEC.md §16.
    Exports all interview sessions, turns, and scorecards to a structured JSONL archive.
    """
    import json
    async with AsyncSessionLocal() as session:
        stmt = select(InterviewSession)
        sessions = (await session.execute(stmt)).scalars().all()
        print(f"Exporting {len(sessions)} interview sessions to {output_path}...")

        exported_count = 0
        with open(output_path, "w", encoding="utf-8") as f:
            for s in sessions:
                t_stmt = select(Turn).where(Turn.session_id == s.id).order_by(Turn.idx)
                turns = (await session.execute(t_stmt)).scalars().all()

                sc_stmt = select(Scorecard).where(Scorecard.session_id == s.id)
                scorecard = (await session.execute(sc_stmt)).scalar_one_or_none()

                record = {
                    "session_id": str(s.id),
                    "student_id": str(s.student_id),
                    "mode": s.mode,
                    "status": s.status,
                    "started_at": s.started_at.isoformat() if s.started_at else None,
                    "ended_at": s.ended_at.isoformat() if s.ended_at else None,
                    "turns": [
                        {
                            "idx": t.idx,
                            "speaker": t.speaker,
                            "text": t.text,
                            "normalized_text": t.normalized_text,
                            "language_detected": t.language_detected,
                            "stt_confidence": t.stt_confidence,
                            "created_at": t.created_at.isoformat() if t.created_at else None,
                        }
                        for t in turns
                    ],
                    "scorecard": {
                        "id": str(scorecard.id),
                        "overall_recommendation": scorecard.overall_recommendation,
                        "scores": scorecard.scores,
                        "generated_at": scorecard.generated_at.isoformat() if scorecard.generated_at else None,
                    } if scorecard else None,
                }
                f.write(json.dumps(record) + "\n")
                exported_count += 1

        print(f"✓ Export complete: {exported_count} sessions exported to {output_path}.")


async def purge_transcripts(retention_days: int):
    """
    Offline data purge CLI per SPEC.md §16.
    Permanently deletes raw turns and transcript text older than retention_days.
    Preserves numerical scorecards and metadata.
    """
    from sqlalchemy import delete
    from datetime import datetime, timedelta, timezone

    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    print(f"Purging turns older than {retention_days} days (cutoff: {cutoff.isoformat()})...")

    async with AsyncSessionLocal() as session:
        del_stmt = delete(Turn).where(Turn.created_at < cutoff)
        result = await session.execute(del_stmt)
        await session.commit()
        deleted_count = result.rowcount
        print(f"✓ Purge complete: {deleted_count} turn records permanently deleted per data minimization policy.")


def main():
    parser = argparse.ArgumentParser(description="AI Interview Platform Management CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # create-admin command
    admin_parser = subparsers.add_parser("create-admin", help="Create an administrator account")
    admin_parser.add_argument("--email", type=str, help="Admin institutional email")
    admin_parser.add_argument("--name", type=str, help="Admin full name")
    admin_parser.add_argument("--password", type=str, help="Admin account password")

    # seed-demo command
    subparsers.add_parser("seed-demo", help="Seed a demo classroom, faculty, and students with scorecards")

    # generate-problem-pool command
    pool_parser = subparsers.add_parser("generate-problem-pool", help="Generate and validate problem pool (SPEC §10.2)")
    pool_parser.add_argument("--domain", type=str, default="dsa", choices=["dsa", "web"], help="Domain (dsa or web)")
    pool_parser.add_argument("--topic", type=str, default="hashing", help="Topic from catalogue (e.g., hashing, arrays)")
    pool_parser.add_argument("--difficulty", type=str, default="medium", choices=["easy", "medium", "hard"], help="Difficulty")
    pool_parser.add_argument("--count", type=int, default=1, help="Number of problems to generate")
    pool_parser.add_argument("--resume", action="store_true", help="Resume generation skipping existing")

    # test-judge0 command
    judge_parser = subparsers.add_parser("test-judge0", help="Test Judge0 execution sandbox with C++, Python, or JS")
    judge_parser.add_argument("--language", type=str, default="cpp", choices=["cpp", "python", "javascript", "c"], help="Language to run")

    # export-transcripts command
    export_parser = subparsers.add_parser("export-transcripts", help="Offline export of all interview transcripts and scorecards (SPEC §16)")
    export_parser.add_argument("--output", type=str, default="transcripts_backup.jsonl", help="Output JSONL archive filepath")

    # purge-transcripts command
    purge_parser = subparsers.add_parser("purge-transcripts", help="Offline purge of raw transcripts older than retention days (SPEC §16)")
    purge_parser.add_argument("--days", type=int, default=90, help="Retention period in days (older turns are permanently deleted)")

    args = parser.parse_args()

    if args.command == "create-admin":
        email = args.email or input("Admin Email: ").strip()
        name = args.name or input("Admin Full Name: ").strip()
        password = args.password or getpass.getpass("Admin Password: ")

        if len(password) < 8:
            print("Error: Password must be at least 8 characters long.")
            sys.exit(1)

        asyncio.run(create_admin(email, name, password))

    elif args.command == "seed-demo":
        from app.seed import reset_and_seed
        asyncio.run(reset_and_seed())

    elif args.command == "generate-problem-pool":
        asyncio.run(generate_problem_pool(
            domain=args.domain,
            topic=args.topic,
            difficulty=args.difficulty,
            count=args.count,
            resume=args.resume,
        ))

    elif args.command == "test-judge0":
        asyncio.run(test_judge0(language=args.language))

    elif args.command == "export-transcripts":
        asyncio.run(export_transcripts(output_path=args.output))

    elif args.command == "purge-transcripts":
        asyncio.run(purge_transcripts(retention_days=args.days))


if __name__ == "__main__":
    main()
