# SPDX-License-Identifier: OWNERS-TO-DECIDE
"""Original tiny Python service module bundled solely for `repolens demo`."""

from __future__ import annotations

import hashlib


class TokenVerifier:
    """Deterministic prefix-and-digest token verifier."""

    def __init__(self, prefix: str = "rl") -> None:
        self.prefix = prefix

    def verify(self, token: str) -> bool:
        """Check whether a token matches the expected format."""
        if not token or ":" not in token:
            return False
        head, body = token.split(":", 1)
        return head == self.prefix and len(body) >= 4


def digest_payload(payload: str) -> str:
    """Compute SHA-256 hex digest of a payload string."""
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def authorize_request(token: str, action: str) -> dict[str, str | bool]:
    """Authorize an action after validating the caller token."""
    verifier = TokenVerifier()
    ok = verifier.verify(token)
    sig = digest_payload(f"{action}:{ok}")
    return {"authorized": ok, "action": action, "sig": sig[:12]}
