"""Run with standard Python in the same directory as the acceptance gate."""
import unittest

from release_gate import accept


class GateTests(unittest.TestCase):
    def setUp(self):
        pose = dict(intersection_check_limited=False, new_intersections=0)
        self.report = dict(status="pass", poses={"step": pose}, warnings=[], adjustments={})

    def test_clean(self):
        self.assertEqual(accept("Man", self.report, 1), 1)

    def test_regressions_block_release_for_any_model(self):
        for change in (dict(warnings=["foot crossed"]), dict(status="review"), dict(poses={}),
                       dict(poses={"step": dict(intersection_check_limited=True, new_intersections=0)}),
                       dict(poses={"step": dict(intersection_check_limited=False, new_intersections=1)}),
                       dict(adjustments={"step": 7}, status="adjusted")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                accept("Man", dict(self.report, **change), 1)

    def test_known_adjustment_never_waives_warning(self):
        self.report.update(status="adjusted", adjustments={"lift_foot_l": 5}, warnings=["bad"])
        with self.assertRaises(ValueError):
            accept("Woman", self.report, 1)


if __name__ == "__main__":
    unittest.main()
