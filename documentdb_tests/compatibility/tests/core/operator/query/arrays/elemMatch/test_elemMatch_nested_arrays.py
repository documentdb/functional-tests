"""Tests for $elemMatch over arrays whose elements are arrays or hold arrays.

Covers: field, numeric and index-then-field operands over arrays nested in an array,
nested $elemMatch, empty and $or-of-empty operands, and element fields that hold arrays.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Nested Array Elements]: $elemMatch evaluates its operand on each element, and an element
# that is an array is matched by index or by a nested $elemMatch.
ELEMMATCH_NESTED_ARRAY_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="elemMatch_field_over_arrays_nested_in_array",
        filter={"rows": {"$elemMatch": {"v": 1}}},
        doc=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
            {"_id": 3, "rows": [[1, 2], [3]]},
        ],
        expected=[{"_id": 2, "rows": [{"v": 1}, [2]]}],
        msg=(
            "Should match only the array whose document element holds the field, "
            "not documents inside nested arrays"
        ),
    ),
    QueryTestCase(
        id="elemMatch_numeric_field_name_over_arrays_nested_in_array",
        filter={"rows": {"$elemMatch": {"0": 1}}},
        doc=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
            {"_id": 3, "rows": [[1, 2], [3]]},
        ],
        expected=[{"_id": 3, "rows": [[1, 2], [3]]}],
        msg="Should read a numeric field name as an index into array elements that are arrays",
    ),
    QueryTestCase(
        id="elemMatch_index_then_field_over_arrays_nested_in_array",
        filter={"rows": {"$elemMatch": {"0.v": 1}}},
        doc=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
            {"_id": 3, "rows": [[1, 2], [3]]},
        ],
        expected=[{"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]}],
        msg=(
            "Should index into array elements that are arrays and then read the "
            "field of the document found"
        ),
    ),
    QueryTestCase(
        id="elemMatch_nested_elemMatch_field_over_arrays_nested_in_array",
        filter={"rows": {"$elemMatch": {"$elemMatch": {"v": 1}}}},
        doc=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
            {"_id": 3, "rows": [[1, 2], [3]]},
        ],
        expected=[{"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]}],
        msg="Should match a nested array element that holds a document with the field",
    ),
    QueryTestCase(
        id="elemMatch_nested_elemMatch_comparison_over_arrays_nested_in_array",
        filter={"rows": {"$elemMatch": {"$elemMatch": {"$gt": 2}}}},
        doc=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
            {"_id": 3, "rows": [[1, 2], [3]]},
        ],
        expected=[{"_id": 3, "rows": [[1, 2], [3]]}],
        msg="Should match a nested array element that holds a value greater than the bound",
    ),
    QueryTestCase(
        id="elemMatch_empty_operand_over_arrays_holding_documents_and_arrays",
        filter={"rows": {"$elemMatch": {}}},
        doc=[
            {"_id": 1, "rows": []},
            {"_id": 2, "rows": [4, 8, 15]},
            {"_id": 3, "rows": ["s", "t"]},
            {"_id": 4, "rows": [{}, {}]},
            {"_id": 5, "rows": [{"k": 1, "j": 2}, {"k": 3}]},
            {"_id": 6, "rows": [[], []]},
            {"_id": 7, "rows": [[3, 4], 7]},
            {"_id": 8, "rows": [5, 6, {}]},
            {"_id": 9, "rows": None},
            {"_id": 10, "note": "m", "tag": 4},
        ],
        expected=[
            {"_id": 4, "rows": [{}, {}]},
            {"_id": 5, "rows": [{"k": 1, "j": 2}, {"k": 3}]},
            {"_id": 6, "rows": [[], []]},
            {"_id": 7, "rows": [[3, 4], 7]},
            {"_id": 8, "rows": [5, 6, {}]},
        ],
        msg="Should match exactly the arrays that hold a document or an array element",
    ),
    QueryTestCase(
        id="elemMatch_or_of_empty_branches_over_arrays_holding_documents_and_arrays",
        filter={"rows": {"$elemMatch": {"$or": [{}, {}]}}},
        doc=[
            {"_id": 1, "rows": []},
            {"_id": 2, "rows": [4, 8, 15]},
            {"_id": 3, "rows": ["s", "t"]},
            {"_id": 4, "rows": [{}, {}]},
            {"_id": 5, "rows": [{"k": 1, "j": 2}, {"k": 3}]},
            {"_id": 6, "rows": [[], []]},
            {"_id": 7, "rows": [[3, 4], 7]},
            {"_id": 8, "rows": [5, 6, {}]},
            {"_id": 9, "rows": None},
            {"_id": 10, "note": "m", "tag": 4},
        ],
        expected=[
            {"_id": 4, "rows": [{}, {}]},
            {"_id": 5, "rows": [{"k": 1, "j": 2}, {"k": 3}]},
            {"_id": 6, "rows": [[], []]},
            {"_id": 7, "rows": [[3, 4], 7]},
            {"_id": 8, "rows": [5, 6, {}]},
        ],
        msg="Should match the same arrays as an empty operand",
    ),
    QueryTestCase(
        id="elemMatch_one_field_over_elements_with_array_values",
        filter={"rows": {"$elemMatch": {"p": 5}}},
        doc=[
            {"_id": 1, "rows": [{"p": [5, 6, 9], "q": [7]}, {"r": 1}]},
            {"_id": 2, "rows": [{"p": 5, "q": 7}, {"p": 2}]},
            {"_id": 3, "rows": [{"p": [9], "q": [7]}]},
        ],
        expected=[
            {"_id": 1, "rows": [{"p": [5, 6, 9], "q": [7]}, {"r": 1}]},
            {"_id": 2, "rows": [{"p": 5, "q": 7}, {"p": 2}]},
        ],
        msg="Should match elements whose field equals the value or holds it in an array",
    ),
    QueryTestCase(
        id="elemMatch_two_fields_over_elements_with_array_values",
        filter={"rows": {"$elemMatch": {"p": 5, "q": 8}}},
        doc=[
            {"_id": 1, "rows": [{"p": [5, 6, 9], "q": [7, 8, 1]}]},
            {"_id": 2, "rows": [{"p": [5], "q": [9]}]},
            {"_id": 3, "rows": [{"p": 6, "q": 8}, {"p": 5, "q": 1}, {"p": 3}]},
        ],
        expected=[{"_id": 1, "rows": [{"p": [5, 6, 9], "q": [7, 8, 1]}]}],
        msg="Should match only when one element satisfies both conditions",
    ),
    QueryTestCase(
        id="elemMatch_nested_elemMatch_empty_operands_on_two_array_fields",
        filter={"rows": {"$elemMatch": {"p": {"$elemMatch": {}}, "q": {"$elemMatch": {}}}}},
        doc=[
            {"_id": 1, "rows": [{"p": [{"m": 1, "n": 2}], "q": [{"s": 5, "t": 6}]}]},
            {"_id": 2, "rows": [{"p": [], "q": [{"s": 5}]}]},
            {"_id": 3, "rows": [{"p": [{"m": 1}]}]},
        ],
        expected=[{"_id": 1, "rows": [{"p": [{"m": 1, "n": 2}], "q": [{"s": 5, "t": 6}]}]}],
        msg="Should match only an element whose two array fields both hold a document",
    ),
    QueryTestCase(
        id="elemMatch_nested_elemMatch_condition_on_one_array_field_empty_on_other",
        filter={
            "rows": {"$elemMatch": {"p": {"$elemMatch": {"m": 1, "n": 2}}, "q": {"$elemMatch": {}}}}
        },
        doc=[
            {
                "_id": 1,
                "rows": [{"p": [{"m": 1, "n": 2}, {"m": 3, "n": 4}], "q": [{"s": 5, "t": 6}]}],
            },
            {"_id": 2, "rows": [{"p": [{"m": 1, "n": 4}], "q": [{"s": 5}]}]},
        ],
        expected=[
            {
                "_id": 1,
                "rows": [{"p": [{"m": 1, "n": 2}, {"m": 3, "n": 4}], "q": [{"s": 5, "t": 6}]}],
            }
        ],
        msg=(
            "Should match only an element whose first array field holds a document "
            "with both values"
        ),
    ),
    QueryTestCase(
        id="elemMatch_nested_elemMatch_conditions_on_two_array_fields",
        filter={
            "rows": {
                "$elemMatch": {
                    "p": {"$elemMatch": {"m": 1, "n": 2}},
                    "q": {"$elemMatch": {"s": 7, "t": 8}},
                }
            }
        },
        doc=[
            {
                "_id": 1,
                "rows": [
                    {
                        "p": [{"m": 1, "n": 2}, {"m": 3, "n": 4}, {"m": 9}],
                        "q": [{"s": 5, "t": 6}, {"s": 7, "t": 8}],
                    }
                ],
            },
            {"_id": 2, "rows": [{"p": [{"m": 1, "n": 2}], "q": [{"s": 5, "t": 9}]}]},
        ],
        expected=[
            {
                "_id": 1,
                "rows": [
                    {
                        "p": [{"m": 1, "n": 2}, {"m": 3, "n": 4}, {"m": 9}],
                        "q": [{"s": 5, "t": 6}, {"s": 7, "t": 8}],
                    }
                ],
            }
        ],
        msg=(
            "Should match only an element whose two array fields each hold a "
            "document meeting their condition"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(ELEMMATCH_NESTED_ARRAY_TESTS))
def test_elemMatch_nested_arrays(collection, test):
    """Test $elemMatch over arrays whose elements are arrays or hold arrays."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, msg=test.msg, ignore_doc_order=True)
