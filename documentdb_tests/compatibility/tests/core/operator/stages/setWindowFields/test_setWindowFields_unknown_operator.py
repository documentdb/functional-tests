"""Tests for $setWindowFields with an output operator that is not a window function."""

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command


# Property [Unknown Window Operator]: an output field whose operator is
# not a window function is rejected when the stage is parsed.
def test_setWindowFields_unknown_window_operator_rejected(collection):
    """Test $setWindowFields rejects an output operator that is not a window function."""
    collection.insert_many([{"_id": 1, "v": 1}, {"_id": 2, "v": 2}])
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"_id": 1},
                        "output": {"s": {"$notAWindowOp": "$v"}},
                    }
                }
            ],
            "cursor": {},
        },
    )
    assertFailureCode(
        result,
        FAILED_TO_PARSE_ERROR,
        msg="An unknown window operator should be rejected with FailedToParse",
    )
