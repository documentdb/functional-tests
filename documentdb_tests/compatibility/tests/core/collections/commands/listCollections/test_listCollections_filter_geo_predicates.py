"""Tests for listCollections filters that hold a geospatial predicate.

The filter is a query predicate on the collection entries, so a geospatial
predicate is accepted and matches no entry, because no entry field holds
location data.
"""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Len

# Property [Filter Geospatial Predicate]: a $geoWithin predicate with a
# $centerSphere shape on an entry field is accepted and matches no
# collection, even next to a name predicate that matches one.
FILTER_GEO_PREDICATE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "filter_geoWithin_centerSphere_matches_none",
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {
                "name": ctx.collection,
                "options.p": {"$geoWithin": {"$centerSphere": [[10, 20], 0.02]}},
            },
        },
        expected={"cursor.firstBatch": Len(0)},
        msg="A $geoWithin $centerSphere predicate should be accepted and match no collection",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FILTER_GEO_PREDICATE_TESTS))
def test_listCollections_filter_geo_predicates(database_client, collection, test):
    """Test listCollections filters that hold a geospatial predicate."""
    target = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(target)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
