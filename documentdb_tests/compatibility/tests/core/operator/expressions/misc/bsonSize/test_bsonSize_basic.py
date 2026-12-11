"""
$bsonSize results.

Tests $bsonSize results, grouped by property: Document Size, Null and Missing and
Expression Types.
"""

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_EPOCH,
    MISSING,
    OID_EPOCH,
)

# Property [Document Size]: the result is the encoded byte size of the input document.
BSONSIZE_DOCUMENT_SIZE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_document_field",
        expression={"$bsonSize": "$v"},
        doc={"v": {}},
        expected=5,
        msg="Should return 5 for an empty document from a field",
    ),
    ExpressionTestCase(
        "int_field",
        expression={"$bsonSize": {"$literal": {"a": 1}}},
        expected=12,
        msg="Should return 12 for a document with one int field",
    ),
    ExpressionTestCase(
        "double_field",
        expression={"$bsonSize": {"$literal": {"a": 1.5}}},
        expected=16,
        msg="Should return 16 for a document with one double field",
    ),
    ExpressionTestCase(
        "decimal128_field",
        expression={"$bsonSize": {"$literal": {"a": Decimal128("1")}}},
        expected=24,
        msg="Should return 24 for a document with one Decimal128 field",
    ),
    ExpressionTestCase(
        "multibyte_string_field",
        expression={"$bsonSize": {"$literal": {"a": "h\u00e9llo"}}},
        expected=19,
        msg="Should return 19 for a document with a string holding a two-byte character",
    ),
    ExpressionTestCase(
        "int_array_field",
        expression={"$bsonSize": {"$literal": {"a": [1, 2]}}},
        expected=27,
        msg="Should return 27 for a document with an array of two ints",
    ),
    ExpressionTestCase(
        "field_name_length",
        expression={"$bsonSize": {"$literal": {"a": 1, "bb": 2}}},
        expected=20,
        msg="Should return 20 for a document with two fields of different name lengths",
    ),
    ExpressionTestCase(
        "nested_three_levels",
        expression={"$bsonSize": "$v"},
        doc={"v": {"a": {"b": {"c": 1}}}},
        expected=28,
        msg="Should return 28 for a document nested three levels from a field",
    ),
    ExpressionTestCase(
        "nested_arrays",
        expression={"$bsonSize": {"$literal": {"arr": [[1, 2], [3, 4]]}}},
        expected=59,
        msg="Should return 59 for a document with nested arrays",
    ),
    ExpressionTestCase(
        "large_string_field",
        expression={"$bsonSize": {"$literal": {"s": "x" * 100000}}},
        expected=100013,
        msg="Should return 100013 for a document with a 100,000-character string",
    ),
    ExpressionTestCase(
        "binary_field_in_document",
        expression={"$bsonSize": {"$literal": {"a": Binary(b"hello")}}},
        expected=18,
        msg="Should return 18 for a document with one binary field",
    ),
    ExpressionTestCase(
        "timestamp_field_in_document",
        expression={"$bsonSize": {"$literal": {"a": Timestamp(1, 1)}}},
        expected=16,
        msg="Should return 16 for a document with one timestamp field",
    ),
    ExpressionTestCase(
        "long_field",
        expression={"$bsonSize": {"$literal": {"a": Int64(1)}}},
        expected=16,
        msg="Should return 16 for a document with one field holding a long",
    ),
    ExpressionTestCase(
        "empty_string_field",
        expression={"$bsonSize": {"$literal": {"a": ""}}},
        expected=13,
        msg="Should return 13 for a document with one field holding an empty string",
    ),
    ExpressionTestCase(
        "four_byte_string_field",
        expression={"$bsonSize": {"$literal": {"a": "\U0001f600"}}},
        expected=17,
        msg="Should return 17 for a document with one string field holding a four-byte character",
    ),
    ExpressionTestCase(
        "bool_field",
        expression={"$bsonSize": {"$literal": {"a": True}}},
        expected=9,
        msg="Should return 9 for a document with one field holding a bool",
    ),
    ExpressionTestCase(
        "null_value_field",
        expression={"$bsonSize": {"$literal": {"a": None}}},
        expected=8,
        msg="Should return 8 for a document with one field holding a null value",
    ),
    ExpressionTestCase(
        "empty_document_value_field",
        expression={"$bsonSize": {"$literal": {"a": {}}}},
        expected=13,
        msg="Should return 13 for a document with one field holding an empty document",
    ),
    ExpressionTestCase(
        "empty_array_value_field",
        expression={"$bsonSize": {"$literal": {"a": []}}},
        expected=13,
        msg="Should return 13 for a document with one field holding an empty array",
    ),
    ExpressionTestCase(
        "empty_binary_field",
        expression={"$bsonSize": {"$literal": {"a": Binary(b"")}}},
        expected=13,
        msg="Should return 13 for a document with one field holding empty binary data",
    ),
    ExpressionTestCase(
        "objectid_field",
        expression={"$bsonSize": {"$literal": {"a": OID_EPOCH}}},
        expected=20,
        msg="Should return 20 for a document with one field holding an ObjectId",
    ),
    ExpressionTestCase(
        "date_field",
        expression={"$bsonSize": {"$literal": {"a": DATE_EPOCH}}},
        expected=16,
        msg="Should return 16 for a document with one field holding a date",
    ),
    ExpressionTestCase(
        "regex_field",
        expression={"$bsonSize": {"$literal": {"a": Regex("ab", "i")}}},
        expected=13,
        msg=(
            "Should return 13 for a document with one field holding a regular expression with a "
            "flag"
        ),
    ),
    ExpressionTestCase(
        "code_field",
        expression={"$bsonSize": {"$literal": {"a": Code("x")}}},
        expected=14,
        msg="Should return 14 for a document with one field holding JavaScript code",
    ),
    ExpressionTestCase(
        "minkey_field",
        expression={"$bsonSize": {"$literal": {"a": MinKey()}}},
        expected=8,
        msg="Should return 8 for a document with one field holding MinKey",
    ),
    ExpressionTestCase(
        "maxkey_field",
        expression={"$bsonSize": {"$literal": {"a": MaxKey()}}},
        expected=8,
        msg="Should return 8 for a document with one field holding MaxKey",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
BSONSIZE_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_literal",
        expression={"$bsonSize": None},
        expected=None,
        msg="Should return null for a null input",
    ),
    ExpressionTestCase(
        "null_field",
        expression={"$bsonSize": "$v"},
        doc={"v": None},
        expected=None,
        msg="Should return null for a null input from a field",
    ),
    ExpressionTestCase(
        "missing_field",
        expression={"$bsonSize": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "remove_variable",
        expression={"$bsonSize": "$$REMOVE"},
        expected=None,
        msg="Should return null for the $$REMOVE variable",
    ),
]

# Property [Expression Types]: operator, array and field-path expressions as input.
BSONSIZE_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "merge_objects_input",
        expression={"$bsonSize": {"$mergeObjects": [{"a": 1}, {"b": 2}]}},
        expected=19,
        msg="Should return 19 for a document built by an operator",
    ),
    ExpressionTestCase(
        "single_argument_list",
        expression={"$bsonSize": ["$v"]},
        doc={"v": {"a": 1}},
        expected=12,
        msg="Should return 12 for a one-argument list holding a document field",
    ),
    ExpressionTestCase(
        "root_variable",
        expression={"$bsonSize": "$$ROOT"},
        doc={"_id": 0, "a": 1},
        expected=21,
        msg="Should return 21 for the ROOT variable",
    ),
    ExpressionTestCase(
        "object_expression_constant",
        expression={"$bsonSize": {"a": 1}},
        expected=12,
        msg="Should return 12 for an object expression with a constant field",
    ),
    ExpressionTestCase(
        "object_expression_field_value",
        expression={"$bsonSize": {"a": "$v"}},
        doc={"v": 1},
        expected=12,
        msg="Should return 12 for an object expression whose field reads a document field",
    ),
    ExpressionTestCase(
        "object_expression_missing_value",
        expression={"$bsonSize": {"a": "$nofield"}},
        expected=5,
        msg="Should return 5 for an object expression whose only field reads a missing field",
    ),
    ExpressionTestCase(
        "current_variable",
        expression={"$bsonSize": "$$CURRENT"},
        doc={"_id": 0, "a": 1},
        expected=21,
        msg="Should return 21 for the CURRENT variable",
    ),
    ExpressionTestCase(
        "nested_field_path",
        expression={"$bsonSize": "$v.w"},
        doc={"v": {"w": {"a": 1}}},
        expected=12,
        msg="Should return 12 for a document from a nested field path",
    ),
]

BSONSIZE_BASIC_TESTS = (
    BSONSIZE_DOCUMENT_SIZE_BASIC_TESTS
    + BSONSIZE_NULL_AND_MISSING_BASIC_TESTS
    + BSONSIZE_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BSONSIZE_BASIC_TESTS))
def test_bsonSize_basic(collection, test):
    """Test $bsonSize results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )


def test_bsonSize_near_document_size_limit(collection):
    """Test $bsonSize for a document close to the 16 MB document size limit."""
    string_length = 16_000_000
    # 4-byte size prefix + type byte + "s\0" + 4-byte string length + string + NUL + document NUL.
    expected = string_length + 13
    result = execute_expression_with_insert(
        collection, {"$bsonSize": "$v"}, {"v": {"s": "x" * string_length}}
    )
    assert_expression_result(
        result,
        expected=expected,
        msg="Should return the encoded size of a document holding a 16,000,000-character string",
    )
