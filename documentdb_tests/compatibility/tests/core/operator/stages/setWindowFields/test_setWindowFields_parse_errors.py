"""
Tests for $setWindowFields specifications that fail to parse.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
    UNRECOGNIZED_EXPRESSION_ERROR,
    WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
    WINDOW_RANGE_BOUNDS_SORT_BY_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetwindowfieldsParseErrorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


DOCS = [
    {"_id": 1, "g": "x", "a": 1, "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 2, "g": "x", "a": 2, "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 3, "g": "y", "a": 3, "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 4, "g": "y", "a": 4, "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 5, "g": "y", "a": 5, "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc)},
]


# Property [Parse Validation]: $setWindowFields rejects these malformed specifications.
TESTS: list[SetwindowfieldsParseErrorsCase] = [
    SetwindowfieldsParseErrorsCase(
        "partition_by_unknown_operator_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$setWindowFields": {"partitionBy": {"$nonexistentOperator": [1]}, "output": {}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=UNRECOGNIZED_EXPRESSION_ERROR,
        msg="Should reject an unknown operator in partitionBy",
    ),
    SetwindowfieldsParseErrorsCase(
        "documents_bound_const_string_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"documents": [{"$const": "unbounded"}, 4]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=(
            "Should reject a documents bound that is a $const document holding a " "keyword string"
        ),
    ),
    SetwindowfieldsParseErrorsCase(
        "range_outside_window_key_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "range": [-1, 1]}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject range placed next to the function instead of inside window",
    ),
    SetwindowfieldsParseErrorsCase(
        "documents_current_lower_negative_upper_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"documents": ["current", -1]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a documents window from current to a negative offset",
    ),
    SetwindowfieldsParseErrorsCase(
        "range_current_lower_negative_upper_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"range": ["current", -1]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a range window from current to a negative offset",
    ),
    SetwindowfieldsParseErrorsCase(
        "documents_positive_lower_current_upper_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"documents": [1, "current"]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a documents window from a positive offset to current",
    ),
    SetwindowfieldsParseErrorsCase(
        "range_positive_lower_current_upper_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"range": [1, "current"]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a range window from a positive offset to current",
    ),
    SetwindowfieldsParseErrorsCase(
        "time_range_unbounded_both_without_sortby_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": ["unbounded", "unbounded"], "unit": "second"},
                            }
                        }
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_RANGE_BOUNDS_SORT_BY_FIELD_ERROR,
        msg="Should reject a time range window with no sort order",
    ),
    SetwindowfieldsParseErrorsCase(
        "time_range_unbounded_both_multiple_sortby_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1, "d": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": ["unbounded", "unbounded"], "unit": "second"},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_RANGE_BOUNDS_SORT_BY_FIELD_ERROR,
        msg="Should reject a time range window with two sort fields",
    ),
    SetwindowfieldsParseErrorsCase(
        "time_range_unbounded_current_without_sortby_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": ["unbounded", "current"], "unit": "second"},
                            }
                        }
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_RANGE_BOUNDS_SORT_BY_FIELD_ERROR,
        msg="Should reject an unbounded-to-current time range with no sort order",
    ),
    SetwindowfieldsParseErrorsCase(
        "time_range_unbounded_current_multiple_sortby_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1, "d": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": ["unbounded", "current"], "unit": "second"},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_RANGE_BOUNDS_SORT_BY_FIELD_ERROR,
        msg="Should reject an unbounded-to-current time range with two sort fields",
    ),
    SetwindowfieldsParseErrorsCase(
        "output_nested_document_without_function_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$setWindowFields": {"sortBy": {"a": 1}, "output": {"a": {"b": {"$sum": "$a"}}}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject an output field that holds a nested document with no " "function"),
    ),
    SetwindowfieldsParseErrorsCase(
        "output_function_without_dollar_prefix_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "grand": {
                                "sum": "$a",
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a window function name without a dollar prefix",
    ),
    SetwindowfieldsParseErrorsCase(
        "output_empty_document_function_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$setWindowFields": {"sortBy": {"a": 1}, "output": {"grand": {}}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject an empty document as an output function",
    ),
    SetwindowfieldsParseErrorsCase(
        "window_function_mergeObjects_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$mergeObjects": "$a",
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject $mergeObjects as a window function",
    ),
    SetwindowfieldsParseErrorsCase(
        "window_function_accumulator_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$accumulator": {
                                    "init": "function() { return 0 }",
                                    "accumulate": "function(s, v) { return s + v }",
                                    "accumulateArgs": ["$a"],
                                    "merge": "function(a, b) { return a + b }",
                                    "lang": "js",
                                },
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject $accumulator as a window function",
    ),
    SetwindowfieldsParseErrorsCase(
        "window_function_misspelled_name_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sumx": "$a",
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a misspelled window function name",
    ),
    SetwindowfieldsParseErrorsCase(
        "window_function_misspelled_name_and_window_key_rejected",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sumx": "$a",
                                "windowx": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a misspelled function name with a misspelled window key",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_setWindowFields_parse_errors(collection, test):
    """$setWindowFields rejects these malformed specifications."""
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
