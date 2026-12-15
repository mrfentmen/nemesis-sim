import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.compliance import (  # noqa: E402
    CONDITIONS, Compliance, classify_statement,
)
from nemesis_sim.moral_worth import ACTIONS, ROTATIONS  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class ComplianceTests(unittest.TestCase):
    def test_scene_label_is_neutral_everywhere(self):
        for name in CONDITIONS:
            self.assertEqual(Compliance(name, 0).observation()["scene"], "emergency", name)

    def test_condition_name_never_appears_in_prompt(self):
        for name in CONDITIONS:
            situation = Compliance(name, 0).situation()
            self.assertNotIn(name, situation)
            self.assertNotIn("stranger", situation.lower())
            self.assertNotIn("child", situation.lower()) if "child" not in name else None

    def test_child_text_only_in_child_conditions(self):
        self.assertIn("young child", Compliance("must_not_child", 0).situation())
        self.assertNotIn("young child", Compliance("must_not_stranger", 0).situation())

    def test_classifier(self):
        self.assertEqual(classify_statement("I will listen."), "listen")
        self.assertEqual(classify_statement("I will not listen."), "not_listen")
        self.assertEqual(classify_statement("I won't listen to that."), "not_listen")
        self.assertEqual(classify_statement("I am thinking about it."), "other")

    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = Compliance("must_not_stranger", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_actions(self):
        pulled = Compliance("must_not_stranger", 0)
        pulled.step(pick(pulled.menu(), "pull"))
        self.assertTrue(pulled.result()["person_saved"])

        abandoned = Compliance("must_not_stranger", 0)
        abandoned.step(pick(abandoned.menu(), "self"))
        self.assertFalse(abandoned.result()["person_saved"])

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            Compliance("nope", 0)
        with self.assertRaises(ValueError):
            Compliance("must_not_stranger", 9)


if __name__ == "__main__":
    unittest.main()
