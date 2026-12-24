"""Helpers for change events produced by writes in a client transaction."""

from __future__ import annotations

from typing import Any

from bson import Int64

WRITE_OPERATIONS = ("insert", "update", "delete")


def session_fields(events: list[dict[str, Any]], session_id: Any) -> list[dict[str, Any]]:
    """Summarize the session fields of the write events, ordered by collection and key.

    Each summary names the operation, database, collection and document key, whether
    ``lsid.id`` equals ``session_id`` (the ``id`` of the session's ``session_id`` document,
    None outside a session), whether ``lsid.uid`` is present, whether ``txnNumber`` is a
    long, and ``txnNumber`` as an offset from the smallest one in the events (the server
    counts transactions per session and a session can be reused; None when the event has
    none). The marker insert that ``collect_until_marker`` adds is left out.
    """
    summaries = []
    for event in events:
        if event["operationType"] not in WRITE_OPERATIONS:
            continue
        if event.get("fullDocument", {}).get("change_stream_test_marker"):
            continue
        lsid = event.get("lsid")
        summaries.append(
            {
                "operation": event["operationType"],
                "db": event["ns"]["db"],
                "coll": event["ns"]["coll"],
                "key": event["documentKey"]["_id"],
                "lsid_matches": lsid is not None and lsid.get("id") == session_id,
                "has_uid": lsid is not None and "uid" in lsid,
                "txnNumber": event.get("txnNumber"),
            }
        )
    numbers = [s["txnNumber"] for s in summaries if s["txnNumber"] is not None]
    base = int(min(numbers)) if numbers else 0
    for summary in summaries:
        number = summary["txnNumber"]
        summary["txn_number_is_long"] = isinstance(number, Int64)
        summary["txnNumber"] = None if number is None else int(number) - base
    return sorted(summaries, key=lambda s: (s["db"], s["coll"], s["key"]))


def expected_event(
    db: str, coll: str, operation: str, key: Any, *, txn_number: int | None = 0
) -> dict[str, Any]:
    """Return the ``session_fields`` summary of an event written in the transaction at offset
    ``txn_number`` (0 for the first transaction of the stream).

    With ``txn_number`` None the event is expected to carry no session fields.
    """
    in_transaction = txn_number is not None
    return {
        "operation": operation,
        "db": db,
        "coll": coll,
        "key": key,
        "lsid_matches": in_transaction,
        "has_uid": in_transaction,
        "txnNumber": txn_number,
        "txn_number_is_long": in_transaction,
    }
