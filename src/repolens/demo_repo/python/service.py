# SPDX-License-Identifier: OWNERS-TO-DECIDE
"""Original tiny Python handler module calling `auth.authorize_request`."""

from __future__ import annotations

from auth import authorize_request


def handle_api_call(token: str, route: str) -> str:
    """Handle an offline demo API call cleanly."""
    if not route:
        return "missing_route"
    res = authorize_request(token, route)
    if res["authorized"]:
        return f"allow:{res['sig']}"
    return "deny"


def test_authorize_request_demo() -> None:
    """Verify valid and invalid demo tokens cleanly."""
    assert handle_api_call("rl:1234", "health") != "deny"
    assert handle_api_call("bad", "health") == "deny"
