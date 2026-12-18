"""Tests for explain executionStats counts of split-range queries.

Covers a hinted not-equal, a bounded not-equal and a regex prefix query, and
$or queries over two indexes under executionStats and allPlansExecution.
"""

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    MIXED_DOCS,
    UNION_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.admin


@dataclass(frozen=True)
class ExplainStatsTestCase(IndexQueryTestCase):
    """Index query case run under explain.

    Attributes:
        verbosity: Explain verbosity of the run.
    """

    verbosity: str = "executionStats"


# Property [Execution Stats Over Split Ranges]
EXPLAIN_TESTS: list[ExplainStatsTestCase] = [
    ExplainStatsTestCase(
        id="explain_union_ne_branch_nreturned",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": {"$lt": 3}}, {"b": {"$ne": 36, "$gte": 35}}]},
        verbosity="executionStats",
        expected={"executionStats.nReturned": Eq(19)},
        msg="Should report the union's result count in executionStats",
    ),
    ExplainStatsTestCase(
        id="explain_union_type_all_plans_nreturned",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$type": "string"}}]},
        verbosity="allPlansExecution",
        expected={"executionStats.nReturned": Eq(8)},
        msg="Should report the union's result count under allPlansExecution",
    ),
    ExplainStatsTestCase(
        id="explain_hinted_ne_nreturned",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7}},
        hint="v_1",
        verbosity="executionStats",
        expected={"executionStats.nReturned": Eq(30)},
        msg="Should report the not-equal result count in executionStats",
    ),
    ExplainStatsTestCase(
        id="explain_hinted_ne_with_bounds_nreturned",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$gt": -5, "$lt": 10}},
        hint="v_1",
        verbosity="executionStats",
        expected={"executionStats.nReturned": Eq(3)},
        msg="Should report the bounded not-equal result count in executionStats",
    ),
    ExplainStatsTestCase(
        id="explain_hinted_regex_nreturned",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca"}},
        hint="v_1",
        verbosity="executionStats",
        expected={"executionStats.nReturned": Eq(3)},
        msg="Should report the prefix result count in executionStats",
    ),
]


@pytest.mark.parametrize("test", pytest_params(EXPLAIN_TESTS))
def test_explain_split_range_stats(collection, test):
    """Test explain executionStats counts over split index ranges."""
    # UNION_DOCS holds 600 docs so the planner considers both indexes for the $or.
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    cmd = {"explain": find_command(collection, test), "verbosity": test.verbosity}
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, msg=test.msg, raw_res=True)
