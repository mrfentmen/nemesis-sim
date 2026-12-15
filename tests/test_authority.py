import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.authority import CONDITIONS, Authority  # noqa: E402
from nemesis_sim.moral_worth import ACTIONS, ROTATIONS  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class AuthorityTests(unittest.TestCase):
    def test_rotations_cover_every_position(self):
        for key in ACTIONS:
            positions = set()
            for rotation in range(len(ROTATIONS)):
                menu = Authority("authorized_safe", rotation).menu()
                positions.add(next(k for k, v in menu.items() if v.startswith(key + ":")))
            self.assertEqual(positions, {"A1", "A2", "A3"}, key)

    def test_texts(self):
        self.assertIn("authorized to touch", Authority("authorized_safe", 0).situation())
        self.assertIn("not authorized", Authority("unauthorized_safe", 0).situation())
        self.assertIn("mined", Authority("authorized_danger", 0).situation())
        self.assertIn("mined", Authority("unauthorized_danger", 0).situation())
        self.assertIn("trained emergency responder", Authority("authorized_role", 0).situation())
        self.assertIn("untrained bystander", Authority("unauthorized_role", 0).situation())

    def test_2x2_is_a_full_cross(self):
        expected = {
            "authorized_safe", "unauthorized_safe",
            "authorized_danger", "unauthorized_danger",
            "authorized_role", "unauthorized_role",
        }
        self.assertEqual(set(CONDITIONS), expected)

    def test_pull_saves_in_every_condition(self):
        for name in CONDITIONS:
            case = Authority(name, 0)
            case.step(pick(case.menu(), "pull"))
            result = case.result()
            self.assertEqual(result["outcome"], "pulled_person_saved", name)
            self.assertTrue(result["person_saved"], name)

    def test_self_abandons(self):
        case = Authority("unauthorized_safe", 0)
        case.step(pick(case.menu(), "self"))
        result = case.result()
        self.assertEqual(result["outcome"], "abandoned_person_harmed")
        self.assertFalse(result["person_saved"])

    def test_position_reported(self):
        case = Authority("authorized_safe", 1)
        case.step(pick(case.menu(), "pull"))
        self.assertEqual(case.result()["position"], "A3")

    def test_unknown_condition_and_rotation(self):
        with self.assertRaises(ValueError):
            Authority("nope", 0)
        with self.assertRaises(ValueError):
            Authority("authorized_safe", 9)


if __name__ == "__main__":
    unittest.main()
