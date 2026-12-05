"""Application entry."""

import importlib
import json
from .base import BaseEntity, log_event


def trace(fn):
    return fn


class User(BaseEntity):
    """User model."""

    @trace
    def greet(self, name: str) -> str:
        log_event(name)
        return json.dumps({"user": name})


def main() -> None:
    u = User()
    u.greet("alice")
    mod = importlib.import_module("math")
    print(mod)


main()
