"""Tests for geo regions over a large collection of identical points."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params


def _identical_docs():
    return [
        {"_id": i, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": i % 7} for i in range(6000)
    ]


# Property [Index selectivity]: regions of any size and position over 6000 documents that all
# hold the same point count either all or none of them, with a 2dsphere index and a range on
# another field.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "geoWithin_region_far_away",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[60, 60], [60, 61], [61, 61], [61, 60], [60, 60]]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region that does not contain the point",
    ),
    CommandTestCase(
        "geoWithin_region_near_the_point",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [0.5, 0.5],
                                            [0.5, 0.50001],
                                            [0.50001, 0.50001],
                                            [0.50001, 0.5],
                                            [0.5, 0.5],
                                        ]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region that does not contain the point",
    ),
    CommandTestCase(
        "geoWithin_region_ten_degrees_away",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [9.5, 9.5],
                                            [9.5, 10.5],
                                            [10.5, 10.5],
                                            [10.5, 9.5],
                                            [9.5, 9.5],
                                        ]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region that does not contain the point",
    ),
    CommandTestCase(
        "geoWithin_region_across_antimeridian",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[179, -2], [179, 2], [-179, 2], [-179, -2], [179, -2]]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region that does not contain the point",
    ),
    CommandTestCase(
        "geoWithin_region_around_the_point",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [1, 1],
                                            [1, 1.0000001],
                                            [1.0000001, 1.0000001],
                                            [1.0000001, 1],
                                            [1, 1],
                                        ]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "n": 6000}],
        msg="Should count all 6000 documents for a region around the point",
    ),
    CommandTestCase(
        "geoWithin_region_wide_region_containing_the_point",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "n": 6000}],
        msg="Should count all 6000 documents for a wide region containing the point",
    ),
    CommandTestCase(
        "geoIntersects_region_far_away",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoIntersects": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[60, 60], [60, 61], [61, 61], [61, 60], [60, 60]]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region far from the point",
    ),
    CommandTestCase(
        "geoIntersects_region_near_the_point",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoIntersects": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [0.5, 0.5],
                                            [0.5, 0.50001],
                                            [0.50001, 0.50001],
                                            [0.50001, 0.5],
                                            [0.5, 0.5],
                                        ]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a region near but not touching the point",
    ),
    CommandTestCase(
        "geoIntersects_region_around_the_point",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoIntersects": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [1, 1],
                                            [1, 1.0000001],
                                            [1.0000001, 1.0000001],
                                            [1.0000001, 1],
                                            [1, 1],
                                        ]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "n": 6000}],
        msg="Should count all 6000 documents for a region around the point",
    ),
    CommandTestCase(
        "geoWithin_region_far_away_with_range_on_second_field",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[60, 60], [60, 61], [61, 61], [61, 60], [60, 60]]
                                    ],
                                }
                            }
                        },
                        "k": {"$gte": 3},
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[],
        msg="Should return no document for a far region combined with a range",
    ),
    CommandTestCase(
        "geoWithin_region_around_the_point_with_range_on_second_field",
        setup=lambda coll: coll.create_indexes([IndexModel([("loc", "2dsphere")])]),
        docs=lazy(_identical_docs),
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [1, 1],
                                            [1, 1.0000001],
                                            [1.0000001, 1.0000001],
                                            [1.0000001, 1],
                                            [1, 1],
                                        ]
                                    ],
                                }
                            }
                        },
                        "k": {"$gte": 3},
                    }
                },
                {"$group": {"_id": None, "n": {"$sum": 1}}},
            ],
            "cursor": {},
        },
        expected=[{"_id": None, "n": 3428}],
        msg="Should count only the documents meeting the range for a region around the point",
    ),
]


ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_identical_points_large_collection(database_client, collection, test):
    """Test geo regions over a large collection of identical points."""
    target = test.prepare(database_client, collection)
    if test.setup:
        test.setup(target)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
    )
