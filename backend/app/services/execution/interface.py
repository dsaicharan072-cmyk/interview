from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel, Field


class ExecutionLimits(BaseModel):
    """
    Limits from SPEC.md §11:
    - CPU: 2s (C/C++) / 5s (Python/JS) per test
    - Memory: 256 MB
    - Output: <= 64 KB
    - Source: <= 64 KB
    - No network
    """
    cpu_time_s: float = 2.0
    memory_mb: int = 256
    output_limit_kb: int = 64
    source_limit_kb: int = 64
    allow_network: bool = False


class TestCase(BaseModel):
    __test__ = False
    stdin: str
    expected_output: Optional[str] = None
    is_hidden: bool = False
    category: str = "sample"  # 'sample' | 'edge_case' | 'large_input'


class ExecutionResult(BaseModel):
    status: str  # 'passed' | 'wrong_answer' | 'time_limit_exceeded' | 'memory_limit_exceeded' | 'compile_error' | 'runtime_error' | 'internal_error'
    stdout: str = ""
    stderr: str = ""
    compile_output: Optional[str] = None
    time_s: float = 0.0
    memory_kb: int = 0
    exit_code: int = 0


class TestResult(BaseModel):
    __test__ = False
    test_case: TestCase
    status: str  # 'passed' | 'wrong_answer' | 'time_limit_exceeded' | 'memory_limit_exceeded' | 'compile_error' | 'runtime_error'
    time_s: float = 0.0
    memory_kb: int = 0
    stdout: str = ""
    stderr: str = ""
    compile_output: Optional[str] = None


class ExecutionProvider(ABC):
    """Abstract Base Class for code execution sandboxes."""

    name: str

    @abstractmethod
    async def run(
        self,
        language: str,
        source: str,
        stdin: str = "",
        limits: Optional[ExecutionLimits] = None,
    ) -> ExecutionResult:
        """Run single execution against provided stdin."""
        pass

    @abstractmethod
    async def run_tests(
        self,
        language: str,
        source: str,
        tests: List[TestCase],
        limits: Optional[ExecutionLimits] = None,
    ) -> List[TestResult]:
        """Run solution against multiple test cases and return per-test results."""
        pass
