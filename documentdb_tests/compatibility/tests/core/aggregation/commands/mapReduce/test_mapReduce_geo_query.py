"""
Tests for the mapReduce query option with geospatial operators.
"""

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command


def test_mapReduce_query_geoIntersects_polygon(collection):
    """Test a mapReduce query option that holds a $geoIntersects polygon."""
    collection.insert_many(
        [
            {"_id": 1, "g": {"type": "Point", "coordinates": [4, 4]}, "v": 1},
            {"_id": 2, "g": {"type": "Point", "coordinates": [30, 30]}, "v": 2},
            {"_id": 3, "g": {"type": "Point", "coordinates": [5, 6]}, "v": 3},
        ]
    )
    result = execute_command(
        collection,
        {
            "mapReduce": collection.name,
            "map": "function() { emit('total', this.v); }",
            "reduce": "function(key, values) { return Array.sum(values); }",
            "query": {
                "g": {
                    "$geoIntersects": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]],
                        }
                    }
                }
            },
            "out": {"inline": 1},
        },
    )
    expected = {"results": [{"_id": "total", "value": 4.0}], "ok": 1.0}
    assertSuccess(
        result,
        expected,
        msg="Should reduce only the documents that intersect the query polygon",
        raw_res=True,
    )
