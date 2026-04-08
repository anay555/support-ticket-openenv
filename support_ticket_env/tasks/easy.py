"""Easy support ticket task."""

from support_ticket_env.models import (
    SupportTask,
    SupportTeam,
    TaskDifficulty,
    TicketCategory,
    TicketPriority,
)

FORGOT_PASSWORD_TASK = SupportTask(
    task_id="forgot_password",
    difficulty=TaskDifficulty.EASY,
    title="Forgot Password",
    objective=(
        "Help the user regain account access by correctly classifying the ticket "
        "and replying with practical reset guidance."
    ),
    customer_tier="standard",
    subject="I forgot my password and can't log in",
    message=(
        "Hi support, I forgot my password and I'm locked out of my account. "
        "Please tell me how to get back in as soon as possible."
    ),
    expected_category=TicketCategory.ACCOUNT_ACCESS,
    expected_priority=TicketPriority.MEDIUM,
    expected_team=SupportTeam.AUTH_SUPPORT,
    expected_escalation=False,
    expected_reply_keywords=(
        "password",
        "reset link",
        "verify identity",
    ),
)
