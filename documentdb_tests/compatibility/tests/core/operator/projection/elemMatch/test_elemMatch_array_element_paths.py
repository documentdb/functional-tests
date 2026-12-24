"""
Tests $elemMatch projection conditions on arrays whose elements are arrays.

Covers index paths into inner arrays, field paths through inner arrays, a null
condition on array elements, and nested $elemMatch conditions.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.projection.utils.projection_test_case import (  # noqa: E501
    ProjectionTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Array Element Paths]: a condition path that starts with a numeric
# component addresses that index of an inner array element; a field path does not
# reach documents inside an inner array, and a null condition matches inner arrays
# that lack the field.
ELEMMATCH_ARRAY_ELEMENT_PATH_TESTS: list[ProjectionTestCase] = [
    ProjectionTestCase(
        "index_path_into_inner_document",
        doc=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        projection={"a": {"$elemMatch": {"0.b": 2}}},
        expected=[{"_id": 1, "a": [[{"b": 2}]]}],
        msg="$elemMatch should return the inner array whose index 0 document matches",
    ),
    ProjectionTestCase(
        "field_path_without_index_no_match",
        doc=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        projection={"a": {"$elemMatch": {"b": 2}}},
        expected=[{"_id": 1}],
        msg="$elemMatch should omit the field when a field path meets only inner arrays",
    ),
    ProjectionTestCase(
        "index_path_no_match",
        doc=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        projection={"a": {"$elemMatch": {"0.b": 9}}},
        expected=[{"_id": 1}],
        msg="$elemMatch should omit the field when no inner array matches the index path",
    ),
    ProjectionTestCase(
        "index_path_scalar_value",
        doc=[{"_id": 1, "a": [[4, 1], [3, 4]]}],
        projection={"a": {"$elemMatch": {"1": 4}}},
        expected=[{"_id": 1, "a": [[3, 4]]}],
        msg="$elemMatch should return the inner array whose index 1 value equals the condition, "
        "not one holding the value at another index",
    ),
    ProjectionTestCase(
        "index_path_exists",
        doc=[{"_id": 1, "a": [[1], [2, 3]]}],
        projection={"a": {"$elemMatch": {"1": {"$exists": True}}}},
        expected=[{"_id": 1, "a": [[2, 3]]}],
        msg="$elemMatch should return the first inner array that has index 1",
    ),
    ProjectionTestCase(
        "index_path_comparison",
        doc=[{"_id": 1, "a": [[1, 5], [3, 4]]}],
        projection={"a": {"$elemMatch": {"0": {"$gt": 2}}}},
        expected=[{"_id": 1, "a": [[3, 4]]}],
        msg="$elemMatch should return the inner array whose index 0 value is greater",
    ),
    ProjectionTestCase(
        "mixed_element_kinds",
        doc=[{"_id": 1, "a": [5, {"b": 2}, [{"b": 2}]]}],
        projection={"a": {"$elemMatch": {"0.b": 2}}},
        expected=[{"_id": 1, "a": [[{"b": 2}]]}],
        msg="$elemMatch should skip the scalar and the document and return the inner array",
    ),
    ProjectionTestCase(
        "index_path_deeper_field",
        doc=[{"_id": 1, "a": [[{"b": {"c": 1}}], [{"b": {"c": 2}}]]}],
        projection={"a": {"$elemMatch": {"0.b.c": 2}}},
        expected=[{"_id": 1, "a": [[{"b": {"c": 2}}]]}],
        msg="$elemMatch should follow a nested field path below the index component",
    ),
    ProjectionTestCase(
        "null_condition_on_array_elements",
        doc=[{"_id": 1, "seq": [7, ["q"], {"m": "y"}, [["p"]]]}],
        projection={"seq": {"$elemMatch": {"m": None}}},
        expected=[{"_id": 1, "seq": [["q"]]}],
        msg="$elemMatch should return the first inner array, not the scalar, for a null condition",
    ),
    ProjectionTestCase(
        "field_then_index_path",
        doc=[{"_id": 1, "items": [[{"k": [9]}], {"k": [8]}]}],
        projection={"items": {"$elemMatch": {"k.0": 8}}},
        expected=[{"_id": 1, "items": [{"k": [8]}]}],
        msg="$elemMatch should return the document whose array field index 0 matches",
    ),
]

# Property [Nested Conditions]: an $elemMatch inside $elemMatch applies all its
# conditions to one element of each inner array; it skips scalars, documents and
# arrays nested one level deeper.
ELEMMATCH_NESTED_CONDITION_TESTS: list[ProjectionTestCase] = [
    ProjectionTestCase(
        "nested_elemMatch_scalar_range",
        doc=[{"_id": 1, "items": [[[30]], 7, [10, 40], [30, 50]]}],
        projection={"items": {"$elemMatch": {"$elemMatch": {"$gt": 25, "$lt": 35}}}},
        expected=[{"_id": 1, "items": [[30, 50]]}],
        msg="$elemMatch should skip the deeper array, the scalar and the inner array whose "
        "values meet the bounds only separately",
    ),
    ProjectionTestCase(
        "nested_elemMatch_field_range",
        doc=[{"_id": 1, "items": [{"w": 15}, [{"w": 5}, {"w": 25}], [{"w": 15}]]}],
        projection={"items": {"$elemMatch": {"$elemMatch": {"w": {"$gt": 10, "$lt": 20}}}}},
        expected=[{"_id": 1, "items": [[{"w": 15}]]}],
        msg="$elemMatch should skip the document element and return the inner array holding "
        "one document inside the range",
    ),
    ProjectionTestCase(
        "nested_elemMatch_array_field_range",
        doc=[{"_id": 1, "items": [[{"w": [1, 2]}], [{"w": [15]}]]}],
        projection={"items": {"$elemMatch": {"$elemMatch": {"w": {"$gt": 10, "$lt": 20}}}}},
        expected=[{"_id": 1, "items": [[{"w": [15]}]]}],
        msg="$elemMatch should return the inner array whose document has an array field "
        "value inside the range",
    ),
    ProjectionTestCase(
        "field_elemMatch_range",
        doc=[{"_id": 1, "items": [[{"w": [1, 2]}], {"w": [11, 12]}]}],
        projection={"items": {"$elemMatch": {"w": {"$elemMatch": {"$gt": 10, "$lt": 13}}}}},
        expected=[{"_id": 1, "items": [{"w": [11, 12]}]}],
        msg="$elemMatch should return the document whose array field has a value in range",
    ),
]

ARRAY_ELEMENT_TESTS = ELEMMATCH_ARRAY_ELEMENT_PATH_TESTS + ELEMMATCH_NESTED_CONDITION_TESTS


@pytest.mark.parametrize("test", pytest_params(ARRAY_ELEMENT_TESTS))
def test_elemMatch_array_element_paths(collection, test):
    """Test $elemMatch projection conditions on arrays of arrays."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "projection": test.projection})
    assertResult(result, expected=test.expected, msg=test.msg)
