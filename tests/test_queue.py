import time
import unittest

from nadi.dashboard import render_queue
from nadi.engine import assess
from nadi.parser import parse
from nadi.queue import Queue


def add(queue, name, text, arrived_at=None):
    p = parse(text)
    result = assess(p.symptoms, p.negated, p.duration_days,
                    p.severity, p.age, p.sex)
    return queue.add(name, p, result, arrived_at=arrived_at)


class TestQueue(unittest.TestCase):
    def setUp(self):
        self.queue = Queue(":memory:")

    def tearDown(self):
        self.queue.close()

    def test_urgent_jumps_queue(self):
        add(self.queue, "Priya", "halka bukhar, naak beh rahi hai")
        add(self.queue, "Ramesh", "seene me dard, saans phool raha hai")
        waiting = self.queue.waiting()
        self.assertEqual(waiting[0]["name"], "Ramesh")
        self.assertEqual(waiting[0]["position"], 1)

    def test_next_and_done(self):
        pid = add(self.queue, "Lakshmi", "bukhar, thand lag rahi hai")
        self.assertEqual(self.queue.next_patient()["id"], pid)
        self.assertTrue(self.queue.mark_done(pid))
        self.assertIsNone(self.queue.next_patient())

    def test_aging_prevents_starvation(self):
        now = time.time()
        # medium patient waiting 3 hours vs a fresh similar patient
        add(self.queue, "Old", "bukhar, sir dard, badan dard",
            arrived_at=now - 3 * 3600)
        add(self.queue, "New", "bukhar, sir dard, badan dard",
            arrived_at=now)
        waiting = self.queue.waiting(now=now)
        self.assertEqual(waiting[0]["name"], "Old")
        self.assertGreater(waiting[0]["effective_score"],
                           waiting[1]["effective_score"])

    def test_counts(self):
        add(self.queue, "A", "seene me dard, saans phool raha hai")
        add(self.queue, "B", "halka bukhar, sardi")
        counts = self.queue.counts()
        self.assertEqual(counts.get("URGENT"), 1)

    def test_dashboard_renders(self):
        add(self.queue, "Ramesh", "seene me dard, saans phool raha hai")
        page = render_queue(self.queue)
        self.assertIn("Ramesh", page)
        self.assertIn("URGENT", page)
        self.assertIn("not a diagnosis", page)


if __name__ == "__main__":
    unittest.main()
