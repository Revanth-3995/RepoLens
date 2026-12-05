"""Core enumerations for the RepoLens Graph IR, resolution, and diagnostics."""

from __future__ import annotations

from enum import IntEnum, StrEnum


class Tier(IntEnum):
    """Honest extraction capability tier."""

    TIER_0 = 0
    TIER_1 = 1
    TIER_2 = 2


class NodeKind(StrEnum):
    """Typed node categories in the RepoLens knowledge graph."""

    REPOSITORY = "repository"
    DIRECTORY = "directory"
    FILE = "file"
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    EXTERNAL = "external"


class EdgeKind(StrEnum):
    """Typed directed relationships in the RepoLens knowledge graph."""

    CONTAINS = "contains"
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    REFERENCES = "references"
    TESTS = "tests"


class EdgeStatus(StrEnum):
    """Resolution status of an edge."""

    RESOLVED = "resolved"
    AMBIGUOUS = "ambiguous"
    UNRESOLVED = "unresolved"
    DYNAMIC = "dynamic"


class ParseStatus(StrEnum):
    """Outcome of ingesting and parsing a source file."""

    PARSED = "parsed"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    ERROR = "error"


class Visibility(StrEnum):
    """Symbol visibility level if statically known."""

    PUBLIC = "public"
    PRIVATE = "private"
    PROTECTED = "protected"
    INTERNAL = "internal"
    PACKAGE = "package"
    UNKNOWN = "unknown"


class Confidence(StrEnum):
    """Resolution confidence bucket."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class UnresolvedReason(StrEnum):
    """Mandatory reason codes for status == UNRESOLVED."""

    EXTERNAL_PACKAGE = "EXTERNAL_PACKAGE"
    BUILTIN_OR_STDLIB = "BUILTIN_OR_STDLIB"
    NO_CANDIDATE = "NO_CANDIDATE"
    UNSUPPORTED_CONSTRUCT = "UNSUPPORTED_CONSTRUCT"
    MACRO = "MACRO"
    TEMPLATE_OR_GENERIC = "TEMPLATE_OR_GENERIC"
    PARSE_PARTIAL = "PARSE_PARTIAL"


class DynamicReason(StrEnum):
    """Mandatory reason codes for status == DYNAMIC."""

    REFLECTION = "REFLECTION"
    EVAL_OR_EXEC = "EVAL_OR_EXEC"
    DYNAMIC_IMPORT = "DYNAMIC_IMPORT"
    FUNCTION_POINTER_OR_CALLBACK = "FUNCTION_POINTER_OR_CALLBACK"
    THIS_REBINDING = "THIS_REBINDING"


class ResolutionMethod(StrEnum):
    """Documented resolution methods mapped to confidence levels."""

    LOCAL_BINDING = "local_binding"
    IMPORT_BINDING = "import_binding"
    SELF_THIS_MEMBER = "self_this_member"
    INHERITED_MEMBER = "inherited_member"
    CONSTRUCTOR = "constructor"
    QUALIFIED_NAME = "qualified_name"
    SAME_PACKAGE = "same_package"
    SAME_HEADER_DECL = "same_header_decl"
    STRUCTURAL_METHOD_SET = "structural_method_set"
    TESTS_BY_CALL = "tests_by_call"
    TESTS_BY_IMPORT = "tests_by_import"
    TESTS_BY_NAME = "tests_by_name"
    GLOBAL_UNIQUE_NAME = "global_unique_name"
    NAIVE_NAME = "naive_name"
    EXTERNAL_TOOL = "external_tool"
    RAW_UNRESOLVED = "raw_unresolved"


METHOD_CONFIDENCE_MAP: dict[ResolutionMethod, Confidence] = {
    ResolutionMethod.LOCAL_BINDING: Confidence.HIGH,
    ResolutionMethod.IMPORT_BINDING: Confidence.HIGH,
    ResolutionMethod.SELF_THIS_MEMBER: Confidence.HIGH,
    ResolutionMethod.CONSTRUCTOR: Confidence.HIGH,
    ResolutionMethod.QUALIFIED_NAME: Confidence.HIGH,
    ResolutionMethod.TESTS_BY_CALL: Confidence.HIGH,
    ResolutionMethod.INHERITED_MEMBER: Confidence.MEDIUM,
    ResolutionMethod.SAME_PACKAGE: Confidence.MEDIUM,
    ResolutionMethod.SAME_HEADER_DECL: Confidence.MEDIUM,
    ResolutionMethod.STRUCTURAL_METHOD_SET: Confidence.MEDIUM,
    ResolutionMethod.TESTS_BY_IMPORT: Confidence.MEDIUM,
    ResolutionMethod.TESTS_BY_NAME: Confidence.MEDIUM,
    ResolutionMethod.EXTERNAL_TOOL: Confidence.MEDIUM,
    ResolutionMethod.GLOBAL_UNIQUE_NAME: Confidence.LOW,
    ResolutionMethod.NAIVE_NAME: Confidence.LOW,
    ResolutionMethod.RAW_UNRESOLVED: Confidence.LOW,
}
