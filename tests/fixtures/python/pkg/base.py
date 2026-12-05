"""Base models."""


class BaseEntity:
    """Base entity docstring."""

    def save(self) -> None:
        log_event("saving")


def log_event(msg: str) -> None:
    print(msg)
