"""Tests for $group $bottomN argument validation: the type and value of n, an n computed from the
group key, and the output, n and sortBy fields of the spec.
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
    N_ACCUMULATOR_INVALID_N_ERROR,
    N_ACCUMULATOR_INVALID_N_RUNTIME_ERROR,
    N_ACCUMULATOR_MISSING_N_TOPN_FAMILY_ERROR,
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
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": 0, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject n 0 with error 7548606",
    ),
    AccumulatorTestCase(
        "n_negative",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": -1, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a negative n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_negative_zero_double",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {"output": "$v", "n": DOUBLE_NEGATIVE_ZERO, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject n -0.0 with error 7548606",
    ),
    AccumulatorTestCase(
        "n_fractional_double",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {"output": "$v", "n": DOUBLE_TWO_AND_HALF, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a fractional double n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_nan",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": FLOAT_NAN, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$bottomN should reject a NaN n with error 31109",
    ),
    AccumulatorTestCase(
        "n_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": FLOAT_INFINITY, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$bottomN should reject an infinite n with error 31109",
    ),
    AccumulatorTestCase(
        "n_negative_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {
                            "output": "$v",
                            "n": FLOAT_NEGATIVE_INFINITY,
                            "sortBy": {"v": 1},
                        }
                    },
                }
            }
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$bottomN should reject a negative infinite n with error 31109",
    ),
    AccumulatorTestCase(
        "n_double_past_int64",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": 1e300, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="$bottomN should reject a double n past the int64 range with error 31109",
    ),
    AccumulatorTestCase(
        "n_int64_zero",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": INT64_ZERO, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject an Int64 zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_negative",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": Int64(-1), "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a negative Int64 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_min",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": INT64_MIN, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject the minimum Int64 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_zero",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": DECIMAL128_ZERO, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a Decimal128 zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative_zero",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {
                            "output": "$v",
                            "n": DECIMAL128_NEGATIVE_ZERO,
                            "sortBy": {"v": 1},
                        }
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a Decimal128 negative zero n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_fractional",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {
                            "output": "$v",
                            "n": DECIMAL128_TWO_AND_HALF,
                            "sortBy": {"v": 1},
                        }
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a fractional Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": Decimal128("-3"), "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a negative Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_nan",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": DECIMAL128_NAN, "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a Decimal128 NaN n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {"output": "$v", "n": DECIMAL128_INFINITY, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject an infinite Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_negative_infinity",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {
                            "output": "$v",
                            "n": DECIMAL128_NEGATIVE_INFINITY,
                            "sortBy": {"v": 1},
                        }
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a negative infinite Decimal128 n with error 7548606",
    ),
    AccumulatorTestCase(
        "n_decimal_past_int64",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {
                        "$bottomN": {
                            "output": "$v",
                            "n": DECIMAL128_INT64_OVERFLOW,
                            "sortBy": {"v": 1},
                        }
                    },
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$bottomN should reject a Decimal128 n one past the int64 maximum with error 7548606",
    ),
    AccumulatorTestCase(
        "n_int64_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": Int64(2), "sortBy": {"v": 1}}},
                }
            },
        ],
        expected=[{"_id": None, "r": [4, 5]}],
        msg="$bottomN should accept an Int64 n as a count of 2",
    ),
    AccumulatorTestCase(
        "n_decimal_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": Decimal128("2"), "sortBy": {"v": 1}}},
                }
            },
        ],
        expected=[{"_id": None, "r": [4, 5]}],
        msg="$bottomN should accept a whole Decimal128 n as a count of 2",
    ),
    AccumulatorTestCase(
        "n_double_whole",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": 2.0, "sortBy": {"v": 1}}},
                }
            },
        ],
        expected=[{"_id": None, "r": [4, 5]}],
        msg="$bottomN should accept a whole double n as a count of 2",
    ),
]

# Property [N Expression]: a non-literal n is evaluated once per group against the group key.
N_EXPRESSION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "n_field_path",
        docs=DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "r": {"$bottomN": {"output": "$v", "n": "$v", "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_RUNTIME_ERROR,
        msg="$bottomN should reject an n that reads a document field with error 7548607",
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
                        "$bottomN": {
                            "output": "$v",
                            "n": {"$cond": {"if": {"$eq": ["$k", 0]}, "then": 1, "else": 2}},
                            "sortBy": {"v": 1},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": {"k": 0}, "r": [4]}, {"_id": {"k": 1}, "r": [3, 5]}],
        msg="$bottomN should take each group's n from the expression over the group key",
    ),
]

# Property [Spec Fields]: the spec must hold exactly its documented fields.
SPEC_FIELDS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "missing_n",
        docs=DOCS,
        pipeline=[
            {"$group": {"_id": None, "r": {"$bottomN": {"output": "$v", "sortBy": {"v": 1}}}}}
        ],
        error_code=N_ACCUMULATOR_MISSING_N_TOPN_FAMILY_ERROR,
        msg="$bottomN should reject a spec without n with error 5788003",
    ),
]

ALL_TESTS = N_VALUE_TESTS + N_EXPRESSION_TESTS + SPEC_FIELDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_bottomN_n_validation(collection, test):
    """$bottomN in $group validates n and its spec as recorded."""
    collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


# Property [N Type]: n takes only numeric types.
BSON_TYPE_PARAMS: list[BsonTypeTestCase] = [
    BsonTypeTestCase(
        id="bottomN_n",
        msg="$bottomN should reject a non-numeric n",
        keyword="n",
        valid_types=[BsonType.INT, BsonType.LONG, BsonType.DOUBLE, BsonType.DECIMAL],
        default_error_code=N_ACCUMULATOR_INVALID_N_ERROR,
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(BSON_TYPE_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_accumulator_bottomN_bson_type_rejected(collection, bson_type, sample_value, spec):
    """$bottomN in $group rejects each non-numeric n type."""
    collection.insert_many(DOCS)
    arg = {"output": "$v", "n": sample_value, "sortBy": {"v": 1}}
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$group": {"_id": None, "r": {"$bottomN": arg}}}],
            "cursor": {},
        },
    )
    assertResult(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: {bson_type.value}",
    )
