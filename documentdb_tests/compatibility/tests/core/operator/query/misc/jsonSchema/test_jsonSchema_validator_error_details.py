"""Tests for the error details a $jsonSchema validator reports for each keyword.

Each case inserts one document into a collection with a $jsonSchema validator
and checks the schemaRulesNotSatisfied details of the rejection, or that an
insert the keyword allows succeeds.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.query.misc.jsonSchema.utils.reply import (
    ACCEPTED,
    ADDITIONAL_ITEM_MISMATCH,
    ADDITIONAL_PROPERTY_MISMATCH,
    ARRAY_LENGTH_NOT_SATISFIED,
    ITEM_MISMATCH,
    NOT_A_MULTIPLE,
    PROPERTY_COUNT_NOT_SATISFIED,
    STRING_LENGTH_NOT_SATISFIED,
    rejected,
)
from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import CustomCollection
from documentdb_tests.framework.test_constants import DECIMAL128_NAN

# Property [Validation Error Details]: a rejected insert reports, per failing
# keyword, the operator name, the specified value, the reason and the considered
# value or count; an insert the keyword accepts succeeds.
DETAILS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "required_nested_empty_object",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"required": ["b", "c"]}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": {}}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["b", "c"]},
                                    "missingProperties": ["b", "c"],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an empty embedded document and list every required name",
    ),
    CommandTestCase(
        "additional_properties_false_two_extras",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {"_id": {}, "a": {}},
                        "additionalProperties": False,
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1, "x": 1, "y": 2}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "additionalProperties",
                    "specifiedAs": {"additionalProperties": False},
                    "additionalProperties": ["x", "y"],
                }
            ]
        ),
        msg="Should reject two undeclared fields and list both under additionalProperties",
    ),
    CommandTestCase(
        "additional_properties_schema_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {"a": {}},
                        "additionalProperties": {"type": "string"},
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": "k", "a": 1, "x": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "additionalProperties",
                    "reason": ADDITIONAL_PROPERTY_MISMATCH,
                    "failingProperty": "x",
                    "details": [
                        {
                            "operatorName": "type",
                            "specifiedAs": {"type": "string"},
                            "reason": "type did not match",
                            "consideredValue": 1,
                            "consideredType": "int",
                        }
                    ],
                }
            ],
            doc_id="k",
        ),
        msg="Should reject and name an undeclared field that fails additionalProperties",
    ),
    CommandTestCase(
        "bson_type_list_mismatch_scalar",
        target_collection=CustomCollection(
            options={
                "validator": {"$jsonSchema": {"properties": {"a": {"bsonType": ["int", "string"]}}}}
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1.5}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "bsonType",
                                    "specifiedAs": {"bsonType": ["int", "string"]},
                                    "reason": "type did not match",
                                    "consideredValue": 1.5,
                                    "consideredType": "double",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a double that matches no bsonType of the list and report its type",
    ),
    CommandTestCase(
        "dotted_path_bson_type_rejected",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a.b": {"bsonType": "int"}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [{"b": "x"}, {"b": "y"}]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a.b",
                            "details": [
                                {
                                    "operatorName": "bsonType",
                                    "specifiedAs": {"bsonType": "int"},
                                    "reason": "type did not match",
                                    "consideredValues": ["x", "y"],
                                    "consideredType": "string",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject strings at a dotted path through an array and report every value",
    ),
    CommandTestCase(
        "dotted_path_bson_type_accepted",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a.b": {"bsonType": "int"}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [{"b": 1}, {"b": 2}]}],
        },
        expected=ACCEPTED,
        msg="Should accept ints reached by a dotted path through an array of documents",
    ),
    CommandTestCase(
        "items_subschema_element_fails",
        target_collection=CustomCollection(
            options={
                "validator": {"$jsonSchema": {"properties": {"a": {"items": {"type": "string"}}}}}
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": ["x", 1]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "items",
                                    "reason": ITEM_MISMATCH,
                                    "itemIndex": 1,
                                    "details": [
                                        {
                                            "operatorName": "type",
                                            "specifiedAs": {"type": "string"},
                                            "reason": "type did not match",
                                            "consideredValue": 1,
                                            "consideredType": "int",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an array element that fails the items subschema and report its index",
    ),
    CommandTestCase(
        "items_array_position_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {"a": {"items": [{"type": "string"}, {"bsonType": "int"}]}}
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [1, "x"]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "items",
                                    "details": [
                                        {
                                            "itemIndex": Int64(0),
                                            "details": [
                                                {
                                                    "operatorName": "type",
                                                    "specifiedAs": {"type": "string"},
                                                    "reason": "type did not match",
                                                    "consideredValue": 1,
                                                    "consideredType": "int",
                                                }
                                            ],
                                        },
                                        {
                                            "itemIndex": Int64(1),
                                            "details": [
                                                {
                                                    "operatorName": "bsonType",
                                                    "specifiedAs": {"bsonType": "int"},
                                                    "reason": "type did not match",
                                                    "consideredValue": "x",
                                                    "consideredType": "string",
                                                }
                                            ],
                                        },
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject elements that fail the items subschema of their position",
    ),
    CommandTestCase(
        "additional_items_false_extra_elements",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {
                            "a": {"items": [{"type": "string"}], "additionalItems": False}
                        }
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": ["x", 2, 3]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "additionalItems",
                                    "specifiedAs": {"additionalItems": False},
                                    "reason": "found additional items",
                                    "additionalItems": [2, 3],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject elements past the items list when additionalItems is false",
    ),
    CommandTestCase(
        "additional_items_schema_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {
                            "a": {
                                "items": [{"type": "string"}],
                                "additionalItems": {"type": "string"},
                            }
                        }
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": ["x", 2]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "additionalItems",
                                    "reason": ADDITIONAL_ITEM_MISMATCH,
                                    "itemIndex": 1,
                                    "details": [
                                        {
                                            "operatorName": "type",
                                            "specifiedAs": {"type": "string"},
                                            "reason": "type did not match",
                                            "consideredValue": 2,
                                            "consideredType": "int",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an element past the items list that fails additionalItems",
    ),
    CommandTestCase(
        "maximum_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"maximum": 5}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 6}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "maximum",
                                    "specifiedAs": {"maximum": 5},
                                    "reason": "comparison failed",
                                    "consideredValue": 6,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a value above maximum and report the value",
    ),
    CommandTestCase(
        "exclusive_maximum_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {"properties": {"a": {"maximum": 5, "exclusiveMaximum": True}}}
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 5}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "maximum",
                                    "specifiedAs": {"maximum": 5, "exclusiveMaximum": True},
                                    "reason": "comparison failed",
                                    "consideredValue": 5,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a value equal to an exclusive maximum",
    ),
    CommandTestCase(
        "minimum_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"minimum": 5}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 4}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "minimum",
                                    "specifiedAs": {"minimum": 5},
                                    "reason": "comparison failed",
                                    "consideredValue": 4,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a value below minimum and report the value",
    ),
    CommandTestCase(
        "exclusive_minimum_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {"properties": {"a": {"minimum": 5, "exclusiveMinimum": True}}}
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 5}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "minimum",
                                    "specifiedAs": {"minimum": 5, "exclusiveMinimum": True},
                                    "reason": "comparison failed",
                                    "consideredValue": 5,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a value equal to an exclusive minimum",
    ),
    CommandTestCase(
        "min_length_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"minLength": 3}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": "ab"}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "minLength",
                                    "specifiedAs": {"minLength": 3},
                                    "reason": STRING_LENGTH_NOT_SATISFIED,
                                    "consideredValue": "ab",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a string shorter than minLength",
    ),
    CommandTestCase(
        "max_length_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"maxLength": 1}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": "ab"}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "maxLength",
                                    "specifiedAs": {"maxLength": 1},
                                    "reason": STRING_LENGTH_NOT_SATISFIED,
                                    "consideredValue": "ab",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a string longer than maxLength",
    ),
    CommandTestCase(
        "max_properties_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"maxProperties": 1}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "maxProperties",
                    "specifiedAs": {"maxProperties": 1},
                    "reason": PROPERTY_COUNT_NOT_SATISFIED,
                    "numberOfProperties": 2,
                }
            ]
        ),
        msg="Should reject more fields than maxProperties and report the field count",
    ),
    CommandTestCase(
        "min_properties_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"minProperties": 3}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "minProperties",
                    "specifiedAs": {"minProperties": 3},
                    "reason": PROPERTY_COUNT_NOT_SATISFIED,
                    "numberOfProperties": 2,
                }
            ]
        ),
        msg="Should reject fewer fields than minProperties and report the field count",
    ),
    CommandTestCase(
        "min_items_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"minItems": 2}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [1]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "minItems",
                                    "specifiedAs": {"minItems": 2},
                                    "reason": ARRAY_LENGTH_NOT_SATISFIED,
                                    "consideredValue": [1],
                                    "numberOfItems": 1,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an array shorter than minItems and report the item count",
    ),
    CommandTestCase(
        "max_items_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"maxItems": 1}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [1, 2]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "maxItems",
                                    "specifiedAs": {"maxItems": 1},
                                    "reason": ARRAY_LENGTH_NOT_SATISFIED,
                                    "consideredValue": [1, 2],
                                    "numberOfItems": 2,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an array longer than maxItems and report the item count",
    ),
    CommandTestCase(
        "unique_items_duplicate_numbers",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"uniqueItems": True}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [1, 2, 1]}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "uniqueItems",
                                    "specifiedAs": {"uniqueItems": True},
                                    "reason": "found a duplicate item",
                                    "consideredValue": [1, 2, 1],
                                    "duplicatedValue": 1,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject an array with a repeated value and report the repeated value",
    ),
    CommandTestCase(
        "unique_items_distinct_values_accepted",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"uniqueItems": True}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": [1, 2, 3]}],
        },
        expected=ACCEPTED,
        msg="Should accept an array whose values are all distinct under uniqueItems",
    ),
    CommandTestCase(
        "multiple_of_double_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"multipleOf": 0.1}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 0.25}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "multipleOf",
                                    "specifiedAs": {"multipleOf": 0.1},
                                    "reason": NOT_A_MULTIPLE,
                                    "consideredValue": 0.25,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a double that is not a multiple of the double multipleOf",
    ),
    CommandTestCase(
        "multiple_of_decimal_value_passes",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {"properties": {"a": {"multipleOf": Decimal128("0.1")}}}
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": Decimal128("0.3")}],
        },
        expected=ACCEPTED,
        msg="Should accept a Decimal128 that is an exact multiple of a Decimal128 multipleOf",
    ),
    CommandTestCase(
        "multiple_of_decimal_value_fails",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {"properties": {"a": {"multipleOf": Decimal128("0.1")}}}
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": Decimal128("0.25")}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "multipleOf",
                                    "specifiedAs": {"multipleOf": Decimal128("0.1")},
                                    "reason": NOT_A_MULTIPLE,
                                    "consideredValue": Decimal128("0.25"),
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a Decimal128 that is not a multiple of a Decimal128 multipleOf",
    ),
    CommandTestCase(
        "multiple_of_decimal_nan_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"multipleOf": 2}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": DECIMAL128_NAN}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "multipleOf",
                                    "specifiedAs": {"multipleOf": 2},
                                    "reason": NOT_A_MULTIPLE,
                                    "consideredValue": DECIMAL128_NAN,
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a Decimal128 NaN value under an int multipleOf",
    ),
    CommandTestCase(
        "pattern_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"properties": {"a": {"pattern": "^a"}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": "b"}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "properties",
                    "propertiesNotSatisfied": [
                        {
                            "propertyName": "a",
                            "details": [
                                {
                                    "operatorName": "pattern",
                                    "specifiedAs": {"pattern": "^a"},
                                    "reason": "regular expression did not match",
                                    "consideredValue": "b",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a string that does not match pattern",
    ),
    CommandTestCase(
        "pattern_properties_fails",
        target_collection=CustomCollection(
            options={
                "validator": {"$jsonSchema": {"patternProperties": {"^a": {"type": "string"}}}}
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "ab": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "patternProperties",
                    "details": [
                        {
                            "propertyName": "ab",
                            "regexMatched": "^a",
                            "details": [
                                {
                                    "operatorName": "type",
                                    "specifiedAs": {"type": "string"},
                                    "reason": "type did not match",
                                    "consideredValue": 1,
                                    "consideredType": "int",
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a field matching a patternProperties regex that fails its subschema",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DETAILS_TESTS))
def test_jsonSchema_validator_error_details(database_client, collection, test):
    """Test the validation error details for each $jsonSchema keyword."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
