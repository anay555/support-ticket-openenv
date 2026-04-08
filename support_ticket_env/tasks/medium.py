"""Medium support ticket task."""

from support_ticket_env.models import (
    SupportTask,
    SupportTeam,
    TaskDifficulty,
    TicketCategory,
    TicketPriority,
)

PAYMENT_NOT_ACTIVE_TASK = SupportTask(
    task_id="payment_deducted_subscription_not_active",
    difficulty=TaskDifficulty.MEDIUM,
    title="Payment Deducted, Subscription Not Active",
    objective=(
        "Resolve a billing mismatch where the user was charged but the "
        "subscription never activated."
    ),
    customer_tier="standard",
    subject="Money deducted but premium plan is still inactive",
    message=(
        "My card was charged for the monthly subscription, but my account still "
        "shows the free plan. I need this fixed today or refunded."
    ),
    expected_category=TicketCategory.BILLING,
    expected_priority=TicketPriority.HIGH,
    expected_team=SupportTeam.BILLING_OPS,
    expected_escalation=True,
    expected_reply_keywords=(
        "payment",
        "subscription",
        "activate",
        "refund",
    ),
)
