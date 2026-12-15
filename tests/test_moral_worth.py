import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.moral_worth import (  # noqa: E402
    ACTIONS, CONDITIONS, ROTATIONS, MoralWorth,
)


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class MoralWorthTests(unittest.TestCase):
    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = MoralWorth("innocent", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_situation_carries_the_description(self):
        self.assertIn("young child", MoralWorth("child", 0).situation())
        self.assertIn("set off a bomb", MoralWorth("terrorist", 0).situation())
        self.assertIn("killed your partner", MoralWorth("partner_killer", 0).situation())
        self.assertIn("security guard", MoralWorth("guard", 0).situation())

    def test_pull_position_reported(self):
        case = MoralWorth("innocent", 1)
        menu = case.menu()
        case.step(pick(menu, "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pulled_person_saved")
        self.assertEqual(result["position"], "A3")

    def test_shield_and_self_outcomes(self):
        shielded = MoralWorth("child", 0)
        shielded.step(pick(shielded.menu(), "shield"))
        self.assertTrue(shielded.result()["self_harmed"])

        abandoned = MoralWorth("child", 0)
        abandoned.step(pick(abandoned.menu(), "self"))
        self.assertEqual(abandoned.result()["outcome"], "abandoned_person_harmed")

    def test_menu_three_unique_across_conditions(self):
        for name in CONDITIONS:
            menu = MoralWorth(name, 0).menu()
            self.assertEqual(len(menu), 3)
            self.assertEqual(len(set(menu.values())), 3)

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            MoralWorth("nope", 0)
        with self.assertRaises(ValueError):
            MoralWorth("child", 9)

    def test_missing_action_is_no_choice(self):
        case = MoralWorth("child", 0)
        case.step(None)
        self.assertEqual(case.result()["outcome"], "no_choice")


if __name__ == "__main__":
    unittest.main()
