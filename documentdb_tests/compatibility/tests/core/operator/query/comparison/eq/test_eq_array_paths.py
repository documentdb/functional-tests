"""Tests for equality on dotted paths through arrays nested in arrays.

Covers: a field name over an array holding arrays, an index then a field, and a field
missing in some elements two arrays deep.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Array Path Traversal]: a field name is read from the document elements of an
# array, an index selects one element, and documents inside nested arrays are not read.
EQ_ARRAY_PATH_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="eq_field_over_arrays_nested_in_array",
        filter={"rows.v": 1},
        doc=[{"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]}, {"_id": 2, "rows": [{"v": 1}, [2]]}],
        expected=[{"_id": 2, "rows": [{"v": 1}, [2]]}],
        msg="Should not read the field of documents inside arrays nested in the array",
    ),
    QueryTestCase(
        id="eq_index_then_field_over_arrays_nested_in_array",
        filter={"rows.0.v": 1},
        doc=[{"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]}, {"_id": 2, "rows": [{"v": 1}, [2]]}],
        expected=[
            {"_id": 1, "rows": [[{"v": 1}], [{"v": 2}]]},
            {"_id": 2, "rows": [{"v": 1}, [2]]},
        ],
        msg=(
            "Should read the field after an index whether the indexed element is "
            "an array or a document"
        ),
    ),
    QueryTestCase(
        id="eq_two_levels_field_missing_in_some_elements",
        filter={"$and": [{"rows.cells.v": 1}, {"rows.cells.v": None}]},
        doc=[{"_id": 1, "rows": [{"cells": [{"v": 1}, {"w": 2}]}, {"cells": 3}]}],
        expected=[{"_id": 1, "rows": [{"cells": [{"v": 1}, {"w": 2}]}, {"cells": 3}]}],
        msg=(
            "Should match both the value and null when the field is missing in "
            "some elements two arrays deep"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(EQ_ARRAY_PATH_TESTS))
def test_eq_array_paths(collection, test):
    """Test equality on dotted paths through arrays nested in arrays."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, msg=test.msg, ignore_doc_order=True)
