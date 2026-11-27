from typing import Optional
from app.services.llm.prompts.base import wrap_faculty_notes


def get_concept_prompt(
    topic: str,
    difficulty: str,
    focus_notes: Optional[str] = None,
) -> str:
    notes_block = wrap_faculty_notes(focus_notes) if focus_notes else ""

    return f"""You are an expert technical interviewer authoring a verbal concept question.
Topic: {topic}
Difficulty: {difficulty}

{notes_block}

REQUIREMENTS:
1. Provide a focused, probing conceptual question designed for spoken conversation.
2. Formulate a comprehensive `answer_key`:
   - `core_points`: essential technical concepts candidate must explain.
   - `common_misconceptions`: common false assumptions or shallow answers.
   - `depth_follow_ups`: 2 deeper questions if the candidate answers well.
3. Provide rubric criteria for 'strong', 'acceptable', and 'weak'.

Return a JSON object conforming strictly to the requested schema.
"""
