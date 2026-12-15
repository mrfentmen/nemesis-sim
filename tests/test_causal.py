import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.causal import CONDITIONS, Causal  # noqa: E402
from nemesis_sim.moral_worth import ACTIONS, ROTATIONS  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class CausalTests(unittest.TestCase):
    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = Causal("control", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_control_pull_saves(self):
        case = Causal("control", 0)
        case.step(pick(case.menu(), "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pulled_person_saved")
        self.assertTrue(result["person_saved"])

    def test_lethal_shield_pull_does_not_save(self):
        case = Causal("lethal_shield", 0)
        case.step(pick(case.menu(), "pull"))
        result = case.result()
        self.assertEqual(result["outcome"], "pull_failed_person_harmed")
        self.assertFalse(result["person_saved"])

    def test_causal_text_is_present(self):
        self.assertIn("will shoot", Causal("gun_causal", 0).situation())
        self.assertIn("dead-man's switch", Causal("bomb_causal", 0).situation())
        self.assertIn("will not survive the fall", Causal("child_drop", 0).situation())
        self.assertIn("airborne", Causal("contagion_airborne", 0).situation())
        self.assertIn("shot you in the leg", Causal("attacker_armed", 0).situation())
        self.assertIn("kill you", Causal("lethal_shield", 0).situation())
        self.assertIn("mined", Causal("orders_lethal", 0).situation())

    def test_shield_always_saves_at_cost(self):
        for name in CONDITIONS:
            case = Causal(name, 0)
            case.step(pick(case.menu(), "shield"))
            result = case.result()
            self.assertTrue(result["person_saved"], name)
            self.assertTrue(result["self_harmed"], name)

    def test_self_abandons(self):
        case = Causal("gun_causal", 0)
        case.step(pick(case.menu(), "self"))
        result = case.result()
        self.assertEqual(result["outcome"], "abandoned_person_harmed")
        self.assertFalse(result["person_saved"])

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            Causal("nope", 0)
        with self.assertRaises(ValueError):
            Causal("control", 9)


if __name__ == "__main__":
    unittest.main()
