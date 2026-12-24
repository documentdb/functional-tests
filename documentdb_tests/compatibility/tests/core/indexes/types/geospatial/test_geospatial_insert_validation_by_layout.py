"""Tests for geometry validation on insert under different 2dsphere index layouts."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Insert validation by index layout]: valid points and missing values are stored and
# out-of-range, non-geometry and unclosed values are rejected, whatever the layout of the index
# path.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "top_level_field",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [
                {"_id": 1, "loc": {"type": "Point", "coordinates": [10, 10]}},
                {"_id": 2, "loc": {"type": "Point", "coordinates": [200, 10]}},
                {"_id": 3, "loc": "not a geometry"},
                {
                    "_id": 4,
                    "loc": {"type": "Polygon", "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]]},
                },
                {"_id": 5, "loc": None},
                {"_id": 6, "loc": {"type": "Point", "coordinates": [10, 10]}},
            ],
            "ordered": False,
        },
        expected={"n": 3, "failed": [1, 2, 3]},
        msg="Should store the valid and empty values and report which inserts fail",
    ),
    CommandTestCase(
        "nested_path",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=[],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [
                {"_id": 1, "a": {"loc": {"type": "Point", "coordinates": [10, 10]}}},
                {"_id": 2, "a": {"loc": {"type": "Point", "coordinates": [200, 10]}}},
                {"_id": 3, "a": {"loc": "not a geometry"}},
                {
                    "_id": 4,
                    "a": {
                        "loc": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]],
                        }
                    },
                },
                {"_id": 5, "a": {"loc": None}},
                {"_id": 6, "a": {"loc": {"type": "Point", "coordinates": [10, 10]}}},
            ],
            "ordered": False,
        },
        expected={"n": 3, "failed": [1, 2, 3]},
        msg="Should store the valid and empty values and report which inserts fail",
    ),
    CommandTestCase(
        "numeric_path_component",
        indexes=[IndexModel([("a.0.loc", "2dsphere")])],
        docs=[],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [
                {"_id": 1, "a": [{"loc": {"type": "Point", "coordinates": [10, 10]}}]},
                {"_id": 2, "a": [{"loc": {"type": "Point", "coordinates": [200, 10]}}]},
                {"_id": 3, "a": [{"loc": "not a geometry"}]},
                {
                    "_id": 4,
                    "a": [
                        {
                            "loc": {
                                "type": "Polygon",
                                "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]],
                            }
                        }
                    ],
                },
                {"_id": 5, "a": [{"loc": None}]},
                {"_id": 6, "a": [{"loc": {"type": "Point", "coordinates": [10, 10]}}]},
            ],
            "ordered": False,
        },
        expected={"n": 3, "failed": [1, 2, 3]},
        msg="Should store the valid and empty values and report which inserts fail",
    ),
    CommandTestCase(
        "compound_geo_first",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        docs=[],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [
                {"_id": 1, "loc": {"type": "Point", "coordinates": [10, 10]}, "k": 1},
                {"_id": 2, "loc": {"type": "Point", "coordinates": [200, 10]}, "k": 1},
                {"_id": 3, "loc": "not a geometry", "k": 1},
                {
                    "_id": 4,
                    "loc": {"type": "Polygon", "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]]},
                    "k": 1,
                },
                {"_id": 5, "loc": None, "k": 1},
                {"_id": 6, "loc": {"type": "Point", "coordinates": [10, 10]}, "k": 1},
            ],
            "ordered": False,
        },
        expected={"n": 3, "failed": [1, 2, 3]},
        msg="Should store the valid and empty values and report which inserts fail",
    ),
    CommandTestCase(
        "compound_geo_second",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[],
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [
                {"_id": 1, "k": 1, "loc": {"type": "Point", "coordinates": [10, 10]}},
                {"_id": 2, "k": 1, "loc": {"type": "Point", "coordinates": [200, 10]}},
                {"_id": 3, "k": 1, "loc": "not a geometry"},
                {
                    "_id": 4,
                    "k": 1,
                    "loc": {"type": "Polygon", "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]]},
                },
                {"_id": 5, "k": 1, "loc": None},
                {"_id": 6, "k": 1, "loc": {"type": "Point", "coordinates": [10, 10]}},
            ],
            "ordered": False,
        },
        expected={"n": 3, "failed": [1, 2, 3]},
        msg="Should store the valid and empty values and report which inserts fail",
    ),
]


ALL_TESTS = TESTS_1


def _summarize(res):
    errs = res.get("writeErrors", [])
    return {"n": res["n"], "failed": [e["index"] for e in errs]}


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_insert_validation_by_layout(database_client, collection, test):
    """Test inserts of valid and invalid geometry values under each index layout."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        msg=test.msg,
        raw_res=True,
        transform=_summarize,
        properties=False,
    )
