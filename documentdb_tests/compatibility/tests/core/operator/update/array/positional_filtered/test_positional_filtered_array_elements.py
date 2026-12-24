"""Tests for $[<identifier>] arrayFilters conditions on arrays whose elements are arrays.

Covers: index paths into inner arrays, field paths through inner arrays, two
identifiers over an array of arrays, a null condition on mixed elements, a nested
$elemMatch condition, and $nor over mixed elements.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.array.positional_filtered.utils.filtered_update_test_case import (  # noqa: E501
    FilteredUpdateTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Array Element Paths]: an arrayFilters path below the identifier that
# starts with a numeric component addresses that index of an inner array element,
# and a field path reaches documents inside an inner array.
ARRAY_ELEMENT_PATH_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "index_path_into_inner_document",
        setup_docs=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].0.c": 1}},
        array_filters=[{"outer.0.b": 2}],
        expected={"_id": 1, "a": [[{"b": 1}], [{"b": 2, "c": 1}]]},
        msg="$[<id>] should update the inner array whose index 0 document matches",
    ),
    FilteredUpdateTestCase(
        "field_path_through_inner_array",
        setup_docs=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].0.c": 1}},
        array_filters=[{"outer.b": 2}],
        expected={"_id": 1, "a": [[{"b": 1}], [{"b": 2, "c": 1}]]},
        msg="$[<id>] should match a field path through the documents of an inner array",
    ),
    FilteredUpdateTestCase(
        "field_path_no_match",
        setup_docs=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].0.c": 1}},
        array_filters=[{"outer.b": 9}],
        expected={"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]},
        msg="$[<id>] should leave the array unchanged when no inner array matches",
    ),
    FilteredUpdateTestCase(
        "index_path_scalar_value",
        setup_docs=[{"_id": 1, "a": [[1, 3], [3, 4]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].0": 9}},
        array_filters=[{"outer.0": 3}],
        expected={"_id": 1, "a": [[1, 3], [9, 4]]},
        msg="$[<id>] should update only the inner array whose index 0 value equals the condition",
    ),
    FilteredUpdateTestCase(
        "index_path_comparison",
        setup_docs=[{"_id": 1, "a": [[5, 2], [3, 4]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer]": 0}},
        array_filters=[{"outer.1": {"$gt": 3}}],
        expected={"_id": 1, "a": [[5, 2], 0]},
        msg="$[<id>] should replace only the inner array whose index 1 value is greater",
    ),
    FilteredUpdateTestCase(
        "mixed_element_kinds",
        setup_docs=[{"_id": 1, "a": [5, {"b": 2}, [{"b": 2}]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer]": 0}},
        array_filters=[{"outer.b": 2}],
        expected={"_id": 1, "a": [5, 0, 0]},
        msg="$[<id>] should replace the document and the inner array but keep the scalar",
    ),
    FilteredUpdateTestCase(
        "two_identifiers_array_of_arrays",
        setup_docs=[{"_id": 1, "a": [[1, 5], [3, 4]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].$[inner]": 0}},
        array_filters=[{"outer.0": 3}, {"inner": {"$gt": 3}}],
        expected={"_id": 1, "a": [[1, 5], [3, 0]]},
        msg="$[<id>].$[<id>] should update only inner values that match both filters",
    ),
    FilteredUpdateTestCase(
        "null_condition_on_array_elements",
        setup_docs=[{"_id": 1, "tags": [{"n": "w"}, ["c"], "a", [["b"]], [{"n": "d"}]]}],
        query={"_id": 1},
        update={"$set": {"tags.$[e]": "X"}},
        array_filters=[{"e.n": None}],
        expected={"_id": 1, "tags": [{"n": "w"}, ["c"], "X", [["b"]], [{"n": "d"}]]},
        msg="$[<id>] with a null condition should update only the scalar element",
    ),
    FilteredUpdateTestCase(
        "field_index_path",
        setup_docs=[{"_id": 1, "cells": [{"r": [3]}, [{"r": [3]}], {"r": [4]}]}],
        query={"_id": 1},
        update={"$set": {"cells.$[e]": 0}},
        array_filters=[{"e.r.0": 3}],
        expected={"_id": 1, "cells": [0, 0, {"r": [4]}]},
        msg="$[<id>] should match a field then index path in documents and inner arrays",
    ),
]

# Property [Nested Conditions]: an $elemMatch condition on the identifier applies
# all its conditions to one element of each inner array.
NESTED_CONDITION_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "nested_elemMatch_condition",
        setup_docs=[{"_id": 1, "grid": [[50, 70], [60, 62], 4]}],
        query={"_id": 1},
        update={"$set": {"grid.$[e]": 0}},
        array_filters=[{"e": {"$elemMatch": {"$gt": 55, "$lt": 65}}}],
        expected={"_id": 1, "grid": [[50, 70], 0, 4]},
        msg="$[<id>] should replace only the inner array holding one value inside both bounds",
    ),
]

# Property [Logical Conditions]: $nor over identifier paths matches every element
# that fails all clauses, scalars included.
LOGICAL_CONDITION_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "nor_condition_on_mixed_elements",
        setup_docs=[
            {"_id": 1, "rows": [{"p": 5, "q": 6}, {"p": 7, "q": 8}, {"p": 7, "q": 9}, "z"]}
        ],
        query={"_id": 1},
        update={"$set": {"rows.$[e]": 0}},
        array_filters=[{"$nor": [{"e.p": 5}, {"e.q": 9}]}],
        expected={"_id": 1, "rows": [{"p": 5, "q": 6}, 0, {"p": 7, "q": 9}, 0]},
        msg="$[<id>] with $nor should replace the document and scalar that fail every clause",
    ),
]

ALL_TESTS = ARRAY_ELEMENT_PATH_TESTS + NESTED_CONDITION_TESTS + LOGICAL_CONDITION_TESTS

# Property [Update Reply]: an update whose arrayFilters match no inner array
# succeeds with the document matched and not modified.
UPDATE_REPLY_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "field_path_no_match_reply",
        setup_docs=[{"_id": 1, "a": [[{"b": 1}], [{"b": 2}]]}],
        query={"_id": 1},
        update={"$set": {"a.$[outer].0.c": 1}},
        array_filters=[{"outer.b": 9}],
        expected={"n": 1, "nModified": 0, "ok": 1.0},
        msg="$[<id>] with no matching inner array should report one match and no modification",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_positional_filtered_array_elements(collection, test: FilteredUpdateTestCase):
    """Test $[<identifier>] arrayFilters conditions on arrays of arrays."""
    collection.insert_many(test.setup_docs)
    execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "arrayFilters": test.array_filters}],
        },
    )
    result = execute_command(
        collection, {"find": collection.name, "filter": {"_id": test.expected["_id"]}}
    )
    assertSuccess(result, [test.expected], msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(UPDATE_REPLY_TESTS))
def test_positional_filtered_array_elements_reply(collection, test: FilteredUpdateTestCase):
    """Test the update reply of $[<identifier>] on arrays of arrays."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "arrayFilters": test.array_filters}],
        },
    )
    assertSuccess(result, test.expected, msg=test.msg, raw_res=True)
