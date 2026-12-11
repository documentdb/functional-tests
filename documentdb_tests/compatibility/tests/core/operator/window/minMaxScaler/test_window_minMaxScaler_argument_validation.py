"""
Tests for $minMaxScaler argument validation.

The operator takes one document with a required 'input' and optional 'min' and
'max'. 'min' and 'max' come together or not at all, each is a constant number,
and 'max' must be above 'min' in the BSON order, where NaN is below every
number. Each malformed argument fails at parse time with the error below.
"""

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.bson_helpers import build_raw_bson_doc
from documentdb_tests.framework.error_codes import (
    DUPLICATE_FIELD_ERROR,
    FAILED_TO_PARSE_ERROR,
    MISSING_FIELD_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

DOCS = [{"_id": 1, "value": 10}, {"_id": 2, "value": 20}]


@dataclass(frozen=True)
class ArgumentTest(BaseTestCase):
    """A $minMaxScaler argument and the parse error it gives."""

    spec: Any = None


ARGUMENT_ERROR_TESTS: list[ArgumentTest] = [
    # Property [Argument Shape]: the argument is a document.
    ArgumentTest(
        "number", spec=5, error_code=TYPE_MISMATCH_ERROR, msg="a number is not a document"
    ),
    ArgumentTest("bool", spec=True, error_code=TYPE_MISMATCH_ERROR, msg="a bool is not a document"),
    ArgumentTest(
        "array", spec=[], error_code=TYPE_MISMATCH_ERROR, msg="an array is not a document"
    ),
    # Property [Required Input]: null and a document without 'input' miss the field.
    ArgumentTest("null", spec=None, error_code=MISSING_FIELD_ERROR, msg="null misses 'input'"),
    ArgumentTest("empty", spec={}, error_code=MISSING_FIELD_ERROR, msg="{} misses 'input'"),
    ArgumentTest(
        "bounds_only",
        spec={"min": 0, "max": 1},
        error_code=MISSING_FIELD_ERROR,
        msg="'min' and 'max' without 'input' miss 'input'",
    ),
    # Property [Known Fields]: a field other than input, min and max is unknown.
    ArgumentTest(
        "unknown_field",
        spec={"input": "$value", "foo": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="an unknown field is rejected",
    ),
    ArgumentTest(
        "unknown_field_with_bounds",
        spec={"input": "$value", "min": 0, "max": 1, "bar": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="an unknown field next to valid bounds is rejected",
    ),
    # Property [Duplicate Fields]: a field twice in the document.
    ArgumentTest(
        "duplicate_input",
        spec=build_raw_bson_doc([("input", "$value"), ("input", "$_id")]),
        error_code=DUPLICATE_FIELD_ERROR,
        msg="'input' twice is a duplicate field",
    ),
    ArgumentTest(
        "duplicate_min",
        spec=build_raw_bson_doc([("input", "$value"), ("min", 0), ("min", 1), ("max", 2)]),
        error_code=DUPLICATE_FIELD_ERROR,
        msg="'min' twice is a duplicate field",
    ),
    ArgumentTest(
        "duplicate_max",
        spec=build_raw_bson_doc([("input", "$value"), ("min", 0), ("max", 1), ("max", 2)]),
        error_code=DUPLICATE_FIELD_ERROR,
        msg="'max' twice is a duplicate field",
    ),
    # Property [Bounds Together]: only one of min and max.
    ArgumentTest(
        "only_min",
        spec={"input": "$value", "min": 0},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="only 'min'",
    ),
    ArgumentTest(
        "only_max",
        spec={"input": "$value", "max": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="only 'max'",
    ),
    # Property [Constant Bounds]: a bound that reads the document is not a constant.
    ArgumentTest(
        "min_field_path",
        spec={"input": "$value", "min": "$value", "max": 100},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a field path 'min' is not a constant",
    ),
    ArgumentTest(
        "max_expression_of_field",
        spec={"input": "$value", "min": {"$literal": 0}, "max": {"$toInt": "$value"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a 'max' that reads a field is not a constant",
    ),
    # Property [Numeric Bounds]: a bound that is not an int32, int64, double or decimal128.
    ArgumentTest(
        "min_null",
        spec={"input": "$value", "min": None, "max": 100},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="null 'min' is not a number",
    ),
    ArgumentTest(
        "min_string",
        spec={"input": "$value", "min": "x", "max": 100},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="string 'min' is not a number",
    ),
    ArgumentTest(
        "min_bool",
        spec={"input": "$value", "min": False, "max": 100},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="bool 'min' is not a number",
    ),
    ArgumentTest(
        "min_array",
        spec={"input": "$value", "min": [0], "max": 100},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="array 'min' is not a number",
    ),
    ArgumentTest(
        "max_string",
        spec={"input": "$value", "min": 0, "max": "1"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="string 'max' is not a number",
    ),
    # Property [Ordered Bounds]: max must be above min in the BSON order.
    ArgumentTest(
        "equal_int",
        spec={"input": "$value", "min": 1, "max": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="max equal to min",
    ),
    ArgumentTest(
        "equal_int_double",
        spec={"input": "$value", "min": 1, "max": 1.0},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="int32 1 equals double 1.0",
    ),
    ArgumentTest(
        "equal_decimal_long",
        spec={"input": "$value", "min": Decimal128("1.0"), "max": Int64(1)},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="decimal128 1.0 equals int64 1",
    ),
    ArgumentTest(
        "equal_signed_zeros",
        spec={"input": "$value", "min": -0.0, "max": 0.0},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="-0.0 equals 0.0",
    ),
    ArgumentTest(
        "reversed",
        spec={"input": "$value", "min": 2, "max": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="max below min",
    ),
    ArgumentTest(
        "max_nan",
        spec={"input": "$value", "min": 0, "max": FLOAT_NAN},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="NaN max is below min",
    ),
    ArgumentTest(
        "both_nan",
        spec={"input": "$value", "min": FLOAT_NAN, "max": FLOAT_NAN},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="NaN equals NaN",
    ),
    ArgumentTest(
        "max_negative_infinity",
        spec={"input": "$value", "min": 1, "max": FLOAT_NEGATIVE_INFINITY},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="-Infinity max is below min",
    ),
    ArgumentTest(
        "equal_infinities",
        spec={"input": "$value", "min": FLOAT_INFINITY, "max": FLOAT_INFINITY},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Infinity equals Infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARGUMENT_ERROR_TESTS))
def test_minMaxScaler_argument_errors(collection, test):
    """Test $minMaxScaler rejects each malformed argument at parse time."""
    result = run_window_operator(
        collection, "$minMaxScaler", docs=DOCS, partition_by=None, expression=test.spec
    )
    assertFailureCode(result, test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(ARGUMENT_ERROR_TESTS))
def test_minMaxScaler_argument_errors_without_documents(collection, test):
    """Test $minMaxScaler rejects each malformed argument on a collection with no documents."""
    result = run_window_operator(
        collection, "$minMaxScaler", docs=[], partition_by=None, expression=test.spec
    )
    assertFailureCode(result, test.error_code, msg=test.msg)
