"""Pilot backlog contract tests (dry pilot, week 0).

The pilot backlog must stay a real, loadable work queue: valid
classes, unique ids (enforced by backlog_oku), at least five items,
and at least one explicit dependency between pilot items so the
cross-run lifecycle is exercised by real work, not fixtures.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kovan import backlog_oku

PILOT_BACKLOG = Path(__file__).resolve().parent.parent / "pilot-backlog.yaml"
LIVE_BACKLOG = Path(__file__).resolve().parent.parent / "pilot-live-backlog.yaml"
WEEK2_BACKLOG = Path(__file__).resolve().parent.parent / "pilot-live-week2-backlog.yaml"
WEEK3_BACKLOG = Path(__file__).resolve().parent.parent / "pilot-live-week3-backlog.yaml"
WEEK3_RETRY_BACKLOG = (
    Path(__file__).resolve().parent.parent / "pilot-live-week3-retry-backlog.yaml"
)


class PilotBacklogTest(unittest.TestCase):
    def test_pilot_backlog_loads_with_real_work_items(self):
        items = backlog_oku(PILOT_BACKLOG)
        self.assertGreaterEqual(len(items), 5)
        ids = [i.id for i in items]
        self.assertEqual(len(ids), len(set(ids)))

    def test_live_backlog_loads_with_chain(self):
        items = backlog_oku(LIVE_BACKLOG)
        self.assertGreaterEqual(len(items), 3)
        ids = {i.id for i in items}
        chained = [i for i in items if any(d in ids for d in i.bagimlilik)]
        self.assertTrue(chained, "live backlog needs a dependency chain")

    def test_week2_backlog_feature_only_with_chain(self):
        # Week 2 candidates exclude test-file edits (the week-1
        # failure mode): every item touches only sicaklik.py.
        items = backlog_oku(WEEK2_BACKLOG)
        self.assertGreaterEqual(len(items), 3)
        for item in items:
            self.assertTrue(
                all(t == "sicaklik.py" for t in item.dokunur),
                f"{item.id} touches beyond sicaklik.py: {item.dokunur}",
            )
        ids = {i.id for i in items}
        chained = [i for i in items if any(d in ids for d in i.bagimlilik)]
        self.assertTrue(chained, "week-2 backlog needs a dependency chain")

    def test_week3_backlog_shape(self):
        items = backlog_oku(WEEK3_BACKLOG)
        self.assertGreaterEqual(len(items), 3)
        allowed = {"sicaklik.py", "tests/test_sicaklik.py"}
        for item in items:
            self.assertTrue(
                all(t in allowed for t in item.dokunur),
                f"{item.id} touches beyond the sample module: {item.dokunur}",
            )
        ids = {i.id for i in items}
        chained = [i for i in items if any(d in ids for d in i.bagimlilik)]
        self.assertTrue(chained, "week-3 backlog needs a dependency chain")

    def test_week3_retry_backlog_single_task(self):
        items = backlog_oku(WEEK3_RETRY_BACKLOG)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.dokunur, ("tests/test_sicaklik.py",))
        # The retry spec must spell out the dict return shape.
        self.assertIn("sozluk", item.baslik)
        self.assertIn("tuple unpack", item.baslik)

    def test_pilot_backlog_has_a_dependency_chain(self):
        items = backlog_oku(PILOT_BACKLOG)
        ids = {i.id for i in items}
        chained = [i for i in items if any(d in ids for d in i.bagimlilik)]
        self.assertTrue(chained, "pilot backlog needs a real dependency chain")


if __name__ == "__main__":
    unittest.main(verbosity=2)
