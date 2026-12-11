"""
Custom assertion helpers for functional tests.

Provides convenient assertion methods for common test scenarios.
"""

import functools
import math
import pprint
from typing import Any, Callable, Dict, Optional, Union

from bson import Decimal128, Int64

from documentdb_tests.framework.infra_exceptions import INFRA_EXCEPTION_TYPES as _INFRA_TYPES
from documentdb_tests.framework.lazy_payload import materialize
from documentdb_tests.framework.override_hook import consult_override
from documentdb_tests.framework.property_checks import _FIELD_ABSENT, Check, LenGt, PerDoc

_MAX_REPR_LEN = 1000


def _overridable(fn: Callable) -> Callable:
    """Let a registered override provider handle ``assertResult`` first.

    Applied to ``assertResult`` ONLY. Every other public helper is a thin wrapper
    that calls ``assertResult``, so this is the single point where a test's
    assertion reaches the override hook -- exactly once per public call, however
    the test chose to spell it. A new helper needs no decorator: writing it as a
    wrapper around ``assertResult`` is enough.

    Inert unless a provider is registered (see ``override_hook``): the wrapper
    then simply calls ``fn``. The undecorated function stays reachable as
    ``fn.__wrapped__`` for providers that need to run the plain comparison.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if consult_override(fn, args, kwargs):
            return None
        return fn(*args, **kwargs)

    return wrapper


# Top-level fields that a replica set / sharded topology appends to command
# responses as cluster and replication gossip. They appear on the connected
# server's responses regardless of the command and are never the subject of a
# compatibility test, so they are stripped from a raw command result before
# comparison. This keeps assertions exact across topologies: on a standalone
# server these fields are absent (stripping is a no-op), and on a replica set
# they no longer cause spurious mismatches.
#
# Stripping is TOP-LEVEL ONLY and limited to this fixed, audited set. Behavioral
# fields that only appear on a replica set (e.g. createIndexes' commitQuorum) are
# NOT included and remain asserted, as does any nested occurrence of these names
# (e.g. the opTime nested in a hello response), so topology-specific behavior
# stays testable.
_REPLICATION_GOSSIP_FIELDS = frozenset({"$clusterTime", "operationTime", "electionId", "opTime"})


def _strip_replication_gossip(result: Any) -> Any:
    """Remove top-level replication/cluster gossip fields from a raw result.

    Only the fixed ``_REPLICATION_GOSSIP_FIELDS`` are removed, and only at the
    top level of a dict result. Non-dict results are returned unchanged.
    """
    if not isinstance(result, dict):
        return result
    return {k: v for k, v in result.items() if k not in _REPLICATION_GOSSIP_FIELDS}


def _truncate_repr(obj: Any) -> str:
    """Format an object for error output, truncating if too long."""
    text = pprint.pformat(obj, width=100)
    if len(text) > _MAX_REPR_LEN:
        return text[:_MAX_REPR_LEN] + f"... (truncated, {len(text)} chars total)"
    return text


# BSON numeric types that must match exactly during comparison. Python's == operator
# treats some of these as equal (e.g. int and Int64) but they are distinct BSON types.
_NUMERIC_BSON_TYPES = (int, float, Int64, Decimal128)


def _strict_equal(a: Any, b: Any) -> bool:
    """Equality with stricter semantics for BSON numeric types.

    Standard == considers -0.0 and 0.0 equal per IEEE 754, but the sign
    of zero is preserved through arithmetic and operators like $toString.
    A sign mismatch would cause downstream behavior differences that
    these tests exist to detect, so we compare the sign bit explicitly
    when both values are zero floats.

    Python's == also considers int and Int64 equal, but they are distinct
    BSON types. We reject cross-type numeric comparisons so that test
    expectations must specify the exact BSON type returned by the server.
    """
    # Recurse into containers.
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return False
        return all(_strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return False
        return all(_strict_equal(x, y) for x, y in zip(a, b))

    # Reject cross-type numeric comparisons.
    if type(a) is not type(b):
        if isinstance(a, _NUMERIC_BSON_TYPES) and isinstance(b, _NUMERIC_BSON_TYPES):
            return False
        return bool(a == b)

    # Distinguish -0.0 from 0.0.
    if isinstance(a, float) and a == 0.0 and a == b:
        return math.copysign(1.0, a) == math.copysign(1.0, b)
    return bool(a == b)


def _sort_if_list(value):
    """Return a sorted copy if value is a list, otherwise return unchanged."""
    if not isinstance(value, list):
        return value
    return sorted(value, key=lambda x: (type(x).__name__, repr(x)))


def _sort_fields(docs, fields):
    """Sort list values for the named fields in each document."""
    if isinstance(docs, dict):
        doc = dict(docs)
        for field in fields:
            if field in doc:
                doc[field] = _sort_if_list(doc[field])
        return doc
    sorted_docs = []
    for doc in docs:
        doc = dict(doc)
        for f in fields:
            if f in doc:
                doc[f] = _sort_if_list(doc[f])
        sorted_docs.append(doc)
    return sorted_docs


class TestSetupError(AssertionError):
    """Raised when a test has invalid setup (bad arguments, malformed expected values)."""

    pass


def _format_exception_error(result: Exception) -> str:
    """Format a non-infra exception result into an assertion error message."""
    code = getattr(result, "code", None)
    msg = getattr(result, "details", {}).get("errmsg", str(result))
    return (
        f"[UNEXPECTED_ERROR] Expected success but got exception:\n"
        f"{_truncate_repr({'code': code, 'msg': msg})}\n"
    )


def _assert_not_error(result: Union[Any, Exception], msg: Optional[str] = None):
    """Assert that the command did not return an error.

    Only checks that the result is not an Exception. Does not validate
    the actual result value.
    """
    if isinstance(result, Exception):
        fail_msg = f"Expected success but got error: {result}"
        if msg:
            fail_msg = f"[{msg}] {fail_msg}"
        raise AssertionError(fail_msg)


def _assert_success(
    result: Union[Any, Exception],
    expected: Any,
    msg: Optional[str] = None,
    raw_res: bool = False,
    transform: Optional[Callable] = None,
    ignore_doc_order: bool = False,
    ignore_order_in: Optional[list[str]] = None,
):
    """
    Assert command succeeded and optionally check result.

    Args:
        result: Result from execute_command
        expected: Expected result value (required)
        msg: Custom assertion message (optional)
        raw_res: If asserting raw result. False by default,
            only compare content of ["cursor"]["firstBatch"]
        transform: Optional callback to transform result before comparison
        ignore_doc_order: If True, compare lists ignoring order (duplicates still matter)
    """
    expected = materialize(expected)
    if isinstance(result, Exception):
        if isinstance(result, _INFRA_TYPES):
            raise result
        raise AssertionError(_format_exception_error(result))

    if not raw_res:
        result = result["cursor"]["firstBatch"]
    else:
        # Raw command result: drop replica-set/cluster gossip fields so the
        # comparison stays exact across topologies. Strip the expected side too,
        # since some tests pass another raw command result as the expected value
        # (e.g. consistency checks comparing two responses).
        result = _strip_replication_gossip(result)
        if isinstance(expected, dict):
            expected = _strip_replication_gossip(expected)

    if transform:
        result = transform(result)

    if ignore_order_in:
        expected = _sort_fields(expected, ignore_order_in)
        result = _sort_fields(result, ignore_order_in)

    error_text = "[RESULT_MISMATCH]"
    if msg:
        error_text += f" {msg}"
    error_text += f"\n\nExpected:\n{_truncate_repr(expected)}"
    error_text += f"\n\nActual:\n{_truncate_repr(result)}\n"

    _large = len(repr(result)) > _MAX_REPR_LEN or len(repr(expected)) > _MAX_REPR_LEN

    if ignore_doc_order:
        result = _sort_if_list(result)
        expected = _sort_if_list(expected)

    if _large:
        if not _strict_equal(result, expected):
            raise AssertionError(error_text)
    else:
        assert _strict_equal(result, expected), error_text


def _extract_partial(expected, actual):
    """Recursively extract only the keys/elements present in expected from actual."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        return {k: _extract_partial(expected[k], actual[k]) for k in expected if k in actual}
    if isinstance(expected, list) and isinstance(actual, list):
        return [_extract_partial(e, a) for e, a in zip(expected, actual)]
    return actual


def partial_match(expected: Dict[str, Any]):
    """Create transform function that extracts only expected fields recursively."""
    return lambda r: _extract_partial(expected, r)


def _assert_failure(
    result: Union[Any, Exception],
    expected: Dict[str, Any],
    msg: Optional[str] = None,
    transform: Optional[Callable] = None,
):
    """
    Assert command failed with expected error.

    Args:
        result: Result from execute_command
        expected: Expected error dict with 'code' and 'msg' keys
            (required unless transform is provided)
        msg: Custom assertion message (optional)
        transform: Optional callback to transform actual error before comparison
    """
    custom_msg = f" {msg}" if msg else ""

    # Check if error is in writeErrors field
    if isinstance(result, dict) and "writeErrors" in result:
        actual = {
            "code": result["writeErrors"][0]["code"],
            "msg": result["writeErrors"][0]["errmsg"],
        }
    elif isinstance(result, Exception):
        if isinstance(result, _INFRA_TYPES):
            raise result
        actual = {
            "code": getattr(result, "code", None),
            "msg": getattr(result, "details", {}).get("errmsg", str(result)),
        }
    else:
        error_text = (
            f"[UNEXPECTED_SUCCESS]{custom_msg} Expected error but got result:\n"
            f"{_truncate_repr(result)}\n"
        )
        raise AssertionError(error_text)

    if transform:
        actual = transform(actual)

    # Validate expected format only if no transform
    if not transform and (
        not isinstance(expected, dict) or "code" not in expected or "msg" not in expected
    ):
        raise TestSetupError(
            f"[TEST_EXCEPTION] Expected must be dict with 'code' and 'msg' keys, got: {expected}"
        )

    error_text = (
        f"[ERROR_MISMATCH]{custom_msg}\n\n"
        f"Expected:\n{_truncate_repr(expected)}\n\n"
        f"Actual:\n{_truncate_repr(actual)}\n"
    )
    if len(repr(actual)) > _MAX_REPR_LEN or len(repr(expected)) > _MAX_REPR_LEN:
        if not _strict_equal(actual, expected):
            raise AssertionError(error_text)
    else:
        assert _strict_equal(actual, expected), error_text


def _is_property_spec(value: Any) -> bool:
    """Return True if a value in an ``expected`` dict denotes property checks.

    A property spec is a ``Check``, a nested dict of checks, or a non-empty
    list of ``Check`` instances (multiple checks applied to one path).
    """
    if isinstance(value, (Check, dict)):
        return True
    if isinstance(value, list) and value:
        return all(isinstance(c, Check) for c in value)
    return False


def _assert_exception_type(
    result: Union[Any, Exception], expected_type: type, msg: Optional[str] = None
):
    """Assert that the result is an exception of the expected type.

    Useful for client-side errors (e.g. InvalidBSON) that don't carry a
    server error code.
    """
    custom_msg = f" {msg}" if msg else ""
    error_text = (
        f"[EXCEPTION_TYPE_MISMATCH]{custom_msg}\n"
        f"Expected exception type: {expected_type.__name__}\n"
        f"Actual: {type(result).__name__}: {result}\n"
    )
    if not isinstance(result, expected_type):
        raise AssertionError(error_text)


def _map_nan(val: Any, double_mark: str, decimal128_mark: str) -> Any:
    """Recursively replace each NaN with the mark of its BSON type."""
    if isinstance(val, float) and math.isnan(val):
        return double_mark
    if isinstance(val, Decimal128) and val.to_decimal().is_nan():
        return decimal128_mark
    if isinstance(val, dict):
        return {k: _map_nan(v, double_mark, decimal128_mark) for k, v in val.items()}
    if isinstance(val, list):
        return [_map_nan(v, double_mark, decimal128_mark) for v in val]
    return val


def _replace_nan(val: Any) -> Any:
    """Recursively replace NaN (float or Decimal128) with __NAN__ so that == works."""
    return _map_nan(val, "__NaN__", "__NaN__")


def mark_nan_types(val: Any) -> Any:
    """Recursively replace each NaN with a mark that names its BSON type.

    Unlike ``nan=True``, a double NaN and a decimal128 NaN get different marks, so a
    result of the wrong NaN type fails. Pass it to the expected value and, as the
    ``transform``, to the result: ``assertResult(result, expected=mark_nan_types(e),
    transform=mark_nan_types)``.
    """
    return _map_nan(val, "NaN (double)", "NaN (decimal128)")


def _walk_path(doc: dict, path: str) -> Any:
    """Walk doc along a dotted path, returning _FIELD_ABSENT if absent.

    Supports dict keys and numeric list indices (e.g. ``cursor.firstBatch.0.name``).
    An empty path returns the document itself (for root-level checks).
    """
    if not path:
        return doc
    current: Any = doc
    for part in path.split("."):
        if isinstance(current, list):
            if not part.isdigit() or int(part) >= len(current):
                return _FIELD_ABSENT
            current = current[int(part)]
        elif isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return _FIELD_ABSENT
    return current


def _assert_properties(
    result: Union[Any, Exception],
    checks: Union[Dict[str, Any], PerDoc],
    msg: Optional[str] = None,
    raw_res: bool = False,
) -> None:
    """Assert that a result document satisfies property checks.

    Unlike ``assertSuccess`` which compares the entire result document
    against an expected value, this function checks individual fields
    by dotted path, allowing structural assertions (existence, type)
    alongside exact-value checks without specifying every field.

    Each key in ``checks`` is a dotted field path. The value must be a
    ``Check`` instance for the assertion to apply. If the value is a
    plain dict, it is treated as a nested group: each sub-key is
    prefixed with the parent path.

    ``checks`` may instead be a ``PerDoc``, holding one checks dict per
    result document; entries are matched positionally and the document
    count must match exactly. A plain dict is broadcast to every document.

    Args:
        result: Result to check.
        checks: Mapping of dotted paths to Check objects or nested dicts,
            or a ``PerDoc`` of one such mapping per document.
        msg: Optional message prefix for failures.
        raw_res: If True, check paths against the raw result dict
            instead of extracting ``cursor.firstBatch[0]``.
    """
    if isinstance(result, Exception):
        if isinstance(result, _INFRA_TYPES):
            raise result
        raise AssertionError(_format_exception_error(result))

    if raw_res:
        docs = [result]
    else:
        docs = result["cursor"]["firstBatch"]
        if not docs:
            prefix = f" {msg}" if msg else ""
            raise AssertionError(f"[NO_DOCUMENTS]{prefix} Expected at least one document")

    if isinstance(checks, PerDoc):
        if len(checks.doc_checks) != len(docs):
            prefix = f" {msg}" if msg else ""
            raise AssertionError(
                f"[DOC_COUNT_MISMATCH]{prefix} Expected {len(checks.doc_checks)} "
                f"document(s), got {len(docs)}"
            )
        per_doc_checks = checks.doc_checks
    else:
        per_doc_checks = [checks] * len(docs)

    failures: list[str] = []

    for i, (doc, doc_checks) in enumerate(zip(docs, per_doc_checks)):
        doc_prefix = f"doc[{i}]: " if len(docs) > 1 else ""

        def _run_checks(checks: dict[str, Any], prefix: str = "") -> None:
            for path, check in checks.items():
                full_path = f"{prefix}.{path}" if prefix else path
                if isinstance(check, dict):
                    _run_checks(check, full_path)
                else:
                    actual = _walk_path(doc, full_path)
                    for one in check if isinstance(check, list) else [check]:
                        err = one.check(actual, full_path)
                        if err:
                            failures.append(f"{doc_prefix}{err}")

        _run_checks(doc_checks)

    if failures:
        prefix = f" {msg}" if msg else ""
        detail = "\n  ".join(failures)
        raise AssertionError(f"[PROPERTY_MISMATCH]{prefix}\n  {detail}")


# ---------------------------------------------------------------------------
# Public assertion API.
#
# ``assertResult`` is the single entry point: every other public helper is a thin
# wrapper that calls it, and only ``assertResult`` carries ``@_overridable``. Its
# parameters fall in two groups:
#
#   * what the test EXPECTS -- ``expected`` (plus ``properties``), ``error_code``,
#     ``error``, ``exception_type``, ``not_error``;
#   * HOW the result is compared -- ``msg``, ``raw_res``, ``transform``,
#     ``partial``, ``nan``, ``ignore_order_in``, ``ignore_doc_order``.
#
# A new helper is written as another wrapper that fixes some of these. If it
# needs a new way of comparing, it adds a keyword to ``assertResult`` below.
# ---------------------------------------------------------------------------


@_overridable
def assertResult(
    result: Union[Any, Exception],
    expected: Any = None,
    error_code: Optional[int] = None,
    msg: Optional[str] = None,
    ignore_order_in: Optional[list[str]] = None,
    ignore_doc_order: bool = False,
    raw_res: bool = False,
    *,
    error: Optional[Dict[str, Any]] = None,
    exception_type: Optional[type] = None,
    not_error: bool = False,
    properties: Optional[bool] = None,
    transform: Optional[Callable] = None,
    partial: bool = False,
    nan: bool = False,
):
    """
    Universal assertion that handles success and error cases.

    Args:
        result: Result from execute_command
        expected: Expected result documents (for success cases)
        error_code: Expected error code (for error cases)
        msg: Custom assertion message (optional)
        ignore_order_in: Field names whose list values should be sorted before
            comparison (for fields like set operation results where element
            order is unspecified)
        ignore_doc_order: If True, compare lists ignoring order (duplicates still matter)
        raw_res: If True, compare the raw result dict instead of
            extracting cursor.firstBatch
        error: Expected error dict with 'code' and 'msg' keys (exact error match)
        exception_type: Expected client-side exception class (e.g. InvalidBSON)
        not_error: If True, only check that the result is not an exception
        properties: Treat ``expected`` as property checks (True), as a plain
            value (False), or decide from its contents (None, the default)
        transform: Optional callback applied to the actual value before comparison
        partial: Compare only the fields present in ``expected`` (implies raw_res)
        nan: Treat NaN == NaN as True

    Usage:
        assertResult(result, expected=[{"_id": 1}])  # Success case
        assertResult(result, error_code=16555)  # Error case
        assertResult(result, expected=[{"r": [3, 1, 2]}], ignore_order_in=["r"])
        assertResult(result, expected={"ok": 1.0}, raw_res=True)  # Raw command result

    Exactly one expectation may be given: a success/property ``expected`` (or
    ``properties=True``), ``error``, ``error_code``, ``exception_type``, or
    ``not_error``. Passing more than one raises ``TestSetupError`` instead of
    resolving the conflict by silent precedence -- ``assertResult`` is public and
    hand-callable, so an ambiguous call is a setup bug, not a precedence
    question. The remaining keywords (``msg``, ``raw_res``, ``transform``,
    ``partial``, ``nan``, ``ignore_order_in``, ``ignore_doc_order``) only shape
    how the chosen expectation is compared; they are not expectation selectors.
    """
    expected = materialize(expected)

    # Reject multiple mutually-exclusive expectation selectors. Each one below
    # chooses a different branch of the if/elif chain, so passing two (e.g.
    # ``error_code=`` beside ``exception_type=``, or ``expected=`` beside
    # ``error_code=``) would silently honor the first and drop the rest. A
    # success/property ``expected`` and ``properties=True`` are one selector (the
    # success/property branch), not two.
    _expectation_selectors = [
        name
        for name, active in (
            ("expected/properties", expected is not None or bool(properties)),
            ("error", error is not None),
            ("error_code", error_code is not None),
            ("exception_type", exception_type is not None),
            ("not_error", not_error),
        )
        if active
    ]
    if len(_expectation_selectors) > 1:
        raise TestSetupError(
            "[TEST_EXCEPTION] assertResult received multiple mutually-exclusive "
            f"expectation selectors ({', '.join(_expectation_selectors)}); pass "
            "exactly one of expected/properties, error, error_code, "
            "exception_type, or not_error"
        )

    if not_error:
        _assert_not_error(result, msg)
    elif exception_type is not None:
        _assert_exception_type(result, exception_type, msg)
    elif error is not None:
        _assert_failure(result, error, msg, transform=transform)
    elif error_code is not None:
        code_only = {"code": error_code}
        _assert_failure(result, code_only, msg, transform=partial_match(code_only))
    elif (
        properties
        if properties is not None
        else isinstance(expected, PerDoc)
        or (isinstance(expected, dict) and any(_is_property_spec(v) for v in expected.values()))
    ):
        _assert_properties(result, expected, msg=msg, raw_res=raw_res)
    else:
        if partial and (nan or transform):
            raise TestSetupError(
                "[TEST_EXCEPTION] partial cannot be combined with nan or transform"
            )
        if nan and transform:
            raise TestSetupError("[TEST_EXCEPTION] nan cannot be combined with transform")
        if partial:
            raw_res, transform = True, partial_match(expected)
        if nan:
            expected, transform = _replace_nan(expected), _replace_nan
        _assert_success(
            result,
            expected,
            msg,
            raw_res=raw_res,
            transform=transform,
            ignore_doc_order=ignore_doc_order,
            ignore_order_in=ignore_order_in,
        )


def assertNotError(result: Union[Any, Exception], msg: Optional[str] = None):
    """Assert that the command did not return an error.

    Only checks that the result is not an Exception. Does not validate
    the actual result value.
    """
    assertResult(result, msg=msg, not_error=True)


def assertSuccess(
    result: Union[Any, Exception],
    expected: Any,
    msg: Optional[str] = None,
    raw_res: bool = False,
    transform: Optional[Callable] = None,
    ignore_doc_order: bool = False,
    ignore_order_in: Optional[list[str]] = None,
):
    """Assert command succeeded and check the result (see ``_assert_success``)."""
    assertResult(
        result,
        expected,
        msg=msg,
        raw_res=raw_res,
        transform=transform,
        ignore_doc_order=ignore_doc_order,
        ignore_order_in=ignore_order_in,
        properties=False,
    )


def assertSuccessPartial(
    result: Union[Any, Exception], expected: Dict[str, Any], msg: Optional[str] = None
):
    """Assert command succeeded and check only specified fields."""
    assertResult(result, expected, msg=msg, partial=True, properties=False)


def assertSuccessNaN(
    result: Union[Any, Exception],
    expected: Any,
    msg: Optional[str] = None,
    ignore_doc_order: bool = False,
    ignore_order_in: Optional[list[str]] = None,
):
    """Assert command succeeded, treating NaN == NaN as True."""
    assertResult(
        result,
        expected,
        msg=msg,
        ignore_doc_order=ignore_doc_order,
        ignore_order_in=ignore_order_in,
        nan=True,
        properties=False,
    )


def assertFailure(
    result: Union[Any, Exception],
    expected: Dict[str, Any],
    msg: Optional[str] = None,
    transform: Optional[Callable] = None,
):
    """Assert command failed with expected error (see ``_assert_failure``)."""
    assertResult(result, msg=msg, error=expected, transform=transform)


def assertFailureCode(result: Union[Any, Exception], expected_code: int, msg: Optional[str] = None):
    """Assert command failed and check only the code field."""
    assertResult(result, error_code=expected_code, msg=msg)


def assertExceptionType(
    result: Union[Any, Exception], expected_type: type, msg: Optional[str] = None
):
    """Assert that the result is an exception of the expected type.

    Useful for client-side errors (e.g. InvalidBSON) that don't carry a
    server error code.
    """
    assertResult(result, msg=msg, exception_type=expected_type)


def assertProperties(
    result: Union[Any, Exception],
    checks: Union[Dict[str, Any], PerDoc],
    msg: Optional[str] = None,
    raw_res: bool = False,
) -> None:
    """Assert that a result document satisfies property checks (see ``_assert_properties``)."""
    assertResult(result, checks, msg=msg, raw_res=raw_res, properties=True)


def assertCommandSupported(result: Union[Any, Exception], msg: Optional[str] = None):
    """Assert a command is supported: it returned a result rather than erroring.

    This is a capability probe for smoke tests. It answers only "does the engine
    support this feature?" and deliberately performs no value or BSON-type
    comparison, so cosmetic divergences (e.g. ``ok`` as int32 vs double, extra
    response fields, count differences) do NOT make the smoke test fail. Exact
    response shape is the job of the feature's detailed tests, not the smoke
    test. A command that raises (OperationFailure / unsupported) fails here;
    infra exceptions propagate unchanged.
    """
    assertResult(result, msg=msg, not_error=True)


def assertChangeStreamEvent(result: Union[Any, Exception], msg: Optional[str] = None):
    """Assert a change-stream getMore returned at least one event.

    Capability probe for change-stream smoke tests: the getMore must succeed and
    ``cursor.nextBatch`` must be non-empty (the expected event was emitted). An
    empty batch fails cleanly here instead of raising ``IndexError`` when the
    test indexes ``nextBatch[0]``. Performs no comparison of the event contents.
    """
    assertResult(result, {"cursor.nextBatch": LenGt(0)}, msg=msg, raw_res=True, properties=True)
