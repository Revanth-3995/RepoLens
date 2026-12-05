import json
from . import sub as sub_mod
from .sub import ExportedService as Svc, helper_a


def shared_name() -> str:
    return "from_circ_a"


def call_shared_a() -> str:
    return shared_name()
