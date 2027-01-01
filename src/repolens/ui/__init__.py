"""Offline-first localhost Product UI (`repolens.ui`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from repolens.ui.server import create_ui_app


def __getattr__(name: str) -> Any:
    """Lazy-load FastAPI server factory so core CLI stays installable without `[ui]`."""
    if name == "create_ui_app":
        from repolens.ui.server import create_ui_app

        return create_ui_app
    raise AttributeError(f"module 'repolens.ui' has no attribute '{name}'")


__all__ = ["create_ui_app"]
