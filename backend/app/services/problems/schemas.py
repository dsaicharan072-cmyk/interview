from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TestCaseSchema(BaseModel):
    __test__ = False
    input: str = Field(..., description="Raw stdin input as a string")
    expected_output: Optional[str] = Field(None, description="Expected stdout (populated by executing reference solution)")
    explanation: Optional[str] = Field(None, description="Explanation for sample test cases")
    category: str = Field("standard", description="sample, edge_case, or large_input")


class DSAPolishedProblem(BaseModel):
    """
    Pydantic schema for AI-generated DSA problems strictly matching SPEC.md §10.2.
    """
    title: str
    topic: str
    difficulty: str  # 'easy' | 'medium' | 'hard'
    statement: str
    input_format: str
    output_format: str
    constraints: List[str] = Field(default_factory=list)
    visible_tests: List[TestCaseSchema] = Field(
        ..., min_length=2, description="At least 2 sample/visible test cases"
    )
    reference_solution: str = Field(
        ..., description="Optimal Python 3 solution reading stdin and printing to stdout"
    )
    brute_force_solution: str = Field(
        ..., description="Independent brute-force Python 3 solution reading stdin and printing to stdout"
    )
    test_inputs: List[str] = Field(
        ..., min_length=8, description="At least 8 diverse stdin test inputs including edge cases and large scale"
    )
    edge_cases: List[str] = Field(default_factory=list)
    expected_complexity: str = Field(..., description="e.g. Time: O(N log N), Space: O(N)")
    hints: List[str] = Field(..., min_length=3, max_length=3, description="Exactly 3 tiered hints")
    common_mistakes: List[str] = Field(default_factory=list)
    starter_code: Dict[str, str] = Field(
        default_factory=dict, description="Starter code for python, cpp, and javascript"
    )
    rubric_snippet: Dict[str, str] = Field(
        ..., description="Evaluation guidelines with 'strong', 'acceptable', and 'weak'"
    )


class WebTaskSchema(BaseModel):
    """
    Pydantic schema for AI-generated Web Development tasks matching SPEC.md §10.3.
    """
    title: str
    kind: str  # 'web_html_css' | 'web_js' | 'web_react' | 'web_node_express' | 'web_mongo'
    topic: str
    difficulty: str
    statement: str
    input_format: str
    output_format: str
    constraints: List[str] = Field(default_factory=list)
    starter_code: Dict[str, str] = Field(
        ..., description="Initial starter files or module code"
    )
    reference_solution: str = Field(
        ..., description="Reference implementation for validation"
    )
    test_specification: Dict[str, Any] = Field(
        default_factory=dict,
        description="Assertions, request tests, or query evaluation dataset"
    )
    rubric_snippet: Dict[str, str] = Field(
        ..., description="Rubric criteria with 'strong', 'acceptable', 'weak'"
    )


class ConceptQuestionSchema(BaseModel):
    """
    Pydantic schema for voice-based concept questions matching SPEC.md §10.3.
    """
    title: str
    topic: str
    difficulty: str
    question: str
    intent: str
    answer_key: Dict[str, Any] = Field(
        ..., description="Core points, nuances, and common misconceptions"
    )
    rubric_snippet: Dict[str, str] = Field(
        ..., description="Rubric criteria with 'strong', 'acceptable', 'weak'"
    )


class ProblemValidationResult(BaseModel):
    is_valid: bool
    total_tests: int = 0
    passed_tests: int = 0
    execution_time_s: float = 0.0
    error_message: Optional[str] = None
    diagnostics: List[Dict[str, Any]] = Field(default_factory=list)
