import importlib
import json
from pkg.sub import ExportedService, helper_a as h_alias
from pkg.circ_b import call_back


def make_service() -> ExportedService:
    return ExportedService("ok")


def run_all(svc_param: ExportedService) -> None:
    # 1. Constructor -> __init__
    svc = ExportedService("init")
    # 2. Receiver type from constructor -> override method
    svc.save("x")
    # 3. Param type hint receiver
    svc_param.save("y")
    # 4. Return-type propagation from make_service()
    svc2 = make_service()
    svc2.save("z")
    # 5. Staticmethod & classmethod
    ExportedService.ping()
    ExportedService.create()
    # 6. Import alias
    h_alias()
    # 7. Local alias
    fn_ref = h_alias
    fn_ref()
    # 8. Circular import chain
    call_back()
    # 9. Nested function shadowing
    def inner_work() -> int:
        return 42
    inner_work()
    # 10. Stdlib & builtin
    json.dumps({"a": 1})
    print("done")
    # 11. Dynamic reflection & import
    getattr(svc, "save")
    importlib.import_module("os")


def test_run_all() -> None:
    s = ExportedService("t")
    run_all(s)
