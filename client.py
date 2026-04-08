"""HTTP client for the support ticket environment."""

from __future__ import annotations

import json
from typing import Any
from urllib import error, request

from models import (
    SupportAction,
    SupportObservation,
    SupportState,
)
from support_ticket_env.models import (
    SupportReward,
    SupportTeam,
    TaskDifficulty,
    TicketCategory,
    TicketPriority,
)


class EnvClient:
    """Thin OpenEnv-style client that wraps the deployed HTTP environment."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:7860",
        timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    @property
    def base_url(self) -> str:
        """Return the target environment base URL."""

        return self._base_url

    def root(self) -> dict[str, Any]:
        """Fetch service metadata from the root endpoint."""

        response = self._request("GET", "/")
        if not isinstance(response, dict):
            raise RuntimeError("Root endpoint returned a non-object response.")
        return response

    def health(self) -> dict[str, Any]:
        """Fetch deployment health information."""

        response = self._request("GET", "/health")
        if not isinstance(response, dict):
            raise RuntimeError("Health endpoint returned a non-object response.")
        return response

    def tasks(self) -> list[dict[str, Any]]:
        """List the public task metadata exposed by the environment."""

        response = self._request("GET", "/tasks")
        if not isinstance(response, list):
            raise RuntimeError("Tasks endpoint returned a non-list response.")
        return response

    def reset(self, task_id: str | None = None) -> SupportObservation:
        """Reset the environment and return the initial observation."""

        payload = {"task_id": task_id} if task_id is not None else None
        response = self._request("POST", "/reset", payload=payload)
        if not isinstance(response, dict) or "observation" not in response:
            raise RuntimeError("Reset endpoint returned an unexpected response.")
        return _parse_observation(response["observation"])

    def step(
        self,
        action: SupportAction,
    ) -> tuple[SupportObservation, float, bool, dict[str, Any]]:
        """Apply an action and mirror the environment step contract."""

        response = self._request("POST", "/step", payload=_serialize_action(action))
        if not isinstance(response, dict):
            raise RuntimeError("Step endpoint returned an unexpected response.")

        observation = _parse_observation(response["observation"])
        reward = float(response["reward"])
        done = bool(response["done"])
        info = response.get("info", {})
        if not isinstance(info, dict):
            raise RuntimeError("Step endpoint returned a non-object info payload.")
        return observation, reward, done, info

    def state(self) -> SupportState:
        """Return the current environment state."""

        response = self._request("GET", "/state")
        if not isinstance(response, dict) or "state" not in response:
            raise RuntimeError("State endpoint returned an unexpected response.")
        return _parse_state(response["state"])

    def close(self) -> None:
        """Close the client."""

    def __enter__(self) -> EnvClient:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        self.close()
        return False

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        """Send a JSON request to the environment API."""

        data: bytes | None = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        http_request = request.Request(
            url=f"{self._base_url}{path}",
            data=data,
            headers=headers,
            method=method,
        )

        try:
            with request.urlopen(http_request, timeout=self._timeout) as response:
                charset = response.headers.get_content_charset("utf-8")
                raw_response = response.read().decode(charset)
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} calling {path}: {body}") from exc
        except error.URLError as exc:
            raise RuntimeError(
                f"Unable to reach '{self._base_url}{path}': {exc.reason}"
            ) from exc

        return json.loads(raw_response) if raw_response else {}


SupportTicketEnvClient = EnvClient


def _serialize_action(action: SupportAction) -> dict[str, Any]:
    """Convert a typed action into the API request payload."""

    return {
        "category": action.category.value,
        "priority": action.priority.value,
        "team": action.team.value,
        "escalate": action.escalate,
        "reply": action.reply,
    }


def _parse_observation(data: Any) -> SupportObservation:
    """Parse a JSON observation payload into the typed model."""

    if not isinstance(data, dict):
        raise RuntimeError("Observation payload must be an object.")

    return SupportObservation(
        task_id=str(data["task_id"]),
        difficulty=TaskDifficulty(data["difficulty"]),
        title=str(data["title"]),
        objective=str(data["objective"]),
        customer_tier=str(data["customer_tier"]),
        subject=str(data["subject"]),
        message=str(data["message"]),
        steps_taken=int(data["steps_taken"]),
        max_steps=int(data["max_steps"]),
        allowed_categories=tuple(
            TicketCategory(item) for item in data.get("allowed_categories", ())
        ),
        allowed_priorities=tuple(
            TicketPriority(item) for item in data.get("allowed_priorities", ())
        ),
        allowed_teams=tuple(
            SupportTeam(item) for item in data.get("allowed_teams", ())
        ),
    )


def _parse_state(data: Any) -> SupportState:
    """Parse a JSON state payload into the typed model."""

    if not isinstance(data, dict):
        raise RuntimeError("State payload must be an object.")

    last_action = data.get("last_action")
    last_reward = data.get("last_reward")
    history = data.get("history", ())
    action_signatures = data.get("action_signatures", ())
    notes = data.get("notes", ())

    return SupportState(
        task_id=str(data["task_id"]),
        difficulty=TaskDifficulty(data["difficulty"]),
        title=str(data["title"]),
        objective=str(data["objective"]),
        steps_taken=int(data.get("steps_taken", 0)),
        max_steps=int(data.get("max_steps", 0)),
        last_action=_parse_action(last_action),
        last_score=float(data.get("last_score", 0.0)),
        raw_cumulative_score=float(data.get("raw_cumulative_score", 0.0)),
        cumulative_score=float(data.get("cumulative_score", 0.0)),
        last_reward=_parse_reward(last_reward),
        best_classification_score=float(data.get("best_classification_score", 0.0)),
        best_priority_score=float(data.get("best_priority_score", 0.0)),
        best_routing_score=float(data.get("best_routing_score", 0.0)),
        best_escalation_score=float(data.get("best_escalation_score", 0.0)),
        best_reply_score=float(data.get("best_reply_score", 0.0)),
        done=bool(data.get("done", False)),
        history=tuple(_parse_action(item) for item in history if item is not None),
        action_signatures=tuple(str(item) for item in action_signatures),
        notes=tuple(str(item) for item in notes),
    )


def _parse_action(data: Any) -> SupportAction | None:
    """Parse a JSON action payload into the typed model."""

    if data is None:
        return None
    if not isinstance(data, dict):
        raise RuntimeError("Action payload must be an object or null.")

    return SupportAction(
        category=TicketCategory(data["category"]),
        priority=TicketPriority(data["priority"]),
        team=SupportTeam(data["team"]),
        escalate=bool(data["escalate"]),
        reply=str(data["reply"]),
    )


def _parse_reward(data: Any) -> SupportReward | None:
    """Parse a JSON reward payload into the typed model."""

    if data is None:
        return None
    if not isinstance(data, dict):
        raise RuntimeError("Reward payload must be an object or null.")

    return SupportReward(
        classification=float(data.get("classification", 0.0)),
        priority=float(data.get("priority", 0.0)),
        routing=float(data.get("routing", 0.0)),
        escalation=float(data.get("escalation", 0.0)),
        reply=float(data.get("reply", 0.0)),
        invalid_penalty=float(data.get("invalid_penalty", 0.0)),
        repetitive_penalty=float(data.get("repetitive_penalty", 0.0)),
        destructive_penalty=float(data.get("destructive_penalty", 0.0)),
        delta=float(data.get("delta", 0.0)),
        cumulative=float(data.get("cumulative", 0.0)),
    )


__all__ = ["EnvClient", "SupportTicketEnvClient"]
