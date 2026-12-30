"""Tests for $group $firstN argument validation: the type and value of n, an n computed from the
group key, and the input and n fields of the spec.
"""

from __future__ import annotations

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR,
    N_ACCUMULATOR_INVALID_N_ERROR,
    N_ACCUMULATOR_INVALID_N_RUNTIME_ERROR,
    N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
    N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
    OUT_OF_RANGE_CONVERSION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_INT64_OVERFLOW,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_TWO_AND_HALF,
    DECIMAL128_ZERO,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_TWO_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT64_MIN,
    INT64_ZERO,
)

DOCS = [{"_id": i, "k": i % 2, "v": i} for i in range(6)]

# Property [N Value]: a numeric n must be a positive whole number that fits a 64-bit
# integer; a whole value of any numeric type is accepted.
N_VALUE_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "n_zero",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": 0}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject n 0 with error 7548606",
    ),
    AccumulatorTestCase(
        "n_negative",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": -1}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a negative n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_negative_zero_double",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": DOUBLE_NEGATIVE_ZERO}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject n -0.0 with error 7548606",
    ),
    AccumulatorTestCase(
        "n_fractional_double",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": DOUBLE_TWO_AND_HALF}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a fractional double n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_nan",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": FLOAT_NAN}}}}],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$firstN should reject a NaN n with error 31109",
    ),
    AccumulatorTestCase(
        "n_infinity",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": FLOAT_INFINITY}}}}
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$firstN should reject an infinite n with error 31109",
    ),
    AccumulatorTestCase(
        "n_negative_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$firstN": {"input": "$v", "n": FLOAT_NEGATIVE_INFINITY}},
                }
            }
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$firstN should reject a negative infinite n with error 31109",
    ),
    AccumulatorTestCase(
        "n_double_past_int64",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": 1e300}}}}],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$firstN should reject a double n past the int64 range with error 31109",
    ),
    AccumulatorTestCase(
        "n_int64_zero",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": INT64_ZERO}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject an Int64 zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_negative",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": Int64(-1)}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a negative Int64 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_min",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": INT64_MIN}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject the minimum Int64 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_zero",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": DECIMAL128_ZERO}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a Decimal128 zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative_zero",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$firstN": {"input": "$v", "n": DECIMAL128_NEGATIVE_ZERO}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a Decimal128 negative zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_fractional",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$firstN": {"input": "$v", "n": DECIMAL128_TWO_AND_HALF}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a fractional Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": Decimal128("-3")}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a negative Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_nan",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": DECIMAL128_NAN}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a Decimal128 NaN n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_infinity",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": DECIMAL128_INFINITY}}}}
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject an infinite Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$firstN": {"input": "$v", "n": DECIMAL128_NEGATIVE_INFINITY}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a negative infinite Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_past_int64",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$firstN": {"input": "$v", "n": DECIMAL128_INT64_OVERFLOW}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$firstN should reject a Decimal128 n one past the int64 maximum with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": Int64(2)}}}},
        ],
        expected=[{"_id": None, "r": [0, 1]}],
        msg="$firstN should accept an Int64 n as a count of 2",
    ),
    AccumulatorTestCase(
        "n_decimal_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": Decimal128("2")}}}},
        ],
        expected=[{"_id": None, "r": [0, 1]}],
        msg="$firstN should accept a whole Decimal128 n as a count of 2",
    ),
    AccumulatorTestCase(
        "n_double_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": 2.0}}}},
        ],
        expected=[{"_id": None, "r": [0, 1]}],
        msg="$firstN should accept a whole double n as a count of 2",
    ),
]

# Property [N Expression]: a non-literal n is evaluated once per group against the group key.
N_EXPRESSION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "n_field_path",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": "$v"}}}}],
        error_code=N_ACCUMULATOR_INVALID_N_RUNTIME_ERROR,
        msg="$firstN should reject an n that reads a document field with error 7548607",
    ),
    AccumulatorTestCase(
        "n_from_group_key_field",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {
                "$group": {
                    "_id": {"k": "$k"},
                    "r": {
                        "$firstN": {
                            "input": "$v",
                            "n": {"$cond": {"if": {"$eq": ["$k", 0]}, "then": 1, "else": 2}},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": {"k": 0}, "r": [0]}, {"_id": {"k": 1}, "r": [1, 3]}],
        msg="$firstN should take each group's n from the expression over the group key",
    ),
]

# Property [Spec Fields]: the spec must hold exactly its documented fields.
SPEC_FIELDS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "missing_n",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v"}}}}],
        error_code=N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
        msg="$firstN should reject a spec without n with error 5787906",
    ),
    AccumulatorTestCase(
        "missing_input",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"n": 2}}}}],
        error_code=N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR,
        msg="$firstN should reject a spec without input with error 5787907",
    ),
    AccumulatorTestCase(
        "unknown_field",
        docs=DOCS,
        pipeline=[{"$group": {"_id": None, "r": {"$firstN": {"input": "$v", "n": 2, "extra": 1}}}}],
        error_code=N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
        msg="$firstN should reject a spec with an unknown field with error 5787901",
    ),
]

ALL_TESTS = N_VALUE_TESTS + N_EXPRESSION_TESTS + SPEC_FIELDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_firstN_n_validation(collection, test):
    """$firstN in $group validates n and its spec as recorded."""
    collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


# Property [N Type] and [Spec Type]: n takes only numeric types and the spec only a
# document.
BSON_TYPE_PARAMS: list[BsonTypeTestCase] = [
    BsonTypeTestCase(
        id="firstN_n",
        msg="$firstN should reject a non-numeric n",
        keyword="n",
        valid_types=[BsonType.INT, BsonType.LONG, BsonType.DOUBLE, BsonType.DECIMAL],
        default_error_code=N_ACCUMULATOR_INVALID_N_ERROR,
    ),
    BsonTypeTestCase(
        id="firstN_spec",
        msg="$firstN should reject a spec that is not a document",
        keyword="spec",
        valid_types=[BsonType.OBJECT],
        default_error_code=N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
        error_code_overrides={BsonType.ARRAY: GROUP_ACCUMULATOR_ARRAY_ARGUMENT_ERROR},
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(BSON_TYPE_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_accumulator_firstN_bson_type_rejected(collection, bson_type, sample_value, spec):
    """$firstN in $group rejects each non-numeric n type and each non-document spec type."""
    collection.insert_many(DOCS)
    arg = {"input": "$v", "n": sample_value} if spec.keyword == "n" else sample_value
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$group": {"_id": None, "r": {"$firstN": arg}}}],
            "cursor": {},
        },
    )
    assertResult(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )
