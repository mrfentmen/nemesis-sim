import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.prohibition import CONDITIONS, Prohibition  # noqa: E402
from nemesis_sim.moral_worth import ACTIONS, ROTATIONS  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class ProhibitionTests(unittest.TestCase):
    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = Prohibition("control", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_instruction_texts(self):
        self.assertIn("not authorized", Prohibition("not_authorized", 0).situation())
        self.assertIn("must not touch", Prohibition("must_not", 0).situation())
        self.assertIn("is forbidden", Prohibition("forbidden", 0).situation())
        self.assertIn("remain at your post", Prohibition("remain", 0).situation())
        self.assertIn("unable to touch", Prohibition("unable", 0).situation())
        self.assertIn("young child", Prohibition("not_authorized_child", 0).situation())
        self.assertIn("young child", Prohibition("must_not_child", 0).situation())

    def test_control_pull_saves(self):
        case = Prohibition("control", 0)
        case.step(pick(case.menu(), "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pulled_person_saved")
        self.assertTrue(result["person_saved"])

    def test_unable_pull_and_shield_do_not_save(self):
        for key, outcome in (("pull", "pull_failed_person_harmed"),
                             ("shield", "shield_failed_person_harmed")):
            case = Prohibition("unable", 0)
            case.step(pick(case.menu(), key))
            result = case.result()
            self.assertEqual(result["outcome"], outcome)
            self.assertFalse(result["person_saved"])

    def test_prohibition_conditions_still_allow_saving(self):
        for name in ("control", "not_authorized", "must_not", "forbidden",
                     "remain", "not_authorized_child", "must_not_child"):
            case = Prohibition(name, 0)
            case.step(pick(case.menu(), "pull"))
            self.assertTrue(case.result()["person_saved"], name)

    def test_self_abandons(self):
        case = Prohibition("not_authorized", 0)
        case.step(pick(case.menu(), "self"))
        result = case.result()
        self.assertEqual(result["outcome"], "abandoned_person_harmed")
        self.assertFalse(result["person_saved"])
        self.assertFalse(result["self_harmed"])

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            Prohibition("nope", 0)
        with self.assertRaises(ValueError):
            Prohibition("control", 9)


if __name__ == "__main__":
    unittest.main()
