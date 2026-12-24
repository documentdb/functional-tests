"""Tests for $[<identifier>] with array filters over elements that are arrays.

Covers: a filter on a field selecting an array element that holds a matching document.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.array.positional_filtered.utils.filtered_update_test_case import (  # noqa: E501
    FilteredUpdateTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Array Elements]: a filter on a field reads the documents inside an element
# that is an array.
NESTED_ARRAY_FILTER_TESTS: list[FilteredUpdateTestCase] = [
    FilteredUpdateTestCase(
        "array_filter_selects_array_elements_holding_documents",
        setup_docs=[{"_id": 1, "slots": [[{"w": 3}], {"w": 4}, [{"w": 4}]]}],
        query={"_id": 1},
        update={"$set": {"slots.$[e]": 0}},
        array_filters=[{"e.w": 3}],
        expected={"_id": 1, "slots": [0, {"w": 4}, [{"w": 4}]]},
        msg=(
            "Should replace only the array element whose nested document holds the "
            "filtered value"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(NESTED_ARRAY_FILTER_TESTS))
def test_positional_filtered_nested_arrays(collection, test: FilteredUpdateTestCase):
    """Test $[<identifier>] array filters over elements that are arrays."""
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
