from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class BrowserExecutionContract(BaseModel):
    """
    Contract for degraded client-side execution (SPEC.md §11).
    Used if server sandboxes are down:
    - Pyodide for Python
    - Web Worker for JavaScript
    - C/C++ displays 'server runner unavailable' while AI continues via code review.
    """
    engine: str  # 'pyodide' | 'web_worker' | 'unavailable'
    language: str
    source_code: str
    stdin: str = ""
    timeout_ms: int = 5000
    memory_limit_mb: int = 128
    worker_url: Optional[str] = None


class BrowserExecutionResult(BaseModel):
    status: str  # 'passed' | 'wrong_answer' | 'timeout' | 'error'
    stdout: str = ""
    stderr: str = ""
    execution_time_ms: int = 0
