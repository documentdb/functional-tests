"""
$acosh errors.

Tests that $acosh rejects a wrong argument count (16020), non-numeric input (28765) and
out-of-range input (50989).
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    NON_NUMERIC_TYPE_MISMATCH_ERROR,
    TRIG_INPUT_OUT_OF_RANGE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NEGATIVE_INFINITY,
)

ACOSH_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_half",
        expression={"$acosh": DOUBLE_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a double input with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$acosh": DECIMAL128_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$acosh": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input of -2 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$acosh": DECIMAL128_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 zero with error 50989",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$acosh": DOUBLE_NEGATIVE_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject -0.0 with error 50989",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$acosh": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$acosh": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$acosh": [DOUBLE_HALF]},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a single-element argument array with error 50989",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$acosh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$acosh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$acosh": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$acosh": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$acosh": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$acosh": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
    ExpressionTestCase(
        "double_just_below_one",
        expression={"$acosh": 0.9999999999999999},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double below 1 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_just_below_one",
        expression={"$acosh": Decimal128("0.9999999999999999999999999999999999")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest 34-digit Decimal128 below 1 with error 50989",
    ),
    ExpressionTestCase(
        "out_of_range_field",
        expression={"$acosh": "$v"},
        doc={"v": DOUBLE_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain double read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_out_of_range_field",
        expression={"$acosh": "$v"},
        doc={"v": DECIMAL128_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain Decimal128 read from a field with error 50989",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACOSH_ERRORS_TESTS))
def test_acosh_errors(collection, test):
    """Test $acosh errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
