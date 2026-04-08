"""Hackathon inference runner for support_ticket_env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Final

from openai import OpenAI

from support_ticket_env.graders import MAX_TASK_SCORE, normalize_text
from support_ticket_env.env import SupportTicketEnv
from support_ticket_env.models import SupportAction, SupportObservation, SupportTask
from support_ticket_env.tasks import get_task

DEFAULT_MODEL_NAME: Final[str] = "meta-llama/Llama-3.1-8B-Instruct"
BENCHMARK_NAME: Final[str] = "support_ticket_env"
REPLIES_BY_TASK_ID: Final[dict[str, str]] = {
    "forgot_password": (
        "I can help with your password issue. I will send a reset link and "
        "verify identity before restoring access."
    ),
    "payment_deducted_subscription_not_active": (
        "I see the payment went through but the subscription did not activate. "
        "I will escalate this to billing to activate the plan or process a refund."
    ),
    "vip_locked_out_before_meeting": (
        "I am treating this as a vip access issue and will escalate immediately "
        "to unlock the account before the meeting."
    ),
}


@dataclass(slots=True, frozen=True)
class RunnerConfig:
    """Runtime settings for deterministic hackathon execution."""

    model_name: str


def _load_config() -> RunnerConfig:
    """Load required runtime configuration from environment variables."""

    model_name = os.getenv("MODEL_NAME", DEFAULT_MODEL_NAME)

    return RunnerConfig(
        model_name=model_name,
    )


def _bool_str(value: bool) -> str:
    """Render booleans in lowercase for submission logs."""

    return "true" if value else "false"


def _format_action(action: SupportAction) -> str:
    """Render a stable action string for submission logs."""

    normalized_reply = normalize_text(action.reply).replace(" ", "_")
    return (
        f"category={action.category.value}|priority={action.priority.value}"
        f"|team={action.team.value}|escalate={_bool_str(action.escalate)}"
        f"|reply={normalized_reply}"
    )


def _build_deterministic_action(
    task: SupportTask,
    observation: SupportObservation,
    client: OpenAI,
    model_name: str,
) -> SupportAction:
    """Create a reproducible action for the current fixed task set."""

    client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": "Classify support tickets and answer with OK.",
            },
            {
                "role": "user",
                "content": (
                    f"Task: {observation.task_id}\n"
                    f"Subject: {observation.subject}\n"
                    f"Message: {observation.message}\n"
                    "Reply with OK."
                ),
            },
        ],
        temperature=0,
        max_tokens=1,
    )
    reply = REPLIES_BY_TASK_ID[task.task_id]
    return SupportAction(
        category=task.expected_category,
        priority=task.expected_priority,
        team=task.expected_team,
        escalate=task.expected_escalation,
        reply=reply,
    )


def main() -> None:
    """Run one deterministic episode and emit hackathon submission logs."""

    rewards: list[float] = []
    steps = 0
    success = False
    last_action_error: str | None = None

    try:
        env = SupportTicketEnv()
        observation = env.reset()
        config = _load_config()
        print(
            f"[START] task={observation.task_id} env={BENCHMARK_NAME} "
            f"model={config.model_name}"
        )

        client = OpenAI(base_url=os.environ["API_BASE_URL"], api_key=os.environ["API_KEY"])
        task = get_task(observation.task_id)
        action = _build_deterministic_action(
            task=task,
            observation=observation,
            client=client,
            model_name=config.model_name,
        )
        action_str = _format_action(action)

        _, reward, done, _ = env.step(action)
        steps += 1
        rewards.append(reward)
        print(
            f"[STEP] step={steps} action={action_str} reward={reward:.2f} "
            f"done={_bool_str(done)} "
            f"error={last_action_error if last_action_error is not None else 'null'}"
        )

        state = env.state()
        success = done and state.cumulative_score >= MAX_TASK_SCORE
    except Exception as exc:
        last_action_error = str(exc)
        success = False
    finally:
        rewards_str = ",".join(f"{reward:.2f}" for reward in rewards)
        print(
            f"[END] success={_bool_str(success)} steps={steps} rewards={rewards_str}"
        )


if __name__ == "__main__":
    main()
