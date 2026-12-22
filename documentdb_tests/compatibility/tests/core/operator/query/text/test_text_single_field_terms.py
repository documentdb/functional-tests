"""Tests for $text search terms on a one-field text index.

Covers punctuation inside the search string, a search of only symbols and
unknown words, and a dash followed by a space.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Text Single Field Terms]
TEXT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="punctuation_delimits",
        indexes=({"key": {"body": "text"}, "name": "text_index"},),
        doc=(
            {"_id": 1, "body": "calm river bend"},
            {"_id": 2, "body": "calm!"},
            {"_id": 3, "body": "is the lamp lit?"},
        ),
        filter={"$text": {"$search": "calm, how's it&going?"}},
        expected=[{"_id": 1, "body": "calm river bend"}, {"_id": 2, "body": "calm!"}],
        msg="Should treat punctuation as delimiters",
    ),
    IndexQueryTestCase(
        id="only_symbols_and_unknown_words",
        indexes=({"key": {"body": "text"}, "name": "text_index"},),
        doc=(
            {"_id": 1, "body": "calm river bend"},
            {"_id": 2, "body": "calm!"},
            {"_id": 3, "body": "is the lamp lit?"},
        ),
        filter={"$text": {"$search": "#@!zz qq"}},
        expected=[],
        msg="Should match nothing for symbols and unknown words",
    ),
    IndexQueryTestCase(
        id="dash_space_term",
        indexes=({"key": {"body": "text"}, "name": "text_index"},),
        doc=(
            {"_id": 1, "body": "calm river bend"},
            {"_id": 2, "body": "calm!"},
            {"_id": 3, "body": "is the lamp lit?"},
        ),
        filter={"$text": {"$search": "- calm"}},
        expected=[{"_id": 1, "body": "calm river bend"}, {"_id": 2, "body": "calm!"}],
        msg="Should treat a dash followed by a space as no negation",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TEXT_TESTS))
def test_text_single_field_terms(collection, test):
    """Verify $text results on a one-field text index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection, {"find": collection.name, "filter": test.filter, "sort": {"_id": 1}}
    )
    assertSuccess(result, test.expected, msg=test.msg)
