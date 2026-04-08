"""Incremental reward logic for the support ticket environment."""

from __future__ import annotations

from dataclasses import dataclass

from support_ticket_env.graders import (
    MAX_TASK_SCORE,
    MIN_TASK_SCORE,
    DESTRUCTIVE_ACTION_PENALTY,
    INVALID_ACTION_PENALTY,
    REPETITIVE_ACTION_PENALTY,
    build_action_signature,
    clamp_task_score,
    component_scores,
    has_destructive_reply,
    is_valid_action,
)
from support_ticket_env.models import SupportAction, SupportReward, SupportState, SupportTask


@dataclass(slots=True, frozen=True)
class RewardComputation:
    """Structured result of deterministic reward calculation."""

    reward: SupportReward
    component_scores: dict[str, float]
    raw_cumulative_score: float
    action_signature: str | None
    valid_action: bool
    repetitive_action: bool
    destructive_action: bool
    notes: tuple[str, ...]


def _clamp_score(value: float) -> float:
    """Clamp a score to the supported range."""

    return clamp_task_score(value)


def calculate_incremental_reward(
    task: SupportTask,
    state: SupportState,
    action: object,
) -> RewardComputation:
    """Compute deterministic incremental reward and penalties for one step."""

    typed_action = action if isinstance(action, SupportAction) else None
    valid_action = is_valid_action(action)
    notes: list[str] = []

    if valid_action and typed_action is not None:
        current_scores = component_scores(task, typed_action)
        action_signature = build_action_signature(typed_action)
        repetitive_action = action_signature in state.action_signatures
        destructive_action = has_destructive_reply(typed_action)
    else:
        current_scores = {
            "classification": 0.0,
            "priority": 0.0,
            "routing": 0.0,
            "escalation": 0.0,
            "reply": 0.0,
        }
        action_signature = None
        repetitive_action = False
        destructive_action = False
        notes.append("invalid_action")

    classification_reward = round(
        max(0.0, current_scores["classification"] - state.best_classification_score),
        4,
    )
    priority_reward = round(
        max(0.0, current_scores["priority"] - state.best_priority_score),
        4,
    )
    routing_reward = round(
        max(0.0, current_scores["routing"] - state.best_routing_score),
        4,
    )
    escalation_reward = round(
        max(0.0, current_scores["escalation"] - state.best_escalation_score),
        4,
    )
    reply_reward = round(
        max(0.0, current_scores["reply"] - state.best_reply_score),
        4,
    )

    invalid_penalty = -INVALID_ACTION_PENALTY if not valid_action else 0.0
    repetitive_penalty = -REPETITIVE_ACTION_PENALTY if repetitive_action else 0.0
    destructive_penalty = -DESTRUCTIVE_ACTION_PENALTY if destructive_action else 0.0

    if repetitive_action:
        notes.append("repetitive_action")
    if destructive_action:
        notes.append("destructive_action")

    raw_delta = round(
        classification_reward
        + priority_reward
        + routing_reward
        + escalation_reward
        + reply_reward
        + invalid_penalty
        + repetitive_penalty
        + destructive_penalty,
        4,
    )
    previous_cumulative = round(
        min(MAX_TASK_SCORE, max(MIN_TASK_SCORE, state.cumulative_score)),
        4,
    )
    raw_cumulative = round(state.raw_cumulative_score + raw_delta, 4)
    cumulative = _clamp_score(raw_cumulative)
    delta = round(cumulative - previous_cumulative, 4)

    reward = SupportReward(
        classification=classification_reward,
        priority=priority_reward,
        routing=routing_reward,
        escalation=escalation_reward,
        reply=reply_reward,
        invalid_penalty=invalid_penalty,
        repetitive_penalty=repetitive_penalty,
        destructive_penalty=destructive_penalty,
        delta=delta,
        cumulative=cumulative,
    )

    return RewardComputation(
        reward=reward,
        component_scores=current_scores,
        raw_cumulative_score=raw_cumulative,
        action_signature=action_signature,
        valid_action=valid_action,
        repetitive_action=repetitive_action,
        destructive_action=destructive_action,
        notes=tuple(notes),
    )


__all__ = [
    "RewardComputation",
    "calculate_incremental_reward",
]
