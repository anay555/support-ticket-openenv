"""Typed models for the support ticket environment."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class TicketCategory(StrEnum):
    """Supported ticket classification buckets."""

    ACCOUNT_ACCESS = "account_access"
    BILLING = "billing"


class TicketPriority(StrEnum):
    """Supported ticket urgency levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class SupportTeam(StrEnum):
    """Routing destinations for support tickets."""

    AUTH_SUPPORT = "auth_support"
    BILLING_OPS = "billing_ops"
    VIP_SUPPORT = "vip_support"


class TaskDifficulty(StrEnum):
    """Difficulty labels used by the environment."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass(slots=True, frozen=True)
class SupportAction:
    """A single agent decision for classifying and responding to a ticket."""

    category: TicketCategory
    priority: TicketPriority
    team: SupportTeam
    escalate: bool
    reply: str


@dataclass(slots=True, frozen=True)
class SupportObservation:
    """The information exposed to an agent at each step."""

    task_id: str
    difficulty: TaskDifficulty
    title: str
    objective: str
    customer_tier: str
    subject: str
    message: str
    steps_taken: int
    max_steps: int
    allowed_categories: tuple[TicketCategory, ...] = field(
        default_factory=lambda: tuple(TicketCategory)
    )
    allowed_priorities: tuple[TicketPriority, ...] = field(
        default_factory=lambda: tuple(TicketPriority)
    )
    allowed_teams: tuple[SupportTeam, ...] = field(
        default_factory=lambda: tuple(SupportTeam)
    )


@dataclass(slots=True, frozen=True)
class SupportReward:
    """Reward breakdown for a single environment step."""

    classification: float = 0.0
    priority: float = 0.0
    routing: float = 0.0
    escalation: float = 0.0
    reply: float = 0.0
    invalid_penalty: float = 0.0
    repetitive_penalty: float = 0.0
    destructive_penalty: float = 0.0
    delta: float = 0.0
    cumulative: float = 0.0

    def to_dict(self) -> dict[str, float]:
        """Serialize the reward for debug info and API responses."""

        return {
            "classification": self.classification,
            "priority": self.priority,
            "routing": self.routing,
            "escalation": self.escalation,
            "reply": self.reply,
            "invalid_penalty": self.invalid_penalty,
            "repetitive_penalty": self.repetitive_penalty,
            "destructive_penalty": self.destructive_penalty,
            "delta": self.delta,
            "cumulative": self.cumulative,
        }


@dataclass(slots=True)
class SupportState:
    """Mutable environment state tracked across steps."""

    task_id: str
    difficulty: TaskDifficulty
    title: str
    objective: str
    steps_taken: int = 0
    max_steps: int = 3
    last_action: SupportAction | None = None
    last_score: float = 0.0
    raw_cumulative_score: float = 0.0
    cumulative_score: float = 0.01
    last_reward: SupportReward | None = None
    best_classification_score: float = 0.0
    best_priority_score: float = 0.0
    best_routing_score: float = 0.0
    best_escalation_score: float = 0.0
    best_reply_score: float = 0.0
    done: bool = False
    history: tuple[SupportAction, ...] = field(default_factory=tuple)
    action_signatures: tuple[str, ...] = field(default_factory=tuple)
    notes: tuple[str, ...] = field(default_factory=tuple)


@dataclass(slots=True, frozen=True)
class SupportTask:
    """A deterministic ticket scenario with grading expectations."""

    task_id: str
    difficulty: TaskDifficulty
    title: str
    objective: str
    customer_tier: str
    subject: str
    message: str
    expected_category: TicketCategory
    expected_priority: TicketPriority
    expected_team: SupportTeam
    expected_escalation: bool
    expected_reply_keywords: tuple[str, ...]
    max_steps: int = 3

    def initial_observation(self) -> SupportObservation:
        """Build the first observation for this task."""

        return SupportObservation(
            task_id=self.task_id,
            difficulty=self.difficulty,
            title=self.title,
            objective=self.objective,
            customer_tier=self.customer_tier,
            subject=self.subject,
            message=self.message,
            steps_taken=0,
            max_steps=self.max_steps,
        )

    def initial_state(self) -> SupportState:
        """Build the initial mutable state for this task."""

        return SupportState(
            task_id=self.task_id,
            difficulty=self.difficulty,
            title=self.title,
            objective=self.objective,
            max_steps=self.max_steps,
        )
