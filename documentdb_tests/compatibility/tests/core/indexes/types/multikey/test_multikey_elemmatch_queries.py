"""Tests for $elemMatch queries served by a multikey index.

Covers compound and dotted-path multikey indexes with $elemMatch over
scalars, nested arrays, documents and $or, each run through the hinted
index.
"""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

COMPOUND_DOCS = (
    {"_id": 0, "g": 0, "h": 0, "items": [{"p": 0, "q": 0}]},
    {"_id": 1, "g": 1, "h": 1, "items": [{"p": 1, "q": 1}]},
    {"_id": 2, "g": 2, "h": 2, "items": [{"p": 2, "q": 2}]},
    {"_id": 3, "g": 3, "h": 3, "items": [{"p": 3, "q": 3}]},
    {"_id": 4, "g": 4, "h": 0, "items": [{"p": 4, "q": 4}]},
    {"_id": 5, "g": 5, "h": 1, "items": [{"p": 5, "q": 5}]},
    {"_id": 6, "g": 6, "h": 2, "items": [{"p": 0, "q": 0}]},
    {"_id": 7, "g": 7, "h": 3, "items": [{"p": 1, "q": 1}]},
    {"_id": 8, "g": 0, "h": 0, "items": [{"p": 2, "q": 2}]},
    {"_id": 9, "g": 1, "h": 1, "items": [{"p": 3, "q": 3}]},
    {"_id": 10, "g": 2, "h": 2, "items": [{"p": 4, "q": 4}]},
    {"_id": 11, "g": 3, "h": 3, "items": [{"p": 5, "q": 5}]},
    {"_id": 12, "g": 4, "h": 0, "items": [{"p": 0, "q": 0}]},
    {"_id": 13, "g": 5, "h": 1, "items": [{"p": 1, "q": 1}]},
    {"_id": 14, "g": 6, "h": 2, "items": [{"p": 2, "q": 2}]},
    {"_id": 15, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
    {"_id": 16, "g": 0, "h": 0, "items": [{"p": 4, "q": 4}]},
    {"_id": 17, "g": 1, "h": 1, "items": [{"p": 5, "q": 5}]},
    {"_id": 18, "g": 2, "h": 2, "items": [{"p": 0, "q": 0}]},
    {"_id": 19, "g": 3, "h": 3, "items": [{"p": 1, "q": 1}]},
    {"_id": 20, "g": 4, "h": 0, "items": [{"p": 2, "q": 2}]},
    {"_id": 21, "g": 5, "h": 1, "items": [{"p": 3, "q": 3}]},
    {"_id": 22, "g": 6, "h": 2, "items": [{"p": 4, "q": 4}]},
    {"_id": 23, "g": 7, "h": 3, "items": [{"p": 5, "q": 5}]},
    {"_id": 24, "g": 0, "h": 0, "items": [{"p": 0, "q": 0}]},
    {"_id": 25, "g": 1, "h": 1, "items": [{"p": 1, "q": 1}]},
    {"_id": 26, "g": 2, "h": 2, "items": [{"p": 2, "q": 2}]},
    {"_id": 27, "g": 3, "h": 3, "items": [{"p": 3, "q": 3}]},
    {"_id": 28, "g": 4, "h": 0, "items": [{"p": 4, "q": 4}]},
    {"_id": 29, "g": 5, "h": 1, "items": [{"p": 5, "q": 5}]},
    {"_id": 30, "g": 6, "h": 2, "items": [{"p": 0, "q": 0}]},
    {"_id": 31, "g": 7, "h": 3, "items": [{"p": 1, "q": 1}]},
    {"_id": 32, "g": 0, "h": 0, "items": [{"p": 2, "q": 2}]},
    {"_id": 33, "g": 1, "h": 1, "items": [{"p": 3, "q": 3}]},
    {"_id": 34, "g": 2, "h": 2, "items": [{"p": 4, "q": 4}]},
    {"_id": 35, "g": 3, "h": 3, "items": [{"p": 5, "q": 5}]},
    {"_id": 36, "g": 4, "h": 0, "items": [{"p": 0, "q": 0}]},
    {"_id": 37, "g": 5, "h": 1, "items": [{"p": 1, "q": 1}]},
    {"_id": 38, "g": 6, "h": 2, "items": [{"p": 2, "q": 2}]},
    {"_id": 39, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
    {"_id": 40, "g": 0, "h": 0, "items": [{"p": 4, "q": 4}]},
    {"_id": 41, "g": 1, "h": 1, "items": [{"p": 5, "q": 5}]},
    {"_id": 42, "g": 2, "h": 2, "items": [{"p": 0, "q": 0}]},
    {"_id": 43, "g": 3, "h": 3, "items": [{"p": 1, "q": 1}]},
    {"_id": 44, "g": 4, "h": 0, "items": [{"p": 2, "q": 2}]},
    {"_id": 45, "g": 5, "h": 1, "items": [{"p": 3, "q": 3}]},
    {"_id": 46, "g": 6, "h": 2, "items": [{"p": 4, "q": 4}]},
    {"_id": 47, "g": 7, "h": 3, "items": [{"p": 5, "q": 5}]},
)

ELEMENT_DOCS = (
    {"_id": 1, "v": 7},
    {"_id": 2, "v": [{}]},
    {"_id": 3, "v": [9, None]},
    {"_id": 4, "v": [{"type": "Point", "coordinates": [2, 2]}]},
    {"_id": 5, "v": ["kiwi", "apple"]},
)

# Property [Multikey ElemMatch On Compound Index]
MULTIKEY_ELEMMATCH_ON_COMPOUND_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="compound_eq_on_second_key",
        indexes=({"key": {"items.p": 1, "g": 1}, "name": "mk_index"},),
        doc=COMPOUND_DOCS,
        filter={"g": 7, "items.p": {"$gte": 0}},
        hint="mk_index",
        expected=[
            {"_id": 7, "g": 7, "h": 3, "items": [{"p": 1, "q": 1}]},
            {"_id": 15, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
            {"_id": 23, "g": 7, "h": 3, "items": [{"p": 5, "q": 5}]},
            {"_id": 31, "g": 7, "h": 3, "items": [{"p": 1, "q": 1}]},
            {"_id": 39, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
            {"_id": 47, "g": 7, "h": 3, "items": [{"p": 5, "q": 5}]},
        ],
        msg="Should match the equality on the second key of an index that leads on an array path",
    ),
    IndexQueryTestCase(
        id="compound_eq_in_and_elemmatch",
        indexes=({"key": {"items.p": 1, "g": 1}, "name": "mk_index"},),
        doc=COMPOUND_DOCS,
        filter={"g": 7, "h": {"$in": [0, 3]}, "items": {"$elemMatch": {"p": 3, "q": 3}}},
        hint="mk_index",
        expected=[
            {"_id": 15, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
            {"_id": 39, "g": 7, "h": 3, "items": [{"p": 3, "q": 3}]},
        ],
        msg="Should need one element to satisfy both $elemMatch fields plus the scalar predicates",
    ),
]

# Property [Multikey ElemMatch Element Operators]
MULTIKEY_ELEMMATCH_ELEMENT_OPERATORS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="elemmatch_exists_true",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$exists": True}}},
        hint="mk_index",
        expected=[
            {"_id": 2, "v": [{}]},
            {"_id": 3, "v": [9, None]},
            {"_id": 4, "v": [{"type": "Point", "coordinates": [2, 2]}]},
            {"_id": 5, "v": ["kiwi", "apple"]},
        ],
        msg="Should match every document whose array has an element",
    ),
    IndexQueryTestCase(
        id="elemmatch_exists_false",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$exists": False}}},
        hint="mk_index",
        expected=[],
        msg="Should match no document since every array element exists",
    ),
    IndexQueryTestCase(
        id="elemmatch_not_exists_false",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$not": {"$exists": False}}}},
        hint="mk_index",
        expected=[
            {"_id": 2, "v": [{}]},
            {"_id": 3, "v": [9, None]},
            {"_id": 4, "v": [{"type": "Point", "coordinates": [2, 2]}]},
            {"_id": 5, "v": ["kiwi", "apple"]},
        ],
        msg="Should match the same documents as $exists true",
    ),
    IndexQueryTestCase(
        id="elemmatch_gt_and_not_exists_false",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$gt": 3, "$not": {"$exists": False}}}},
        hint="mk_index",
        expected=[{"_id": 3, "v": [9, None]}],
        msg="Should match only arrays with an element greater than the bound",
    ),
    IndexQueryTestCase(
        id="elemmatch_in_null",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$in": [None]}}},
        hint="mk_index",
        expected=[{"_id": 3, "v": [9, None]}],
        msg="Should match the array that holds a null element",
    ),
    IndexQueryTestCase(
        id="elemmatch_eq_null",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$eq": None}}},
        hint="mk_index",
        expected=[{"_id": 3, "v": [9, None]}],
        msg="Should match the array that holds a null element",
    ),
    IndexQueryTestCase(
        id="elemmatch_not_in_regex",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={"v": {"$elemMatch": {"$not": {"$in": [Regex("^k")]}}}},
        hint="mk_index",
        expected=[
            {"_id": 2, "v": [{}]},
            {"_id": 3, "v": [9, None]},
            {"_id": 4, "v": [{"type": "Point", "coordinates": [2, 2]}]},
            {"_id": 5, "v": ["kiwi", "apple"]},
        ],
        msg="Should match arrays with an element that is not a string matching the pattern",
    ),
    IndexQueryTestCase(
        id="elemmatch_geowithin_element",
        indexes=({"key": {"v": 1}, "name": "mk_index", "sparse": True},),
        doc=ELEMENT_DOCS,
        filter={
            "v": {
                "$elemMatch": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[1, 1], [1, 3], [3, 3], [3, 1], [1, 1]]],
                        }
                    }
                }
            }
        },
        hint="mk_index",
        expected=[{"_id": 4, "v": [{"type": "Point", "coordinates": [2, 2]}]}],
        msg="Should match the array whose point element lies in the polygon",
    ),
]

# Property [Multikey ElemMatch Or]
MULTIKEY_ELEMMATCH_OR_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="elemmatch_or_inside",
        indexes=({"key": {"k": 1, "rows.m": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "k": 1, "rows": [{"m": 10}]},
            {"_id": 1, "k": 2, "rows": [{"m": 11}]},
            {"_id": 2, "k": 1, "rows": [{"m": 12}]},
            {"_id": 3, "k": 2, "rows": [{"m": 13}]},
            {"_id": 4, "k": 1, "rows": [{"m": 10}]},
            {"_id": 5, "k": 2, "rows": [{"m": 11}]},
            {"_id": 6, "k": 1, "rows": [{"m": 12}]},
            {"_id": 7, "k": 2, "rows": [{"m": 13}]},
        ),
        filter={"k": 1, "rows": {"$elemMatch": {"$or": [{"m": 10}, {"m": 11}]}}},
        hint="mk_index",
        expected=[{"_id": 0, "k": 1, "rows": [{"m": 10}]}, {"_id": 4, "k": 1, "rows": [{"m": 10}]}],
        msg="Should match documents where an element satisfies one $or branch",
    ),
    IndexQueryTestCase(
        id="or_around_elemmatch_or",
        indexes=({"key": {"k": 1, "rows.m": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "k": 1, "rows": [{"m": 10}]},
            {"_id": 1, "k": 2, "rows": [{"m": 11}]},
            {"_id": 2, "k": 1, "rows": [{"m": 12}]},
            {"_id": 3, "k": 2, "rows": [{"m": 13}]},
            {"_id": 4, "k": 1, "rows": [{"m": 10}]},
            {"_id": 5, "k": 2, "rows": [{"m": 11}]},
            {"_id": 6, "k": 1, "rows": [{"m": 12}]},
            {"_id": 7, "k": 2, "rows": [{"m": 13}]},
        ),
        filter={
            "k": 1,
            "$or": [{"k": 2}, {"rows": {"$elemMatch": {"$or": [{"m": 10}, {"m": 11}]}}}],
        },
        hint="mk_index",
        expected=[{"_id": 0, "k": 1, "rows": [{"m": 10}]}, {"_id": 4, "k": 1, "rows": [{"m": 10}]}],
        msg="Should match documents through the $elemMatch branch of a top-level $or",
    ),
    IndexQueryTestCase(
        id="nested_elemmatch_with_or",
        indexes=({"key": {"rows.u": 1, "rows.sub.z": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "k": 3, "rows": [{"sub": [{"z": 20}], "w": 30}]},
            {"_id": 1, "k": 4, "rows": [{"sub": [{"z": 20}], "u": 31}]},
            {"_id": 2, "k": 3, "rows": [{"sub": [{"z": 21}], "u": 30}]},
            {"_id": 3, "k": 4, "rows": [{"sub": [{"z": 21}], "w": 31}]},
            {"_id": 4, "k": 3, "rows": [{"sub": [{"z": 20}], "u": 30}]},
            {"_id": 5, "k": 4, "rows": [{"sub": [{"z": 20}], "u": 31}]},
            {"_id": 6, "k": 3, "rows": [{"sub": [{"z": 21}], "w": 30}]},
            {"_id": 7, "k": 4, "rows": [{"sub": [{"z": 21}], "u": 31}]},
            {"_id": 8, "k": 3, "rows": [{"sub": [{"z": 20}], "u": 30}]},
            {"_id": 9, "k": 4, "rows": [{"sub": [{"z": 20}], "w": 31}]},
        ),
        filter={
            "k": 3,
            "rows": {
                "$elemMatch": {"sub": {"$elemMatch": {"z": 20}}, "$or": [{"u": 30}, {"w": 31}]}
            },
        },
        hint="mk_index",
        expected=[
            {"_id": 4, "k": 3, "rows": [{"sub": [{"z": 20}], "u": 30}]},
            {"_id": 8, "k": 3, "rows": [{"sub": [{"z": 20}], "u": 30}]},
        ],
        msg="Should require the nested $elemMatch and one $or branch in the same element",
    ),
    IndexQueryTestCase(
        id="elemmatch_or_two_field_branches",
        indexes=({"key": {"pairs.s": 1, "pairs.t": 1, "r": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "pairs": [{"s": 0, "t": 40}], "r": 0},
            {"_id": 1, "pairs": [{"s": 1, "t": 40}], "r": 1},
            {"_id": 2, "pairs": [{"s": 2, "t": 40}], "r": 2},
            {"_id": 3, "pairs": [{"s": 0, "t": 41}], "r": 3},
            {"_id": 4, "pairs": [{"s": 1, "t": 41}], "r": 4},
            {"_id": 5, "pairs": [{"s": 2, "t": 41}], "r": 0},
            {"_id": 6, "pairs": [{"s": 0, "t": 40}], "r": 1},
            {"_id": 7, "pairs": [{"s": 1, "t": 40}], "r": 2},
            {"_id": 8, "pairs": [{"s": 2, "t": 40}], "r": 3},
            {"_id": 9, "pairs": [{"s": 0, "t": 41}], "r": 4},
            {"_id": 10, "pairs": [{"s": 1, "t": 41}], "r": 0},
            {"_id": 11, "pairs": [{"s": 2, "t": 41}], "r": 1},
        ),
        filter={"pairs": {"$elemMatch": {"$or": [{"s": 1, "t": 40}, {"s": 1, "t": 41}]}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "pairs": [{"s": 1, "t": 40}], "r": 1},
            {"_id": 4, "pairs": [{"s": 1, "t": 41}], "r": 4},
            {"_id": 7, "pairs": [{"s": 1, "t": 40}], "r": 2},
            {"_id": 10, "pairs": [{"s": 1, "t": 41}], "r": 0},
        ],
        msg="Should match elements that satisfy either two-field branch",
    ),
    IndexQueryTestCase(
        id="elemmatch_or_with_equality",
        indexes=({"key": {"z": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "z": [31, 34]},
            {"_id": 2, "z": [26, 37, 50]},
            {"_id": 3, "z": [31]},
            {"_id": 4, "z": [None, [], "kiwi"]},
        ),
        filter={"$or": [{"z": {"$elemMatch": {"$gt": 30, "$lt": 35}}}, {"z": 50}]},
        hint="mk_index",
        expected=[{"_id": 1, "z": [31, 34]}, {"_id": 2, "z": [26, 37, 50]}, {"_id": 3, "z": [31]}],
        msg="Should match either the $elemMatch range or the equality",
    ),
    IndexQueryTestCase(
        id="elemmatch_and_with_equality",
        indexes=({"key": {"z": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "z": [31, 34]},
            {"_id": 2, "z": [26, 37, 50]},
            {"_id": 3, "z": [31]},
            {"_id": 4, "z": [None, [], "kiwi"]},
        ),
        filter={"$and": [{"z": {"$elemMatch": {"$gt": 30, "$lt": 35}}}, {"z": 34}]},
        hint="mk_index",
        expected=[{"_id": 1, "z": [31, 34]}],
        msg="Should require the $elemMatch range and the equality",
    ),
    IndexQueryTestCase(
        id="elemmatch_mod_in_or",
        indexes=({"key": {"z": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "z": [31, 34]},
            {"_id": 2, "z": [26, 37, 50]},
            {"_id": 3, "z": [31]},
            {"_id": 4, "z": [None, [], "kiwi"]},
        ),
        filter={"$or": [{"z": {"$elemMatch": {"$gt": 30, "$mod": [30, 1]}}}, {"z": 50}]},
        hint="mk_index",
        expected=[{"_id": 1, "z": [31, 34]}, {"_id": 2, "z": [26, 37, 50]}, {"_id": 3, "z": [31]}],
        msg="Should match an element above the bound with the given remainder, or the equality",
    ),
    IndexQueryTestCase(
        id="elemmatch_in_null_empty_or",
        indexes=({"key": {"z": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "z": [31, 34]},
            {"_id": 2, "z": [26, 37, 50]},
            {"_id": 3, "z": [31]},
            {"_id": 4, "z": [None, [], "kiwi"]},
        ),
        filter={
            "$or": [
                {"z": {"$elemMatch": {"$in": [37]}}},
                {"z": {"$elemMatch": {"$in": [[], None]}}},
            ]
        },
        hint="mk_index",
        expected=[{"_id": 2, "z": [26, 37, 50]}, {"_id": 4, "z": [None, [], "kiwi"]}],
        msg="Should match either $elemMatch $in branch",
    ),
]

# Property [Multikey ElemMatch Scalars]
MULTIKEY_ELEMMATCH_SCALARS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="scalar_elemmatch_gt",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$gt": 14}}},
        hint="mk_index",
        expected=[{"_id": 1, "n": [12, 18]}, {"_id": 2, "n": [15]}, {"_id": 3, "n": [16]}],
        msg="Should match arrays with an element above the bound",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_range_one_element",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$gt": 14, "$lt": 16}}},
        hint="mk_index",
        expected=[{"_id": 2, "n": [15]}],
        msg="Should require one element inside both bounds",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_range_single_value",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$gte": 15, "$lte": 15}}},
        hint="mk_index",
        expected=[{"_id": 2, "n": [15]}],
        msg="Should match the element equal to both inclusive bounds",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_with_not_gte",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$gt": 14, "$not": {"$gte": 16}}}},
        hint="mk_index",
        expected=[{"_id": 2, "n": [15]}],
        msg="Should match an element above the lower bound and below the negated bound",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_with_not_ne",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$gt": 14, "$not": {"$ne": 16}}}},
        hint="mk_index",
        expected=[{"_id": 3, "n": [16]}],
        msg="Should match the element equal to the negated $ne value",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_in_and_gt",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$in": [14, 16], "$gt": 15}}},
        hint="mk_index",
        expected=[{"_id": 3, "n": [16]}],
        msg="Should match an element in the list and above the bound",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_regex",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"n": {"$elemMatch": {"$regex": "^m"}}},
        hint="mk_index",
        expected=[{"_id": 4, "n": ["melon"]}],
        msg="Should match the string element that matches the pattern",
    ),
    IndexQueryTestCase(
        id="scalar_elemmatch_and_outer_predicate",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"$and": [{"n": {"$elemMatch": {"$gt": 14}}}, {"n": {"$lt": 16}}]},
        hint="mk_index",
        expected=[{"_id": 1, "n": [12, 18]}, {"_id": 2, "n": [15]}],
        msg="Should let each condition match a different element",
    ),
    IndexQueryTestCase(
        id="scalar_two_elemmatch_same_field",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": [12, 18]},
            {"_id": 2, "n": [15]},
            {"_id": 3, "n": [16]},
            {"_id": 4, "n": ["melon"]},
            {"_id": 5, "n": [14]},
        ),
        filter={"$and": [{"n": {"$elemMatch": {"$gt": 14}}}, {"n": {"$elemMatch": {"$lt": 16}}}]},
        hint="mk_index",
        expected=[{"_id": 1, "n": [12, 18]}, {"_id": 2, "n": [15]}],
        msg="Should let each $elemMatch match a different element",
    ),
    IndexQueryTestCase(
        id="scalar_field_elemmatch_range_no_match",
        indexes=({"key": {"n": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "n": 21},
            {"_id": 2, "n": 24},
            {"_id": 3, "n": 27},
        ),
        filter={"n": {"$elemMatch": {"$gt": 20, "$lt": 25}}},
        hint="mk_index",
        expected=[],
        msg="Should match no document when the indexed field holds scalars",
    ),
]

# Property [Multikey ElemMatch Nested Arrays]
MULTIKEY_ELEMMATCH_NESTED_ARRAYS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="nested_array_elemmatch_in",
        indexes=({"key": {"w.e": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "w": [[17]]},
            {"_id": 2, "w": [[{"e": 4}]]},
            {"_id": 3, "w": [[{"e": [3, 6]}]]},
            {"_id": 4, "w": [{"e": [4]}]},
            {"_id": 5, "w": [{"e": [5]}]},
            {"_id": 6, "w": [{"e": [7]}]},
        ),
        filter={"w": {"$elemMatch": {"$elemMatch": {"$in": [17]}}}},
        hint="mk_index",
        expected=[{"_id": 1, "w": [[17]]}],
        msg="Should match the inner array holding the listed value",
    ),
    IndexQueryTestCase(
        id="nested_array_elemmatch_field_range",
        indexes=({"key": {"w.e": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "w": [[17]]},
            {"_id": 2, "w": [[{"e": 4}]]},
            {"_id": 3, "w": [[{"e": [3, 6]}]]},
            {"_id": 4, "w": [{"e": [4]}]},
            {"_id": 5, "w": [{"e": [5]}]},
            {"_id": 6, "w": [{"e": [7]}]},
        ),
        filter={"w": {"$elemMatch": {"$elemMatch": {"e": {"$gte": 4, "$lte": 4}}}}},
        hint="mk_index",
        expected=[{"_id": 2, "w": [[{"e": 4}]]}, {"_id": 3, "w": [[{"e": [3, 6]}]]}],
        msg="Should match inner documents whose field, scalar or array, meets the range",
    ),
    IndexQueryTestCase(
        id="field_elemmatch_range_inside_elemmatch",
        indexes=({"key": {"w.e": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "w": [[17]]},
            {"_id": 2, "w": [[{"e": 4}]]},
            {"_id": 3, "w": [[{"e": [3, 6]}]]},
            {"_id": 4, "w": [{"e": [4]}]},
            {"_id": 5, "w": [{"e": [5]}]},
            {"_id": 6, "w": [{"e": [7]}]},
        ),
        filter={"w": {"$elemMatch": {"e": {"$elemMatch": {"$gte": 4, "$lte": 6}}}}},
        hint="mk_index",
        expected=[{"_id": 4, "w": [{"e": [4]}]}, {"_id": 5, "w": [{"e": [5]}]}],
        msg="Should require one element of the inner array inside the range",
    ),
    IndexQueryTestCase(
        id="field_elemmatch_with_outer_in",
        indexes=({"key": {"w.e": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "w": [[17]]},
            {"_id": 2, "w": [[{"e": 4}]]},
            {"_id": 3, "w": [[{"e": [3, 6]}]]},
            {"_id": 4, "w": [{"e": [4]}]},
            {"_id": 5, "w": [{"e": [5]}]},
            {"_id": 6, "w": [{"e": [7]}]},
        ),
        filter={
            "w": {"$elemMatch": {"e": {"$elemMatch": {"$gte": 4, "$lte": 6}}}},
            "w.e": {"$in": [5, 9]},
        },
        hint="mk_index",
        expected=[{"_id": 5, "w": [{"e": [5]}]}],
        msg="Should apply the outer $in on the dotted path as well",
    ),
    IndexQueryTestCase(
        id="field_elemmatch_in_and_field_in",
        indexes=({"key": {"w.e": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "w": [[17]]},
            {"_id": 2, "w": [[{"e": 4}]]},
            {"_id": 3, "w": [[{"e": [3, 6]}]]},
            {"_id": 4, "w": [{"e": [4]}]},
            {"_id": 5, "w": [{"e": [5]}]},
            {"_id": 6, "w": [{"e": [7]}]},
        ),
        filter={"w": {"$elemMatch": {"e": {"$elemMatch": {"$in": [4, 5]}, "$in": [5, 7]}}}},
        hint="mk_index",
        expected=[{"_id": 5, "w": [{"e": [5]}]}],
        msg="Should require both the inner $elemMatch and the sibling $in",
    ),
    IndexQueryTestCase(
        id="dotted_path_elemmatch_in_scalars",
        indexes=({"key": {"o.l": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "o": {"l": [31, 34, 37]}},
            {"_id": 2, "o": 31},
            {"_id": 3, "o": {"l": [31, [[40], 41], 37]}},
            {"_id": 4, "o": {"l": [None, [[None]], []]}},
        ),
        filter={"o.l": {"$elemMatch": {"$in": [37, 34]}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "o": {"l": [31, 34, 37]}},
            {"_id": 3, "o": {"l": [31, [[40], 41], 37]}},
        ],
        msg="Should match arrays on the dotted path holding a listed value",
    ),
    IndexQueryTestCase(
        id="dotted_path_elemmatch_in_nested_array_operand",
        indexes=({"key": {"o.l": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "o": {"l": [31, 34, 37]}},
            {"_id": 2, "o": 31},
            {"_id": 3, "o": {"l": [31, [[40], 41], 37]}},
            {"_id": 4, "o": {"l": [None, [[None]], []]}},
        ),
        filter={"o.l": {"$elemMatch": {"$in": [[[40], 41]]}}},
        hint="mk_index",
        expected=[{"_id": 3, "o": {"l": [31, [[40], 41], 37]}}],
        msg="Should match the element equal to the nested array operand",
    ),
    IndexQueryTestCase(
        id="dotted_path_elemmatch_in_nested_null_operand",
        indexes=({"key": {"o.l": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "o": {"l": [31, 34, 37]}},
            {"_id": 2, "o": 31},
            {"_id": 3, "o": {"l": [31, [[40], 41], 37]}},
            {"_id": 4, "o": {"l": [None, [[None]], []]}},
        ),
        filter={"o.l": {"$elemMatch": {"$in": [[[None]]]}}},
        hint="mk_index",
        expected=[{"_id": 4, "o": {"l": [None, [[None]], []]}}],
        msg="Should match the element equal to the nested null operand",
    ),
    IndexQueryTestCase(
        id="elemmatch_on_document_field_range",
        indexes=({"key": {"o.l": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "o": {"l": [31, 34, 37]}},
            {"_id": 2, "o": 31},
            {"_id": 3, "o": {"l": [31, [[40], 41], 37]}},
            {"_id": 4, "o": {"l": [None, [[None]], []]}},
        ),
        filter={"o": {"$elemMatch": {"$gt": 30, "$lt": 35}}},
        hint="mk_index",
        expected=[],
        msg="Should match no document when the field holds a document or a scalar",
    ),
    IndexQueryTestCase(
        id="array_elemmatch_in_null_and_empty",
        indexes=({"key": {"x": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "x": [31, 34, 37]},
            {"_id": 2, "x": [None, 37, []]},
            {"_id": 3, "x": [[[]]]},
            {"_id": 4, "x": [[[None, 37]]]},
            {"_id": 5, "x": [26, 37, 38, [31]]},
        ),
        filter={"x": {"$elemMatch": {"$in": [None, []]}}},
        hint="mk_index",
        expected=[{"_id": 2, "x": [None, 37, []]}],
        msg="Should match the array holding null or an empty array element",
    ),
    IndexQueryTestCase(
        id="array_elemmatch_in_empty_array_operand",
        indexes=({"key": {"x": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "x": [31, 34, 37]},
            {"_id": 2, "x": [None, 37, []]},
            {"_id": 3, "x": [[[]]]},
            {"_id": 4, "x": [[[None, 37]]]},
            {"_id": 5, "x": [26, 37, 38, [31]]},
        ),
        filter={"x": {"$elemMatch": {"$in": [[]]}}},
        hint="mk_index",
        expected=[{"_id": 2, "x": [None, 37, []]}],
        msg="Should match the array holding an empty array element",
    ),
    IndexQueryTestCase(
        id="array_elemmatch_in_nested_operand",
        indexes=({"key": {"x": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "x": [31, 34, 37]},
            {"_id": 2, "x": [None, 37, []]},
            {"_id": 3, "x": [[[]]]},
            {"_id": 4, "x": [[[None, 37]]]},
            {"_id": 5, "x": [26, 37, 38, [31]]},
        ),
        filter={"x": {"$elemMatch": {"$in": [[[None, 37]]]}}},
        hint="mk_index",
        expected=[{"_id": 4, "x": [[[None, 37]]]}],
        msg="Should match the element equal to the nested operand",
    ),
    IndexQueryTestCase(
        id="array_elemmatch_range_skips_nested_array",
        indexes=({"key": {"x": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "x": [31, 34, 37]},
            {"_id": 2, "x": [None, 37, []]},
            {"_id": 3, "x": [[[]]]},
            {"_id": 4, "x": [[[None, 37]]]},
            {"_id": 5, "x": [26, 37, 38, [31]]},
        ),
        filter={"x": {"$elemMatch": {"$gt": 30, "$lt": 35}}},
        hint="mk_index",
        expected=[{"_id": 1, "x": [31, 34, 37]}],
        msg="Should not match a value inside a nested array element",
    ),
    IndexQueryTestCase(
        id="dotted_elemmatch_range_array_of_mixed",
        indexes=({"key": {"y.f": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "y": [31, 34, {"f": [31, 34]}]},
            {"_id": 2, "y": [26, 37]},
            {"_id": 3, "y": [{"f": 31}, {"f": 37}]},
            {"_id": 4, "y": [{"f": [31]}, {"f": [34, 37]}]},
        ),
        filter={"y.f": {"$elemMatch": {"$gt": 30, "$lt": 35}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "y": [31, 34, {"f": [31, 34]}]},
            {"_id": 4, "y": [{"f": [31]}, {"f": [34, 37]}]},
        ],
        msg="Should match arrays reached through the dotted path with an element in the range",
    ),
    IndexQueryTestCase(
        id="outer_elemmatch_range_array_of_mixed",
        indexes=({"key": {"y.f": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "y": [31, 34, {"f": [31, 34]}]},
            {"_id": 2, "y": [26, 37]},
            {"_id": 3, "y": [{"f": 31}, {"f": 37}]},
            {"_id": 4, "y": [{"f": [31]}, {"f": [34, 37]}]},
        ),
        filter={"y": {"$elemMatch": {"$gt": 30, "$lt": 35}}},
        hint="mk_index",
        expected=[{"_id": 1, "y": [31, 34, {"f": [31, 34]}]}],
        msg="Should match only scalar elements of the outer array in the range",
    ),
]

# Property [Multikey ElemMatch Two Fields]
MULTIKEY_ELEMMATCH_TWO_FIELDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="two_field_elemmatch_eq_and_range",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": "ink", "qty": {"$gte": 9}}}},
        hint="mk_index",
        expected=[{"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]}],
        msg="Should require both fields in the same element",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_in_both",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": {"$in": ["pen", "ink"]}, "qty": {"$in": [3, 6]}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
        ],
        msg="Should match elements with both fields in their lists",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_in_null_and_array_operand",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={
            "lines": {"$elemMatch": {"sku": {"$in": [None, []]}, "qty": {"$in": [9, [11, 12]]}}}
        },
        hint="mk_index",
        expected=[
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
        ],
        msg="Should match null or missing with an array operand member",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_array_equality",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": {"$in": [None, []]}, "qty": {"$eq": [11, 12]}}}},
        hint="mk_index",
        expected=[
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
        ],
        msg="Should match the field equal to the whole array",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_both_null",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": None, "qty": None}}},
        hint="mk_index",
        expected=[
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ],
        msg="Should match elements where both fields are null or missing",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_in_null_both",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": {"$in": [None]}, "qty": {"$in": [None]}}}},
        hint="mk_index",
        expected=[
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ],
        msg="Should match the same elements as both fields null",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_regex_and_mod",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": Regex("^p"), "qty": {"$mod": [3, 0]}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
        ],
        msg="Should match the pattern and the remainder in one element",
    ),
    IndexQueryTestCase(
        id="elemmatch_and_dotted_equality",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"$and": [{"lines": {"$elemMatch": {"sku": "ink"}}}, {"lines.sku": "cap"}]},
        hint="mk_index",
        expected=[],
        msg="Should require the $elemMatch and the dotted equality",
    ),
    IndexQueryTestCase(
        id="elemmatch_or_dotted_range",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={
            "$or": [
                {"lines": {"$elemMatch": {"sku": "ink", "qty": {"$gte": 9}}}},
                {"lines.qty": {"$lte": 3}},
            ]
        },
        hint="mk_index",
        expected=[
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
        ],
        msg="Should match the $elemMatch or the dotted range",
    ),
    IndexQueryTestCase(
        id="two_elemmatch_and_on_same_array",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={
            "$and": [
                {"lines": {"$elemMatch": {"sku": "pen", "qty": {"$gte": 9}}}},
                {"lines": {"$elemMatch": {"sku": "ink", "qty": 3}}},
            ]
        },
        hint="mk_index",
        expected=[{"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]}],
        msg="Should let each $elemMatch match its own element",
    ),
    IndexQueryTestCase(
        id="two_elemmatch_or_on_same_array",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={
            "$or": [
                {"lines": {"$elemMatch": {"sku": "ink", "qty": {"$gte": 9}}}},
                {"lines": {"$elemMatch": {"sku": "cap", "qty": {"$lte": 9}}}},
            ]
        },
        hint="mk_index",
        expected=[
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
        ],
        msg="Should match either $elemMatch",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_array_value_and_array_bound",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": ["ink"], "qty": {"$gte": [9]}}}},
        hint="mk_index",
        expected=[],
        msg="Should match no element when a scalar field is compared with arrays",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_in_with_array_members",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": None, "qty": {"$in": [9, [11, 12], [[None]]]}}}},
        hint="mk_index",
        expected=[
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
        ],
        msg="Should match null fields with an $in holding scalars and arrays",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_inner_array_range",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": [31, 34, 37]}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": [26, 37, 38]}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "ink", "qty": [26, 38]}, {"sku": "ink", "qty": 33}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": "pen", "qty": {"$gt": 30, "$lt": 35}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "lines": [{"sku": "pen", "qty": [31, 34, 37]}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": [26, 37, 38]}, {"sku": "ink", "qty": 6}]},
        ],
        msg="Should let elements of the inner array satisfy the range together",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_inner_array_in_and_gt",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": [31, 34, 37]}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": [26, 37, 38]}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "ink", "qty": [26, 38]}, {"sku": "ink", "qty": 33}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": "ink", "qty": {"$in": [38, 33], "$gt": 5}}}},
        hint="mk_index",
        expected=[
            {"_id": 3, "lines": [{"sku": "ink", "qty": [26, 38]}, {"sku": "ink", "qty": 33}]}
        ],
        msg="Should match the element whose value is listed and above the bound",
    ),
    IndexQueryTestCase(
        id="two_field_elemmatch_hint_by_key_pattern",
        indexes=({"key": {"lines.sku": 1, "lines.qty": 1}, "name": "sku_qty"},),
        doc=(
            {"_id": 1, "lines": [{"sku": "pen", "qty": 12}, {"sku": "ink", "qty": 3}]},
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
            {"_id": 4, "lines": [{"sku": "pen", "qty": 6}, {"sku": "cap", "qty": 9}]},
            {"_id": 5, "lines": [{"sku": None, "qty": [11, 12]}, {"sku": "cap", "qty": 9}]},
            {"_id": 6, "lines": [{"sku": None, "qty": None}, {"sku": None, "qty": [11, 12]}]},
            {"_id": 7, "lines": [{"x": "pen", "y": 6}]},
        ),
        filter={"lines": {"$elemMatch": {"sku": "ink", "qty": {"$gte": 6}}}},
        hint={"lines.sku": 1, "lines.qty": 1},
        expected=[
            {"_id": 2, "lines": [{"sku": "pen", "qty": 9}, {"sku": "ink", "qty": 6}]},
            {"_id": 3, "lines": [{"sku": "pen", "qty": 6}, {"sku": "ink", "qty": 9}]},
        ],
        msg="Should give the same documents with the index hinted by key pattern",
    ),
]

# Property [Multikey ElemMatch Dotted Paths]
MULTIKEY_ELEMMATCH_DOTTED_PATHS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="nested_elemmatch_two_level_compound",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={
            "boxes": {"$elemMatch": {"slot": {"$elemMatch": {"tag": "red", "w": {"$gte": 9}}}}}
        },
        hint="mk_index",
        expected=[{"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]}],
        msg="Should require both fields in one inner element",
    ),
    IndexQueryTestCase(
        id="dotted_outer_elemmatch_doc_or_array",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={"boxes.slot": {"$elemMatch": {"tag": "blue", "w": {"$gt": 9}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
        ],
        msg="Should match the dotted array whether its parent is a document or an array",
    ),
    IndexQueryTestCase(
        id="dotted_outer_elemmatch_in_null_nested",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={
            "boxes.slot": {"$elemMatch": {"tag": {"$in": [None, []]}, "w": {"$in": [[[None]]]}}}
        },
        hint="mk_index",
        expected=[{"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]}],
        msg="Should match the element with null and the nested null array",
    ),
    IndexQueryTestCase(
        id="elemmatch_dotted_inner_paths",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={"boxes": {"$elemMatch": {"slot.tag": "blue", "slot.w": {"$gt": 9}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]}
        ],
        msg="Should match dotted inner paths across the inner array",
    ),
    IndexQueryTestCase(
        id="elemmatch_dotted_inner_paths_nin",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={
            "boxes": {"$elemMatch": {"slot.tag": {"$nin": ["red"]}, "slot.w": {"$in": [10, 8]}}}
        },
        hint="mk_index",
        expected=[{"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]}],
        msg="Should apply $nin and $in to the dotted inner paths",
    ),
    IndexQueryTestCase(
        id="elemmatch_positional_inner_path",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={"boxes": {"$elemMatch": {"slot.1.tag": "blue", "slot.1.w": {"$gt": 9}}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]}
        ],
        msg="Should match the positional inner path",
    ),
    IndexQueryTestCase(
        id="elemmatch_positional_inner_path_null",
        indexes=({"key": {"boxes.slot.tag": 1, "boxes.slot.w": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 2, "boxes": {"slot": [{"tag": "blue", "w": 10}, {"tag": "green", "w": 3}]}},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ),
        filter={"boxes": {"$elemMatch": {"slot.1.tag": None, "slot.1.w": None}}},
        hint="mk_index",
        expected=[
            {"_id": 1, "boxes": [{"slot": [{"tag": "red", "w": 2}, {"tag": "blue", "w": 11}]}]},
            {"_id": 3, "boxes": [{"slot": {"tag": "blue", "w": 8}}]},
            {"_id": 4, "boxes": [{"slot": [{"tag": "red", "w": 9}]}]},
            {"_id": 5, "boxes": [{"slot": ["green"], "tag": 1}, {"slot": "blue", "tag": 2}]},
            {"_id": 6, "boxes": [{"slot": [{"tag": None, "w": [[None]]}]}]},
        ],
        msg="Should match elements where the positional paths are null or missing",
    ),
    IndexQueryTestCase(
        id="deep_dotted_inner_paths_range",
        indexes=({"key": {"lv1.lv2.lv3.val": 1, "lv1.lv2.alt.val": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "lv1": [{"lv2": [{"lv3": {"val": 0}, "alt": {"val": 0}}]}]},
            {"_id": 1, "lv1": [{"lv2": [{"lv3": {"val": 3}, "alt": {"val": 5}}]}]},
            {"_id": 2, "lv1": [{"lv2": [{"lv3": {"val": 6}, "alt": {"val": 10}}]}]},
            {"_id": 3, "lv1": [{"lv2": [{"lv3": {"val": 9}, "alt": {"val": 4}}]}]},
            {"_id": 4, "lv1": [{"lv2": [{"lv3": {"val": 1}, "alt": {"val": 9}}]}]},
            {"_id": 5, "lv1": [{"lv2": [{"lv3": {"val": 4}, "alt": {"val": 3}}]}]},
            {"_id": 6, "lv1": [{"lv2": [{"lv3": {"val": 7}, "alt": {"val": 8}}]}]},
            {"_id": 7, "lv1": [{"lv2": [{"lv3": {"val": 10}, "alt": {"val": 2}}]}]},
            {"_id": 8, "lv1": [{"lv2": [{"lv3": {"val": []}, "alt": {"val": None}}]}]},
        ),
        filter={"lv1": {"$elemMatch": {"lv2.lv3.val": {"$lt": 6}, "lv2.alt.val": {"$gt": 5}}}},
        hint="mk_index",
        expected=[{"_id": 4, "lv1": [{"lv2": [{"lv3": {"val": 1}, "alt": {"val": 9}}]}]}],
        msg="Should match both deep inner paths in one element",
    ),
    IndexQueryTestCase(
        id="deep_dotted_inner_paths_in_null_nested",
        indexes=({"key": {"lv1.lv2.lv3.val": 1, "lv1.lv2.alt.val": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 0, "lv1": [{"lv2": [{"lv3": {"val": 0}, "alt": {"val": 0}}]}]},
            {"_id": 1, "lv1": [{"lv2": [{"lv3": {"val": 3}, "alt": {"val": 5}}]}]},
            {"_id": 2, "lv1": [{"lv2": [{"lv3": {"val": 6}, "alt": {"val": 10}}]}]},
            {"_id": 3, "lv1": [{"lv2": [{"lv3": {"val": 9}, "alt": {"val": 4}}]}]},
            {"_id": 4, "lv1": [{"lv2": [{"lv3": {"val": 1}, "alt": {"val": 9}}]}]},
            {"_id": 5, "lv1": [{"lv2": [{"lv3": {"val": 4}, "alt": {"val": 3}}]}]},
            {"_id": 6, "lv1": [{"lv2": [{"lv3": {"val": 7}, "alt": {"val": 8}}]}]},
            {"_id": 7, "lv1": [{"lv2": [{"lv3": {"val": 10}, "alt": {"val": 2}}]}]},
            {"_id": 8, "lv1": [{"lv2": [{"lv3": {"val": []}, "alt": {"val": None}}]}]},
        ),
        filter={
            "lv1": {
                "$elemMatch": {"lv2.lv3.val": {"$in": [10, []]}, "lv2.alt.val": {"$in": [None]}}
            }
        },
        hint="mk_index",
        expected=[{"_id": 8, "lv1": [{"lv2": [{"lv3": {"val": []}, "alt": {"val": None}}]}]}],
        msg="Should match the empty array and the null deep values",
    ),
    IndexQueryTestCase(
        id="elemmatch_inner_array_range_split_elements",
        indexes=({"key": {"c.d": 1}, "name": "mk_index"},),
        doc=(
            {"_id": 1, "c": [{"d": [10, 30]}]},
            {"_id": 2, "c": [{"d": [20]}]},
        ),
        filter={"c": {"$elemMatch": {"d": {"$gte": 20, "$lte": 20}}}},
        hint="mk_index",
        expected=[{"_id": 1, "c": [{"d": [10, 30]}]}, {"_id": 2, "c": [{"d": [20]}]}],
        msg="Should match inner arrays whose elements satisfy the bounds separately",
    ),
]

ALL_TESTS = (
    MULTIKEY_ELEMMATCH_ON_COMPOUND_INDEX_TESTS
    + MULTIKEY_ELEMMATCH_ELEMENT_OPERATORS_TESTS
    + MULTIKEY_ELEMMATCH_OR_TESTS
    + MULTIKEY_ELEMMATCH_SCALARS_TESTS
    + MULTIKEY_ELEMMATCH_NESTED_ARRAYS_TESTS
    + MULTIKEY_ELEMMATCH_TWO_FIELDS_TESTS
    + MULTIKEY_ELEMMATCH_DOTTED_PATHS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_elemmatch_queries(collection, test):
    """Verify $elemMatch results through the hinted multikey index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)
