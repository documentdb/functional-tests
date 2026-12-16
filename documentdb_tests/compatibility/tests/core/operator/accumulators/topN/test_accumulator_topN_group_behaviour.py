"""Tests for the $topN accumulator in $group: constant output, sortBy ties, sortBy direction,
output expressions, sibling accumulators, sortBy specification and argument validation.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.accumulators.utils import (
    AccumulatorTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    EXPRESSION_NOT_OBJECT_ERROR,
    N_ACCUMULATOR_INVALID_N_ERROR,
    N_ACCUMULATOR_MISSING_N_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_OUTPUT_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_SORTBY_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
    N_ACCUMULATOR_UNKNOWN_FIELD_TOPN_FAMILY_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

GROUP_DOCS = [
    {"_id": 1, "g": "A", "a": 1, "b": 2, "v": 10},
    {"_id": 2, "g": "A", "a": 0, "b": 1, "v": 20},
    {"_id": 3, "g": "B", "a": 1, "b": 1, "v": 30},
    {"_id": 4, "g": "A", "a": 1, "b": 0, "v": 40},
    {"_id": 5, "g": "B", "a": 0, "b": 2, "v": 50},
    {"_id": 6, "g": "A", "a": 0, "b": 0, "v": 60},
]

TIE_DOCS = [
    {"_id": 0, "a": 1, "b": 1, "v": 7},
    {"_id": 1, "a": 1, "b": 1, "v": 7},
    {"_id": 2, "a": 1, "b": 1, "v": 7},
    {"_id": 3, "a": 1, "b": 1, "v": 7},
]

# Property [Constant Output]: a constant output is repeated min(n, group size) times.
CONSTANT_OUTPUT_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "literal_output_string",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 3, "output": "abc", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": ["abc", "abc", "abc"]}],
        msg="$topN with a constant string output should repeat it n times",
    ),
    AccumulatorTestCase(
        "literal_output_object",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$topN": {"n": 2, "output": {"$literal": {"k": 1}}, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [{"k": 1}, {"k": 1}]}],
        msg="$topN with a $literal object output should repeat the object n times",
    ),
    AccumulatorTestCase(
        "literal_output_n_exceeds",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 9, "output": "abc", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": ["abc", "abc", "abc", "abc", "abc", "abc"]}],
        msg=(
            "$topN with a constant output and n above the group size should repeat it once "
            "per document"
        ),
    ),
    AccumulatorTestCase(
        "literal_output_per_group",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$topN": {"n": 3, "output": "abc", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": "A", "result": ["abc", "abc", "abc"]},
            {"_id": "B", "result": ["abc", "abc"]},
        ],
        msg="$topN with a constant output should repeat it min(n, group size) times per group",
    ),
]

# Property [SortBy Ties]: ties on a sortBy key fall through to the next key.
SORTBY_TIES_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "sort_ties_two_keys",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 4, "output": "$v", "sortBy": {"a": 1, "b": -1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": [50, 20, 60, 10]}],
        msg="$topN should break ties on the first sortBy key with the second key",
    ),
    AccumulatorTestCase(
        "sort_ties_all_keys",
        docs=TIE_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 3, "output": "$v", "sortBy": {"a": 1, "b": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": [7, 7, 7]}],
        msg="$topN should return the shared output when every sortBy key ties",
    ),
]

# Property [SortBy Direction]: ascending and descending sortBy over several groups.
SORTBY_DIRECTION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "group_sort_dir_ascending",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$topN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": "A", "result": [10, 20]}, {"_id": "B", "result": [30, 50]}],
        msg="$topN with an ascending sortBy should return the smallest values per group",
    ),
    AccumulatorTestCase(
        "group_sort_dir_descending",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$topN": {"n": 2, "output": "$v", "sortBy": {"v": -1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": "A", "result": [60, 40]}, {"_id": "B", "result": [50, 30]}],
        msg="$topN with a descending sortBy should return the largest values per group",
    ),
    AccumulatorTestCase(
        "group_sort_dir_bottom",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "result": {"$bottomN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": "A", "result": [40, 60]}, {"_id": "B", "result": [30, 50]}],
        msg="$bottomN with an ascending sortBy should return the largest values per group",
    ),
]

# Property [Output Expressions]: the output can be an object of fields or a nested path.
OUTPUT_EXPRESSIONS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "field_names_object",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {
                        "$topN": {"n": 2, "output": {"a": "$a", "v": "$v"}, "sortBy": {"v": 1}}
                    },
                }
            }
        ],
        expected=[{"_id": None, "result": [{"a": 1, "v": 10}, {"a": 0, "v": 20}]}],
        msg="$topN should return an object output for each selected document",
    ),
    AccumulatorTestCase(
        "field_names_missing_path",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 2, "output": "$x.y", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[{"_id": None, "result": [None, None]}],
        msg="$topN should return null for an output path the documents lack",
    ),
]

# Property [Sibling Accumulators]: accumulators sharing one sortBy give the same results as
# when used alone.
SIBLING_ACCUMULATORS_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "shared_sort_key",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": "$g",
                    "t": {"$top": {"output": "$v", "sortBy": {"v": 1}}},
                    "tn": {"$topN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                    "b": {"$bottom": {"output": "$v", "sortBy": {"v": 1}}},
                    "bn": {"$bottomN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": "A", "t": 10, "tn": [10, 20], "b": 60, "bn": [40, 60]},
            {"_id": "B", "t": 30, "tn": [30, 50], "b": 50, "bn": [30, 50]},
        ],
        msg=(
            "$top, $topN, $bottom and $bottomN sharing one sortBy should each give their own "
            "result"
        ),
    ),
]

# Property [SortBy Specification]: an empty sortBy and an empty collection.
SORTBY_SPECIFICATION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "sort_by_empty",
        docs=GROUP_DOCS,
        pipeline=[
            {"$sort": {"_id": 1}},
            {"$group": {"_id": None, "result": {"$topN": {"n": 2, "output": "$v", "sortBy": {}}}}},
        ],
        expected=[{"_id": None, "result": [10, 20]}],
        msg="$topN with an empty sortBy should keep the input order",
    ),
    AccumulatorTestCase(
        "sort_by_empty_collection",
        docs=[],
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 2, "output": "$v", "sortBy": {"v": 1}}},
                }
            }
        ],
        expected=[],
        msg="$topN over an empty collection should produce no groups",
    ),
]

# Property [Argument Validation]: invalid specs are rejected.
ARGUMENT_VALIDATION_TESTS: list[AccumulatorTestCase] = [
    AccumulatorTestCase(
        "spec_errors_missing_n",
        docs=GROUP_DOCS,
        pipeline=[
            {"$group": {"_id": None, "result": {"$topN": {"output": "$v", "sortBy": {"v": 1}}}}}
        ],
        error_code=N_ACCUMULATOR_MISSING_N_TOPN_FAMILY_ERROR,
        msg="$topN should reject a spec without n with error 5788003",
    ),
    AccumulatorTestCase(
        "spec_errors_missing_output",
        docs=GROUP_DOCS,
        pipeline=[{"$group": {"_id": None, "result": {"$topN": {"n": 2, "sortBy": {"v": 1}}}}}],
        error_code=N_ACCUMULATOR_MISSING_OUTPUT_TOPN_FAMILY_ERROR,
        msg="$topN should reject a spec without output with error 5788004",
    ),
    AccumulatorTestCase(
        "spec_errors_missing_sort_by",
        docs=GROUP_DOCS,
        pipeline=[{"$group": {"_id": None, "result": {"$topN": {"n": 2, "output": "$v"}}}}],
        error_code=N_ACCUMULATOR_MISSING_SORTBY_TOPN_FAMILY_ERROR,
        msg="$topN should reject a spec without sortBy with error 5788005",
    ),
    AccumulatorTestCase(
        "spec_errors_unknown_field",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 2, "output": "$v", "sortBy": {"v": 1}, "extra": 1}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_UNKNOWN_FIELD_TOPN_FAMILY_ERROR,
        msg="$topN should reject an unknown field with error 5788002",
    ),
    AccumulatorTestCase(
        "spec_errors_n_zero",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": 0, "output": "$v", "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$topN should reject n = 0 with error 7548606",
    ),
    AccumulatorTestCase(
        "spec_errors_n_string",
        docs=GROUP_DOCS,
        pipeline=[
            {
                "$group": {
                    "_id": None,
                    "result": {"$topN": {"n": "2", "output": "$v", "sortBy": {"v": 1}}},
                }
            }
        ],
        error_code=N_ACCUMULATOR_INVALID_N_ERROR,
        msg="$topN should reject a string n with error 7548606",
    ),
    AccumulatorTestCase(
        "spec_errors_sort_by_not_object",
        docs=GROUP_DOCS,
        pipeline=[
            {"$group": {"_id": None, "result": {"$topN": {"n": 2, "output": "$v", "sortBy": 1}}}}
        ],
        error_code=EXPRESSION_NOT_OBJECT_ERROR,
        msg="$topN should reject a sortBy that is not an object with error 10065",
    ),
    AccumulatorTestCase(
        "spec_errors_not_object",
        docs=GROUP_DOCS,
        pipeline=[{"$group": {"_id": None, "result": {"$topN": "$v"}}}],
        error_code=N_ACCUMULATOR_SPEC_NOT_OBJECT_TOPN_FAMILY_ERROR,
        msg="$topN should reject a spec that is not an object with error 5788001",
    ),
]

ALL_TESTS = (
    CONSTANT_OUTPUT_TESTS
    + SORTBY_TIES_TESTS
    + SORTBY_DIRECTION_TESTS
    + OUTPUT_EXPRESSIONS_TESTS
    + SIBLING_ACCUMULATORS_TESTS
    + SORTBY_SPECIFICATION_TESTS
    + ARGUMENT_VALIDATION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_topN_group_behaviour(collection, test):
    """$topN in $group gives the recorded result."""
    if test.docs:
        collection.insert_many(test.docs)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        nan=True,
    )
