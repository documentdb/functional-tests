"""
Tests for $integral in each entry point of $setWindowFields: $facet, a $lookup
sub-pipeline with a let variable in 'input', $unionWith and a view. The stage owns
the entry points; each case checks the operator gives the same sums there.
"""

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command

# x 0, 10, 20, 30 and y 10, 20, 30, 40: growing sums 0, 150, 400, 750.
DOCS = [{"_id": i + 1, "x": 10 * i, "y": 10 * (i + 1)} for i in range(4)]
GROWING_STAGE = {
    "$setWindowFields": {
        "sortBy": {"x": 1},
        "output": {
            "result": {
                "$integral": {"input": "$y"},
                "window": {"documents": ["unbounded", "current"]},
            }
        },
    }
}
ROWS = [{"$sort": {"_id": 1}}, {"$project": {"_id": 0, "result": 1}}]
GROWING_RESULTS = [{"result": 0}, {"result": 150.0}, {"result": 400.0}, {"result": 750.0}]


def test_integral_in_facet(collection):
    """Test $integral in a $facet sub-pipeline."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$facet": {"rows": [GROWING_STAGE] + ROWS}}],
            "cursor": {},
        },
    )
    assertResult(result, expected=[{"rows": GROWING_RESULTS}], msg="the sums in $facet")


def test_integral_in_lookup_with_let(collection):
    """Test $integral in a correlated $lookup, its input scaled by a let variable."""
    collection.insert_many(DOCS + [{"_id": 0, "k": 2}])
    stage = {
        "$setWindowFields": {
            "sortBy": {"x": 1},
            "output": {"result": {"$integral": {"input": {"$multiply": ["$y", "$$k"]}}}},
        }
    }
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"_id": 0}},
                {
                    "$lookup": {
                        "from": collection.name,
                        "let": {"k": "$k"},
                        "pipeline": [{"$match": {"x": {"$exists": True}}}, stage] + ROWS,
                        "as": "rows",
                    }
                },
                {"$project": {"_id": 0, "rows": 1}},
            ],
            "cursor": {},
        },
    )
    assertResult(
        result, expected=[{"rows": [{"result": 1500.0}] * 4}], msg="2 * 750 in a correlated $lookup"
    )


def test_integral_in_union_with(collection):
    """Test $integral in a $unionWith sub-pipeline."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"_id": -1}},
                {"$unionWith": {"coll": collection.name, "pipeline": [GROWING_STAGE] + ROWS}},
            ],
            "cursor": {},
        },
    )
    assertResult(result, expected=GROWING_RESULTS, msg="the sums in $unionWith")


def test_integral_in_view(collection):
    """Test $integral in the pipeline of a view."""
    collection.insert_many(DOCS)
    view_name = f"{collection.name}_view"
    collection.database.drop_collection(view_name)
    collection.database.command(
        "create", view_name, viewOn=collection.name, pipeline=[GROWING_STAGE]
    )
    result = execute_command(
        collection,
        {"aggregate": view_name, "pipeline": ROWS, "cursor": {}},
    )
    collection.database.drop_collection(view_name)
    assertResult(result, expected=GROWING_RESULTS, msg="the sums through a view")


def test_integral_with_index_on_sort_field(collection):
    """Test $integral when an index on the sortBy field can supply the order (hinted)."""
    collection.insert_many(list(reversed(DOCS)))
    collection.create_index("x")
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [GROWING_STAGE] + ROWS,
            "hint": {"x": 1},
            "cursor": {},
        },
    )
    assertResult(result, expected=GROWING_RESULTS, msg="the sums over an index on x")
