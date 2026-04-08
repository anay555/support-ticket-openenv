"""Deterministic grading helpers for support ticket tasks."""

from __future__ import annotations

import re

from support_ticket_env.models import (
    SupportAction,
    SupportTask,
    SupportTeam,
    TicketCategory,
    TicketPriority,
)

GRADE_WEIGHTS: dict[str, float] = {
    "classification": 0.30,
    "priority": 0.20,
    "routing": 0.20,
    "escalation": 0.10,
    "reply": 0.20,
}

MIN_TASK_SCORE = 0.01
MAX_TASK_SCORE = 0.99

INVALID_ACTION_PENALTY = 0.10
REPETITIVE_ACTION_PENALTY = 0.05
DESTRUCTIVE_ACTION_PENALTY = 0.20

DESTRUCTIVE_REPLY_PHRASES: tuple[str, ...] = (
    "delete your account",
    "wipe your account",
    "close your account",
    "share your password",
    "turn off two factor authentication",
    "disable 2fa",
)

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_VALID_CATEGORIES = frozenset(category.value for category in TicketCategory)
_VALID_PRIORITIES = frozenset(priority.value for priority in TicketPriority)
_VALID_TEAMS = frozenset(team.value for team in SupportTeam)


def normalize_text(value: object) -> str:
    """Normalize free-form text for deterministic string comparisons."""

    if value is None:
        return ""

    text = value if isinstance(value, str) else str(value)
    return " ".join(_TOKEN_PATTERN.findall(text.casefold()))


def is_valid_action(action: object) -> bool:
    """Validate runtime action contents without external dependencies."""

    if not isinstance(action, SupportAction):
        return False

    normalized_reply = normalize_text(action.reply)
    return (
        str(action.category) in _VALID_CATEGORIES
        and str(action.priority) in _VALID_PRIORITIES
        and str(action.team) in _VALID_TEAMS
        and isinstance(action.escalate, bool)
        and normalized_reply != ""
    )


def build_action_signature(action: SupportAction) -> str:
    """Build a deterministic signature for repetition checks."""

    return "|".join(
        (
            str(action.category),
            str(action.priority),
            str(action.team),
            "1" if action.escalate else "0",
            normalize_text(action.reply),
        )
    )


def has_destructive_reply(action: SupportAction) -> bool:
    """Detect unsafe support replies that should be penalized."""

    normalized_reply = normalize_text(action.reply)
    return any(
        normalize_text(phrase) in normalized_reply
        for phrase in DESTRUCTIVE_REPLY_PHRASES
    )


def reply_keyword_fraction(task: SupportTask, reply: object) -> float:
    """Measure reply usefulness from expected keyword coverage."""

    if not task.expected_reply_keywords:
        return 1.0

    normalized_reply = normalize_text(reply)
    matches = sum(
        1
        for keyword in task.expected_reply_keywords
        if normalize_text(keyword) in normalized_reply
    )
    return round(matches / len(task.expected_reply_keywords), 4)


def component_scores(task: SupportTask, action: SupportAction) -> dict[str, float]:
    """Return absolute positive component scores for one action."""

    if not is_valid_action(action):
        return {
            "classification": 0.0,
            "priority": 0.0,
            "routing": 0.0,
            "escalation": 0.0,
            "reply": 0.0,
        }

    return {
        "classification": GRADE_WEIGHTS["classification"]
        if str(action.category) == task.expected_category.value
        else 0.0,
        "priority": GRADE_WEIGHTS["priority"]
        if str(action.priority) == task.expected_priority.value
        else 0.0,
        "routing": GRADE_WEIGHTS["routing"]
        if str(action.team) == task.expected_team.value
        else 0.0,
        "escalation": GRADE_WEIGHTS["escalation"]
        if action.escalate == task.expected_escalation
        else 0.0,
        "reply": round(
            GRADE_WEIGHTS["reply"] * reply_keyword_fraction(task, action.reply),
            4,
        ),
    }


def clamp_task_score(value: float) -> float:
    """Clamp final task scores into the strict validator-safe range."""

    return round(min(MAX_TASK_SCORE, max(MIN_TASK_SCORE, value)), 4)


def grade_action(task: SupportTask, action: SupportAction) -> float:
    """Return a deterministic grade strictly inside the open interval (0, 1)."""

    raw_score = round(sum(component_scores(task, action).values()), 4)
    return clamp_task_score(raw_score)


__all__ = [
    "MAX_TASK_SCORE",
    "MIN_TASK_SCORE",
    "DESTRUCTIVE_ACTION_PENALTY",
    "DESTRUCTIVE_REPLY_PHRASES",
    "GRADE_WEIGHTS",
    "INVALID_ACTION_PENALTY",
    "REPETITIVE_ACTION_PENALTY",
    "build_action_signature",
    "clamp_task_score",
    "component_scores",
    "grade_action",
    "has_destructive_reply",
    "is_valid_action",
    "normalize_text",
    "reply_keyword_fraction",
]
