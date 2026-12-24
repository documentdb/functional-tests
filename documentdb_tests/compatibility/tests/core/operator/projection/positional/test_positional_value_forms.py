"""
Tests the positional ($) projection with fractional numeric values.

Covers positive and negative fractional double and decimal128 projection values.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.projection.utils.projection_test_case import (  # noqa: E501
    ProjectionTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_NEGATIVE_HALF,
    DOUBLE_HALF,
    DOUBLE_NEGATIVE_HALF,
)

# Property [Positional Value Forms]: a non-zero fractional projection value, positive
# or negative, double or decimal128, includes the first matching element.
POSITIONAL_VALUE_FORM_TESTS: list[ProjectionTestCase] = [
    ProjectionTestCase(
        "fractional_double_value",
        doc=[{"_id": 1, "x": [1, 2], "y": 1}],
        filter={"x": 1},
        projection={"x.$": DOUBLE_HALF},
        expected=[{"_id": 1, "x": [1]}],
        msg="A positive fractional double value should include the first matching element",
    ),
    ProjectionTestCase(
        "negative_fractional_double_value",
        doc=[{"_id": 1, "x": [1, 2], "y": 1}],
        filter={"x": 1},
        projection={"x.$": DOUBLE_NEGATIVE_HALF},
        expected=[{"_id": 1, "x": [1]}],
        msg="A negative fractional double value should include the first matching element",
    ),
    ProjectionTestCase(
        "fractional_decimal_value",
        doc=[{"_id": 1, "x": [1, 2], "y": 1}],
        filter={"x": 1},
        projection={"x.$": DECIMAL128_HALF},
        expected=[{"_id": 1, "x": [1]}],
        msg="A positive fractional decimal128 value should include the first matching element",
    ),
    ProjectionTestCase(
        "negative_fractional_decimal_value",
        doc=[{"_id": 1, "x": [1, 2], "y": 1}],
        filter={"x": 1},
        projection={"x.$": DECIMAL128_NEGATIVE_HALF},
        expected=[{"_id": 1, "x": [1]}],
        msg="A negative fractional decimal128 value should include the first matching element",
    ),
]


@pytest.mark.parametrize("test", pytest_params(POSITIONAL_VALUE_FORM_TESTS))
def test_positional_value_forms(collection, test):
    """Test positional projection with fractional numeric values."""
    collection.insert_many(test.doc)
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "projection": test.projection},
    )
    assertSuccess(result, test.expected, msg=test.msg)
