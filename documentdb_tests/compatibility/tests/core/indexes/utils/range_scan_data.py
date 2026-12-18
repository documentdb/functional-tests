"""Shared data sets and helpers for the split index range tests.

The data sets hold one document per value class the range tests read. The
helpers run a hinted find with the projection the tests compare and group a
sorted result by its sort-key values, so that documents with equal sort keys
compare as one group whose order is not defined.
"""

from datetime import datetime, timezone

import bson
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, Regex, Timestamp
from bson.raw_bson import RawBSONDocument

from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)


class _Undefined:
    """Marks a BSON undefined value, which has no Python type in the driver."""


UNDEFINED = _Undefined()


def _elements(doc):
    out = b""
    items = doc.items() if isinstance(doc, dict) else ((str(i), v) for i, v in enumerate(doc))
    for key, value in items:
        name = key.encode() + b"\x00"
        if value is UNDEFINED:
            out += b"\x06" + name
        elif isinstance(value, (dict, list)):
            body = _elements(value)
            kind = b"\x03" if isinstance(value, dict) else b"\x04"
            out += kind + name + (len(body) + 5).to_bytes(4, "little") + body + b"\x00"
        else:
            out += bson.encode({key: value})[4:-1]
    return out


def raw_doc(doc):
    """Encode a document that may hold UNDEFINED values as raw BSON."""
    body = _elements(doc)
    return RawBSONDocument((len(body) + 5).to_bytes(4, "little") + body + b"\x00")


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

ARRAY_DOCS = (
    {"_id": 1, "v": [1, 30]},
    {"_id": 2, "v": [4, 4]},
    {"_id": 3, "v": [-2, 50]},
    {"_id": 4, "v": ["cab", 9]},
    {"_id": 5, "v": ["dot", "cot"]},
    {"_id": 6, "v": []},
    {"_id": 7, "v": 4},
    {"_id": 8, "v": [None, 8]},
    {"_id": 9, "v": [True, 2.5]},
    {"_id": 10},
)

TYPED_DOCS = (
    {"_id": 1, "v": Regex("^q")},
    {"_id": 2, "v": Timestamp(5, 1)},
    {"_id": 3, "v": datetime(1999, 1, 1, tzinfo=timezone.utc)},
    {"_id": 4, "v": "q"},
    {"_id": 5, "v": 3},
)

CODE_DOCS = (
    {"_id": 1, "v": Code("return 1", None)},
    {"_id": 2, "v": "return 1"},
)

SECOND_FIELD_DOCS = (
    {"_id": 1, "v": 7},
    {"_id": 2, "v": 8, "w": 1},
    {"_id": 3, "v": 9},
    {"_id": 4, "w": 2},
    {"_id": 5, "v": None},
)

_SPARSE_DOCS = (
    {"_id": 1, "s": 1},
    {"_id": 2, "s": {"k": 1}},
    {"_id": 3, "s": None},
    {"_id": 4},
    {"_id": 5, "s": [4, 5]},
    {"_id": 6, "s": [None]},
    {"_id": 7, "s": UNDEFINED},
    {"_id": 8, "s": [UNDEFINED]},
)
SPARSE_DOCS = tuple(raw_doc(doc) for doc in _SPARSE_DOCS)

_SPARSE_PAIR_DOCS = (
    {"_id": 1, "s": 1, "t": 1},
    {"_id": 2, "s": {"k": 1}, "t": 1},
    {"_id": 3, "s": None, "t": 1},
    {"_id": 4, "t": 1},
    {"_id": 5, "s": 2, "t": [6, 7]},
    {"_id": 6, "s": UNDEFINED, "t": 1},
    {"_id": 7, "s": [UNDEFINED], "t": 1},
    {"_id": 8, "s": [3, 4], "t": 1},
)
SPARSE_PAIR_DOCS = tuple(raw_doc(doc) for doc in _SPARSE_PAIR_DOCS)

_SPARSE_PATH_DOCS = (
    {"_id": 1, "s": {"m": [{"n": {"o": 1}}]}},
    {"_id": 2, "s": {"m": [{"n": {"o": {"z": 1}}}]}},
    {"_id": 3, "s": {"m": [{"n": {"o": None}}]}},
    {"_id": 4, "s": {"m": [{"n": {}}]}},
    {"_id": 5, "s": [{"m": [{"n": {"o": 2}}]}]},
    {"_id": 6},
    {"_id": 7, "s": {"m": [{"n": {"o": UNDEFINED}}]}},
)
SPARSE_PATH_DOCS = tuple(raw_doc(doc) for doc in _SPARSE_PATH_DOCS)

_UNDEFINED_DOCS = (
    {"_id": 1, "v": UNDEFINED},
    {"_id": 2, "v": None},
    {"_id": 3},
    {"_id": 4, "v": [None, UNDEFINED]},
    {"_id": 5, "v": [1, UNDEFINED]},
    {"_id": 6, "v": 1},
    {"_id": 7, "v": [1, 2]},
)
UNDEFINED_DOCS = tuple(raw_doc(doc) for doc in _UNDEFINED_DOCS)

SPARSE_EXISTS_DOCS = (
    {"_id": 1},
    {"_id": 2, "s": 1},
    {"_id": 3, "s": {"k": 1}, "t": 1},
)

SPARSE_ELEMENT_DOCS = (
    {"_id": 1, "s": [{}]},
    {"_id": 2, "s": [{"k": 1}]},
    {"_id": 3, "s": [{"k": [1]}]},
)


def _pairs():
    docs = []
    for p in [0, 1, 2, 3]:
        for q in [0, 1, 2, 3, "m", None]:
            docs.append({"_id": len(docs) + 1, "p": p, "q": q})
    docs.append({"_id": len(docs) + 1, "p": "s", "q": 1})
    docs.append({"_id": len(docs) + 1, "q": 2})
    return docs


def _pair_arrays():
    docs = []
    for p in [0, 1, 2, 3]:
        for q in [[0, 1], [2, 3], [1, "m"], [None, 2]]:
            docs.append({"_id": len(docs) + 1, "p": p, "q": q})
    return docs


def _triples():
    docs = []
    for p in [1, 2]:
        for q in [1, 2, 3]:
            for r in [1, 2]:
                docs.append({"_id": len(docs) + 1, "p": p, "q": q, "r": r})
    return docs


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


PAIR_DOCS = tuple(_pairs())
PAIR_ARRAY_DOCS = tuple(_pair_arrays())
TRIPLE_DOCS = tuple(_triples())
UNION_DOCS = tuple(_union())


def docs(name):
    """Return the documents of a data set by its name."""
    return globals()[name]


def sort_projection(keys):
    """Projection that keeps _id and the sort-key fields."""
    proj = {"_id": 1}
    proj.update({key: 1 for key in keys})
    return proj


def find_command(collection, test):
    """Build the case's find command.

    Unsorted cases project _id only; sorted cases also keep the sort-key
    fields, which sort_groups reads.
    """
    cmd = {"find": collection.name, "filter": test.filter}
    if test.sort:
        cmd["sort"] = test.sort
        cmd["projection"] = sort_projection(list(test.sort))
    else:
        cmd["projection"] = {"_id": 1}
    if test.hint:
        cmd["hint"] = test.hint
    return cmd


def sort_groups(keys):
    """Transform a sorted result into runs of equal sort keys, each run as sorted _ids."""

    def transform(result):
        groups, last = [], object()
        for doc in result:
            key = [doc.get(k) for k in keys]
            if groups and key == last:
                groups[-1].append(doc["_id"])
            else:
                groups.append([doc["_id"]])
            last = key
        return [sorted(group) for group in groups]

    return transform
