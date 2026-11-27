import logging
import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.problem import Problem
from app.services.problems.schemas import DSAPolishedProblem, WebTaskSchema

logger = logging.getLogger(__name__)


class ProblemPool:
    """
    Problem Pool manager per SPEC.md §10.2:
    Pre-generated and validated problems per topic x difficulty.
    Enables instant start and continuous operation during free-tier quota exhaustion.
    """

    async def get_problem(
        self,
        db: AsyncSession,
        domain: str,
        topic: Optional[str] = None,
        difficulty: str = "medium",
    ) -> Optional[Problem]:
        """
        Fetch problem from pool matching domain, topic, and difficulty.
        Picks the problem with the lowest times_served to ensure diversity.
        """
        query = (
            select(Problem)
            .where(
                Problem.domain == domain,
                Problem.difficulty == difficulty,
            )
        )

        if topic:
            # 1. Try exact or substring match
            t_clean = topic.strip()
            topic_filter = Problem.topic.ilike(f"%{t_clean}%")
            
            # Extract key terms for smart matching
            t_lower = t_clean.lower()
            keywords = []
            if "linked" in t_lower or "list" in t_lower:
                keywords.extend(["linked lists", "linked", "list", "node"])
            elif "graph" in t_lower or "bfs" in t_lower or "dfs" in t_lower or "island" in t_lower:
                keywords.extend(["graphs (bfs/dfs)", "graph", "bfs", "dfs", "island"])
            elif "sort" in t_lower or "search" in t_lower or "binary search" in t_lower or "rotated" in t_lower:
                keywords.extend(["sorting & searching", "sort", "search", "binary search", "rotated"])
            elif "recurs" in t_lower or "backtrack" in t_lower or "subset" in t_lower or "combinat" in t_lower:
                keywords.extend(["recursion & backtracking", "recursion", "backtracking", "combination"])
            elif "heap" in t_lower or "priority" in t_lower or "kth" in t_lower:
                keywords.extend(["heaps", "heap", "priority queue", "kth"])
            elif "greedy" in t_lower or "jump" in t_lower:
                keywords.extend(["greedy", "jump"])
            elif "bit" in t_lower or "xor" in t_lower or "single number" in t_lower:
                keywords.extend(["bit manipulation", "bit", "xor", "single"])
            elif "string" in t_lower or "palindrome" in t_lower or "anagram" in t_lower:
                keywords.extend(["strings", "string", "palindrome"])
            elif "sliding" in t_lower or "pointer" in t_lower or "two pointer" in t_lower:
                keywords.extend(["two pointers", "sliding window", "pointer"])
            elif "dp" in t_lower or "dynamic" in t_lower or "coin" in t_lower:
                keywords.extend(["dynamic programming", "dp", "memoization"])
            elif "tree" in t_lower or "bst" in t_lower:
                keywords.extend(["tree", "bst"])
            elif "stack" in t_lower or "queue" in t_lower or "parenthes" in t_lower:
                keywords.extend(["stack", "queue", "parentheses"])
            elif "complexity" in t_lower or "fundamental" in t_lower or "python" in t_lower or "c++" in t_lower:
                keywords.extend(["complexity analysis", "complexity", "peak"])
            elif "array" in t_lower or "hash" in t_lower:
                keywords.extend(["array", "hash", "map"])
            elif "react" in t_lower or "component" in t_lower:
                keywords.extend(["react", "component"])
            elif "express" in t_lower or "node" in t_lower or "auth" in t_lower:
                keywords.extend(["express", "node", "jwt"])
            elif "css" in t_lower or "flex" in t_lower or "html" in t_lower or "responsive" in t_lower:
                keywords.extend(["css", "flexbox", "html"])

            if keywords:
                keyword_clauses = [Problem.topic.ilike(f"%{kw}%") for kw in keywords]
                query = query.where(or_(topic_filter, *keyword_clauses))
            else:
                query = query.where(topic_filter)

        query = query.order_by(Problem.times_served.asc(), Problem.created_at.desc()).limit(1)
        problem = (await db.execute(query)).scalar_one_or_none()

        # If no matching topic in pool, relax topic filter within same domain and difficulty
        if not problem and topic:
            fallback_query = (
                select(Problem)
                .where(
                    Problem.domain == domain,
                    Problem.difficulty == difficulty,
                )
                .order_by(Problem.times_served.asc())
                .limit(1)
            )
            problem = (await db.execute(fallback_query)).scalar_one_or_none()

        if problem:
            problem.times_served += 1
            await db.commit()
            await db.refresh(problem)

        return problem

    async def save_dsa_problem(
        self,
        db: AsyncSession,
        problem: DSAPolishedProblem,
        validation_meta: Optional[Dict[str, Any]] = None,
    ) -> Problem:
        """Persist a validated DSA problem into the pool."""
        visible_tests_data = [t.model_dump() for t in problem.visible_tests[:2]]

        hidden_tests_data = []
        for inp in problem.test_inputs[2:]:
            hidden_tests_data.append({
                "input": inp,
                "category": "large_input" if len(inp) > 500 else "hidden",
            })

        meta = dict(validation_meta or {})
        meta["title"] = problem.title
        meta["starter_code"] = problem.starter_code
        meta["hints"] = problem.hints
        meta["rubric_snippet"] = problem.rubric_snippet
        meta["expected_complexity"] = problem.expected_complexity
        meta["input_format"] = problem.input_format
        meta["output_format"] = problem.output_format

        db_problem = Problem(
            id=uuid.uuid4(),
            domain="dsa",
            kind="dsa_code",
            topic=problem.topic,
            difficulty=problem.difficulty,
            statement=problem.statement,
            constraints="\n".join(problem.constraints) if isinstance(problem.constraints, list) else str(problem.constraints or ""),
            visible_tests=visible_tests_data,
            hidden_tests=hidden_tests_data,
            reference_solution=problem.reference_solution,
            validation=meta,
            source="curated",
            times_served=0,
        )

        db.add(db_problem)
        await db.commit()
        await db.refresh(db_problem)
        return db_problem

    async def save_web_task(
        self,
        db: AsyncSession,
        task: WebTaskSchema,
        validation_meta: Optional[Dict[str, Any]] = None,
    ) -> Problem:
        """Persist a validated Web task into the pool."""
        meta = dict(validation_meta or {})
        meta["title"] = task.title
        meta["starter_code"] = task.starter_code
        meta["test_specification"] = task.test_specification
        meta["rubric_snippet"] = task.rubric_snippet
        meta["input_format"] = task.input_format
        meta["output_format"] = task.output_format

        db_problem = Problem(
            id=uuid.uuid4(),
            domain="web",
            kind=task.kind,
            topic=task.topic,
            difficulty=task.difficulty,
            statement=task.statement,
            constraints="\n".join(task.constraints) if isinstance(task.constraints, list) else str(task.constraints or ""),
            visible_tests=[],
            hidden_tests=[],
            reference_solution=task.reference_solution,
            validation=meta,
            source="curated",
            times_served=0,
        )

        db.add(db_problem)
        await db.commit()
        await db.refresh(db_problem)
        return db_problem

    async def count_pool(self, db: AsyncSession) -> Dict[str, Any]:
        """Return counts of available problems grouped by domain and difficulty."""
        stmt = (
            select(
                Problem.domain,
                Problem.difficulty,
                func.count(Problem.id).label("count"),
            )
            .group_by(Problem.domain, Problem.difficulty)
        )
        rows = (await db.execute(stmt)).all()
        return {f"{r.domain}:{r.difficulty}": r.count for r in rows}


problem_pool = ProblemPool()

