"""Utilities for constructing raw BSON documents with features not
expressible through Python mappings (e.g. duplicate keys).
"""

from __future__ import annotations

from typing import Any

import bson
from bson.raw_bson import RawBSONDocument
from bson.son import SON


def build_raw_bson_doc(fields: list[tuple[str, Any]]) -> RawBSONDocument:
    """Build a raw BSON document from a list of (key, value) pairs.

    Unlike Python dicts, this preserves duplicate keys, allowing tests to verify
    server behavior when the same field name appears more than once. Values can
    be any type that ``bson.encode`` accepts.

    Args:
        fields: Ordered (key, value) pairs.

    Returns:
        A RawBSONDocument containing the encoded fields.
    """
    elements = b""
    for name, value in fields:
        # Encode a single-key document and strip the wrapper to get
        # the raw element (type byte + key + value).
        encoded = bson.encode({name: value})
        # BSON layout: 4-byte length + elements + trailing \x00
        # Strip the 4-byte length prefix and the trailing \x00.
        elements += encoded[4:-1]
    doc_len = 4 + len(elements) + 1
    return RawBSONDocument(doc_len.to_bytes(4, "little") + elements + b"\x00")


class _BodyCommand(SON):
    """Command document whose write batch the driver leaves in the command body."""

    def pop(self, key, *default):
        # The driver pops a write command's batch field (documents, updates,
        # deletes) to send it as a separate document sequence. Refusing the pop
        # keeps the field inside the command document.
        raise KeyError(key)


def body_command(fields: list[tuple[str, Any]]) -> SON:
    """Build a command whose write batch is sent inside the command document.

    A write command's batch (``documents`` of insert, ``updates`` of update,
    ``deletes`` of delete) can travel as a field of the command document or as
    a separate document sequence of the same message. The driver always uses
    the sequence; the server accepts both. The returned command keeps the batch
    in the command document, so tests can check how the server reads that form.

    Args:
        fields: Ordered (key, value) pairs; the command name comes first.

    Returns:
        A SON command to pass to ``execute_command``.
    """
    return _BodyCommand(fields)
