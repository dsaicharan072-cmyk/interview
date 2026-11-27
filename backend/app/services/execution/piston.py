import logging
from typing import Dict, List, Optional
import httpx
from app.services.execution.interface import (
    ExecutionLimits,
    ExecutionProvider,
    ExecutionResult,
    TestCase,
    TestResult,
)

logger = logging.getLogger(__name__)


class PistonProvider(ExecutionProvider):
    """
    Piston Execution Provider stub implementing SPEC.md §11.
    Connects to Piston API v2 endpoints (/api/v2/execute).
    """

    name = "piston"

    LANGUAGE_MAP: Dict[str, Dict[str, str]] = {
        "python": {"language": "python", "version": "3.10.0"},
        "cpp": {"language": "c++", "version": "10.2.0"},
        "c": {"language": "c", "version": "10.2.0"},
        "javascript": {"language": "javascript", "version": "18.15.0"},
    }

    def __init__(self, base_url: str = "http://localhost:2000"):
        self.base_url = base_url.rstrip("/")

    async def run(
        self,
        language: str,
        source: str,
        stdin: str = "",
        limits: Optional[ExecutionLimits] = None,
    ) -> ExecutionResult:
        lang_info = self.LANGUAGE_MAP.get(language.lower())
        if not lang_info:
            return ExecutionResult(
                status="compile_error",
                stderr=f"Language '{language}' not configured in PistonProvider",
                exit_code=1,
            )

        payload = {
            "language": lang_info["language"],
            "version": lang_info["version"],
            "files": [{"name": "main", "content": source}],
            "stdin": stdin,
            "run_timeout": int(limits.cpu_time_s * 1000) if limits else 3000,
        }

        url = f"{self.base_url}/api/v2/execute"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()

            run_data = data.get("run", {})
            output = run_data.get("output", "")
            code = run_data.get("code", 0)
            signal = run_data.get("signal")

            if signal == "SIGKILL" or "Time Limit Exceeded" in output:
                status = "time_limit_exceeded"
            elif code != 0:
                status = "runtime_error"
            else:
                status = "passed"

            return ExecutionResult(
                status=status,
                stdout=run_data.get("stdout", output),
                stderr=run_data.get("stderr", ""),
                exit_code=code,
            )
        except Exception as e:
            logger.warning(f"Piston execution error: {e}")
            return ExecutionResult(
                status="internal_error",
                stderr=str(e),
                exit_code=1,
            )

    async def run_tests(
        self,
        language: str,
        source: str,
        tests: List[TestCase],
        limits: Optional[ExecutionLimits] = None,
    ) -> List[TestResult]:
        results = []
        for tc in tests:
            res = await self.run(language, source, tc.stdin, limits)
            status = res.status
            if status == "passed" and tc.expected_output is not None:
                if res.stdout.strip() != tc.expected_output.strip():
                    status = "wrong_answer"
            results.append(
                TestResult(
                    test_case=tc,
                    status=status,
                    stdout=res.stdout,
                    stderr=res.stderr,
                    time_s=res.time_s,
                )
            )
        return results
