from typing import Optional
from app.services.llm.prompts.base import wrap_faculty_notes


def get_web_task_prompt(
    kind: str,
    topic: str,
    difficulty: str,
    focus_notes: Optional[str] = None,
) -> str:
    notes_block = wrap_faculty_notes(focus_notes) if focus_notes else ""

    kind_guidelines = {
        "web_html_css": "Focus on semantic HTML5 structure, responsive layout (Flexbox/Grid), and CSS accessibility styling.",
        "web_js": "Focus on async programming, closures, event handling, or DOM manipulation algorithms.",
        "web_react": "Focus on React component state, custom hooks, useEffect lifecycles, and event dispatching.",
        "web_node_express": "Focus on Express middleware, route handlers, error handling, or token auth. Candidate code exports `app`.",
        "web_mongo": "Focus on MongoDB query pipelines or aggregation stages ($match, $group, $sort) on a seeded dataset.",
    }.get(kind, "Focus on modern full-stack web engineering.")

    return f"""You are an expert technical interviewer creating a real-world Web Development task.
Domain Task: {kind}
Topic: {topic}
Difficulty: {difficulty}

{kind_guidelines}

{notes_block}

REQUIREMENTS:
1. Provide a realistic hands-on prompt with unambiguous input/output requirements.
2. Supply clean starter code files in `starter_code`.
3. Provide a working `reference_solution`.
4. Include test specifications or assertions in `test_specification`.
5. Provide rubric evaluation snippets for 'strong', 'acceptable', and 'weak' submissions.

Return a JSON object conforming strictly to the requested schema.
"""
