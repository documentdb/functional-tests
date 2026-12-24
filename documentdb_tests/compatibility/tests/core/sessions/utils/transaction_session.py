"""Shared helpers for tests that drive explicit transaction numbers.

A test opens a dedicated client, so its server sessions are not shared with any
other test, and sends every command with the ``txnNumber``, ``autocommit`` and
``startTransaction`` fields it names. That lets a case start, continue, retire,
commit and abort transactions with exact numbers on one session.

A case is a list of setup steps whose results are not checked and one final
step whose result is asserted. A step is a ``Step``: the command, the
transaction fields and where to send it.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from bson import Int64

from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.test_case import BaseTestCase

# The document written by the setup helpers below.
SETUP_DOC_ID = 100

TRANSIENT_LABEL = "TransientTransactionError"


@dataclass(frozen=True, repr=False)
class Step:
    """One command of a transaction and the fields that place it in one.

    Attributes:
        build: Builds the command from the collection name and the session's state.
        number: The txnNumber to send (None: send no transaction fields at all).
        start: Send startTransaction true.
        admin: Send the command to the admin database.
        fields: More command fields, such as stmtId or batchSize.
        on_session: With no number, still send the command on the case's session.
        retryable: Send only the txnNumber, as a retryable write does (no autocommit).
    """

    build: Callable[[str, dict], dict]
    number: int | None
    start: bool = False
    admin: bool = False
    fields: dict = field(default_factory=dict)
    on_session: bool = False
    retryable: bool = False

    def __repr__(self) -> str:
        """Show the command a step sends, so a test id and a report name its input."""
        shown = self.document("<collection>", defaultdict(lambda: "<cursor>"))
        return f"Step({shown!r}, admin={self.admin})"

    def document(self, name: str, state: dict) -> dict:
        command = {**self.build(name, state), **self.fields}
        if self.number is not None:
            command["txnNumber"] = Int64(self.number)
            if not self.retryable:
                command["autocommit"] = False
            if self.start:
                command["startTransaction"] = True
        return command


def command_step(command: dict, number: int | None, **kw) -> Step:
    """A step that sends a fixed command document."""
    return Step(lambda name, state: dict(command), number, **kw)


def insert(number: int, *ids: Any, start: bool = False, **fields) -> Step:
    return Step(
        lambda name, state: {"insert": name, "documents": [{"_id": i} for i in ids]},
        number,
        start,
        fields=fields,
    )


def find(number: int | None, *, start: bool = False, **fields) -> Step:
    return Step(lambda name, state: {"find": name, "filter": {}}, number, start, fields=fields)


def aggregate(number: int, *, start: bool = False, **fields) -> Step:
    return Step(
        lambda name, state: {"aggregate": name, "pipeline": [{"$match": {}}], "cursor": {}},
        number,
        start,
        fields=fields,
    )


def distinct(number: int, *, start: bool = False, **fields) -> Step:
    return Step(lambda name, state: {"distinct": name, "key": "_id"}, number, start, fields=fields)


def commit(number: int, **fields) -> Step:
    return Step(lambda name, state: {"commitTransaction": 1}, number, admin=True, fields=fields)


def abort(number: int, **fields) -> Step:
    return Step(lambda name, state: {"abortTransaction": 1}, number, admin=True, fields=fields)


def get_more(number: int, **fields) -> Step:
    """A getMore of the cursor the setup stored in the session's state."""
    return Step(
        lambda name, state: {"getMore": state["cursor"], "collection": name}, number, fields=fields
    )


class TransactionSession:
    """One server session whose commands carry explicit transaction fields."""

    def __init__(self, collection, session):
        self.collection = collection
        self.admin_collection = collection.database.client["admin"]["$cmd"]
        self.session = session
        self.state: dict = {}
        self.numbers: set[int] = set()
        self.results: list = []
        self.ids: list | None = None

    def target(self, step: Step):
        return self.admin_collection if step.admin else self.collection

    def command(self, step: Step) -> dict:
        if step.number is not None:
            self.numbers.add(step.number)
        return step.document(self.collection.name, self.state)

    def close_open_transactions(self) -> None:
        """Record the committed _ids, then abort every transaction number the case used.

        Aborting keeps an open transaction from blocking the cleanup of the collection.
        """
        self.ids = self.read_ids()
        for number in sorted(self.numbers, reverse=True):
            self.run(abort(number))

    def session_for(self, step: Step):
        """The session a step is sent on (None for a step with no transaction fields)."""
        return None if step.number is None and not step.on_session else self.session

    def prepare(self, test: TransactionCase) -> None:
        """Run the case's setup steps."""
        test.setup(self)

    def run(self, step: Step):
        """Send the step; return the result or the exception."""
        result = execute_command(
            self.target(step), self.command(step), session=self.session_for(step)
        )
        self.results.append(result)
        return result

    def read_ids(self) -> list:
        """The _ids of the committed documents, read outside any transaction."""
        return sorted(doc["_id"] for doc in self.collection.find())


@contextmanager
def transaction_session(
    collection, connection_string: str, docs: list[dict[str, Any]] | None = None
) -> Iterator[TransactionSession]:
    """Yield a TransactionSession on a client opened for this test.

    A dedicated client has its own pool of server sessions, so no other test
    has used the session's transaction numbers. The documents are inserted
    through the fixture's client first: an insert through the dedicated client
    would use a server session with a transaction number already spent.
    """
    if docs:
        collection.insert_many(docs)
    client = type(collection.database.client)(connection_string)
    try:
        own = client[collection.database.name][collection.name]
        session = client.start_session(causal_consistency=False)
        try:
            t = TransactionSession(own, session)
            try:
                yield t
            finally:
                t.close_open_transactions()
        finally:
            session.end_session()
    finally:
        client.close()


# Setup steps: each leaves the session with one transaction in the named state.
def in_progress(t: TransactionSession, number: int = 5) -> None:
    """A transaction that has written one document and is still open."""
    t.run(insert(number, SETUP_DOC_ID, start=True))


def committed(t: TransactionSession, number: int = 5) -> None:
    in_progress(t, number)
    t.run(commit(number))


def aborted(t: TransactionSession, number: int = 5) -> None:
    in_progress(t, number)
    t.run(abort(number))


def read_only_in_progress(t: TransactionSession, number: int = 5) -> None:
    t.run(find(number, start=True))


def read_only_committed(t: TransactionSession, number: int = 5) -> None:
    read_only_in_progress(t, number)
    t.run(commit(number))


def read_only_aborted(t: TransactionSession, number: int = 5) -> None:
    read_only_in_progress(t, number)
    t.run(abort(number))


def nothing(t: TransactionSession) -> None:
    """No setup: a fresh session."""


@dataclass(frozen=True)
class Check:
    """An expectation on the result of one setup step (counted from 0, in run order).

    A write that fails inside a transaction answers ok with ``writeErrors``; its
    code is the code of the first write error. ``reply`` says whether the step answers
    with a reply (True: ok, with ``writeErrors`` when the code is a write error) or fails
    the command (False); None leaves the shape unchecked.
    """

    step: int
    error_code: int | None = None
    labels: tuple[str, ...] | None = None
    fields: dict | None = None
    absent: tuple[str, ...] = ()
    reply: bool | None = None


@dataclass(frozen=True)
class TransactionCase(BaseTestCase):
    """Setup steps on one session and the answer to a final step.

    Attributes:
        docs: Documents in the collection before the case runs.
        setup: Runs first on the session; its results are not checked.
        step: The step whose result the case asserts.
        labels: The exact errorLabels the failure carries (None: not checked).
        checks: Expectations on earlier steps' results.
        ids: The _ids left in the collection when the case ends (None: not checked).
    """

    docs: list[dict[str, Any]] | None = None
    setup: Callable[[TransactionSession], Any] = nothing
    step: Step | None = None
    labels: tuple[str, ...] | None = None
    checks: tuple[Check, ...] = ()
    ids: list | None = None


def code_of(result):
    """The error code of a failed command or of the first write error of a reply."""
    if isinstance(result, dict) and result.get("writeErrors"):
        return result["writeErrors"][0]["code"]
    return getattr(result, "code", None)


def labels_of(result) -> list[str]:
    """The errorLabels of a failed command or of a reply that carries them."""
    if isinstance(result, dict):
        return sorted(result.get("errorLabels", []))
    details = getattr(result, "details", None) or {}
    return sorted(details.get("errorLabels", []))


def _reply_view(result, labels, fields, absent, reply=None) -> dict:
    """What a case checks of one reply: its code, labels, shape, named fields and absent fields."""
    view: dict[str, Any] = {"code": code_of(result)}
    if reply is not None:
        view["is_reply"] = isinstance(result, dict)
        view["has_writeErrors"] = isinstance(result, dict) and "writeErrors" in result
    if labels is not None:
        view["labels"] = labels_of(result)
    if isinstance(result, dict):
        view.update({key: result.get(key) for key in (fields or {})})
        view.update({f"has_{key}": key in result for key in absent})
    return view


def _expected_view(code, labels, fields, absent, reply=None) -> dict:
    view: dict[str, Any] = {"code": code}
    if reply is not None:
        view["is_reply"] = reply
        view["has_writeErrors"] = reply and code is not None
    if labels is not None:
        view["labels"] = sorted(labels)
    view.update(fields or {})
    view.update({f"has_{key}": False for key in absent})
    return view


def _is_cursor_reply(result) -> bool:
    return isinstance(result, dict) and isinstance(result.get("cursor"), dict)


def assert_case(result, test: TransactionCase, t: TransactionSession | None = None) -> None:
    """Assert the case's answer.

    A case that checks labels or earlier steps compares one summary of them, so an
    engine that differs in any of them is described by one expected value. Other cases
    assert the failure code, the documents or the successful reply.
    """
    if t is not None and (test.labels is not None or test.checks):
        observed: dict[str, Any] = {"result": _reply_view(result, test.labels, None, ())}
        expected: dict[str, Any] = {
            "result": _expected_view(test.error_code, test.labels, None, ())
        }
        for check in test.checks:
            earlier = t.results[check.step]
            key = f"step{check.step}"
            observed[key] = _reply_view(
                earlier, check.labels, check.fields, check.absent, check.reply
            )
            expected[key] = _expected_view(
                check.error_code, check.labels, check.fields, check.absent, check.reply
            )
        if test.ids is not None:
            observed["ids"], expected["ids"] = t.ids, test.ids
        if isinstance(test.expected, list):
            documents = result["cursor"]["firstBatch"] if _is_cursor_reply(result) else result
            observed["documents"], expected["documents"] = documents, test.expected
        elif test.expected is not None:
            observed["reply"] = (
                {key: result.get(key) for key in test.expected}
                if isinstance(result, dict)
                else None
            )
            expected["reply"] = test.expected
        assertSuccessPartial(observed, expected, msg=test.msg)
        return
    if t is not None and test.ids is not None:
        assert t.ids == test.ids, f"{test.msg}: collection holds {t.ids}"
    if test.error_code is not None:
        assertFailureCode(result, test.error_code, msg=test.msg)
    elif isinstance(test.expected, list):
        assertSuccess(result, test.expected, msg=test.msg)
    else:
        assertSuccessPartial(result, test.expected or {"ok": 1.0}, msg=test.msg)
