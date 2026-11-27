import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger("planner")


class PlanSlot(BaseModel):
    idx: int
    kind: str  # "concept", "dsa_code", "web_node_express", "web_react", "web_js", "web_mongo"
    topic: str
    difficulty: str  # "easy", "medium", "hard"
    intent: str  # "warm-up", "core_implementation", "complexity_analysis", "follow_up"
    completed: bool = False
    performance: Optional[str] = None  # "strong", "neutral", "weak"


class InterviewPlan(BaseModel):
    domain: str
    difficulty: str
    slots: List[PlanSlot] = Field(default_factory=list)
    current_slot_idx: int = 0
    consecutive_weak: int = 0
    consecutive_strong: int = 0


DIFFICULTY_LEVELS = ["easy", "medium", "hard"]


class InterviewPlanner:
    """
    SPEC.md §8.2 Planner:
    Creates an adaptive InterviewPlan of 3-6 slots (concept warm-up, coding problems,
    complexity/design follow-ups) with dynamic difficulty adjustments between slots.
    """

    def create_plan(
        self,
        domain: str,
        topics: List[str],
        base_difficulty: str = "medium",
        seniority: str = "junior",
        question_budget: int = 4,
        focus_notes: Optional[str] = None,
    ) -> InterviewPlan:
        budget = max(3, min(6, question_budget))
        domain_norm = domain.lower()
        base_diff = base_difficulty if base_difficulty in DIFFICULTY_LEVELS else "medium"

        if not topics:
            topics = ["hashing"] if domain_norm == "dsa" else ["Express"]

        slots: List[PlanSlot] = []

        if domain_norm == "dsa":
            # Slot 1: Primary selected DSA topic
            slots.append(
                PlanSlot(
                    idx=1,
                    kind="dsa_code",
                    topic=topics[0],
                    difficulty="easy" if base_diff == "easy" else "medium",
                    intent="warm-up",
                )
            )

            # Slot 2: Secondary or reinforced DSA coding problem
            core_topic = topics[1 % len(topics)] if len(topics) > 1 else topics[0]
            slots.append(
                PlanSlot(
                    idx=2,
                    kind="dsa_code",
                    topic=core_topic,
                    difficulty=base_diff,
                    intent="core_implementation",
                )
            )

            # Slot 3: Complexity / Edge Case reasoning or second problem
            if budget >= 3:
                third_topic = topics[2 % len(topics)]
                slots.append(
                    PlanSlot(
                        idx=3,
                        kind="dsa_code" if budget > 3 else "concept",
                        topic=third_topic,
                        difficulty=base_diff,
                        intent="complexity_analysis" if budget == 3 else "second_implementation",
                    )
                )

            # Slots 4-6 if requested in budget
            for i in range(4, budget + 1):
                t = topics[(i - 1) % len(topics)]
                slots.append(
                    PlanSlot(
                        idx=i,
                        kind="dsa_code" if i % 2 == 0 else "concept",
                        topic=t,
                        difficulty=base_diff,
                        intent=f"follow_up_slot_{i}",
                    )
                )

        else:  # Web Development
            # Slot 1: Concept warm-up
            slots.append(
                PlanSlot(
                    idx=1,
                    kind="concept",
                    topic=topics[0],
                    difficulty="easy" if base_diff == "easy" else "medium",
                    intent="warm-up",
                )
            )

            # Slot 2: Hands-on web task (e.g. Express, React, JS, Mongo)
            web_kind = "web_node_express"
            t_lower = topics[0].lower()
            if "react" in t_lower:
                web_kind = "web_react"
            elif "mongo" in t_lower:
                web_kind = "web_mongo"
            elif "js" in t_lower or "javascript" in t_lower:
                web_kind = "web_js"
            elif "css" in t_lower or "html" in t_lower:
                web_kind = "web_html_css"

            slots.append(
                PlanSlot(
                    idx=2,
                    kind=web_kind,
                    topic=topics[0],
                    difficulty=base_diff,
                    intent="hands_on_coding",
                )
            )

            # Slot 3+: Concept or secondary task
            if budget >= 3:
                second_topic = topics[1 % len(topics)]
                slots.append(
                    PlanSlot(
                        idx=3,
                        kind="concept",
                        topic=second_topic,
                        difficulty=base_diff,
                        intent="architecture_tradeoffs",
                    )
                )

            for i in range(4, budget + 1):
                t = topics[(i - 1) % len(topics)]
                slots.append(
                    PlanSlot(
                        idx=i,
                        kind="concept" if i % 2 == 1 else "web_js",
                        topic=t,
                        difficulty=base_diff,
                        intent=f"web_slot_{i}",
                    )
                )

        return InterviewPlan(
            domain=domain_norm,
            difficulty=base_diff,
            slots=slots,
            current_slot_idx=0,
            consecutive_weak=0,
            consecutive_strong=0,
        )

    def record_slot_outcome(
        self,
        plan: InterviewPlan,
        slot_idx: int,
        performance: str,  # "strong", "neutral", "weak"
    ) -> str:
        """
        Record slot performance and adapt next slot's difficulty (SPEC.md §8.2).
        Returns next recommended difficulty.
        """
        if 0 <= slot_idx < len(plan.slots):
            plan.slots[slot_idx].completed = True
            plan.slots[slot_idx].performance = performance

        if performance == "weak":
            plan.consecutive_weak += 1
            plan.consecutive_strong = 0
        elif performance == "strong":
            plan.consecutive_strong += 1
            plan.consecutive_weak = 0
        else:
            plan.consecutive_weak = 0
            plan.consecutive_strong = 0

        current_diff = plan.difficulty
        idx = DIFFICULTY_LEVELS.index(current_diff) if current_diff in DIFFICULTY_LEVELS else 1

        # Two consecutive weak -> ease difficulty
        if plan.consecutive_weak >= 2:
            new_idx = max(0, idx - 1)
            plan.difficulty = DIFFICULTY_LEVELS[new_idx]
            plan.consecutive_weak = 0
            logger.info(f"Adaptive difficulty eased to: {plan.difficulty}")

        # Two consecutive strong -> raise difficulty
        elif plan.consecutive_strong >= 2:
            new_idx = min(len(DIFFICULTY_LEVELS) - 1, idx + 1)
            plan.difficulty = DIFFICULTY_LEVELS[new_idx]
            plan.consecutive_strong = 0
            logger.info(f"Adaptive difficulty raised to: {plan.difficulty}")

        # Apply adjusted difficulty to upcoming slots
        for future_slot in plan.slots[slot_idx + 1:]:
            if not future_slot.completed:
                future_slot.difficulty = plan.difficulty

        return plan.difficulty


interview_planner = InterviewPlanner()
