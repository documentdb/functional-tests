"""
Tests for the numeric types of $minMaxScaler results.

The result is ((x - min(X)) / (max(X) - min(X))) * ('max' - 'min') + 'min', each
step computed as $subtract, $divide, $multiply and $add compute it: the narrower
operand takes the wider type, a quotient of integers is a double, an integer
result past its range widens, and a double next to a decimal128 becomes a
decimal128 of 15 significant digits. So a row's result is a double unless a
decimal128 is among x, min(X), max(X), 'min' and 'max', and then a decimal128.

Every case scales over the whole partition with the default bounds int32 0 and 1.
"""

from dataclasses import dataclass, field

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_MAX,
    DECIMAL128_MIN,
    FLOAT_NAN,
    INT32_MAX,
    INT32_MIN,
    INT64_MAX,
    INT64_MIN,
)


@dataclass(frozen=True)
class NumericTest(BaseTestCase):
    """Inputs in sort order and the scaled input of each."""

    values: list = field(default_factory=list)


NUMERIC_TESTS: list[NumericTest] = [
    # Property [Result Type]: a double without a decimal128, else a decimal128.
    NumericTest(
        "int64_inputs",
        values=[Int64(100), Int64(200), Int64(300)],
        expected=results(0.0, 0.5, 1.0),
        msg="int64 inputs give doubles",
    ),
    NumericTest(
        "double_inputs",
        values=[0.5, 1.5, 2.5],
        expected=results(0.0, 0.5, 1.0),
        msg="double inputs give doubles",
    ),
    # x = int64 3: (3 - 1) / int64 2 = 1.0; x = 2.5: (2.5 - 1) / 2 = 0.75.
    NumericTest(
        "mixed_integer_and_double",
        values=[1, Int64(3), 2.5],
        expected=results(0.0, 1.0, 0.75),
        msg="int32, int64 and double inputs give doubles",
    ),
    # decimal128 steps keep the exact quotient: 1 / 2 = 0.5, 2 / 2 = 1.
    NumericTest(
        "decimal128_inputs",
        values=[Decimal128("1"), Decimal128("2"), Decimal128("3")],
        expected=results(Decimal128("0"), Decimal128("0.5"), Decimal128("1")),
        msg="decimal128 inputs give decimal128s",
    ),
    # Only the row whose x is a decimal128 has a decimal128 among its operands.
    NumericTest(
        "decimal128_current_only",
        values=[1, Decimal128("2"), 3],
        expected=results(0.0, Decimal128("0.5"), 1.0),
        msg="a decimal128 x gives a decimal128; other rows stay double",
    ),
    # max(X) is the decimal128 3, so every row divides by a decimal128.
    NumericTest(
        "decimal128_extreme",
        values=[1, 2, Decimal128("3")],
        expected=results(Decimal128("0"), Decimal128("0.5"), Decimal128("1")),
        msg="a decimal128 extreme makes every row a decimal128",
    ),
    # The double 0.5 becomes 0.500000000000000; 0.500000000000000 / 1.500000000000000
    # is 0.3333333333333333333333333333333333 (34 digits).
    NumericTest(
        "double_next_to_decimal128",
        values=[0.5, Decimal128("1"), Decimal128("2")],
        expected=results(
            Decimal128("0"), Decimal128("0.3333333333333333333333333333333333"), Decimal128("1")
        ),
        msg="a double next to a decimal128 takes 15 significant digits",
    ),
    NumericTest(
        "decimal128_precision",
        values=[
            Decimal128("1"),
            Decimal128("1.000000000000000000000000000000001"),
            Decimal128("2"),
        ],
        expected=results(Decimal128("0"), Decimal128("1E-33"), Decimal128("1")),
        msg="decimal128 keeps 34 digits",
    ),
    # Property [Integer Overflow]: an int32 difference past int32 is an int64, an int64
    # difference past int64 is a double: (2^31) / (2^32 - 1) and 2^63 / 2^64.
    NumericTest(
        "int32_overflow",
        values=[INT32_MIN, 0, INT32_MAX],
        expected=results(0.0, 0.5000000001164153, 1.0),
        msg="int32 differences widen to int64",
    ),
    NumericTest(
        "int64_overflow",
        values=[INT64_MIN, Int64(0), INT64_MAX],
        expected=results(0.0, 0.5, 1.0),
        msg="int64 differences widen to double",
    ),
    # Property [Middle Step Overflow]: max(X) - min(X) = 2e308 is Infinity, so x = 0.0
    # gives 1e308 / Infinity = 0.0 and x = 1e308 gives Infinity / Infinity = NaN.
    NumericTest(
        "double_overflow",
        values=[-1e308, 0.0, 1e308],
        expected=results(0.0, 0.0, FLOAT_NAN),
        msg="a double difference past the range is Infinity",
    ),
    NumericTest(
        "decimal128_overflow",
        values=[DECIMAL128_MIN, Decimal128("0"), DECIMAL128_MAX],
        expected=results(Decimal128("0E-6176"), Decimal128("0E-6176"), Decimal128("NaN")),
        msg="a decimal128 difference past the range is Infinity",
    ),
    # Property [Middle Step Underflow]: max(X) - min(X) is the 34-digit
    # 1.000000000000000000000000000000000E+6000. x = 1E-6000 gives the ratio 1E-12000,
    # too near 0 for a decimal128, so a decimal128 zero; x = 0 gives 0E-5967.
    NumericTest(
        "decimal128_underflow",
        values=[Decimal128("0"), Decimal128("1E-6000"), Decimal128("1E+6000")],
        expected=results(Decimal128("0E-5967"), Decimal128("0E-6176"), Decimal128("1")),
        msg="a decimal128 ratio too near 0 is a decimal128 zero",
    ),
    # Property [Conversion Loss]: the double 0.1000000000000006 becomes the decimal128
    # 0.100000000000001, about 199 widths of max(X) - min(X) = 2E-18 above min(X).
    NumericTest(
        "conversion_leaves_bounds",
        values=[
            Decimal128("0.1000000000000006012959908591474232"),
            0.1000000000000006,
            Decimal128("0.1000000000000006032959908591474232"),
        ],
        expected=results(Decimal128("0"), Decimal128("199.3520045704262884"), Decimal128("1")),
        msg="a conversion can put the result outside [min, max]",
    ),
    # max(X) - min(X) is zero after a conversion: double 0.1 - decimal128 0.1, and
    # int64 2^53 + 1 - double 2^53; $divide fails.
    NumericTest(
        "conversion_zero_width_decimal128",
        values=[Decimal128("0.1"), 0.1],
        error_code=BAD_VALUE_ERROR,
        msg="a width of zero after conversion fails the $divide",
    ),
    NumericTest(
        "conversion_zero_width_int64",
        values=[Int64(9007199254740993), 9007199254740992.0],
        error_code=BAD_VALUE_ERROR,
        msg="int64 2^53 + 1 becomes double 2^53, a width of zero",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NUMERIC_TESTS))
def test_minMaxScaler_numeric_types(collection, test):
    """Test $minMaxScaler gives each step's type and value."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs_of(test.values),
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertResult(
        result,
        expected=mark_nan_types(test.expected),
        error_code=test.error_code,
        msg=test.msg,
        transform=mark_nan_types,
    )
