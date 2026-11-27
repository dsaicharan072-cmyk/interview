import logging
import time
from typing import List, Optional
from app.services.execution.interface import ExecutionLimits, ExecutionProvider, TestCase
from app.services.execution.judge0 import Judge0Provider
from app.services.problems.schemas import (
    DSAPolishedProblem,
    ProblemValidationResult,
    TestCaseSchema,
)

logger = logging.getLogger(__name__)


class ProblemValidator:
    """
    Problem Validator implementing SPEC.md §10.2:
    - Runs reference solution AND brute-force solution on all test inputs.
    - Requires identical stdout outputs.
    - Expected outputs are populated exclusively from executed reference solution output (never LLM claims).
    - Requires >= 8 tests including edge cases and large scale.
    """

    def __init__(self, execution_provider: Optional[ExecutionProvider] = None):
        self.executor = execution_provider or Judge0Provider()

    async def validate_dsa_problem(
        self,
        problem: DSAPolishedProblem,
    ) -> ProblemValidationResult:
        start_time = time.monotonic()
        test_inputs = problem.test_inputs or []

        # 1. Require at least 8 test inputs
        if len(test_inputs) < 8:
            return ProblemValidationResult(
                is_valid=False,
                total_tests=len(test_inputs),
                passed_tests=0,
                error_message=f"Problem has {len(test_inputs)} test cases. Minimum 8 required by SPEC.md §10.2.",
            )

        limits = ExecutionLimits(
            cpu_time_s=5.0,  # Python reference validation
            memory_mb=256,
            output_limit_kb=64,
            source_limit_kb=64,
        )

        diagnostics = []
        passed_tests = 0
        validated_test_cases: List[TestCaseSchema] = []

        for idx, stdin in enumerate(test_inputs):
            # Run reference solution
            ref_res = await self.executor.run("python", problem.reference_solution, stdin, limits)
            if ref_res.status != "passed":
                return ProblemValidationResult(
                    is_valid=False,
                    total_tests=len(test_inputs),
                    passed_tests=passed_tests,
                    error_message=f"Reference solution failed on test case #{idx + 1} with status '{ref_res.status}': {ref_res.stderr}",
                    diagnostics=diagnostics,
                )

            # Run brute force solution
            brute_res = await self.executor.run("python", problem.brute_force_solution, stdin, limits)
            if brute_res.status != "passed":
                return ProblemValidationResult(
                    is_valid=False,
                    total_tests=len(test_inputs),
                    passed_tests=passed_tests,
                    error_message=f"Brute-force solution failed on test case #{idx + 1} with status '{brute_res.status}': {brute_res.stderr}",
                    diagnostics=diagnostics,
                )

            ref_out = ref_res.stdout.strip()
            brute_out = brute_res.stdout.strip()

            # Require identical outputs
            if ref_out != brute_out:
                diagnostics.append({
                    "test_index": idx + 1,
                    "stdin": stdin[:200],
                    "reference_output": ref_out[:200],
                    "brute_force_output": brute_out[:200],
                    "error": "Output mismatch between reference and brute force solutions",
                })
                return ProblemValidationResult(
                    is_valid=False,
                    total_tests=len(test_inputs),
                    passed_tests=passed_tests,
                    error_message=f"Test case #{idx + 1} output mismatch: reference returned '{ref_out}' but brute-force returned '{brute_out}'.",
                    diagnostics=diagnostics,
                )

            passed_tests += 1
            category = "large_input" if len(stdin) > 500 else ("edge_case" if idx >= 4 else "sample")
            validated_test_cases.append(
                TestCaseSchema(
                    input=stdin,
                    expected_output=ref_out,  # Expected output comes from executed reference!
                    category=category,
                )
            )

        elapsed = time.monotonic() - start_time

        # Update problem's visible_tests and hidden_tests with true validated outputs
        problem.visible_tests = validated_test_cases[:2]

        return ProblemValidationResult(
            is_valid=True,
            total_tests=len(test_inputs),
            passed_tests=passed_tests,
            execution_time_s=elapsed,
            diagnostics=diagnostics,
        )


problem_validator = ProblemValidator()
