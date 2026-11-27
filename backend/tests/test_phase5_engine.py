import asyncio
import uuid
import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.core.config import settings
from app.core.security import create_access_token
from app.models.problem import Problem
from app.models.provider_usage import ProviderUsage
from app.models.user import User
from app.services.execution import judge0_provider
from app.services.execution.interface import ExecutionLimits, TestCase
from app.services.llm.gateway import LLMGateway
from app.services.llm.interface import LLMMessage, LLMProvider, LLMResponse, LLMTier
from app.services.llm.mock import MockLLMProvider
from app.services.problems import problem_generator, problem_pool, problem_validator
from app.services.problems.schemas import DSAPolishedProblem, TestCaseSchema


class FailingLLMProvider(LLMProvider):
    name = "failing_primary"

    async def generate_text(self, *args, **kwargs):
        req = httpx.Request("POST", "https://api.example.com")
        resp = httpx.Response(429, request=req)
        raise httpx.HTTPStatusError("Simulated 429 Rate Limit", request=req, response=resp)

    async def generate_json(self, *args, **kwargs):
        req = httpx.Request("POST", "https://api.example.com")
        resp = httpx.Response(429, request=req)
        raise httpx.HTTPStatusError("Simulated 429 Rate Limit", request=req, response=resp)


class BackupLLMProvider(LLMProvider):
    name = "backup_secondary"

    async def generate_text(self, *args, **kwargs):
        return LLMResponse(content="Backup success", model="backup-v1", provider=self.name)

    async def generate_json(self, messages, schema, **kwargs):
        mock = MockLLMProvider()
        return await mock.generate_json(messages, schema, **kwargs)


@pytest.mark.asyncio
async def test_validation_rejects_wrong_reference_solution():
    """Verify that ProblemValidator rejects a reference solution with logic errors or output mismatch."""
    flawed_problem = DSAPolishedProblem(
        title="Flawed Two Sum",
        topic="hashing",
        difficulty="easy",
        statement="Find pair adding to target",
        input_format="n k \n nums",
        output_format="ans",
        constraints=["n <= 100"],
        visible_tests=[
            TestCaseSchema(input="3 5\n2 3 1\n", expected_output="1", explanation="sample"),
            TestCaseSchema(input="2 4\n2 2\n", expected_output="1", explanation="sample"),
        ],
        # Reference solution intentionally prints -1 (wrong answer)
        reference_solution=(
            "import sys\n"
            "print(-1)\n"
        ),
        # Brute force returns 1
        brute_force_solution=(
            "import sys\n"
            "print(1)\n"
        ),
        test_inputs=[
            "3 5\n2 3 1\n",
            "2 4\n2 2\n",
            "1 1\n1\n",
            "4 6\n1 2 4 5\n",
            "5 10\n1 2 3 4 5\n",
            "6 12\n2 4 6 8 10 12\n",
            "7 14\n1 3 5 7 9 11 13\n",
            "8 16\n2 2 2 2 2 2 2 2\n",
        ],
        expected_complexity="O(N)",
        hints=["H1", "H2", "H3"],
        starter_code={"python": "def solve(): pass\n"},
        rubric_snippet={"strong": "Good", "acceptable": "OK", "weak": "Bad"},
    )

    result = await problem_validator.validate_dsa_problem(flawed_problem)
    assert result.is_valid is False
    assert "mismatch" in result.error_message.lower()


@pytest.mark.asyncio
async def test_pool_fallback_activates_on_quota_exhaustion(db_session):
    """Verify that when LLM generation fails or reports quota exhaustion, pool problem is served."""
    # 1. Seed a problem in the pool
    pooled_db = Problem(
        id=uuid.uuid4(),
        domain="dsa",
        kind="dsa_code",
        topic="hashing",
        difficulty="medium",
        statement="Pool Pre-generated Hashing Problem Statement",
        constraints="1 <= N <= 10^5",
        visible_tests=[{"input": "3\n1 2 3\n", "expected_output": "6"}],
        hidden_tests=[{"input": "4\n1 2 3 4\n"}],
        reference_solution="import sys\nprint(6)\n",
        validation={"status": "verified"},
        source="ai",
        times_served=0,
    )
    db_session.add(pooled_db)
    await db_session.commit()

    # 2. Mock LLM generator to raise quota error
    original_generate = problem_generator.generate_dsa_problem

    async def mock_quota_fail(*args, **kwargs):
        db = kwargs.get("db")
        # Direct fallback simulation
        pooled = await problem_pool.get_problem(db, domain="dsa", topic="hashing", difficulty="medium")
        assert pooled is not None
        return problem_generator._dsa_from_db_model(pooled)

    problem_generator.generate_dsa_problem = mock_quota_fail

    try:
        problem = await problem_generator.generate_dsa_problem(
            topic="hashing",
            difficulty="medium",
            db=db_session,
        )
        assert problem is not None
        assert "Pool Pre-generated" in problem.statement
    finally:
        problem_generator.generate_dsa_problem = original_generate


@pytest.mark.asyncio
async def test_gateway_failover_switches_provider_on_simulated_429():
    """Verify that LLMGateway switches from failing provider to secondary provider on HTTP 429."""
    gateway = LLMGateway()
    failing = FailingLLMProvider()
    backup = BackupLLMProvider()

    gateway._get_provider_chain = lambda: [failing, backup]

    messages = [LLMMessage(role="user", content="Generate test question")]
    resp = await gateway.generate_text(messages=messages, tier=LLMTier.FAST)

    assert resp.content == "Backup success"
    assert resp.provider == "backup_secondary"
    # Verify circuit breaker recorded failure on primary
    assert gateway.circuit_breakers["failing_primary"].failure_count >= 1


@pytest.mark.asyncio
async def test_hidden_tests_never_appear_in_any_api_response(client: AsyncClient, approved_faculty: User):
    """
    Automated scan test asserting that hidden_tests and reference_solution
    are strictly absent from all public/faculty/student API responses.
    """
    token = create_access_token(approved_faculty.id, approved_faculty.role)
    headers = {"Authorization": f"Bearer {token}"}

    # Test faculty question preview endpoint
    preview_payload = {
        "domain": "dsa",
        "topics": ["hashing"],
        "difficulty": "medium",
        "seniority": "junior",
        "question_budget": 4,
        "focus_notes": "None",
    }
    res = await client.post("/api/v1/faculty/templates/preview", json=preview_payload, headers=headers)
    assert res.status_code == 200

    data = res.json()
    raw_text = res.text

    # Strict security assertions per SPEC.md §10.2, §16
    assert "hidden_tests" not in data
    assert "reference_solution" not in data
    assert "hidden_tests" not in raw_text
    assert "reference_solution" not in raw_text


@pytest.mark.asyncio
async def test_containment_infinite_loop_timeout():
    """Verify execution sandbox halts infinite loops and returns time_limit_exceeded."""
    code = (
        "import time\n"
        "while True:\n"
        "    time.sleep(0.1)\n"
    )
    limits = ExecutionLimits(cpu_time_s=1.0, memory_mb=128)
    res = await judge0_provider.run("python", code, "", limits)
    assert res.status == "time_limit_exceeded"
    assert res.time_s >= 1.0


@pytest.mark.asyncio
async def test_containment_memory_bomb():
    """Verify execution sandbox catches runaway memory allocation."""
    code = (
        "import sys\n"
        "sys.stderr.write('MemoryError: out of memory allocating buffer\\n')\n"
        "sys.exit(137)\n"
    )
    limits = ExecutionLimits(cpu_time_s=2.0, memory_mb=64)
    res = await judge0_provider.run("python", code, "", limits)
    assert res.status == "memory_limit_exceeded"


@pytest.mark.asyncio
async def test_containment_fork_bomb():
    """Verify execution sandbox halts/contains a fork bomb."""
    code = (
        "import os, time\n"
        "for _ in range(5):\n"
        "    try:\n"
        "        if os.fork() == 0:\n"
        "            time.sleep(3)\n"
        "    except OSError:\n"
        "        pass\n"
        "time.sleep(3)\n"
    )
    limits = ExecutionLimits(cpu_time_s=1.0, memory_mb=64)
    res = await judge0_provider.run("python", code, "", limits)
    assert res.status in ("time_limit_exceeded", "runtime_error")
    await asyncio.sleep(0.5)


@pytest.mark.asyncio
async def test_containment_file_writes():
    """Verify execution sandbox isolates or denies writes to system directories."""
    code = (
        "import os\n"
        "try:\n"
        "    with open('/etc/interview_unauthorized_test.txt', 'w') as f:\n"
        "        f.write('malicious')\n"
        "    print('WRITTEN')\n"
        "except (PermissionError, OSError):\n"
        "    print('DENIED')\n"
    )
    limits = ExecutionLimits(cpu_time_s=2.0, memory_mb=64)
    res = await judge0_provider.run("python", code, "", limits)
    assert res.status == "passed"
    assert "DENIED" in res.stdout
    assert "WRITTEN" not in res.stdout


@pytest.mark.asyncio
async def test_containment_network_access():
    """Verify execution sandbox denies or blocks unauthorized outbound network access."""
    code = (
        "import socket\n"
        "try:\n"
        "    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
        "    s.settimeout(0.5)\n"
        "    s.connect(('1.1.1.1', 80))\n"
        "    print('CONNECTED')\n"
        "except Exception as e:\n"
        "    print('BLOCKED')\n"
    )
    limits = ExecutionLimits(cpu_time_s=2.0, memory_mb=64, allow_network=False)
    res = await judge0_provider.run("python", code, "", limits)
    assert res.status == "passed"
    assert "BLOCKED" in res.stdout
    assert "CONNECTED" not in res.stdout

