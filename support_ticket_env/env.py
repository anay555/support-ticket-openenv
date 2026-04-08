"""Environment interface and orchestration for support ticket tasks."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from support_ticket_env.models import (
    SupportAction,
    SupportObservation,
    SupportState,
    SupportTask,
)
from support_ticket_env.graders import MAX_TASK_SCORE
from support_ticket_env.reward import calculate_incremental_reward
from support_ticket_env.tasks import TASKS, get_task


class SupportTicketEnv:
    """Lightweight deterministic environment for support ticket handling."""

    def __init__(
        self,
        tasks: tuple[SupportTask, ...] = TASKS,
        default_task_id: str | None = None,
    ) -> None:
        if not tasks:
            raise ValueError("SupportTicketEnv requires at least one task.")

        self._tasks = tasks
        self._default_task_id = default_task_id
        self._next_task_index = 0
        self._current_task: SupportTask | None = None
        self._state: SupportState | None = None

    def reset(self, task_id: str | None = None) -> SupportObservation:
        """Load one task and return its initial observation."""

        selected_task = self._select_task(task_id or self._default_task_id)
        self._current_task = selected_task
        self._state = selected_task.initial_state()
        return self._build_observation()

    def step(
        self,
        action: object,
    ) -> tuple[SupportObservation, float, bool, dict[str, Any]]:
        """Apply an action and return observation, reward, done, and info."""

        task = self._require_task()
        state = self._require_state()

        if state.done:
            observation = self._build_observation()
            return (
                observation,
                0.0,
                True,
                {
                    "task_id": task.task_id,
                    "message": "Episode already completed. Call reset() to start again.",
                    "reward_breakdown": (
                        state.last_reward.to_dict() if state.last_reward is not None else {}
                    ),
                    "score_after_step": state.cumulative_score,
                },
            )

        reward_result = calculate_incremental_reward(task, state, action)

        state.steps_taken += 1
        state.last_score = reward_result.reward.delta
        state.raw_cumulative_score = reward_result.raw_cumulative_score
        state.cumulative_score = reward_result.reward.cumulative
        state.last_reward = reward_result.reward
        state.best_classification_score = max(
            state.best_classification_score,
            reward_result.component_scores["classification"],
        )
        state.best_priority_score = max(
            state.best_priority_score,
            reward_result.component_scores["priority"],
        )
        state.best_routing_score = max(
            state.best_routing_score,
            reward_result.component_scores["routing"],
        )
        state.best_escalation_score = max(
            state.best_escalation_score,
            reward_result.component_scores["escalation"],
        )
        state.best_reply_score = max(
            state.best_reply_score,
            reward_result.component_scores["reply"],
        )

        if isinstance(action, SupportAction):
            state.last_action = action
            state.history = state.history + (action,)

        if reward_result.action_signature is not None:
            state.action_signatures = state.action_signatures + (
                reward_result.action_signature,
            )

        if reward_result.notes:
            state.notes = state.notes + reward_result.notes

        state.done = (
            state.cumulative_score >= MAX_TASK_SCORE
            or state.steps_taken >= state.max_steps
        )

        observation = self._build_observation()
        info: dict[str, Any] = {
            "task_id": task.task_id,
            "component_scores": dict(reward_result.component_scores),
            "reward_breakdown": reward_result.reward.to_dict(),
            "score_after_step": state.cumulative_score,
            "valid_action": reward_result.valid_action,
            "repetitive_action": reward_result.repetitive_action,
            "destructive_action": reward_result.destructive_action,
            "notes": reward_result.notes,
        }
        return observation, reward_result.reward.delta, state.done, info

    def state(self) -> SupportState:
        """Return the current environment state."""

        return replace(self._require_state())

    def _select_task(self, task_id: str | None) -> SupportTask:
        """Choose a task deterministically."""

        if task_id is not None:
            return get_task(task_id)

        task = self._tasks[self._next_task_index]
        self._next_task_index = (self._next_task_index + 1) % len(self._tasks)
        return task

    def _build_observation(self) -> SupportObservation:
        """Build an observation snapshot from the current task and state."""

        task = self._require_task()
        state = self._require_state()
        return SupportObservation(
            task_id=task.task_id,
            difficulty=task.difficulty,
            title=task.title,
            objective=task.objective,
            customer_tier=task.customer_tier,
            subject=task.subject,
            message=task.message,
            steps_taken=state.steps_taken,
            max_steps=state.max_steps,
        )

    def _require_task(self) -> SupportTask:
        """Ensure a task has been loaded before interacting with the env."""

        if self._current_task is None:
            raise RuntimeError("reset() must be called before using the environment.")
        return self._current_task

    def _require_state(self) -> SupportState:
        """Ensure environment state exists before interacting with the env."""

        if self._state is None:
            raise RuntimeError("reset() must be called before using the environment.")
        return self._state


__all__ = ["SupportTicketEnv"]
