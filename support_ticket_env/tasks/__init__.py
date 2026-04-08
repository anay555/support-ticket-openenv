"""Task registry for support ticket scenarios."""

from __future__ import annotations

from collections.abc import Callable

from support_ticket_env.graders import GRADE_WEIGHTS, grade_action, normalize_text
from support_ticket_env.models import SupportAction, SupportTask

from .easy import FORGOT_PASSWORD_TASK
from .hard import VIP_LOCKOUT_TASK
from .medium import PAYMENT_NOT_ACTIVE_TASK

TASKS: tuple[SupportTask, ...] = (
    FORGOT_PASSWORD_TASK,
    PAYMENT_NOT_ACTIVE_TASK,
    VIP_LOCKOUT_TASK,
)
TASKS_BY_ID: dict[str, SupportTask] = {task.task_id: task for task in TASKS}
TASK_GRADERS: dict[str, Callable[[SupportAction], float]] = {
    task.task_id: (lambda action, task=task: grade_action(task, action))
    for task in TASKS
}


def get_task(task_id: str) -> SupportTask:
    """Fetch a task by id."""

    return TASKS_BY_ID[task_id]


def grade_task(task_id: str, action: SupportAction) -> float:
    """Grade one task by its task id using the task-specific deterministic grader."""

    return TASK_GRADERS[task_id](action)


__all__ = [
    "FORGOT_PASSWORD_TASK",
    "PAYMENT_NOT_ACTIVE_TASK",
    "VIP_LOCKOUT_TASK",
    "GRADE_WEIGHTS",
    "TASKS",
    "TASK_GRADERS",
    "TASKS_BY_ID",
    "grade_task",
    "get_task",
    "grade_action",
    "normalize_text",
]
