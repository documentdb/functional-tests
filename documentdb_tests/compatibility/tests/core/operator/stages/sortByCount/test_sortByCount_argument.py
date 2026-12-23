"""Tests for the $sortByCount stage argument: object expressions, field path strings,
argument types and parse-time rejection on missing and empty collections.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    SORT_BY_COUNT_ARGUMENT_TYPE_ERROR,
    SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
    SORT_BY_COUNT_STRING_NOT_PATH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

NUMBER_DOCS = [
    {"_id": 1, "n": 4},
    {"_id": 2, "n": 7},
    {"_id": 3, "n": 4},
]

# Property [Object Argument]: an object argument must be one expression operator; it groups
# by the computed value, and an object whose first key is not an operator is rejected.
OBJECT_ARGUMENT_TESTS: list[StageTestCase] = [
    StageTestCase(
        "object_expression_operator",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": {"$mod": ["$n", 2]}}],
        expected=[{"_id": 0, "count": 2}, {"_id": 1, "count": 1}],
        msg="$sortByCount should group by the value an expression operator computes",
    ),
    StageTestCase(
        "object_literal_empty_document",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": {"$literal": {}}}],
        expected=[{"_id": {}, "count": 3}],
        msg="$sortByCount should put every document in one group keyed by an empty document",
    ),
    StageTestCase(
        "object_empty",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": {}}],
        error_code=SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
        msg="$sortByCount should reject an empty object with error 40147",
    ),
    StageTestCase(
        "object_key_without_dollar",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": {"n": 1}}],
        error_code=SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
        msg="$sortByCount should reject an object whose key is not an operator with error 40147",
    ),
    StageTestCase(
        "object_first_key_without_dollar",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": {"n": 1, "$abs": "$n"}}],
        error_code=SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
        msg=(
            "$sortByCount should reject an object whose first key is not an operator "
            "with error 40147"
        ),
    ),
]

# Property [String Argument]: a string argument must be a field path with a name after "$".
STRING_ARGUMENT_TESTS: list[StageTestCase] = [
    StageTestCase(
        "string_empty",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": ""}],
        error_code=SORT_BY_COUNT_STRING_NOT_PATH_ERROR,
        msg="$sortByCount should reject an empty string with error 40148",
    ),
    StageTestCase(
        "string_dollar_only",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": "$"}],
        error_code=SORT_BY_COUNT_STRING_NOT_PATH_ERROR,
        msg='$sortByCount should reject the string "$" with error 40148',
    ),
    StageTestCase(
        "string_without_dollar",
        docs=NUMBER_DOCS,
        pipeline=[{"$sortByCount": "n"}],
        error_code=SORT_BY_COUNT_STRING_NOT_PATH_ERROR,
        msg="$sortByCount should reject a string without a leading $ with error 40148",
    ),
]

# Property [Parse Time]: the argument is rejected while the pipeline is parsed, so a
# collection that does not exist or holds no documents gives the same error.
PARSE_TIME_TESTS: list[StageTestCase] = [
    StageTestCase(
        "missing_collection_object_empty",
        docs=None,
        pipeline=[{"$sortByCount": {}}],
        error_code=SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
        msg="$sortByCount should reject an empty object on a missing collection with error 40147",
    ),
    StageTestCase(
        "empty_collection_object_empty",
        docs=[],
        pipeline=[{"$sortByCount": {}}],
        error_code=SORT_BY_COUNT_OBJECT_NOT_EXPRESSION_ERROR,
        msg="$sortByCount should reject an empty object on an empty collection with error 40147",
    ),
]

ALL_TESTS = OBJECT_ARGUMENT_TESTS + STRING_ARGUMENT_TESTS + PARSE_TIME_TESTS


@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_sortByCount_argument(collection, test_case: StageTestCase):
    """Test $sortByCount object and string arguments."""
    collection = populate_collection(collection, test_case)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )


# Property [Argument Type]: only a string or an object is accepted as the argument.
ARGUMENT_TYPE_SPECS = [
    BsonTypeTestCase(
        id="sort_by_count_argument",
        msg="$sortByCount should reject an argument that is not a string or an object",
        valid_types=[BsonType.STRING, BsonType.OBJECT],
        default_error_code=SORT_BY_COUNT_ARGUMENT_TYPE_ERROR,
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(ARGUMENT_TYPE_SPECS)
)
def test_sortByCount_argument_type_rejected(collection, bson_type, sample_value, spec):
    """Test $sortByCount rejects every argument type other than string and object."""
    collection.insert_many(NUMBER_DOCS)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": [{"$sortByCount": sample_value}], "cursor": {}},
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)
