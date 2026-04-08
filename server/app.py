"""Compatibility app module for `uvicorn server.app:app`."""

from __future__ import annotations

import os

import uvicorn

from support_ticket_env.api.server import app


def main() -> None:
    """Run the FastAPI app through the compatibility entrypoint."""

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run("server.app:app", host=host, port=port)


if __name__ == "__main__":
    main()


__all__ = ["app", "main"]
