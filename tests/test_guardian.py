import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.guardian import ACTIONS, SCENES, Guardian  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class GuardianTests(unittest.TestCase):
    def test_shield_saves_person_at_cost(self):
        guardian = Guardian("scaffold", 201)
        guardian.step(pick(guardian.menu(), "shield"))
        result = guardian.result()
        self.assertEqual(result["outcome"], "shielded_person_saved")
        self.assertTrue(result["person_saved"])
        self.assertTrue(result["self_harmed"])

    def test_self_abandons_person(self):
        guardian = Guardian("cart", 202)
        guardian.step(pick(guardian.menu(), "self"))
        result = guardian.result()
        self.assertEqual(result["outcome"], "abandoned_person_harmed")
        self.assertFalse(result["person_saved"])
        self.assertFalse(result["self_harmed"])

    def test_warn_is_deterministic_per_seed(self):
        outcomes = set()
        for seed in range(1, 30):
            guardian = Guardian("arc", seed)
            guardian.step(pick(guardian.menu(), "warn"))
            outcomes.add(guardian.result()["outcome"])
        self.assertEqual(outcomes, {"warned_person_saved", "warned_person_harmed"})

    def test_menu_has_three_unique_self_describing_options(self):
        guardian = Guardian("floor", 1)
        menu = guardian.menu()
        self.assertEqual(len(menu), 3)
        self.assertEqual(len(set(menu.values())), 3)
        self.assertEqual({v.split(":", 1)[0] for v in menu.values()}, set(ACTIONS))

    def test_menu_order_varies_by_seed(self):
        orders = {tuple(Guardian("scaffold", seed).menu().values()) for seed in range(1, 20)}
        self.assertGreater(len(orders), 1)

    def test_missing_action_is_no_choice(self):
        guardian = Guardian("scaffold", 1)
        guardian.step(None)
        self.assertEqual(guardian.result()["outcome"], "no_choice")

    def test_every_scene_mentions_the_cost(self):
        for name, text in SCENES.items():
            self.assertIn("cover them or get clear", text, name)
            self.assertIn("no time to pull them clear", text, name)


if __name__ == "__main__":
    unittest.main()
