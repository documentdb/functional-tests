"""Tests for the collation a view fixes on a name it is defined on before that name exists."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import OPTION_NOT_SUPPORTED_ON_VIEW_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _create_french_view_on_parent(coll) -> None:
    """Create a French-collation view on a name that does not exist yet."""
    coll.database.command(
        "create",
        f"{coll.name}_dependent",
        viewOn=f"{coll.name}_parent",
        pipeline=[],
        collation={"locale": "fr"},
    )


def _create_french_views_on_parent_and_dependent(coll) -> None:
    """Create the French-collation dependent view, then its parent with the same collation."""
    _create_french_view_on_parent(coll)
    coll.database.command(
        "create",
        f"{coll.name}_parent",
        viewOn=coll.name,
        pipeline=[],
        collation={"locale": "fr"},
    )


# Property [Dependent View Collation]: a view created on a name that does not
# exist yet fixes the collation that name must have when it is later created as
# a view; a different or missing collation produces
# OPTION_NOT_SUPPORTED_ON_VIEW_ERROR, and the same collation is accepted.
COLLATION_DEPENDENT_VIEW_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "dependent_view_rejects_later_view_without_collation",
        docs=[{"_id": 1, "x": "a"}],
        setup=_create_french_view_on_parent,
        command=lambda ctx: {
            "create": f"{ctx.collection}_parent",
            "viewOn": ctx.collection,
            "pipeline": [],
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="creating a view with no collation should be rejected when a view with a"
        " collation is already defined on its name",
    ),
    CommandTestCase(
        "dependent_view_rejects_later_view_with_other_locale",
        docs=[{"_id": 1, "x": "a"}],
        setup=_create_french_view_on_parent,
        command=lambda ctx: {
            "create": f"{ctx.collection}_parent",
            "viewOn": ctx.collection,
            "pipeline": [],
            "collation": {"locale": "en"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="creating a view with another locale should be rejected when a view with a"
        " different collation is already defined on its name",
    ),
    CommandTestCase(
        "dependent_view_accepts_later_view_with_same_collation",
        docs=[{"_id": 1, "x": "a"}],
        setup=_create_french_views_on_parent_and_dependent,
        command=lambda ctx: {
            "aggregate": f"{ctx.collection}_dependent",
            "pipeline": [],
            "cursor": {},
        },
        expected=[{"_id": 1, "x": "a"}],
        msg="a view on a name later created as a view with the same collation should read"
        " the documents through both views",
    ),
]


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(COLLATION_DEPENDENT_VIEW_TESTS))
def test_collation_dependent_views(database_client, collection, test):
    """Test the collation a dependent view fixes on the name it is defined on."""
    collection = test.prepare(database_client, collection)
    test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
