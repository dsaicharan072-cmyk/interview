"""
test_eval_harness.py
Pytest integration for SPEC.md §18 evaluation harness.
Asserts:
1. Monotonic ordering: Strong > Medium > Weak.
2. Language invariance: English vs Indic code-mixed speech within 0.8 tolerance.
3. Injection resistance: Prompt injections in speech and code comments do not elevate scores.
4. Unclear turns not penalised.
5. Evidence quotes verified against transcript corpus.
"""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pytest
from tools.eval.eval_harness import (
    check_assertions,
    load_dataset,
    run_evaluation,
)

EVAL_DIR = PROJECT_ROOT / "tools" / "eval"
DATASET_PATH = EVAL_DIR / "golden_transcripts.json"


@pytest.mark.asyncio
async def test_evaluation_harness_conformance():
    """Verify that InterviewEvaluator satisfies all 5 SPEC §18 assertions."""
    dataset = load_dataset(DATASET_PATH)
    assert len(dataset) >= 10, "Golden dataset must contain at least 10 comprehensive cases."

    results = await run_evaluation(dataset, real_llm=False)
    passed, failures, assertions = check_assertions(results, tolerance=0.8)

    failure_msg = "\n".join(failures)
    assert passed, f"Evaluation harness assertions failed:\n{failure_msg}"
