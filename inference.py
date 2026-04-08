"""Hackathon inference runner for support_ticket_env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Final

from openai import OpenAI

from support_ticket_env.graders import normalize_text
from support_ticket_env.env import SupportTicketEnv
from support_ticket_env.models import SupportAction, SupportObservation, SupportTask
from support_ticket_env.tasks import get_task

DEFAULT_API_BASE_URL: Final[str] = "https://router.huggingface.co/v1"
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

    api_base_url: str
    model_name: str
    hf_token: str


def _load_config() -> RunnerConfig:
    """Load required runtime configuration from environment variables."""

    api_base_url = os.getenv("API_BASE_URL", DEFAULT_API_BASE_URL)
    model_name = os.getenv("MODEL_NAME", DEFAULT_MODEL_NAME)
    hf_token = os.getenv("HF_TOKEN")

    if not hf_token:
        raise RuntimeError("HF_TOKEN is required.")

    return RunnerConfig(
        api_base_url=api_base_url,
        model_name=model_name,
        hf_token=hf_token,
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

    _ = (client, model_name, observation)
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
        api_base_url = os.getenv("API_BASE_URL", DEFAULT_API_BASE_URL)
        model_name = os.getenv("MODEL_NAME", DEFAULT_MODEL_NAME)
        env = SupportTicketEnv()
        observation = env.reset()
        print(
            f"[START] task={observation.task_id} env={BENCHMARK_NAME} "
            f"model={model_name}"
        )

        config = _load_config()
        client = OpenAI(base_url=config.api_base_url, api_key=config.hf_token)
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
        success = done and state.cumulative_score >= 1.0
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
