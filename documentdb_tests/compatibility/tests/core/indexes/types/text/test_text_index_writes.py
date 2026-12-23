"""Tests that writes keep a text index current: updates of the indexed field, of a compound key
field and of the language fields, replacements, pipeline updates, updateMany and deleteMany with
a $text filter, removal of the indexed field, and field names a text index does not key."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

BODY_TEXT = [IndexModel([("body", "text")])]
WILDCARD_TEXT = [IndexModel([("$**", "text")])]


def _update(flt, update):
    return lambda coll: coll.update_one(flt, update)


def _search(term, language=None, extra=None):
    text = {"$search": term}
    if language:
        text["$language"] = language
    return lambda ctx: {"find": ctx.collection, "filter": {**(extra or {}), "$text": text}}


MAPLE = [{"_id": 1, "body": "maple leaf"}, {"_id": 2, "body": "oak"}]
SPANISH = [{"_id": 1, "body": "running", "language": "spanish"}]
SHELF = [{"_id": 1, "shelf": 1, "body": "maple"}]

# Property [Text Index Maintenance On Write]: after a write, a $text query finds the new terms and
# key values and no longer finds the old ones.
TEXT_WRITE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "set_indexed_field_new_term_matches",
        indexes=BODY_TEXT,
        docs=MAPLE,
        setup=_update({"_id": 1}, {"$set": {"body": "birch bark"}}),
        command=_search("birch"),
        expected=[{"_id": 1, "body": "birch bark"}],
        msg="A term written by $set should be found",
    ),
    CommandTestCase(
        "set_indexed_field_old_term_gone",
        indexes=BODY_TEXT,
        docs=MAPLE,
        setup=_update({"_id": 1}, {"$set": {"body": "birch bark"}}),
        command=_search("maple"),
        expected=[],
        msg="A term overwritten by $set should no longer be found",
    ),
    CommandTestCase(
        "wildcard_text_set_new_term_matches",
        indexes=WILDCARD_TEXT,
        docs=MAPLE[:1],
        setup=_update({"_id": 1}, {"$set": {"body": "birch bark"}}),
        command=_search("birch"),
        expected=[{"_id": 1, "body": "birch bark"}],
        msg="A wildcard text index should find a term written by $set",
    ),
    CommandTestCase(
        "wildcard_text_set_old_term_gone",
        indexes=WILDCARD_TEXT,
        docs=MAPLE[:1],
        setup=_update({"_id": 1}, {"$set": {"body": "birch bark"}}),
        command=_search("maple"),
        expected=[],
        msg="A wildcard text index should drop a term overwritten by $set",
    ),
    CommandTestCase(
        "compound_prefix_update_new_value_matches",
        indexes=[IndexModel([("shelf", 1), ("body", "text")])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 2}),
        expected=[{"_id": 1, "shelf": 2, "body": "maple"}],
        msg="The new value of a leading key field should match",
    ),
    CommandTestCase(
        "compound_prefix_update_old_value_gone",
        indexes=[IndexModel([("shelf", 1), ("body", "text")])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 1}),
        expected=[],
        msg="The old value of a leading key field should no longer match",
    ),
    CommandTestCase(
        "compound_wildcard_text_prefix_update",
        indexes=[IndexModel([("shelf", 1), ("$**", "text")])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 2}),
        expected=[{"_id": 1, "shelf": 2, "body": "maple"}],
        msg="A leading key before a wildcard text term should follow an update",
    ),
    CommandTestCase(
        "compound_suffix_update_new_value_matches",
        indexes=[IndexModel([("body", "text"), ("shelf", 1)])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 2}),
        expected=[{"_id": 1, "shelf": 2, "body": "maple"}],
        msg="The new value of a trailing key field should match",
    ),
    CommandTestCase(
        "compound_suffix_update_old_value_gone",
        indexes=[IndexModel([("body", "text"), ("shelf", 1)])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 1}),
        expected=[],
        msg="The old value of a trailing key field should no longer match",
    ),
    CommandTestCase(
        "compound_wildcard_text_suffix_update",
        indexes=[IndexModel([("$**", "text"), ("shelf", 1)])],
        docs=SHELF,
        setup=_update({"_id": 1}, {"$set": {"shelf": 2}}),
        command=_search("maple", extra={"shelf": 2}),
        expected=[{"_id": 1, "shelf": 2, "body": "maple"}],
        msg="A trailing key after a wildcard text term should follow an update",
    ),
    CommandTestCase(
        "language_field_update_new_language_applies",
        indexes=BODY_TEXT,
        docs=SPANISH,
        setup=_update({"_id": 1}, {"$set": {"language": "english"}}),
        command=_search("run", language="english"),
        expected=[{"_id": 1, "body": "running", "language": "english"}],
        msg="A document whose language field changes should be stemmed in the new language",
    ),
    CommandTestCase(
        "language_field_update_old_language_gone",
        indexes=BODY_TEXT,
        docs=SPANISH,
        setup=_update({"_id": 1}, {"$set": {"language": "english"}}),
        command=_search("running", language="spanish"),
        expected=[],
        msg="A document whose language field changes should no longer match in the old language",
    ),
    CommandTestCase(
        "nested_language_field_update",
        indexes=[IndexModel([("doc.body", "text")])],
        docs=[{"_id": 1, "doc": {"body": "running", "language": "spanish"}}],
        setup=_update({"_id": 1}, {"$set": {"doc.language": "english"}}),
        command=_search("run", language="english"),
        expected=[{"_id": 1, "doc": {"body": "running", "language": "english"}}],
        msg="A nested language field change should apply to the nested text field",
    ),
    CommandTestCase(
        "language_override_field_update",
        indexes=[IndexModel([("body", "text")], language_override="lang")],
        docs=[{"_id": 1, "body": "running", "lang": "spanish"}],
        setup=_update({"_id": 1}, {"$set": {"lang": "english"}}),
        command=_search("run", language="english"),
        expected=[{"_id": 1, "body": "running", "lang": "english"}],
        msg="A language_override field change should apply the new language",
    ),
    CommandTestCase(
        "replace_new_text_matches",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple"}],
        setup=lambda coll: coll.replace_one({"_id": 1}, {"body": "birch"}),
        command=_search("birch"),
        expected=[{"_id": 1, "body": "birch"}],
        msg="A replacement document's text should be found",
    ),
    CommandTestCase(
        "replace_old_text_gone",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple"}],
        setup=lambda coll: coll.replace_one({"_id": 1}, {"body": "birch"}),
        command=_search("maple"),
        expected=[],
        msg="A replaced document's old text should no longer be found",
    ),
    CommandTestCase(
        "update_many_text_filter_rewrites_terms",
        indexes=BODY_TEXT,
        docs=[
            {"_id": 1, "body": "maple"},
            {"_id": 2, "body": "maple syrup"},
            {"_id": 3, "body": "oak"},
        ],
        setup=lambda coll: coll.update_many(
            {"$text": {"$search": "maple"}}, {"$set": {"body": "birch"}}
        ),
        command=_search("birch"),
        expected=[{"_id": 1, "body": "birch"}, {"_id": 2, "body": "birch"}],
        msg="updateMany with a $text filter should rewrite every matching document",
    ),
    CommandTestCase(
        "update_other_field_keeps_match",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple", "n": 1}],
        setup=_update({"_id": 1}, {"$inc": {"n": 1}}),
        command=_search("maple"),
        expected=[{"_id": 1, "body": "maple", "n": 2}],
        msg="An update of a field outside the index should keep the document found",
    ),
    CommandTestCase(
        "unset_indexed_field_removes_match",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple"}],
        setup=_update({"_id": 1}, {"$unset": {"body": ""}}),
        command=_search("maple"),
        expected=[],
        msg="Unsetting the indexed field should remove the document from text results",
    ),
    CommandTestCase(
        "pipeline_update_appends_term",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple"}],
        setup=_update({"_id": 1}, [{"$set": {"body": {"$concat": ["$body", " birch"]}}}]),
        command=_search("birch"),
        expected=[{"_id": 1, "body": "maple birch"}],
        msg="A term appended by a pipeline update should be found",
    ),
    CommandTestCase(
        "delete_many_text_filter",
        indexes=BODY_TEXT,
        docs=[{"_id": 1, "body": "maple"}, {"_id": 2, "body": "oak"}],
        setup=lambda coll: coll.delete_many({"$text": {"$search": "maple"}}),
        command=lambda ctx: {"find": ctx.collection, "filter": {}},
        expected=[{"_id": 2, "body": "oak"}],
        msg="deleteMany with a $text filter should remove only the matching document",
    ),
    CommandTestCase(
        "dotted_field_name_not_indexed",
        indexes=[IndexModel([("doc.body", "text")])],
        docs=[{"_id": 1, "doc.body": "maple"}],
        command=_search("maple"),
        expected=[],
        msg="A top-level field whose name holds a dot should not be keyed by a dotted text path",
    ),
    CommandTestCase(
        "wildcard_text_skips_dotted_and_dollar_names",
        indexes=WILDCARD_TEXT,
        docs=[
            {"_id": 1, "doc.body": "maple"},
            {"_id": 2, "$tag": "maple"},
            {"_id": 3, "body": "maple"},
        ],
        command=_search("maple"),
        expected=[{"_id": 3, "body": "maple"}],
        msg="A wildcard text index should skip field names holding a dot or starting with $",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TEXT_WRITE_TESTS))
def test_text_index_write(database_client, collection, test):
    """Verify a text index reflects each write in later $text queries."""
    collection = test.prepare(database_client, collection)
    if test.setup:
        test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        ignore_doc_order=True,
    )
