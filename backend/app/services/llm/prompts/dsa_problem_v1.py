from typing import Optional
from app.services.llm.prompts.base import wrap_faculty_notes


def get_dsa_problem_prompt(
    topic: str,
    difficulty: str,
    focus_notes: Optional[str] = None,
) -> str:
    notes_block = wrap_faculty_notes(focus_notes) if focus_notes else ""

    return f"""You are an expert technical interview problem author for college engineering candidates.
Generate an original, rigorous Data Structures and Algorithms problem for:
- Topic: {topic}
- Difficulty: {difficulty}

{notes_block}

CRITICAL RELIABILITY REQUIREMENTS (SPEC.md §10.2):
1. Both `reference_solution` (optimal) and `brute_force_solution` (alternative/naive) MUST be written in Python 3.
2. Both solutions MUST read input from standard input (sys.stdin) and write the exact output to standard output (sys.stdout).
3. Both solutions MUST produce the EXACT same output for every valid test input.
4. Provide at least 8 diverse stdin `test_inputs`:
   - Sample cases
   - Minimal / base cases (e.g., single element, empty, zero, negative)
   - Edge cases (e.g., duplicates, boundary values, worst-case distribution)
   - At least 1 large input test case to test time complexity boundaries.
5. Provide starter code templates for Python, C++, and JavaScript.
6. Provide exactly 3 tiered hints (slight conceptual nudge -> data structure/approach -> implementation step).
7. Provide rubric criteria for 'strong', 'acceptable', and 'weak' candidate performance.

Return a JSON object conforming strictly to the requested schema. Ensure all JSON strings are properly escaped.
"""
