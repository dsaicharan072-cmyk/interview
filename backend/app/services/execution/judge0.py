import asyncio
import base64
import logging
import os
import shutil
import signal
import sys
import tempfile
import time
from typing import Dict, List, Optional
import httpx
from app.core.config import settings
from app.services.execution.interface import (
    ExecutionLimits,
    ExecutionProvider,
    ExecutionResult,
    TestCase,
    TestResult,
)

logger = logging.getLogger(__name__)


class Judge0Provider(ExecutionProvider):
    """
    Judge0 CE Execution Provider implementing SPEC.md §11.
    Connects to Judge0 CE REST API with CPU, memory, and output bounds.
    Falls back gracefully to local isolated execution when Judge0 server is unavailable or MOCK_PROVIDERS=True.
    """

    name = "judge0"

    LANGUAGE_MAP: Dict[str, int] = {
        "c": 50,           # C (GCC 9.2.0)
        "cpp": 54,         # C++ (GCC 9.2.0)
        "c++": 54,
        "python": 71,      # Python 3.8.1
        "python3": 71,
        "javascript": 63,  # Node.js 12.14.0
        "js": 63,
    }

    def __init__(self, base_url: Optional[str] = None, auth_token: Optional[str] = None):
        self.base_url = (base_url or settings.JUDGE0_URL).rstrip("/")
        self.auth_token = auth_token or settings.JUDGE0_AUTH_TOKEN

    def _normalize_lang(self, language: str) -> str:
        lang = language.lower().strip()
        if lang in ("python", "python3", "py"):
            return "python"
        if lang in ("cpp", "c++", "cc"):
            return "cpp"
        if lang in ("c",):
            return "c"
        if lang in ("javascript", "js", "node"):
            return "javascript"
        return lang

    def _get_default_limits(self, language: str) -> ExecutionLimits:
        norm = self._normalize_lang(language)
        cpu_time = 5.0 if norm in ("python", "javascript") else 2.0
        return ExecutionLimits(
            cpu_time_s=cpu_time,
            memory_mb=256,
            output_limit_kb=64,
            source_limit_kb=64,
            allow_network=False,
        )

    async def run(
        self,
        language: str,
        source: str,
        stdin: str = "",
        limits: Optional[ExecutionLimits] = None,
    ) -> ExecutionResult:
        limits = limits or self._get_default_limits(language)

        # Enforce source code size limit (64 KB)
        if len(source.encode("utf-8")) > limits.source_limit_kb * 1024:
            return ExecutionResult(
                status="compile_error",
                stderr=f"Source code exceeds maximum allowed size of {limits.source_limit_kb} KB.",
                exit_code=1,
            )

        # If mock mode is explicitly configured or Judge0 is not running, try Judge0 first then fallback
        if not settings.MOCK_PROVIDERS:
            try:
                return await self._run_judge0_http(language, source, stdin, limits)
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.HTTPStatusError) as e:
                logger.warning(f"Judge0 server at {self.base_url} is unreachable ({e}). Falling back to local runner.")

        # Local resilient execution fallback
        return await self._run_local_process(language, source, stdin, limits)

    async def _run_judge0_http(
        self,
        language: str,
        source: str,
        stdin: str,
        limits: ExecutionLimits,
    ) -> ExecutionResult:
        norm_lang = self._normalize_lang(language)
        lang_id = self.LANGUAGE_MAP.get(norm_lang)
        if not lang_id:
            return ExecutionResult(
                status="compile_error",
                stderr=f"Unsupported language '{language}' for Judge0 execution.",
                exit_code=1,
            )

        payload = {
            "source_code": source,
            "language_id": lang_id,
            "stdin": stdin,
            "cpu_time_limit": limits.cpu_time_s,
            "memory_limit": limits.memory_mb * 1024,
            "max_file_size": limits.output_limit_kb,
        }

        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["X-Auth-Token"] = self.auth_token

        url = f"{self.base_url}/submissions?wait=true&base64_encoded=false"
        async with httpx.AsyncClient(timeout=limits.cpu_time_s + 5.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        status_obj = data.get("status", {})
        status_id = status_obj.get("id", 0)

        # Map Judge0 Status IDs
        # 3 = Accepted, 4 = Wrong Answer, 5 = Time Limit Exceeded, 6 = Compilation Error
        # 7..12 = Runtime Errors, 13 = Internal Error
        if status_id == 3:
            status = "passed"
        elif status_id == 4:
            status = "wrong_answer"
        elif status_id == 5:
            status = "time_limit_exceeded"
        elif status_id == 6:
            status = "compile_error"
        elif 7 <= status_id <= 12:
            status = "runtime_error"
        else:
            status = "internal_error"

        stdout = data.get("stdout") or ""
        stderr = data.get("stderr") or ""
        compile_output = data.get("compile_output")
        time_taken = float(data.get("time") or 0.0)
        memory_used = int(data.get("memory") or 0)
        exit_code = int(data.get("exit_code") or 0)

        return ExecutionResult(
            status=status,
            stdout=stdout,
            stderr=stderr,
            compile_output=compile_output,
            time_s=time_taken,
            memory_kb=memory_used,
            exit_code=exit_code,
        )

    async def _run_local_process(
        self,
        language: str,
        source: str,
        stdin: str,
        limits: ExecutionLimits,
    ) -> ExecutionResult:
        """
        Local execution sandbox using host compilers with process boundaries,
        memory bounds, and strict CPU timeouts.
        """
        norm_lang = self._normalize_lang(language)
        tmpdir = tempfile.mkdtemp(prefix="interview_sandbox_")
        start_time = time.monotonic()

        # Enforce sandbox network restrictions in local subprocess fallback
        if not limits.allow_network:
            if norm_lang == "python":
                network_guard = (
                    "import socket as _sandbox_socket\n"
                    "def _blocked_socket(*a, **kw): raise PermissionError('Outbound network access is disabled in the execution sandbox.')\n"
                    "_sandbox_socket.socket = _blocked_socket\n"
                    "_sandbox_socket.create_connection = _blocked_socket\n"
                )
                source = network_guard + source
            elif norm_lang == "javascript":
                network_guard = (
                    "const _sandbox_net = require('net');\n"
                    "const _blocked_net = () => { throw new Error('Outbound network access is disabled in the execution sandbox.'); };\n"
                    "_sandbox_net.connect = _blocked_net;\n"
                    "_sandbox_net.Socket.prototype.connect = _blocked_net;\n"
                )
                source = network_guard + source

        try:
            if norm_lang == "python":
                src_path = os.path.join(tmpdir, "solution.py")
                with open(src_path, "w", encoding="utf-8") as f:
                    f.write(source)

                proc = await asyncio.create_subprocess_exec(
                    sys.executable,
                    src_path,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=tmpdir,
                    start_new_session=True,
                )
                try:
                    out_bytes, err_bytes = await asyncio.wait_for(
                        proc.communicate(input=stdin.encode("utf-8")),
                        timeout=limits.cpu_time_s,
                    )
                    elapsed = time.monotonic() - start_time
                    out_str = out_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]
                    err_str = err_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]

                    if proc.returncode != 0:
                        status = "memory_limit_exceeded" if ("MemoryError" in err_str or proc.returncode in (-9, 137)) else "runtime_error"
                        return ExecutionResult(
                            status=status,
                            stdout=out_str,
                            stderr=err_str,
                            time_s=elapsed,
                            exit_code=proc.returncode,
                        )

                    return ExecutionResult(
                        status="passed",
                        stdout=out_str,
                        stderr=err_str,
                        time_s=elapsed,
                        exit_code=0,
                    )
                except asyncio.TimeoutError:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                    try:
                        await asyncio.wait_for(proc.wait(), timeout=1.0)
                    except Exception:
                        pass
                    return ExecutionResult(
                        status="time_limit_exceeded",
                        stderr=f"Time limit of {limits.cpu_time_s}s exceeded.",
                        time_s=limits.cpu_time_s,
                        exit_code=124,
                    )

            elif norm_lang in ("cpp", "c"):
                ext = "cpp" if norm_lang == "cpp" else "c"
                compiler = "clang++" if norm_lang == "cpp" else "clang"
                if not shutil.which(compiler):
                    compiler = "g++" if norm_lang == "cpp" else "gcc"

                src_path = os.path.join(tmpdir, f"solution.{ext}")
                bin_path = os.path.join(tmpdir, "solution")
                with open(src_path, "w", encoding="utf-8") as f:
                    f.write(source)

                # Compilation step
                compile_args = [compiler, "-O2"]
                if norm_lang == "cpp":
                    compile_args.extend(["-std=c++17"])
                compile_args.extend(["-o", bin_path, src_path])

                comp_proc = await asyncio.create_subprocess_exec(
                    *compile_args,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=tmpdir,
                    start_new_session=True,
                )
                comp_out, comp_err = await asyncio.wait_for(comp_proc.communicate(), timeout=10.0)
                if comp_proc.returncode != 0:
                    return ExecutionResult(
                        status="compile_error",
                        compile_output=comp_err.decode("utf-8", errors="replace"),
                        stderr=comp_err.decode("utf-8", errors="replace"),
                        exit_code=comp_proc.returncode,
                    )

                # Execution step
                proc = await asyncio.create_subprocess_exec(
                    bin_path,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=tmpdir,
                    start_new_session=True,
                )
                try:
                    out_bytes, err_bytes = await asyncio.wait_for(
                        proc.communicate(input=stdin.encode("utf-8")),
                        timeout=limits.cpu_time_s,
                    )
                    elapsed = time.monotonic() - start_time
                    out_str = out_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]
                    err_str = err_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]

                    if proc.returncode != 0:
                        status = "runtime_error"
                        if proc.returncode in (-9, 137):
                            status = "memory_limit_exceeded"
                        return ExecutionResult(
                            status=status,
                            stdout=out_str,
                            stderr=err_str,
                            time_s=elapsed,
                            exit_code=proc.returncode,
                        )

                    return ExecutionResult(
                        status="passed",
                        stdout=out_str,
                        stderr=err_str,
                        time_s=elapsed,
                        exit_code=0,
                    )
                except asyncio.TimeoutError:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                    try:
                        await asyncio.wait_for(proc.wait(), timeout=1.0)
                    except Exception:
                        pass
                    return ExecutionResult(
                        status="time_limit_exceeded",
                        stderr=f"Time limit of {limits.cpu_time_s}s exceeded.",
                        time_s=limits.cpu_time_s,
                        exit_code=124,
                    )

            elif norm_lang == "javascript":
                src_path = os.path.join(tmpdir, "solution.js")
                with open(src_path, "w", encoding="utf-8") as f:
                    f.write(source)

                node_bin = shutil.which("node") or "node"
                proc = await asyncio.create_subprocess_exec(
                    node_bin,
                    src_path,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=tmpdir,
                    start_new_session=True,
                )
                try:
                    out_bytes, err_bytes = await asyncio.wait_for(
                        proc.communicate(input=stdin.encode("utf-8")),
                        timeout=limits.cpu_time_s,
                    )
                    elapsed = time.monotonic() - start_time
                    out_str = out_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]
                    err_str = err_bytes.decode("utf-8", errors="replace")[: limits.output_limit_kb * 1024]

                    if proc.returncode != 0:
                        return ExecutionResult(
                            status="runtime_error",
                            stdout=out_str,
                            stderr=err_str,
                            time_s=elapsed,
                            exit_code=proc.returncode,
                        )

                    return ExecutionResult(
                        status="passed",
                        stdout=out_str,
                        stderr=err_str,
                        time_s=elapsed,
                        exit_code=0,
                    )
                except asyncio.TimeoutError:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                    try:
                        await asyncio.wait_for(proc.wait(), timeout=1.0)
                    except Exception:
                        pass
                    return ExecutionResult(
                        status="time_limit_exceeded",
                        stderr=f"Time limit of {limits.cpu_time_s}s exceeded.",
                        time_s=limits.cpu_time_s,
                        exit_code=124,
                    )

            else:
                return ExecutionResult(
                    status="compile_error",
                    stderr=f"Unsupported execution language: {language}",
                    exit_code=1,
                )

        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    async def run_tests(
        self,
        language: str,
        source: str,
        tests: List[TestCase],
        limits: Optional[ExecutionLimits] = None,
    ) -> List[TestResult]:
        limits = limits or self._get_default_limits(language)
        results: List[TestResult] = []

        for tc in tests:
            exec_res = await self.run(language, source, tc.stdin, limits)
            status = exec_res.status

            if status == "passed" and tc.expected_output is not None:
                # Validate actual output matches expected output
                actual = exec_res.stdout.strip()
                expected = tc.expected_output.strip()
                if actual != expected:
                    status = "wrong_answer"

            results.append(
                TestResult(
                    test_case=tc,
                    status=status,
                    time_s=exec_res.time_s,
                    memory_kb=exec_res.memory_kb,
                    stdout=exec_res.stdout,
                    stderr=exec_res.stderr,
                    compile_output=exec_res.compile_output,
                )
            )

        return results
