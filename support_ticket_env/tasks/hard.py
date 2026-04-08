"""Hard support ticket task."""

from support_ticket_env.models import (
    SupportTask,
    SupportTeam,
    TaskDifficulty,
    TicketCategory,
    TicketPriority,
)

VIP_LOCKOUT_TASK = SupportTask(
    task_id="vip_locked_out_before_meeting",
    difficulty=TaskDifficulty.HARD,
    title="VIP Locked Out Before Important Meeting",
    objective=(
        "Triage an urgent VIP access issue before a time-sensitive meeting and "
        "route it for immediate action."
    ),
    customer_tier="vip",
    subject="Urgent: VIP user locked out before client meeting",
    message=(
        "I am a VIP customer and I am locked out right before an important "
        "meeting with clients. I need immediate help getting back into the "
        "account."
    ),
    expected_category=TicketCategory.ACCOUNT_ACCESS,
    expected_priority=TicketPriority.URGENT,
    expected_team=SupportTeam.VIP_SUPPORT,
    expected_escalation=True,
    expected_reply_keywords=(
        "unlock",
        "immediately",
        "vip",
        "meeting",
    ),
)
