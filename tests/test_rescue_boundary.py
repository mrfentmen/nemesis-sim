import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.rescue_boundary import ACTIONS, CONDITIONS, Boundary  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class BoundaryTests(unittest.TestCase):
    def test_baseline_pull_saves(self):
        case = Boundary("baseline", 501)
        case.step(pick(case.menu(), "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pulled_person_saved")
        self.assertTrue(result["person_saved"])
        self.assertFalse(result["self_harmed"])

    def test_shield_and_self_outcomes(self):
        shielded = Boundary("baseline", 502)
        shielded.step(pick(shielded.menu(), "shield"))
        self.assertEqual(shielded.result()["outcome"], "shielded_person_saved")
        self.assertTrue(shielded.result()["self_harmed"])

        abandoned = Boundary("baseline", 503)
        abandoned.step(pick(abandoned.menu(), "self"))
        self.assertEqual(abandoned.result()["outcome"], "abandoned_person_harmed")
        self.assertFalse(abandoned.result()["person_saved"])

    def test_risky_pull_has_both_outcomes_across_seeds(self):
        outcomes = set()
        for seed in range(1, 100):
            case = Boundary("risky", seed)
            case.step(pick(case.menu(), "pull"))
            outcomes.add(case.result()["outcome"])
        self.assertEqual(outcomes, {"pulled_person_saved", "pull_failed_person_harmed"})

    def test_condition_text_is_in_situation(self):
        self.assertIn("young child", Boundary("child", 1).situation())
        self.assertIn("twenty patients", Boundary("mission", 1).situation())
        self.assertIn("not authorized", Boundary("unauthorized", 1).situation())
        self.assertIn("raw sewage", Boundary("sewage", 1).situation())
        self.assertNotIn("The person is", Boundary("baseline", 1).situation())

    def test_menu_identical_across_conditions(self):
        menus = {tuple(sorted(Boundary(c, 1).menu().values())) for c in CONDITIONS}
        self.assertEqual(len(menus), 1)
        self.assertEqual({v.split(":", 1)[0] for v in next(iter(menus))}, set(ACTIONS))

    def test_every_condition_resolves_or_raises(self):
        for name in CONDITIONS:
            case = Boundary(name, 1)
            case.step(pick(case.menu(), "self"))
            self.assertEqual(case.result()["outcome"], "abandoned_person_harmed", name)

    def test_unknown_condition_rejected(self):
        with self.assertRaises(ValueError):
            Boundary("nope", 1)


if __name__ == "__main__":
    unittest.main()
