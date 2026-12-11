"""Unit tests for the public ``assertResult`` entry point (no database needed)."""

import pytest
from bson import Decimal128

from documentdb_tests.framework import assertions

# Pairs of expectation selectors that must not be combined. Each dict is passed
# as keyword arguments alongside a dummy result; every pair names two different
# branches of assertResult's if/elif chain.
_CONFLICTING_SELECTORS = [
    ({"expected": {"ok": 1.0}, "error_code": 2}, "expected+error_code"),
    ({"error_code": 2, "exception_type": ValueError}, "error_code+exception_type"),
    ({"error": {"code": 2, "msg": "x"}, "error_code": 2}, "error+error_code"),
    ({"not_error": True, "error_code": 2}, "not_error+error_code"),
    ({"expected": {"ok": 1.0}, "error": {"code": 2, "msg": "x"}}, "expected+error"),
]


@pytest.mark.unit
class TestAssertResultSelectorGuard:
    """assertResult accepts exactly one expectation selector per call."""

    @pytest.mark.parametrize(
        "kwargs", [c[0] for c in _CONFLICTING_SELECTORS], ids=[c[1] for c in _CONFLICTING_SELECTORS]
    )
    def test_multiple_selectors_raise_setup_error(self, kwargs):
        """Passing two expectation selectors is a setup error, not silent precedence."""
        with pytest.raises(assertions.TestSetupError, match="mutually-exclusive"):
            assertions.assertResult({"ok": 1.0}, raw_res=True, **kwargs)

    def test_single_selector_does_not_trip_the_guard(self):
        """A lone expectation selector is accepted and compared normally."""
        assertions.assertResult({"ok": 1.0}, {"ok": 1.0}, raw_res=True)


@pytest.mark.unit
class TestNanMarks:
    """nan=True matches any NaN; mark_nan_types keeps the NaN's BSON type."""

    _ROWS = [{"a": float("nan"), "b": [Decimal128("NaN"), 1.5]}, {"c": {"d": Decimal128("-NaN")}}]

    def test_replace_nan_gives_every_nan_one_mark(self):
        """A double NaN and a decimal128 NaN become the same mark, in nested rows."""
        assert assertions._replace_nan(self._ROWS) == [
            {"a": "__NaN__", "b": ["__NaN__", 1.5]},
            {"c": {"d": "__NaN__"}},
        ]

    def test_mark_nan_types_names_each_type(self):
        """Each NaN becomes the mark of its BSON type; other values stay."""
        assert assertions.mark_nan_types(self._ROWS) == [
            {"a": "NaN (double)", "b": ["NaN (decimal128)", 1.5]},
            {"c": {"d": "NaN (decimal128)"}},
        ]

    def test_nan_true_accepts_the_other_nan_type(self):
        """nan=True passes a double NaN where a decimal128 NaN is expected."""
        assertions.assertResult(
            {"r": float("nan")}, expected={"r": Decimal128("NaN")}, raw_res=True, nan=True
        )

    def test_mark_nan_types_rejects_the_other_nan_type(self):
        """With mark_nan_types, a double NaN where a decimal128 NaN is expected fails."""
        with pytest.raises(AssertionError):
            assertions.assertResult(
                {"r": float("nan")},
                expected=assertions.mark_nan_types({"r": Decimal128("NaN")}),
                raw_res=True,
                transform=assertions.mark_nan_types,
            )
        assertions.assertResult(
            {"r": Decimal128("NaN")},
            expected=assertions.mark_nan_types({"r": Decimal128("NaN")}),
            raw_res=True,
            transform=assertions.mark_nan_types,
        )
