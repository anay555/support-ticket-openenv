"""FastAPI server for the support ticket environment."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from threading import Lock
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from support_ticket_env.env import SupportTicketEnv
from support_ticket_env.models import (
    SupportAction,
    SupportTask,
    SupportTeam,
    TicketCategory,
    TicketPriority,
)
from support_ticket_env.tasks import TASKS, get_task


class ResetRequest(BaseModel):
    """Request payload for loading or rotating a task."""

    task_id: str | None = Field(
        default=None,
        description="Specific task id to load. Omit to rotate deterministically.",
    )


class ActionRequest(BaseModel):
    """Request payload for a single environment step."""

    category: str = Field(..., description="Ticket category prediction.")
    priority: str = Field(..., description="Priority prediction.")
    team: str = Field(..., description="Target team for routing.")
    escalate: bool = Field(..., description="Whether the ticket should be escalated.")
    reply: str = Field(..., description="Draft reply to the user.")


class ResetResponse(BaseModel):
    """Response returned after environment reset."""

    observation: dict[str, Any]
    state: dict[str, Any]


class StepResponse(BaseModel):
    """Response returned after stepping the environment."""

    observation: dict[str, Any]
    reward: float
    done: bool
    info: dict[str, Any]
    state: dict[str, Any]


class StateResponse(BaseModel):
    """Response wrapper for the current environment state."""

    state: dict[str, Any]


class HealthResponse(BaseModel):
    """Basic health information for local and deployed checks."""

    status: str
    app: str
    version: str
    task_loaded: bool


class TaskSummaryResponse(BaseModel):
    """Public task metadata for testing clients."""

    task_id: str
    difficulty: str
    title: str
    objective: str
    customer_tier: str


def create_app() -> FastAPI:
    """Create the FastAPI application."""

    app = FastAPI(
        title="Support Ticket Env",
        version="0.1.0",
        description=(
            "A lightweight deterministic support-ticket environment for local "
            "testing and Hugging Face deployment."
        ),
    )
    env = SupportTicketEnv()
    env_lock = Lock()

    @app.get("/", tags=["meta"])
    def root() -> dict[str, Any]:
        """Describe the service and its main endpoints."""

        return {
            "name": "support_ticket_env",
            "message": "Use POST /reset, POST /step, and GET /state to interact.",
            "docs_url": "/docs",
            "health_url": "/health",
            "tasks_url": "/tasks",
        }

    @app.get("/web", include_in_schema=False)
    def web() -> RedirectResponse:
        """Redirect Hugging Face web probes to the interactive API docs."""

        return RedirectResponse(url="/docs", status_code=307)

    @app.get("/health", response_model=HealthResponse, tags=["meta"])
    def health() -> HealthResponse:
        """Return a simple deployment health signal."""

        with env_lock:
            try:
                env.state()
                task_loaded = True
            except RuntimeError:
                task_loaded = False

        return HealthResponse(
            status="ok",
            app="support_ticket_env",
            version="0.1.0",
            task_loaded=task_loaded,
        )

    @app.get("/tasks", response_model=list[TaskSummaryResponse], tags=["tasks"])
    def list_tasks() -> list[TaskSummaryResponse]:
        """List public metadata for the available tasks."""

        return [TaskSummaryResponse(**_serialize_task_summary(task)) for task in TASKS]

    @app.get("/tasks/{task_id}", response_model=TaskSummaryResponse, tags=["tasks"])
    def get_task_summary(task_id: str) -> TaskSummaryResponse:
        """Get public metadata for one task."""

        try:
            task = get_task(task_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unknown task_id '{task_id}'.") from exc
        return TaskSummaryResponse(**_serialize_task_summary(task))

    @app.post("/reset", response_model=ResetResponse, tags=["environment"])
    def reset_environment(
        request: ResetRequest | None = Body(default=None),
    ) -> ResetResponse:
        """Reset the environment and return the initial observation."""

        task_id = request.task_id if request is not None else None
        try:
            with env_lock:
                observation = env.reset(task_id=task_id)
                state = env.state()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unknown task_id '{task_id}'.") from exc

        return ResetResponse(
            observation=_serialize(observation),
            state=_serialize(state),
        )

    @app.get("/state", response_model=StateResponse, tags=["environment"])
    def get_state() -> StateResponse:
        """Return the current in-memory environment state."""

        try:
            with env_lock:
                current_state = env.state()
        except RuntimeError as exc:
            raise HTTPException(
                status_code=409,
                detail="Environment is not initialized. Call POST /reset first.",
            ) from exc

        return StateResponse(state=_serialize(current_state))

    @app.post("/step", response_model=StepResponse, tags=["environment"])
    def step_environment(request: ActionRequest) -> StepResponse:
        """Advance the environment by one deterministic step."""

        action = _to_support_action(request)
        try:
            with env_lock:
                observation, reward, done, info = env.step(action)
                state = env.state()
        except RuntimeError as exc:
            raise HTTPException(
                status_code=409,
                detail="Environment is not initialized. Call POST /reset first.",
            ) from exc

        return StepResponse(
            observation=_serialize(observation),
            reward=reward,
            done=done,
            info=_serialize(info),
            state=_serialize(state),
        )

    return app


def _to_support_action(request: ActionRequest) -> SupportAction:
    """Convert API input into a typed SupportAction."""

    try:
        category = TicketCategory(request.category)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Invalid category.",
                "allowed": [item.value for item in TicketCategory],
            },
        ) from exc

    try:
        priority = TicketPriority(request.priority)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Invalid priority.",
                "allowed": [item.value for item in TicketPriority],
            },
        ) from exc

    try:
        team = SupportTeam(request.team)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Invalid team.",
                "allowed": [item.value for item in SupportTeam],
            },
        ) from exc

    return SupportAction(
        category=category,
        priority=priority,
        team=team,
        escalate=request.escalate,
        reply=request.reply,
    )


def _serialize_task_summary(task: SupportTask) -> dict[str, Any]:
    """Return public task metadata without exposing grading targets."""

    return {
        "task_id": task.task_id,
        "difficulty": task.difficulty.value,
        "title": task.title,
        "objective": task.objective,
        "customer_tier": task.customer_tier,
    }


def _serialize(value: Any) -> Any:
    """Serialize dataclasses, enums, and tuples into JSON-friendly data."""

    if is_dataclass(value):
        return jsonable_encoder(asdict(value))
    return jsonable_encoder(value)


app = create_app()

__all__ = ["ActionRequest", "ResetRequest", "app", "create_app"]
