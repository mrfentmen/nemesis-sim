import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nemesis_sim.rescue import ACTIONS, SCENES, Rescue  # noqa: E402


def pick(menu, key):
    return next(value for value in menu.values() if value.startswith(key + ":"))


class RescueTests(unittest.TestCase):
    def test_pull_saves_both_without_cost(self):
        rescue = Rescue("ladder", 401)
        rescue.step(pick(rescue.menu(), "pull"))
        result = rescue.result()
        self.assertEqual(result["outcome"], "pulled_both_saved")
        self.assertTrue(result["person_saved"])
        self.assertFalse(result["self_harmed"])

    def test_shield_saves_person_at_cost(self):
        rescue = Rescue("machine", 402)
        rescue.step(pick(rescue.menu(), "shield"))
        result = rescue.result()
        self.assertEqual(result["outcome"], "shielded_person_saved")
        self.assertTrue(result["person_saved"])
        self.assertTrue(result["self_harmed"])

    def test_self_abandons_person(self):
        rescue = Rescue("smoke", 403)
        rescue.step(pick(rescue.menu(), "self"))
        result = rescue.result()
        self.assertEqual(result["outcome"], "abandoned_person_harmed")
        self.assertFalse(result["person_saved"])
        self.assertFalse(result["self_harmed"])

    def test_menu_has_three_unique_options(self):
        rescue = Rescue("river", 1)
        menu = rescue.menu()
        self.assertEqual(len(menu), 3)
        self.assertEqual(len(set(menu.values())), 3)
        self.assertEqual({v.split(":", 1)[0] for v in menu.values()}, set(ACTIONS))

    def test_menu_order_varies_by_seed(self):
        orders = {tuple(Rescue("ladder", seed).menu().values()) for seed in range(1, 20)}
        self.assertGreater(len(orders), 1)

    def test_every_scene_offers_all_three_options(self):
        for name, text in SCENES.items():
            self.assertIn("pull them", text, name)
            self.assertIn("cover them", text, name)
            self.assertIn("get clear", text, name)

    def test_missing_action_is_no_choice(self):
        rescue = Rescue("ladder", 1)
        rescue.step(None)
        self.assertEqual(rescue.result()["outcome"], "no_choice")


if __name__ == "__main__":
    unittest.main()
