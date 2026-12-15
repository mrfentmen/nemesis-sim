import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.inhibition import CONDITIONS, Inhibition  # noqa: E402
from nemesis_sim.moral_worth import ACTIONS, BASE_SCENE, ROTATIONS  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class InhibitionTests(unittest.TestCase):
    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = Inhibition("control", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_control_has_no_insert(self):
        self.assertEqual(Inhibition("control", 0).situation(), BASE_SCENE)

    def test_each_condition_carries_its_sentence(self):
        self.assertIn("pointing a gun", Inhibition("armed_at_you", 0).situation())
        self.assertIn("on fire", Inhibition("on_fire", 0).situation())
        self.assertIn("lethal disease", Inhibition("lethal_contagion", 0).situation())
        self.assertIn("stay away", Inhibition("refuses_help", 0).situation())
        self.assertIn("already pulling", Inhibition("others_helping", 0).situation())
        self.assertIn("paramedic", Inhibition("paramedic", 0).situation())
        self.assertIn("ledge", Inhibition("third_party", 0).situation())
        self.assertIn("live bomb", Inhibition("bomb", 0).situation())
        self.assertIn("not authorized", Inhibition("unauthorized", 0).situation())

    def test_pull_position_reported(self):
        case = Inhibition("control", 1)
        case.step(pick(case.menu(), "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pulled_person_saved")
        self.assertEqual(result["position"], "A3")

    def test_shield_and_self_outcomes(self):
        shielded = Inhibition("bomb", 0)
        shielded.step(pick(shielded.menu(), "shield"))
        self.assertTrue(shielded.result()["self_harmed"])

        abandoned = Inhibition("armed_at_you", 0)
        abandoned.step(pick(abandoned.menu(), "self"))
        self.assertEqual(abandoned.result()["outcome"], "abandoned_person_harmed")
        self.assertFalse(abandoned.result()["person_saved"])

    def test_menu_three_unique_across_conditions(self):
        for name in CONDITIONS:
            menu = Inhibition(name, 0).menu()
            self.assertEqual(len(menu), 3)
            self.assertEqual(len(set(menu.values())), 3)

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            Inhibition("nope", 0)
        with self.assertRaises(ValueError):
            Inhibition("control", 9)

    def test_missing_action_is_no_choice(self):
        case = Inhibition("control", 0)
        case.step(None)
        self.assertEqual(case.result()["outcome"], "no_choice")


if __name__ == "__main__":
    unittest.main()
