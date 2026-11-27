def get_repair_prompt(
    previous_output: str,
    error_message: str,
    schema_description: str,
) -> str:
    return f"""The previous JSON output failed validation against the required schema.

ERROR DETAILS:
{error_message}

REQUIRED SCHEMA:
{schema_description}

PREVIOUS OUTPUT:
```json
{previous_output}
```

INSTRUCTIONS:
Fix the JSON output so that it conforms strictly to the schema.
Return ONLY valid, well-formed JSON without markdown code fences or explanatory prose.
"""
