"""Task registry for support ticket scenarios."""

from __future__ import annotations

from support_ticket_env.graders import GRADE_WEIGHTS, grade_action, normalize_text
from support_ticket_env.models import SupportTask

from .easy import FORGOT_PASSWORD_TASK
from .hard import VIP_LOCKOUT_TASK
from .medium import PAYMENT_NOT_ACTIVE_TASK

TASKS: tuple[SupportTask, ...] = (
    FORGOT_PASSWORD_TASK,
    PAYMENT_NOT_ACTIVE_TASK,
    VIP_LOCKOUT_TASK,
)
TASKS_BY_ID: dict[str, SupportTask] = {task.task_id: task for task in TASKS}


def get_task(task_id: str) -> SupportTask:
    """Fetch a task by id."""

    return TASKS_BY_ID[task_id]


__all__ = [
    "FORGOT_PASSWORD_TASK",
    "PAYMENT_NOT_ACTIVE_TASK",
    "VIP_LOCKOUT_TASK",
    "GRADE_WEIGHTS",
    "TASKS",
    "TASKS_BY_ID",
    "get_task",
    "grade_action",
    "normalize_text",
]
