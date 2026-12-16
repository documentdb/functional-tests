"""Tests for positional $ projection on dotted paths that cross arrays.

Covers the matched outer element when the path holds arrays at one or more levels,
combinations with other inclusions, and filters built from $elemMatch or several conditions.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.projection.utils.projection_test_case import (  # noqa: E501
    ProjectionTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Positional Path Through Arrays]: positional $ on a dotted path returns the
# outermost array element selected by the filter, with the nested arrays below it intact
# and unrelated sibling fields removed.
NESTED_ARRAY_PATH_TESTS: list[ProjectionTestCase] = [
    ProjectionTestCase(
        "two_level_first_matching_outer_element",
        doc=[
            {
                "_id": 1,
                "depts": [
                    {"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}], "site": "N"},
                    {"teams": [{"n": "bo", "lvl": 2}], "site": "S"},
                ],
                "owner": "x",
            }
        ],
        filter={"depts.teams.n": "bo"},
        projection={"depts.teams.$": 1},
        expected=[
            {"_id": 1, "depts": [{"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}]}]}
        ],
        msg="Positional on a path below an outer array returns the first matching outer element",
    ),
    ProjectionTestCase(
        "match_only_in_later_outer_element",
        doc=[
            {
                "_id": 1,
                "depts": [
                    {"teams": [{"n": "ann"}]},
                    {"teams": [{"n": "bo"}]},
                    {"teams": [{"n": "cy"}]},
                ],
            }
        ],
        filter={"depts.teams.n": "cy"},
        projection={"depts.teams.$": 1},
        expected=[{"_id": 1, "depts": [{"teams": [{"n": "cy"}]}]}],
        msg="Positional should return the later outer element when only it matches",
    ),
    ProjectionTestCase(
        "other_field_included",
        doc=[
            {
                "_id": 1,
                "depts": [
                    {"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}], "site": "N"},
                    {"teams": [{"n": "bo", "lvl": 2}], "site": "S"},
                ],
                "owner": "x",
            }
        ],
        filter={"depts.teams.n": "bo"},
        projection={"depts.teams.$": 1, "owner": 1},
        expected=[
            {
                "_id": 1,
                "depts": [{"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}]}],
                "owner": "x",
            }
        ],
        msg="Positional on a nested path should combine with another inclusion",
    ),
    ProjectionTestCase(
        "id_excluded",
        doc=[
            {
                "_id": 1,
                "depts": [
                    {"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}], "site": "N"},
                    {"teams": [{"n": "bo", "lvl": 2}], "site": "S"},
                ],
                "owner": "x",
            }
        ],
        filter={"depts.teams.n": "bo"},
        projection={"depts.teams.$": 1, "_id": 0},
        expected=[{"depts": [{"teams": [{"n": "ann", "lvl": 1}, {"n": "bo", "lvl": 2}]}]}],
        msg="Positional on a nested path should combine with _id exclusion",
    ),
    ProjectionTestCase(
        "three_level_path",
        doc=[
            {
                "_id": 1,
                "regions": [
                    {"zones": {"cells": [{"v": 10}, {"v": 20}]}},
                    {"zones": {"cells": [{"v": 20}]}},
                ],
            }
        ],
        filter={"regions.zones.cells.v": 20},
        projection={"regions.zones.cells.$": 1},
        expected=[{"_id": 1, "regions": [{"zones": {"cells": [{"v": 10}, {"v": 20}]}}]}],
        msg="Positional should select the outer element when a document sits between two arrays",
    ),
    ProjectionTestCase(
        "elemMatch_filter_selects_outer_element",
        doc=[
            {
                "_id": 1,
                "depts": [{"teams": [{"n": "ann"}], "k": 1}, {"teams": [{"n": "bo"}], "k": 2}],
            }
        ],
        filter={"depts": {"$elemMatch": {"k": 2}}},
        projection={"depts.teams.$": 1},
        expected=[{"_id": 1, "depts": [{"teams": [{"n": "bo"}]}]}],
        msg="Positional should use the outer element chosen by an $elemMatch filter",
    ),
    ProjectionTestCase(
        "multiple_documents_own_match_positions",
        doc=[
            {"_id": 1, "depts": [{"teams": [{"n": "ann"}]}, {"teams": [{"n": "bo"}]}]},
            {"_id": 2, "depts": [{"teams": [{"n": "bo"}]}, {"teams": [{"n": "cy"}]}]},
        ],
        filter={"depts.teams.n": "bo"},
        projection={"depts.teams.$": 1},
        expected=[
            {"_id": 1, "depts": [{"teams": [{"n": "bo"}]}]},
            {"_id": 2, "depts": [{"teams": [{"n": "bo"}]}]},
        ],
        msg="Positional should pick the matching outer element separately for each document",
    ),
    ProjectionTestCase(
        "scalar_array_leaf_under_outer_array",
        doc=[
            {"_id": 1, "rows": [{"cols": [5, 6, 7]}, {"cols": [8, 9]}, {"cols": [10, 11, 12, 13]}]}
        ],
        filter={"rows.cols": {"$gt": 10}},
        projection={"rows.cols.$": 1, "_id": 0},
        expected=[{"rows": [{"cols": [10, 11, 12, 13]}]}],
        msg="Positional should return the outer element whose scalar array matches",
    ),
    ProjectionTestCase(
        "sibling_field_included_with_nested_positional",
        doc=[{"_id": 1, "rows": [{"cols": [1, 2], "tag": "p"}, {"cols": [3, 4], "tag": "q"}]}],
        filter={"rows.cols": 3},
        projection={"rows.cols.$": 1, "rows.tag": 1, "_id": 0},
        expected=[{"rows": [{"cols": [3, 4], "tag": "q"}]}],
        msg="Positional should keep a sibling field included under the same outer array",
    ),
    ProjectionTestCase(
        "nested_array_value_match",
        doc=[{"_id": 1, "rows": [{"cols": [1, 2]}, {"cols": [[3, 3]]}, {"cols": [4, 5]}]}],
        filter={"rows.cols": {"$eq": [3, 3]}},
        projection={"rows.cols.$": 1, "_id": 0},
        expected=[{"rows": [{"cols": [[3, 3]]}]}],
        msg="Positional should return the outer element whose inner array holds the nested array",
    ),
    ProjectionTestCase(
        "four_level_scalar_leaf",
        doc=[
            {
                "_id": 1,
                "world": [
                    {"lands": [{"towns": [{"pop": 1}, {"pop": 2}]}, {"towns": [{"pop": 3}]}]},
                    {"lands": [{"towns": [{"pop": 4}]}]},
                ],
            }
        ],
        filter={"world.lands.towns.pop": 3},
        projection={"world.lands.towns.pop.$": 1, "_id": 0},
        expected=[
            {"world": [{"lands": [{"towns": [{"pop": 1}, {"pop": 2}]}, {"towns": [{"pop": 3}]}]}]}
        ],
        msg="Positional on a scalar leaf under three array levels returns the first outer element",
    ),
    ProjectionTestCase(
        "inner_array_elemMatch_filter",
        doc=[
            {
                "_id": 1,
                "world": [
                    {"lands": [{"towns": [{"pop": 1}, {"pop": 2}]}, {"towns": [{"pop": 3}]}]},
                    {"lands": [{"towns": [{"pop": 4}]}]},
                ],
            }
        ],
        filter={"world.lands.towns": {"$elemMatch": {"pop": 4}}},
        projection={"world.lands.towns.$": 1, "_id": 0},
        expected=[{"world": [{"lands": [{"towns": [{"pop": 4}]}]}]}],
        msg="Positional should use the outer element selected by an $elemMatch on an inner array",
    ),
    ProjectionTestCase(
        "two_condition_filter_remaining_path",
        doc=[
            {
                "_id": 1,
                "world": [
                    {"lands": [{"towns": [{"pop": 1}]}]},
                    {"lands": [{"towns": [{"pop": 7}]}, {"towns": [{"pop": 8, "flag": 0}]}]},
                ],
            }
        ],
        filter={"world.lands.towns": {"$elemMatch": {"pop": 7}}, "world.lands.towns.flag": 0},
        projection={"world.lands.$": 1, "_id": 0},
        expected=[
            {"world": [{"lands": [{"towns": [{"pop": 7}]}, {"towns": [{"pop": 8, "flag": 0}]}]}]}
        ],
        msg="Positional should return the outer element when two conditions match inner elements",
    ),
    ProjectionTestCase(
        "positional_in_nested_projection_document",
        doc=[{"_id": 1, "cfg": {"opts": {"vals": [7, 8, 9]}}}],
        filter={"cfg.opts.vals": 8},
        projection={"cfg.opts": {"vals.$": 1}},
        expected=[{"_id": 1, "cfg": {"opts": {"vals": [8]}}}],
        msg="Positional inside a nested projection document should return the matching element",
    ),
    ProjectionTestCase(
        "array_before_dollar_reached",
        doc=[{"_id": 1, "grid": [[{"k": 5}], {"k": 5}]}],
        filter={"grid.k": 5},
        projection={"grid.$": 1, "_id": 0},
        expected=[{"grid": [{"k": 5}]}],
        msg="Positional should return the matched element when an array nests in the outer array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NESTED_ARRAY_PATH_TESTS))
def test_positional_nested_array_path(collection, test):
    """Test $ projection on dotted paths that cross arrays."""
    collection.insert_many(test.doc)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": test.projection,
        },
    )
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
