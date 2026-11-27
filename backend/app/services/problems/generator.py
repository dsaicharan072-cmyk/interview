import logging
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.services.llm.interface import LLMMessage, LLMTier
from app.services.llm.prompts.concept_v1 import get_concept_prompt
from app.services.llm.prompts.dsa_problem_v1 import get_dsa_problem_prompt
from app.services.llm.prompts.web_task_v1 import get_web_task_prompt
from app.services.problems.pool import problem_pool
from app.services.problems.schemas import (
    ConceptQuestionSchema,
    DSAPolishedProblem,
    WebTaskSchema,
)
from app.services.problems.validator import problem_validator

logger = logging.getLogger(__name__)


class ProblemGenerator:
    """
    Problem generation and verification pipeline (SPEC.md §10.2, §10.3):
    1. LLM structured generation (tier: strong)
    2. Sandbox verification of reference and brute-force equivalence
    3. Up to 3 regenerations on validation failure
    4. Automatic fallback to pre-validated problem pool
    """

    @property
    def gateway(self):
        from app.services.llm.gateway import llm_gateway
        return llm_gateway

    async def generate_dsa_problem(
        self,
        topic: str,
        difficulty: str = "medium",
        focus_notes: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> DSAPolishedProblem:
        prompt = get_dsa_problem_prompt(topic, difficulty, focus_notes)
        messages = [LLMMessage(role="user", content=prompt)]

        # Try up to 3 regenerations
        for attempt in range(1, 4):
            try:
                problem: DSAPolishedProblem = await self.gateway.generate_json(
                    messages=messages,
                    schema=DSAPolishedProblem,
                    tier=LLMTier.STRONG,
                    temperature=0.2,
                )

                # Validate with dual execution
                val_res = await problem_validator.validate_dsa_problem(problem)
                if val_res.is_valid:
                    logger.info(f"DSA problem '{problem.title}' validated successfully on attempt {attempt}.")
                    # Optionally persist to pool if db session is provided
                    if db:
                        try:
                            await problem_pool.save_dsa_problem(db, problem, val_res.model_dump())
                        except Exception as e:
                            logger.warning(f"Could not persist problem to pool: {e}")
                    return problem

                logger.warning(
                    f"DSA problem validation failed on attempt {attempt}/3: {val_res.error_message}. Retrying..."
                )
            except Exception as exc:
                logger.warning(f"Generation attempt {attempt}/3 failed with error: {exc}. Retrying...")

        # If all 3 attempts fail or quota exhausted, fall back to pool
        logger.warning(f"All 3 generation attempts failed for topic '{topic}'. Falling back to pool.")
        if db:
            pooled = await problem_pool.get_problem(db, domain="dsa", topic=topic, difficulty=difficulty)
            if pooled:
                return self._dsa_from_db_model(pooled)

        # Final resilient fallback using Mock generator
        logger.info("Serving default validated problem from fallback mock.")
        mock_problem = await self.gateway.mock_provider.generate_json(
            messages=[LLMMessage(role="user", content=f"topic: {topic}, difficulty: {difficulty}")],
            schema=DSAPolishedProblem,
            tier=LLMTier.STRONG,
        )
        return mock_problem

    async def generate_web_task(
        self,
        kind: str,
        topic: str,
        difficulty: str = "medium",
        focus_notes: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> WebTaskSchema:
        prompt = get_web_task_prompt(kind, topic, difficulty, focus_notes)
        messages = [LLMMessage(role="user", content=prompt)]

        try:
            task: WebTaskSchema = await self.gateway.generate_json(
                messages=messages,
                schema=WebTaskSchema,
                tier=LLMTier.STRONG,
                temperature=0.2,
            )
            return task
        except Exception as exc:
            logger.warning(f"Web task generation failed: {exc}. Falling back to pool/mock.")
            if db:
                pooled = await problem_pool.get_problem(db, domain="web", topic=topic, difficulty=difficulty)
                if pooled:
                    return self._web_from_db_model(pooled)

            return await self.gateway.mock_provider.generate_json(
                messages=[LLMMessage(role="user", content=f"web task {kind} {topic}")],
                schema=WebTaskSchema,
                tier=LLMTier.STRONG,
            )

    async def generate_concept_question(
        self,
        topic: str,
        difficulty: str = "medium",
        focus_notes: Optional[str] = None,
    ) -> ConceptQuestionSchema:
        prompt = get_concept_prompt(topic, difficulty, focus_notes)
        messages = [LLMMessage(role="user", content=prompt)]

        try:
            return await self.gateway.generate_json(
                messages=messages,
                schema=ConceptQuestionSchema,
                tier=LLMTier.FAST,
                temperature=0.2,
            )
        except Exception as exc:
            logger.warning(f"Concept question generation failed: {exc}. Falling back to mock.")
            return await self.gateway.mock_provider.generate_json(
                messages=[LLMMessage(role="user", content=f"concept {topic}")],
                schema=ConceptQuestionSchema,
                tier=LLMTier.FAST,
            )

    def _dsa_from_db_model(self, db_prob: Any) -> DSAPolishedProblem:
        val = db_prob.validation or {}
        visible = db_prob.visible_tests or []
        examples = []
        for v in visible:
            examples.append({
                "input": v.get("input", ""),
                "expected_output": v.get("expected_output", ""),
                "explanation": v.get("explanation", ""),
            })
        while len(examples) < 2:
            examples.append({
                "input": "1 1\n1\n",
                "expected_output": "1",
                "explanation": "Sample test case",
            })

        all_inputs = [v.get("input", "") for v in visible] + [h.get("input", "") for h in (db_prob.hidden_tests or [])]
        while len(all_inputs) < 8:
            all_inputs.append("1 1\n1\n")

        title = val.get("title") or (db_prob.topic.capitalize() + " Problem")
        starter_code = val.get("starter_code") or {"python": "def solve():\n    pass\n"}
        hints = val.get("hints") or ["Hint 1: Review constraints and edge cases.", "Hint 2: Identify optimal subproblems.", "Hint 3: Consider space-time trade-offs."]
        rubric_snippet = val.get("rubric_snippet") or {"strong": "Optimal approach", "acceptable": "Working solution", "weak": "Brute force"}
        input_format = val.get("input_format") or "Standard Input"
        output_format = val.get("output_format") or "Standard Output"
        expected_complexity = val.get("expected_complexity") or "O(N)"

        return DSAPolishedProblem(
            title=title,
            topic=db_prob.topic,
            difficulty=db_prob.difficulty,
            statement=db_prob.statement,
            input_format=input_format,
            output_format=output_format,
            constraints=[db_prob.constraints or ""],
            visible_tests=examples,
            reference_solution=db_prob.reference_solution,
            brute_force_solution=db_prob.reference_solution,
            test_inputs=all_inputs,
            expected_complexity=expected_complexity,
            hints=hints,
            starter_code=starter_code,
            rubric_snippet=rubric_snippet,
        )

    def _web_from_db_model(self, db_prob: Any) -> WebTaskSchema:
        val = db_prob.validation or {}
        title = val.get("title") or f"Web Task: {db_prob.topic}"
        starter_code = val.get("starter_code") or {"app.js": "// starter code\n"}
        test_specification = val.get("test_specification") or {}
        rubric_snippet = val.get("rubric_snippet") or {"strong": "Clean implementation", "acceptable": "Passes tests", "weak": "Fails tests"}
        input_format = val.get("input_format") or "Task Input"
        output_format = val.get("output_format") or "Task Output"

        return WebTaskSchema(
            title=title,
            kind=db_prob.kind or "web_js",
            topic=db_prob.topic,
            difficulty=db_prob.difficulty,
            statement=db_prob.statement,
            input_format=input_format,
            output_format=output_format,
            constraints=[db_prob.constraints or ""],
            starter_code=starter_code,
            reference_solution=db_prob.reference_solution,
            test_specification=test_specification,
            rubric_snippet=rubric_snippet,
        )


problem_generator = ProblemGenerator()
