"""
Tests for filtered and all-element positional updates with each update operator.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PositionalFilteredUpdateOperatorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Update Operators]: Each update operator applies through filtered and all-element
# positions.
TESTS: list[PositionalFilteredUpdateOperatorsCase] = [
    PositionalFilteredUpdateOperatorsCase(
        "set_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9, "b.$[]": 8}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 9, 9], "b": [8, 8, 8]}],
        msg="Should set the filtered elements and every element of another array",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "unset_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$unset": {"xs.$[i]": 1, "b.$[]": 1}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, None, None], "b": [None, None, None]}],
        msg=(
            "Should replace unset elements with null through filtered and all-element " "positions"
        ),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "inc_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$inc": {"xs.$[i]": 10, "b.$[]": 1}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 12, 13], "b": [2, 3, 4]}],
        msg=("Should increment the filtered elements and every element of another " "array"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "mul_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$mul": {"xs.$[i]": 10, "b.$[]": 2}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 20, 30], "b": [2, 4, 6]}],
        msg="Should multiply the filtered elements and every element of another array",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "rename_dynamic_path_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$rename": {"xs.$[i]": "z"}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $rename with a filtered identifier in its source",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "rename_all_positional_path_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$rename": {"b": "xs.$[]"}}, "arrayFilters": []}],
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $rename with the all-element operator in its target",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "set_on_insert_filtered_and_all_positional_upsert",
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 5, "xs": [1, 2, 3], "b": [1, 2]},
                    "u": {"$setOnInsert": {"xs.$[i]": 9, "b.$[]": 8}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                    "upsert": True,
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 5, "xs": [1, 9, 9], "b": [8, 8]}],
        msg=(
            "Should apply $setOnInsert through filtered and all-element positions in " "an upsert"
        ),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "min_filtered_and_all_positional_on_subfield",
        docs=[{"_id": 1, "xs": [{"b": 1, "c": 5, "d": 5}, {"b": 2, "c": 5, "d": 5}]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$min": {"xs.$[i].c": 3, "xs.$[].d": 4}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [{"b": 1, "c": 5, "d": 4}, {"b": 2, "c": 3, "d": 4}]}],
        msg="Should lower the subfield of the filtered element and of every element",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "max_filtered_and_all_positional_on_subfield",
        docs=[{"_id": 1, "xs": [{"b": 1, "c": 5, "d": 5}, {"b": 2, "c": 5, "d": 5}]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$max": {"xs.$[i].c": 8, "xs.$[].d": 9}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [{"b": 1, "c": 5, "d": 9}, {"b": 2, "c": 8, "d": 9}]}],
        msg="Should raise the subfield of the filtered element and of every element",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "current_date_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [{"b": 1, "c": 5, "d": 5}, {"b": 2, "c": 5, "d": 5}]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$currentDate": {"xs.$[i].t": True, "xs.$[].u": True}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$project": {
                        "t": {"$map": {"input": "$a", "in": {"$type": "$$this.t"}}},
                        "u": {"$map": {"input": "$a", "in": {"$type": "$$this.u"}}},
                    }
                }
            ],
            "cursor": {},
        },
        expected=[{"_id": 1, "t": None, "u": None}],
        msg="Should set dates only on the targeted elements",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "add_to_set_filtered_and_all_positional",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3]},
                    {"b": 2, "x": [1, 2, 3], "y": [1, 2, 3]},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$addToSet": {"xs.$[i].x": 4, "xs.$[].y": 5}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3, 5]},
                    {"b": 2, "x": [1, 2, 3, 4], "y": [1, 2, 3, 5]},
                ],
            }
        ],
        msg=("Should add to the inner arrays of the filtered element and of every " "element"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "pop_filtered_and_all_positional",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3]},
                    {"b": 2, "x": [1, 2, 3], "y": [1, 2, 3]},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$pop": {"xs.$[i].x": 1, "xs.$[].y": -1}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [{"b": 1, "x": [1, 2, 3], "y": [2, 3]}, {"b": 2, "x": [1, 2], "y": [2, 3]}],
            }
        ],
        msg=("Should pop from the inner arrays of the filtered element and of every " "element"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "pull_all_filtered_and_all_positional",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3]},
                    {"b": 2, "x": [1, 2, 3], "y": [1, 2, 3]},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$pullAll": {"xs.$[i].x": [1, 2], "xs.$[].y": [3]}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [{"b": 1, "x": [1, 2, 3], "y": [1, 2]}, {"b": 2, "x": [3], "y": [1, 2]}],
            }
        ],
        msg=("Should remove listed values from the inner arrays of the targeted " "elements"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "pull_filtered_and_all_positional",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3]},
                    {"b": 2, "x": [1, 2, 3], "y": [1, 2, 3]},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$pull": {"xs.$[i].x": {"$gte": 2}, "xs.$[].y": 1}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [{"b": 1, "x": [1, 2, 3], "y": [2, 3]}, {"b": 2, "x": [1], "y": [2, 3]}],
            }
        ],
        msg=("Should remove matching values from the inner arrays of the targeted " "elements"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "push_filtered_and_all_positional",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3]},
                    {"b": 2, "x": [1, 2, 3], "y": [1, 2, 3]},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$push": {"xs.$[i].x": 4, "xs.$[].y": 5}},
                    "arrayFilters": [{"i.b": 2}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [
                    {"b": 1, "x": [1, 2, 3], "y": [1, 2, 3, 5]},
                    {"b": 2, "x": [1, 2, 3, 4], "y": [1, 2, 3, 5]},
                ],
            }
        ],
        msg=("Should append to the inner arrays of the filtered element and of every " "element"),
    ),
    PositionalFilteredUpdateOperatorsCase(
        "bit_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$bit": {"xs.$[i]": {"or": 8}, "b.$[]": {"or": 16}}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 10, 11], "b": [17, 18, 19]}],
        msg="Should apply a bitwise or to the filtered elements and to every element",
    ),
    PositionalFilteredUpdateOperatorsCase(
        "all_positional_then_filtered_in_array_of_arrays",
        docs=[{"_id": 1, "xs": [[1, 2], [3, 4]]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[].$[j]": 0}},
                    "arrayFilters": [{"j": {"$gt": 1}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [[1, 0], [0, 0]]}],
        msg="Should apply an all-element position followed by a filtered position",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_positional_filtered_update_operators(collection, test):
    """Each update operator applies through filtered and all-element positions."""
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=test.props,
        transform=test.post,
    )
