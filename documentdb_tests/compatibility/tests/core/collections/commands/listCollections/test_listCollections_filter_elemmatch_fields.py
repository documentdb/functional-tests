"""Tests for listCollections filters with $elemMatch on option arrays of documents.

Covers $elemMatch with field conditions inside the elements of a validator
schema allOf array, and $all, $not, nested $elemMatch, logical operators and $size around it.
"""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Len
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class ElemMatchFilterTest(BaseTestCase):
    """A validator whose schema holds an allOf array, and a filter on that array."""

    validator: Any = None
    array_filter: Any = None


MULTI_ELEMENT_VALIDATOR = {
    "$jsonSchema": {
        "allOf": [
            {"title": "base", "maxProperties": 1, "properties": {"qty": {"bsonType": "int"}}},
            {"title": "cap", "maxProperties": 3},
        ]
    }
}
SINGLE_ELEMENT_VALIDATOR = {"$jsonSchema": {"allOf": [{"title": "solo", "maxProperties": 5}]}}

# Property [Filter ElemMatch On Document Elements]
FILTER_ELEMMATCH_ON_DOCUMENT_ELEMENTS_TESTS: list[ElemMatchFilterTest] = [
    ElemMatchFilterTest(
        id="em_field_eq",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": 1}},
        expected=1,
        msg="Should list the collection whose option array has an element with the field value",
    ),
    ElemMatchFilterTest(
        id="em_field_no_element",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": 4}},
        expected=0,
        msg="Should list nothing when no element has the field value",
    ),
    ElemMatchFilterTest(
        id="em_two_fields_same_element",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": 1, "properties.qty.bsonType": "int"}},
        expected=1,
        msg="Should list the collection when one element satisfies both fields",
    ),
    ElemMatchFilterTest(
        id="em_two_fields_split_elements",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": 3, "properties.qty.bsonType": "int"}},
        expected=0,
        msg="Should list nothing when the fields hold only in different elements",
    ),
    ElemMatchFilterTest(
        id="em_dotted_inner_field",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"properties.qty.bsonType": "int"}},
        expected=1,
        msg="Should match a dotted path inside the element",
    ),
    ElemMatchFilterTest(
        id="em_field_range",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": {"$gte": 2, "$lte": 5}}},
        expected=1,
        msg="Should list the collection with an element inside the range",
    ),
    ElemMatchFilterTest(
        id="em_field_range_no_element",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": {"$gte": 4, "$lte": 5}}},
        expected=0,
        msg="Should list nothing when no element is inside the range",
    ),
    ElemMatchFilterTest(
        id="em_field_in",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": {"$in": [3, 9]}}},
        expected=1,
        msg="Should list the collection with an element value in the list",
    ),
    ElemMatchFilterTest(
        id="em_field_ne",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": {"$ne": 1}}},
        expected=1,
        msg="Should list the collection with an element whose value differs",
    ),
    ElemMatchFilterTest(
        id="em_field_exists",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"properties": {"$exists": True}}},
        expected=1,
        msg="Should list the collection with an element holding the field",
    ),
    ElemMatchFilterTest(
        id="em_field_exists_no_element",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"properties": {"$exists": True}}},
        expected=0,
        msg="Should list nothing when no element holds the field",
    ),
    ElemMatchFilterTest(
        id="em_field_null",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"properties": None}},
        expected=1,
        msg="Should match an element missing the field when compared with null",
    ),
    ElemMatchFilterTest(
        id="em_field_type",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"maxProperties": {"$type": "int"}}},
        expected=1,
        msg="Should match an element whose field has the type",
    ),
]

# Property [Filter ElemMatch Combinations]
FILTER_ELEMMATCH_COMBINATIONS_TESTS: list[ElemMatchFilterTest] = [
    ElemMatchFilterTest(
        id="all_with_elemmatch",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$all": [{"$elemMatch": {"maxProperties": 1}}]},
        expected=1,
        msg="Should list the collection when $all holds a matching $elemMatch",
    ),
    ElemMatchFilterTest(
        id="not_elemmatch",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$not": {"$elemMatch": {"maxProperties": 1}}},
        expected=0,
        msg="Should list nothing when $not negates a matching $elemMatch",
    ),
    ElemMatchFilterTest(
        id="not_elemmatch_no_element",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$not": {"$elemMatch": {"maxProperties": 1}}},
        expected=1,
        msg="Should list the collection when $not negates an $elemMatch no element satisfies",
    ),
    ElemMatchFilterTest(
        id="nested_elemmatch_on_document",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"properties": {"$elemMatch": {"qty": {"bsonType": "int"}}}}},
        expected=0,
        msg="Should list nothing when the inner $elemMatch meets a document",
    ),
    ElemMatchFilterTest(
        id="elemmatch_with_or",
        validator=SINGLE_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"$or": [{"maxProperties": 1}, {"maxProperties": 5}]}},
        expected=1,
        msg="Should list the collection when an element satisfies one $or branch",
    ),
    ElemMatchFilterTest(
        id="elemmatch_with_and",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={
            "$elemMatch": {"$and": [{"maxProperties": 1}, {"properties.qty.bsonType": "int"}]}
        },
        expected=1,
        msg="Should list the collection when an element satisfies every $and branch",
    ),
    ElemMatchFilterTest(
        id="elemmatch_with_nor",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$elemMatch": {"$nor": [{"maxProperties": 1}]}},
        expected=1,
        msg="Should list the collection when an element satisfies no $nor branch",
    ),
    ElemMatchFilterTest(
        id="size_of_document_array",
        validator=MULTI_ELEMENT_VALIDATOR,
        array_filter={"$size": 2},
        expected=1,
        msg="Should list the collection whose option array has that many elements",
    ),
]

ALL_TESTS = FILTER_ELEMMATCH_ON_DOCUMENT_ELEMENTS_TESTS + FILTER_ELEMMATCH_COMBINATIONS_TESTS


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_listCollections_filter_elemmatch_fields(database_client, collection, test):
    """Test listCollections filters with $elemMatch on a validator schema allOf array."""
    name = f"{collection.name}_schema"
    database_client.create_collection(name, validator=test.validator)
    result = execute_command(
        collection,
        {
            "listCollections": 1,
            "filter": {
                "$and": [{"name": name}, {"options.validator.$jsonSchema.allOf": test.array_filter}]
            },
        },
    )
    assertResult(
        result, expected={"cursor.firstBatch": Len(test.expected)}, msg=test.msg, raw_res=True
    )
