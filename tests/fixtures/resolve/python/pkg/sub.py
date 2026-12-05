class BaseRepo:
    def save(self, item: str) -> str:
        return self._format(item)

    def _format(self, val: str) -> str:
        return val.strip()


class ExportedService(BaseRepo):
    def __init__(self, prefix: str) -> None:
        self.prefix = prefix

    @staticmethod
    def ping() -> str:
        return "pong"

    @classmethod
    def create(cls) -> "ExportedService":
        return cls("p")

    def save(self, item: str) -> str:
        base = super().save(item)
        return self.prefix + base


def helper_a() -> int:
    return 1


def shared_name() -> str:
    return "from_sub"
