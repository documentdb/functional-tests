"""
Shared test case builders for the $firstN, $lastN, $maxN and $minN array expressions.

The four operators take the same {n, input} argument and reject the same invalid values with the
same error codes, so their error cases are built here from the operator name.
"""

from __future__ import annotations

from typing import Any

from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.framework.bson_helpers import BSON_UNDEFINED, build_raw_bson_undefined_doc
from documentdb_tests.framework.error_codes import (
    N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
    N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
    N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
    N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
    OUT_OF_RANGE_CONVERSION_ERROR,
)
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_TWO_AND_HALF,
    DOUBLE_FROM_INT64_MAX,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ONE_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

_INPUT = [8, 6, 7]


def _n_case(
    op: str, case_id: str, n: Any, error_code: int, msg: str, doc: dict[str, Any] | None = None
) -> ExpressionTestCase:
    return ExpressionTestCase(
        case_id,
        expression={op: {"n": n, "input": _INPUT}},
        doc=doc,
        error_code=error_code,
        msg=f"Should reject {msg} with error {error_code}",
    )


def _n_field_case(
    op: str, case_id: str, value: Any, error_code: int, msg: str
) -> ExpressionTestCase:
    return ExpressionTestCase(
        case_id,
        expression={op: {"n": "$v", "input": _INPUT}},
        doc={"v": value},
        error_code=error_code,
        msg=f"Should reject {msg} from a field with error {error_code}",
    )


def _input_case(
    op: str, case_id: str, value: Any, msg: str, doc: dict[str, Any] | None = None
) -> ExpressionTestCase:
    return ExpressionTestCase(
        case_id,
        expression={op: {"n": 2, "input": value}},
        doc=doc,
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg=f"Should reject {msg} with error {N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR}",
    )


def _arg_case(
    op: str, case_id: str, argument: Any, error_code: int, msg: str
) -> ExpressionTestCase:
    return ExpressionTestCase(
        case_id,
        expression={op: argument},
        error_code=error_code,
        msg=f"Should reject {msg} with error {error_code}",
    )


def build_n_errors_tests(operator: str, non_object_arg_error: int) -> list[ExpressionTestCase]:
    """
    Build the error cases of an $n array expression.

    Args:
        operator: The operator name without the $ prefix, e.g. "firstN".
        non_object_arg_error: The error code the operator returns for an argument that is not
            an object. It is the one code that differs between the operators.

    Returns:
        list[ExpressionTestCase]: The error cases, grouped by the property they check.
    """
    op = f"${operator}"
    non_numeric = N_ACCUMULATOR_N_NON_NUMERIC_ERROR
    not_positive = N_ACCUMULATOR_N_NOT_POSITIVE_ERROR
    non_integral = N_ACCUMULATOR_N_NON_INTEGRAL_ERROR
    out_of_range = OUT_OF_RANGE_CONVERSION_ERROR
    unknown_field = N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR

    # Property [N Null and Missing]: a null or missing n is rejected.
    n_null_and_missing = [
        _n_case(op, "n_null", None, non_numeric, "a null n"),
        _n_case(op, "n_missing", MISSING, non_numeric, "a missing n"),
    ]

    # Property [N Non-Numeric]: a non-numeric n is rejected.
    n_non_numeric = [
        _n_case(op, "n_string_literal", "2", non_numeric, "a string n given as a literal"),
        _n_case(op, "n_bool_literal", True, non_numeric, "a bool n given as a literal"),
    ]

    # Property [N Non-Positive]: a zero, negative zero or negative n is rejected.
    n_non_positive = [
        _n_case(op, "n_zero", 0, not_positive, "n of 0"),
        _n_field_case(op, "n_zero_field", 0, not_positive, "n of 0"),
        _n_case(op, "n_negative", -1, not_positive, "a negative n"),
        _n_field_case(op, "n_negative_field", -1, not_positive, "a negative n"),
        _n_case(op, "n_negative_zero", DOUBLE_NEGATIVE_ZERO, not_positive, "a negative zero n"),
        _n_field_case(
            op, "n_negative_zero_field", DOUBLE_NEGATIVE_ZERO, not_positive, "a negative zero n"
        ),
        _n_case(
            op,
            "n_negative_zero_decimal128",
            DECIMAL128_NEGATIVE_ZERO,
            not_positive,
            "a negative zero Decimal128 n",
        ),
        _n_field_case(
            op,
            "n_negative_zero_decimal128_field",
            DECIMAL128_NEGATIVE_ZERO,
            not_positive,
            "a negative zero Decimal128 n",
        ),
    ]

    # Property [N Non-Integral]: a fractional n is rejected.
    n_non_integral = [
        _n_case(
            op, "n_fractional_double", DOUBLE_ONE_AND_HALF, non_integral, "a fractional double n"
        ),
        _n_field_case(
            op,
            "n_fractional_double_field",
            DOUBLE_ONE_AND_HALF,
            non_integral,
            "a fractional double n",
        ),
        _n_case(
            op,
            "n_fractional_decimal128",
            DECIMAL128_TWO_AND_HALF,
            non_integral,
            "a fractional Decimal128 n",
        ),
        _n_field_case(
            op,
            "n_fractional_decimal128_field",
            DECIMAL128_TWO_AND_HALF,
            non_integral,
            "a fractional Decimal128 n",
        ),
    ]

    # Property [N Non-Finite]: a NaN or infinite n is rejected.
    n_non_finite = [
        _n_case(op, "n_double_nan", FLOAT_NAN, out_of_range, "a double NaN n"),
        _n_field_case(op, "n_double_nan_field", FLOAT_NAN, out_of_range, "a double NaN n"),
        _n_case(op, "n_double_infinity", FLOAT_INFINITY, out_of_range, "an infinite double n"),
        _n_field_case(
            op, "n_double_infinity_field", FLOAT_INFINITY, out_of_range, "an infinite double n"
        ),
        _n_case(
            op,
            "n_double_negative_infinity",
            FLOAT_NEGATIVE_INFINITY,
            out_of_range,
            "a negative infinite double n",
        ),
        _n_field_case(
            op,
            "n_double_negative_infinity_field",
            FLOAT_NEGATIVE_INFINITY,
            out_of_range,
            "a negative infinite double n",
        ),
        _n_case(op, "n_decimal128_nan", DECIMAL128_NAN, non_integral, "a Decimal128 NaN n"),
        _n_field_case(
            op, "n_decimal128_nan_field", DECIMAL128_NAN, non_integral, "a Decimal128 NaN n"
        ),
        _n_case(
            op,
            "n_decimal128_infinity",
            DECIMAL128_INFINITY,
            non_integral,
            "an infinite Decimal128 n",
        ),
        _n_field_case(
            op,
            "n_decimal128_infinity_field",
            DECIMAL128_INFINITY,
            non_integral,
            "an infinite Decimal128 n",
        ),
        _n_case(
            op,
            "n_decimal128_negative_infinity",
            DECIMAL128_NEGATIVE_INFINITY,
            non_integral,
            "a negative infinite Decimal128 n",
        ),
        _n_field_case(
            op,
            "n_decimal128_negative_infinity_field",
            DECIMAL128_NEGATIVE_INFINITY,
            non_integral,
            "a negative infinite Decimal128 n",
        ),
    ]

    # Property [N Out of Range]: an n at or beyond either end of the 64-bit integer range is
    # rejected.
    n_out_of_range = [
        _n_case(
            op, "n_double_beyond_int64", 9.3e18, out_of_range, "a double n beyond the 64-bit range"
        ),
        _n_case(
            op,
            "n_decimal128_beyond_int64",
            Decimal128("1E30"),
            non_integral,
            "a Decimal128 n beyond the 64-bit range",
        ),
        _n_field_case(
            op,
            "n_double_beyond_int64_field",
            9.3e18,
            out_of_range,
            "a double n beyond the 64-bit range",
        ),
        _n_field_case(
            op,
            "n_decimal128_beyond_int64_field",
            Decimal128("1E30"),
            non_integral,
            "a Decimal128 n beyond the 64-bit range",
        ),
        _n_case(
            op, "n_double_below_int64", -9.3e18, out_of_range, "a double n below the 64-bit range"
        ),
        _n_field_case(
            op,
            "n_double_below_int64_field",
            -9.3e18,
            out_of_range,
            "a double n below the 64-bit range",
        ),
        _n_case(
            op,
            "n_double_at_int64_max",
            DOUBLE_FROM_INT64_MAX,
            out_of_range,
            "a double n equal to 2^63, the first value above the 64-bit range",
        ),
        _n_field_case(
            op,
            "n_double_at_int64_max_field",
            DOUBLE_FROM_INT64_MAX,
            out_of_range,
            "a double n equal to 2^63, the first value above the 64-bit range",
        ),
    ]

    # Property [Input Null and Missing]: a null or missing input is rejected.
    input_null_and_missing = [
        _input_case(op, "input_null", None, "a null input"),
        _input_case(op, "input_missing", MISSING, "a missing input"),
    ]

    # Property [Input Non-Array]: an input that does not evaluate to an array is rejected.
    input_non_array = [
        _input_case(
            op,
            "input_object_expression",
            {"a": "$x"},
            "an input given as an object expression",
            {"x": 1},
        ),
        _input_case(op, "input_string_literal", "abc", "a string input given as a literal"),
        _input_case(op, "input_int_literal", 1, "an int input given as a literal"),
    ]

    # Property [Argument Shape]: the argument must be an object with exactly the fields n and
    # input.
    missing_n = N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR
    missing_input = N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR
    argument_shape = [
        _arg_case(op, "arg_missing_n", {"input": _INPUT}, missing_n, "an argument without n"),
        _arg_case(op, "arg_missing_input", {"n": 2}, missing_input, "an argument without input"),
        _arg_case(
            op,
            "arg_unknown_field",
            {"n": 2, "input": _INPUT, "z": 1},
            unknown_field,
            "an argument with an unknown field",
        ),
        _arg_case(op, "arg_not_object", 2, non_object_arg_error, "a scalar argument"),
        _arg_case(op, "arg_null", None, non_object_arg_error, "a null argument"),
        _arg_case(op, "arg_array", [2, [1]], non_object_arg_error, "an array argument"),
        ExpressionTestCase(
            "arg_undefined",
            expression=build_raw_bson_undefined_doc([(op, BSON_UNDEFINED)]),
            error_code=non_object_arg_error,
            msg=f"Should reject an undefined argument with error {non_object_arg_error}",
        ),
        _arg_case(
            op,
            "arg_sort_by_field",
            {"n": 2, "input": _INPUT, "sortBy": {"a": 1}},
            unknown_field,
            "an argument with the sortBy field of the sorting accumulators",
        ),
    ]

    return (
        n_null_and_missing
        + n_non_numeric
        + n_non_positive
        + n_non_integral
        + n_non_finite
        + n_out_of_range
        + input_null_and_missing
        + input_non_array
        + argument_shape
    )
