"""Shared data sets and helpers for the split index range tests.

The data sets hold one document per value class the range tests read. The
helper runs a hinted find that projects _id only.
"""

from datetime import datetime, timezone

from bson import Binary, Decimal128, Int64, MaxKey, MinKey

from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

MIXED_DOCS = (
    {"_id": 1, "v": None},
    {"_id": 2},
    {"_id": 3, "v": FLOAT_NAN},
    {"_id": 4, "v": FLOAT_NEGATIVE_INFINITY},
    {"_id": 5, "v": -3},
    {"_id": 6, "v": 0},
    {"_id": 7, "v": 7},
    {"_id": 8, "v": Int64(7)},
    {"_id": 9, "v": 7.5},
    {"_id": 10, "v": Decimal128("12")},
    {"_id": 11, "v": FLOAT_INFINITY},
    {"_id": 12, "v": "ca"},
    {"_id": 13, "v": "cab"},
    {"_id": 14, "v": "cat"},
    {"_id": 15, "v": "cot"},
    {"_id": 16, "v": "Cat"},
    {"_id": 17, "v": "dog\ncat"},
    {"_id": 18, "v": {"k": 1}},
    {"_id": 19, "v": {"k": 2}},
    {"_id": 20, "v": []},
    {"_id": 21, "v": [7]},
    {"_id": 22, "v": [7, 9]},
    {"_id": 23, "v": True},
    {"_id": 24, "v": False},
    {"_id": 25, "v": Binary(b"\x01")},
    {"_id": 26, "v": MinKey()},
    {"_id": 27, "v": MaxKey()},
    {"_id": 28, "v": datetime(2001, 2, 3, tzinfo=timezone.utc)},
    {"_id": 29, "v": "c.t"},
    {"_id": 30, "v": "é"},
    {"_id": 31, "v": "ét"},
    {"_id": 32, "v": "ê"},
    {"_id": 33, "v": "c\x7fz"},
    {"_id": 34, "v": "c a t"},
)


def _union():
    docs = []
    for i in range(600):
        doc = {"_id": i, "a": i, "b": i % 37}
        if i % 97 == 5:
            doc["b"] = "tag%d" % i
        if i == 300:
            doc["b"] = MaxKey()
        if i == 301:
            doc["b"] = None
        docs.append(doc)
    return docs


UNION_DOCS = tuple(_union())


def find_command(collection, test):
    """Build the case's find command: the filter, an _id projection and the hint."""
    cmd = {"find": collection.name, "filter": test.filter, "projection": {"_id": 1}}
    if test.hint:
        cmd["hint"] = test.hint
    return cmd
