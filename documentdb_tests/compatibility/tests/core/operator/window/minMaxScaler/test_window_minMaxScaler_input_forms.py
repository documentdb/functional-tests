"""
Tests for the $minMaxScaler input forms: field paths and expressions.

The input is an expression, evaluated on each document of the frame and on the
current document. A field path that reaches an array gives an array, which is not
a number and fails the query. An input that reads the document's metadata, such as
{$meta: "textScore"}, reads it on the current document too.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.error_codes import MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class InputFormTest(BaseTestCase):
    """Documents in _id order, the input expression, and the results."""

    docs: list = field(default_factory=list)
    input: Any = None


INPUT_FORM_TESTS: list[InputFormTest] = [
    # Property [Field Paths]: (x - 2) / 8 over 2, 4, 10.
    InputFormTest(
        "nested_field",
        docs=[{"_id": i + 1, "a": {"b": {"c": v}}} for i, v in enumerate([2, 4, 10])],
        input="$a.b.c",
        expected=results(0.0, 0.25, 1.0),
        msg="a nested field path is the input",
    ),
    InputFormTest(
        "root_variable",
        docs=[{"_id": i + 1, "value": v} for i, v in enumerate([2, 4, 10])],
        input="$$ROOT.value",
        expected=results(0.0, 0.25, 1.0),
        msg="$$ROOT.value is the input",
    ),
    # Property [Expressions]: -1, -2, -3 scale to 1.0, 0.5, 0.0.
    InputFormTest(
        "expression",
        docs=[{"_id": i + 1, "value": v} for i, v in enumerate([1, 2, 3])],
        input={"$multiply": ["$value", -1]},
        expected=results(1.0, 0.5, 0.0),
        msg="an expression of the document is the input",
    ),
    # a + b: 3, 5, 11 scale by (x - 3) / 8.
    InputFormTest(
        "expression_of_two_fields",
        docs=[{"_id": 1, "a": 1, "b": 2}, {"_id": 2, "a": 2, "b": 3}, {"_id": 3, "a": 5, "b": 6}],
        input={"$add": ["$a", "$b"]},
        expected=results(0.0, 0.25, 1.0),
        msg="an expression of two fields is the input",
    ),
    # Property [Paths Through Arrays]: the input is an array, not a number.
    InputFormTest(
        "array_field",
        docs=[{"_id": 1, "value": 1}, {"_id": 2, "value": [2]}],
        input="$value",
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="an array field is not a number",
    ),
    InputFormTest(
        "path_through_array",
        docs=[{"_id": 1, "arr": [{"v": 1}]}, {"_id": 2, "arr": [{"v": 2}, {"v": 3}]}],
        input="$arr.v",
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a path through an array of objects gives an array",
    ),
    InputFormTest(
        "numeric_path_component",
        docs=[{"_id": 1, "arr": [{"v": 1}]}, {"_id": 2, "arr": [{"v": 2}]}],
        input="$arr.0.v",
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a numeric path component does not index the array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INPUT_FORM_TESTS))
def test_minMaxScaler_input_forms(collection, test):
    """Test $minMaxScaler evaluates each input form."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        test.docs,
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": test.input},
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


def test_minMaxScaler_text_score_input(collection):
    """Test $minMaxScaler scales a {$meta: "textScore"} input.

    Two documents match "apple", and "apple apple pie" scores above "apple". The two
    scores are the frame's ends, so the results are 0.0 and 1.0 with the default
    bounds, and 'min' and 'max' with bounds -1 and 1, whatever the score values.
    """
    collection.create_index([("s", "text")])
    collection.insert_many(
        [{"_id": 1, "s": "apple"}, {"_id": 2, "s": "apple apple pie"}, {"_id": 3, "s": "pear"}]
    )
    score = {"$meta": "textScore"}
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple"}}},
                {
                    "$setWindowFields": {
                        "sortBy": {"_id": 1},
                        "output": {
                            "result": {"$minMaxScaler": {"input": score}},
                            "bounded": {"$minMaxScaler": {"input": score, "min": -1, "max": 1}},
                        },
                    }
                },
                {"$project": {"_id": 1, "result": 1, "bounded": 1}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
    )
    assertSuccess(
        result,
        [{"_id": 1, "result": 0.0, "bounded": -1.0}, {"_id": 2, "result": 1.0, "bounded": 1.0}],
        msg="the lower score scales to 'min' and the higher to 'max'",
    )
