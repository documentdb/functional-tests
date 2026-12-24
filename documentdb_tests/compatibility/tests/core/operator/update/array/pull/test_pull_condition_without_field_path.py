"""Tests $pull with logical conditions whose clauses hold no field path.

Covers $and, $or and $nor whose only clause is $comment: the document after the
update and the update reply.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Logical Conditions Without Field Paths]: a $comment-only clause holds
# no predicate and is true, so $and and $or remove every document element and $nor
# removes none; scalar and array elements are kept.
PULL_LOGICAL_WITHOUT_PATH_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "and_clause_without_field_path",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$and": [{"$comment": "c"}]}}},
        expected={"_id": 1, "vals": [4, [6]]},
        msg="$pull with a $comment-only $and should remove every document element",
    ),
    UpdateTestCase(
        "or_clause_without_field_path",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$or": [{"$comment": "c"}]}}},
        expected={"_id": 1, "vals": [4, [6]]},
        msg="$pull with a $comment-only $or should remove every document element",
    ),
    UpdateTestCase(
        "nor_clause_without_field_path",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$nor": [{"$comment": "c"}]}}},
        expected={"_id": 1, "vals": [4, {"n": 8}, [6], {}]},
        msg="$pull with a $comment-only $nor should leave the array unchanged",
    ),
]

# Property [Update Reply]: the same $pull updates succeed and report whether the
# array was modified.
PULL_LOGICAL_WITHOUT_PATH_REPLY_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "and_clause_without_field_path_reply",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$and": [{"$comment": "c"}]}}},
        expected={"n": 1, "nModified": 1, "ok": 1.0},
        msg="$pull with a $comment-only $and should succeed and modify the document",
    ),
    UpdateTestCase(
        "or_clause_without_field_path_reply",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$or": [{"$comment": "c"}]}}},
        expected={"n": 1, "nModified": 1, "ok": 1.0},
        msg="$pull with a $comment-only $or should succeed and modify the document",
    ),
    UpdateTestCase(
        "nor_clause_without_field_path_reply",
        setup_docs=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        query={"_id": 1},
        update={"$pull": {"vals": {"$nor": [{"$comment": "c"}]}}},
        expected={"n": 1, "nModified": 0, "ok": 1.0},
        msg="$pull with a $comment-only $nor should succeed without modifying the document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PULL_LOGICAL_WITHOUT_PATH_TESTS))
def test_pull_condition_without_field_path(collection, test):
    """Test $pull with logical clauses that hold no field path."""
    collection.insert_many(test.setup_docs)
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    result = execute_command(
        collection, {"find": collection.name, "filter": {"_id": test.expected["_id"]}}
    )
    assertSuccess(result, [test.expected], msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(PULL_LOGICAL_WITHOUT_PATH_REPLY_TESTS))
def test_pull_condition_without_field_path_reply(collection, test):
    """Test the update reply of $pull with logical clauses that hold no field path."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertSuccess(result, test.expected, msg=test.msg, raw_res=True)
