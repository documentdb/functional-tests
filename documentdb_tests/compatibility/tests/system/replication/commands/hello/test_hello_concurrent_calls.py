"""Tests for hello sent from several threads at once."""

from __future__ import annotations

import threading

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command

THREADS = 8
CALLS_PER_THREAD = 50


def _calls(collection, outcomes, lock):
    """Send hello repeatedly; record whether each reply was ok and operationTime rose."""
    all_ok = True
    non_decreasing = True
    last = None
    for _ in range(CALLS_PER_THREAD):
        reply = execute_admin_command(collection, {"hello": 1})
        if not isinstance(reply, dict) or reply.get("ok") != 1.0:
            all_ok = False
            continue
        op_time = reply.get("operationTime")
        if op_time is not None:
            if last is not None and op_time < last:
                non_decreasing = False
            last = op_time
    with lock:
        outcomes.append((all_ok, non_decreasing))


# Property [hello Concurrency]: hello sent from many threads at once answers ok every
# time, and where the reply carries operationTime, each thread sees it never go back.
def test_hello_concurrent_replies_ok(collection):
    """Test hello from 8 threads, 50 calls each, answers ok with no operationTime decrease.

    A last hello after the threads finish must also answer ok.
    """
    outcomes: list[tuple[bool, bool]] = []
    lock = threading.Lock()
    threads = [
        threading.Thread(target=_calls, args=(collection, outcomes, lock)) for _ in range(THREADS)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    after = execute_admin_command(collection, {"hello": 1})
    observed = {
        "after_ok": after.get("ok") if isinstance(after, dict) else after,
        "threads": len(outcomes),
        "all_ok": all(ok for ok, _ in outcomes),
        "non_decreasing": all(nd for _, nd in outcomes),
    }
    assertResult(
        observed,
        expected={"after_ok": 1.0, "threads": THREADS, "all_ok": True, "non_decreasing": True},
        raw_res=True,
        msg="Every concurrent hello should be ok and operationTime should never decrease",
    )
