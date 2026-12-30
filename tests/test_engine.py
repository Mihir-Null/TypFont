"""Pruning must respect the order and visibility of the shaping program."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from engine import Engine


class PruneTests(unittest.TestCase):
    def test_forward_feedback_and_barrier(self):
        e = Engine()
        e.mark("start", "input", "middle", "out", "barrier", "dead")
        # The second rule's output enables the first one at the next glyph.
        e.ctx([(["middle"], {"input": "out"}, []),
               (["start"], {"input": "middle"}, []),
               (["dead"], {"input": "dead"}, [])], see={"barrier"})
        e.prune(["start", "input", "barrier"])
        self.assertIn("out", e.order)
        self.assertIn("barrier", e.main[0][2])
        self.assertNotIn("dead", e.order)
        self.assertEqual(len(e.main[0][1]), 2)

    def test_reverse_feedback(self):
        e = Engine()
        e.mark("end", "input", "middle", "out")
        e.reverse([({"input": "out"}, ["middle"]), ({"input": "middle"}, ["end"])])
        e.prune(["end", "input"])
        self.assertIn("out", e.order)
        self.assertEqual(len(e.main[0][1]), 2)

    def test_repeated_lookup(self):
        e = Engine()
        e.mark("first", "second", "third", "unused")
        e.simple({"unused": "first"})
        e.simple({"first": "second", "second": "third"})
        e.again(1)
        e.prune(["first"])
        self.assertNotIn("unused", e.order)
        self.assertEqual(e.main[1][:2], ("same", 0))
        self.assertEqual(e.main[0][1]["second"], "third")
        self.assertIn("third", e.order)
