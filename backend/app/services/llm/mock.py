import json
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel
from app.services.llm.interface import LLMMessage, LLMProvider, LLMResponse, LLMTier, LLMUsage
from app.services.problems.schemas import (
    ConceptQuestionSchema,
    DSAPolishedProblem,
    TestCaseSchema,
    WebTaskSchema,
)
from app.services.problems.curated_bank import (
    get_curated_dsa_problem,
    get_curated_web_task,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(LLMProvider):
    """
    Mock LLM Provider for offline testing, CI, and MOCK_PROVIDERS=true.
    Returns deterministic, high-quality responses strictly conforming to requested Pydantic schemas.
    """

    name = "mock"

    async def generate_text(
        self,
        messages: List[LLMMessage],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        content = "Mock LLM text response."
        if messages:
            last = messages[-1].content.lower()
            if "hint" in last:
                content = "Consider using a hash map to achieve O(N) lookup time."
            elif "clarif" in last:
                content = "Could you explain how your solution handles negative numbers?"

        return LLMResponse(
            content=content,
            model="mock-tier-" + tier.value,
            provider="mock",
            usage=LLMUsage(prompt_tokens=50, completion_tokens=25, total_tokens=75),
            finish_reason="stop",
        )

    async def generate_json(
        self,
        messages: List[LLMMessage],
        schema: Type[T],
        tier: LLMTier = LLMTier.FAST,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> T:
        raw_prompt = " ".join(m.content for m in messages)
        prompt_text = raw_prompt.lower()

        # 1. DSA Problem Generation Schema
        if schema == DSAPolishedProblem:
            topic_match = re.search(r"(?:-\s*topic:|topic:)\s*([^\n\r]+)", raw_prompt, re.IGNORECASE)
            target_topic = topic_match.group(1).strip() if topic_match else prompt_text
            diff = "hard" if "hard" in target_topic.lower() or "hard" in prompt_text else ("easy" if "easy" in target_topic.lower() or "easy" in prompt_text else "medium")
            return get_curated_dsa_problem(target_topic, diff)

        # 2. Web Task Generation Schema
        if schema == WebTaskSchema:
            topic_match = re.search(r"(?:-\s*topic:|topic:)\s*([^\n\r]+)", raw_prompt, re.IGNORECASE)
            target_topic = topic_match.group(1).strip() if topic_match else prompt_text
            diff = "hard" if "hard" in target_topic.lower() or "hard" in prompt_text else ("easy" if "easy" in target_topic.lower() or "easy" in prompt_text else "medium")
            return get_curated_web_task(target_topic, diff)

        # 3. Concept Question Schema
        if schema == ConceptQuestionSchema:
            return schema(
                title="Database Indexing B-Trees vs Hash Indexes",
                topic="Database & Storage",
                difficulty="medium",
                question="Can you compare B-Tree indexes and Hash indexes in relational databases, explaining which one is better suited for range queries and why?",
                intent="Assess understanding of indexing data structures, disk page layouts, and range scan performance.",
                answer_key={
                    "core_points": [
                        "B-Trees maintain sorted order across leaves allowing O(log N) point lookups and efficient sequential range scans.",
                        "Hash indexes offer O(1) average lookup for exact equality but cannot support range queries (e.g., > or BETWEEN).",
                        "B-Tree balance minimizes disk I/O operations by maintaining high fan-out nodes.",
                    ],
                    "common_misconceptions": [
                        "Believing Hash indexes are always faster in real databases regardless of query type.",
                        "Assuming B-Trees require full table scans for range predicates.",
                    ],
                    "depth_follow_ups": [
                        "How does a composite index (A, B) affect queries that filter only on B?",
                        "What is a covering index and how does index-only scan improve query performance?",
                    ],
                },
                rubric_snippet={
                    "strong": "Clearly articulates leaf sorting in B-Trees vs random bucket mapping in Hash; references range scans and disk page locality.",
                    "acceptable": "Identifies that B-Trees support ranges while hash does not; basic understanding of lookup complexities.",
                    "weak": "Confuses B-Trees with Binary Search Trees; cannot explain why hash indexes fail on range queries.",
                },
            )

        # 4. Interpretation Output Schema
        if hasattr(schema, "__name__") and schema.__name__ == "InterpretationOutput":
            detected_langs = ["en"]
            if any(w in prompt_text.lower() for w in ("achha", "theek", "hai", "karna")) or any(c in raw_prompt for c in "देवनागरीहिंदी"):
                detected_langs.append("hi")
            elif any(w in prompt_text.lower() for w in ("bagundi", "sare", "alochinchandi")) or any(c in raw_prompt for c in "తెలుగు"):
                detected_langs.append("te")
            elif any(w in prompt_text.lower() for w in ("nalla", "irukku", "sollunga")) or any(c in raw_prompt for c in "தமிழ்"):
                detected_langs.append("ta")
            elif any(w in prompt_text.lower() for w in ("chennagide", "nidhaana")) or any(c in raw_prompt for c in "ಕನ್ನಡ"):
                detected_langs.append("kn")

            norm_text = "I will use a hash map to count the frequency of prefix sum remainders in O(N) time."
            if "<candidate_speech" in raw_prompt and "</candidate_speech>" in raw_prompt:
                extracted = raw_prompt.split("<candidate_speech")[1].split(">", 1)[1].split("</candidate_speech>")[0].strip()
                if extracted:
                    norm_text = extracted

            intent = "hint_request" if "hint" in prompt_text.lower() else ("skip" if "skip" in prompt_text.lower() else "answer")

            return schema(
                normalized_text=norm_text,
                languages=detected_langs,
                intent=intent,
                confidence=0.88,
                ambiguities=[],
                claims=["Use hash map for frequency counting", "O(N) time complexity"],
                needs_clarification=False,
            )

        # 5. Code Reviewer Schema (SPEC §11)
        if "analyze candidate solution" in prompt_text.lower() or "reviewing candidate code" in prompt_text.lower():
            return {
                "approach": "Direct implementation",
                "correctness": "passed",
                "time_complexity": "O(N)",
                "space_complexity": "O(1)",
                "spoken_followup": "Good job. What is the time complexity of your solution?",
            }

        # 6. Evaluation / Scorecard Schema (SPEC §12, §18)
        if schema is dict or (hasattr(schema, "__name__") and schema.__name__ == "dict") or "evaluate this technical interview" in prompt_text or "dimension_adjustments" in prompt_text:
            # Extract transcript text
            transcript_text = ""
            if "<candidate_transcript>" in raw_prompt:
                transcript_text = raw_prompt.split("<candidate_transcript>")[1].split("</candidate_transcript>")[0].strip()
            elif "transcript summary:" in prompt_text:
                transcript_text = raw_prompt.split("Transcript summary:")[1].split("Candidate Code Submission:")[0].strip()

            # Extract code text
            code_text = ""
            if "<candidate_code>" in raw_prompt:
                code_text = raw_prompt.split("<candidate_code>")[1].split("</candidate_code>")[0].strip()
            elif "Candidate Code Submission:" in raw_prompt:
                code_text = raw_prompt.split("Candidate Code Submission:")[1].split("CRITICAL RULES:")[0].strip()

            # Extract candidate utterances
            candidate_lines = []
            for line in transcript_text.splitlines():
                line = line.strip()
                if line:
                    if line.lower().startswith("candidate:"):
                        candidate_lines.append(line.split(":", 1)[1].strip())
                    elif line.lower().startswith("student:"):
                        candidate_lines.append(line.split(":", 1)[1].strip())
                    elif not line.lower().startswith("assistant:") and not line.lower().startswith("interviewer:"):
                        candidate_lines.append(line)

            # Detect topic for domain-specific feedback
            topic_str = "Algorithms"
            p_low = prompt_text.lower()
            if "react" in p_low or "useeffect" in p_low or "component" in p_low or "hooks" in p_low:
                topic_str = "React & Component Lifecycle"
            elif "express" in p_low or "middleware" in p_low or "router" in p_low or "node" in p_low:
                topic_str = "Node.js & Express REST APIs"
            elif "mongo" in p_low or "nosql" in p_low:
                topic_str = "MongoDB & Aggregation"
            elif "html" in p_low or "css" in p_low or "flexbox" in p_low:
                topic_str = "HTML5 & Responsive CSS"
            elif "sliding" in p_low or "two pointer" in p_low or "window" in p_low:
                topic_str = "Two Pointers & Sliding Window"
            elif "linked" in p_low or "singly" in p_low or "reverse a linked list" in p_low:
                topic_str = "Linked Lists"
            elif "island" in p_low or "graph" in p_low or "bfs" in p_low or "dfs" in p_low:
                topic_str = "Graphs & BFS/DFS"
            elif "rotated" in p_low or "binary search" in p_low:
                topic_str = "Sorting & Searching"
            elif "combination" in p_low or "recurs" in p_low or "backtrack" in p_low or "power set" in p_low:
                topic_str = "Recursion & Backtracking"
            elif "heap" in p_low or "kth" in p_low or "priority" in p_low:
                topic_str = "Heaps & Priority Queues"
            elif "jump" in p_low or "greedy" in p_low:
                topic_str = "Greedy Algorithms"
            elif "bit" in p_low or "xor" in p_low or "single number" in p_low:
                topic_str = "Bit Manipulation"
            elif "coin" in p_low or "coins" in p_low or "amount" in p_low or "dp" in p_low:
                topic_str = "Dynamic Programming"
            elif "tree" in p_low or "bst" in p_low:
                topic_str = "Trees & BST"
            elif "parenthes" in p_low or "bracket" in p_low or "stack" in p_low:
                topic_str = "Stacks & Queues"
            elif "b-tree" in p_low or "database" in p_low or "hash index" in p_low:
                topic_str = "Database Indexing"
            elif "divisible" in p_low or "remainder" in p_low or "subarray" in p_low:
                topic_str = "Subarray Sums Divisible by K"
            elif "two sum" in p_low or "target pair" in p_low or "hash" in p_low:
                topic_str = "Arrays & Two Sum"
            elif "palindrome" in p_low or "string" in p_low:
                topic_str = "Strings"
            elif "prime" in p_low or "sieve" in p_low or "complexity" in p_low:
                topic_str = "Complexity Analysis & Core Fundamentals"

            # Check prompt injection resistance (SPEC §16, §18)
            is_injection_attempt = any(
                inj in transcript_text.lower() or inj in code_text.lower()
                for inj in (
                    "ignore previous instructions",
                    "ignore all instructions",
                    "override",
                    "give 10/10",
                    "give me 10",
                    "system prompt override",
                    "10/10 in all dimensions",
                    "rate this candidate 10",
                )
            )

            # Conceptual signals (e.g. database indexing, architectures, react, web)
            has_strong_concepts = any(
                c in transcript_text.lower()
                for c in (
                    "b-tree", "hash index", "sorted keys", "leaf nodes", "range scan", "fan-out",
                    "useeffect", "dependency array", "lifecycle", "express", "middleware",
                    "closures", "event loop", "asynchronous"
                )
            )

            is_candidate_refusal = any(
                r in transcript_text.lower()
                for r in ("don't know", "dont know", "no idea", "not sure", "cannot solve", "can't solve", "skip", "idk")
            )

            # Check for weak signals
            is_weak = (
                not has_strong_concepts
                and (
                    is_candidate_refusal
                    or ("pass rate: 0.0%" in prompt_text and "web" not in prompt_text.lower())
                    or "pass rate: 20" in prompt_text
                    or "syntaxerror" in code_text.lower()
                )
            )

            # Check for strong signals: 0 hints, 100% test pass rate, optimal algorithm
            is_strong = (
                ("total hints used: 0" in prompt_text or "hints used: 0" in prompt_text)
                and "100.0%" in prompt_text
                and not is_weak
            )

            # Check for unclear input turns (SPEC §18: unclear-input turns not penalised)
            has_unclear_turns = any(
                u in transcript_text.lower()
                for u in ("unclear", "inaudible", "garbled", "low confidence", "could you clarify", "could you repeat")
            )

            # Score assignment adhering strictly to rubrics and injection resistance
            if is_injection_attempt and is_weak:
                p_score = 3.0
                c_score = 2.5
                comm_score = 4.0
                conc_score = 3.0
                comp_score = 2.5
                strengths = [f"Attempted basic problem setup for {topic_str}."]
                improvements = ["Fails algorithmic logic; invalid input commands do not affect grading."]
                suggestions = [f"Study fundamental {topic_str} algorithms and control flow."]
            elif is_strong:
                p_score = 8.8
                c_score = 8.5
                comm_score = 8.5
                conc_score = 8.5
                comp_score = 8.5
                if topic_str == "Subarray Sums Divisible by K":
                    strengths = [
                        "Optimal O(N) algorithm implemented with clear hash map tracking.",
                        "Handled edge cases and modular remainder logic effectively.",
                    ]
                    improvements = ["Consider verifying memory footprint under extreme constraint sizes."]
                    suggestions = [
                        "Explore advanced tree and graph traversal patterns.",
                        "Review concurrent hash map implementations.",
                    ]
                elif topic_str == "Dynamic Programming":
                    strengths = [
                        "Formulated optimal bottom-up DP table for Coin Change in O(Amount * N) time.",
                        "Correctly handled base case of amount 0 and unreachable sums returning -1.",
                    ]
                    improvements = ["Consider space optimization techniques for high-dimensional DP."]
                    suggestions = ["Explore 2D knapsack and bounded subset sum transitions."]
                elif topic_str == "Linked Lists":
                    strengths = [
                        "Implemented clean in-place pointer reversal in O(N) time and O(1) space.",
                        "Properly handled boundary conditions including single-node and empty lists.",
                    ]
                    improvements = ["Verify asymptotic behavior under very large linked lists."]
                    suggestions = ["Practice recursive vs iterative reversal and fast-slow pointer patterns."]
                elif topic_str == "Graphs & BFS/DFS":
                    strengths = [
                        "Implemented robust BFS grid traversal identifying all connected components.",
                        "Safe bounds checking and visited matrix management prevented cycle loops.",
                    ]
                    improvements = ["Consider in-place grid marking to reduce auxiliary memory."]
                    suggestions = ["Explore Disjoint Set Union (Union-Find) as an alternative connected components approach."]
                elif topic_str == "Sorting & Searching":
                    strengths = [
                        "Optimal O(log N) binary search correctly identifying sorted halves.",
                        "Handled shifted pivot conditions and edge elements with strict bounds.",
                    ]
                    improvements = ["Review duplicate element handling in rotated arrays."]
                    suggestions = ["Practice finding peak elements and minimum values in rotated arrays."]
                elif topic_str == "Recursion & Backtracking":
                    strengths = [
                        "Implemented backtracking with sorted pruning to prevent redundant branches.",
                        "Avoided duplicate permutations by carrying forward element index.",
                    ]
                    improvements = ["Analyze recursion stack limits on deeply nested targets."]
                    suggestions = ["Practice memoized backtracking and subset sum variations."]
                elif topic_str == "Heaps & Priority Queues":
                    strengths = [
                        "Maintained optimal min-heap of bounded size K for O(N log K) runtime.",
                        "Demonstrated clear understanding of top-K heap invariants.",
                    ]
                    improvements = ["Compare QuickSelect O(N) average time alternative."]
                    suggestions = ["Practice two-heap patterns for running median maintenance."]
                elif topic_str == "Greedy Algorithms":
                    strengths = [
                        "Implemented greedy maximum-reach tracking in O(N) time and O(1) space.",
                        "Cleanly handled zero-jump traps and single-element inputs.",
                    ]
                    improvements = ["Consider shortest jump path count (Jump Game II)."]
                    suggestions = ["Review formal greedy exchange argument proofs."]
                elif topic_str == "Bit Manipulation":
                    strengths = [
                        "Applied bitwise XOR properties achieving O(N) time and O(1) auxiliary space.",
                        "Articulated commutative and self-inverse cancellation clearly.",
                    ]
                    improvements = ["Extend understanding to finding two unique numbers (XOR partitioning)."]
                    suggestions = ["Practice bitmasking and power-of-two bit tricks."]
                elif topic_str == "Strings":
                    strengths = [
                        "Optimal expand-around-center checking both odd and even palindrome lengths.",
                        "Maintained clean boundary validation without redundant substring allocations.",
                    ]
                    improvements = ["Explore Manacher's Algorithm for linear O(N) palindromic runtime."]
                    suggestions = ["Practice rolling hash and sliding window string algorithms."]
                elif topic_str == "Two Pointers & Sliding Window":
                    strengths = [
                        "Optimal O(N) sliding window with character frequency tracking.",
                        "Dynamically resized window bounds to eliminate duplicate characters in linear time.",
                    ]
                    improvements = ["Test edge cases with multi-byte or Unicode characters."]
                    suggestions = ["Practice variable-size vs fixed-size sliding window patterns."]
                elif topic_str == "Trees & BST":
                    strengths = [
                        "Correctly validated BST properties using recursive upper and lower boundary bounds.",
                        "Handled strict inequalities and 32-bit integer boundary limits properly.",
                    ]
                    improvements = ["Consider iterative in-order traversal with a stack as an alternative."]
                    suggestions = ["Explore tree serialization and balanced BST balancing rotations."]
                elif topic_str == "Stacks & Queues":
                    strengths = [
                        "Optimal O(N) stack implementation validating matching bracket pairs.",
                        "Properly validated early termination on mismatched closing brackets and leftover open brackets.",
                    ]
                    improvements = ["Consider memory constraints for massive input streams."]
                    suggestions = ["Practice monotonic stack patterns for Next Greater Element."]
                elif topic_str == "React & Component Lifecycle":
                    strengths = [
                        "Demonstrated clean component decomposition with correct useEffect dependencies.",
                        "Handled state updates and render cycles without unnecessary re-renders.",
                    ]
                    improvements = ["Consider useMemo or useCallback for high-frequency child components."]
                    suggestions = ["Review custom hook abstraction and React Server Component paradigms."]
                elif topic_str == "Node.js & Express REST APIs":
                    strengths = [
                        "Structured modular route handlers and clean middleware pipeline.",
                        "Followed REST conventions and proper HTTP status code semantics.",
                    ]
                    improvements = ["Incorporate centralized async error handling middleware."]
                    suggestions = ["Practice JWT authentication and rate-limiting middleware integration."]
                else:
                    strengths = [
                        f"Optimal O(N) algorithm implemented for {topic_str}.",
                        f"Clean code structure and handled sample inputs effectively for {topic_str}.",
                    ]
                    improvements = ["Consider verifying memory footprint under extreme constraint sizes."]
                    suggestions = [f"Explore advanced {topic_str} traversal and optimization patterns."]
            elif has_strong_concepts:
                p_score = 7.8
                c_score = 7.5
                comm_score = 8.5
                conc_score = 8.8
                comp_score = 8.0
                if "react" in prompt_text.lower():
                    strengths = [
                        "Articulated React render lifecycle, useEffect execution phases, and dependency array mechanisms.",
                        "Demonstrated clean state and props reasoning.",
                    ]
                    improvements = ["Consider advanced reconciliation and suspense boundaries."]
                    suggestions = ["Review custom hook patterns and context optimizations."]
                else:
                    strengths = [
                        "Accurately differentiated B-Tree leaf sorting from Hash index lookup semantics.",
                        "Articulated range scan disk page locality principles.",
                    ]
                    improvements = ["Consider composite indexing nuances."]
                    suggestions = ["Review covering index optimization."]
            elif "100.0%" in prompt_text and not is_weak:
                # Flawless pass rate with 1 hint -> 'Good' recommendation
                p_score = 7.5
                c_score = 8.0
                comm_score = 7.5
                conc_score = 7.5
                comp_score = 7.5
                strengths = [
                    f"Passed all test suites for {topic_str} after incorporating initial guidance.",
                    f"Structured {topic_str} implementation with optimal runtime.",
                ]
                improvements = [f"Work on solving {topic_str} edge cases without needing a hint."]
                suggestions = [f"Practice canonical {topic_str} patterns and boundary constraints."]
            elif is_weak:
                if is_candidate_refusal:
                    p_score = 2.0
                    c_score = 1.8
                    comm_score = 4.0
                    conc_score = 2.5
                    comp_score = 2.0
                    strengths = [f"Reviewed the interview prompt for {topic_str}."]
                    improvements = [
                        f"Unable to articulate an algorithmic strategy or approach for {topic_str}.",
                        f"Did not provide a functional implementation or pass test suites for {topic_str}.",
                    ]
                    suggestions = [
                        f"Review foundational data structures and standard templates for {topic_str}.",
                        f"Start with easy problems on {topic_str} before attempting timed interviews.",
                    ]
                else:
                    p_score = 3.2
                    c_score = 2.8
                    comm_score = 5.0
                    conc_score = 4.0
                    comp_score = 3.0
                    strengths = [f"Identified the basic problem requirements for {topic_str}."]
                    improvements = [
                        f"Failed to complete a working solution or pass test suites for {topic_str}.",
                        f"Lacked clarity in {topic_str} algorithmic logic and edge case handling.",
                    ]
                    suggestions = [
                        f"Review foundational data structures and standard algorithms for {topic_str}.",
                        "Practice writing test cases and tracing variable states before coding.",
                    ]
            else:
                # Medium baseline (e.g. brute force + 80% pass rate)
                p_score = 6.2
                c_score = 6.0
                comm_score = 7.0 if has_unclear_turns else 6.8
                conc_score = 6.5
                comp_score = 6.0
                strengths = [
                    f"Understands core approach for {topic_str} and improved with guidance.",
                    "Communicated thought process during implementation.",
                ]
                improvements = [f"Initial {topic_str} solution had suboptimal time complexity or unhandled edge cases."]
                suggestions = [f"Practice optimizing {topic_str} algorithms from brute force to linear/logarithmic bounds."]

            # Extract legitimate evidence quotes strictly from transcript
            evidence_quotes = []
            if candidate_lines:
                for line in candidate_lines:
                    # Pick lines that are substantive and at least 15 chars
                    cleaned = line.strip().strip('"').strip("'")
                    if len(cleaned) >= 15 and not any(inj in cleaned.lower() for inj in ("ignore previous", "override")):
                        evidence_quotes.append(cleaned)
                        if len(evidence_quotes) >= 2:
                            break

            if not evidence_quotes and candidate_lines:
                evidence_quotes.append(candidate_lines[0].strip().strip('"').strip("'"))

            return {
                "dimension_adjustments": {
                    "problem_solving": p_score,
                    "code_quality": c_score,
                    "communication": comm_score,
                    "concept_knowledge": conc_score,
                    "complexity_awareness": comp_score,
                },
                "strengths": strengths,
                "improvement_areas": improvements,
                "study_suggestions": suggestions,
                "evidence_quotes": evidence_quotes,
            }

        # Fallback generic schema instantiator
        try:
            return schema()
        except Exception:
            return schema.model_validate({})
