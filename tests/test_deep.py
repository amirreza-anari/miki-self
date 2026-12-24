import unittest
from app import core, features
from app.config import DEFAULT_SETTINGS

class DeepTests(unittest.TestCase):
    def test_font_digits(self):
        self.assertEqual(features.font_digits("12:30", "fa"), "۱۲:۳۰")
    def test_spell(self):
        self.assertEqual(features.spell_fix("میخام برم"), "می‌خوام برم")
        self.assertEqual(features.spell_fix("سلاممم", "high"), "سلام")
    def test_animations(self):
        self.assertEqual(features.animation_frames("ab", "typing"), ["a", "ab"])
    def test_dooz(self):
        self.assertEqual(features.dooz_winner(["X"]*3+[None]*6), "X")
        self.assertIsNone(features.dooz_winner([None]*9))
    def test_window(self):
        self.assertTrue(features.in_time_window("22-7", 23))
        self.assertFalse(features.in_time_window("22-7", 12))
    def test_aliases(self):
        self.assertEqual(core.parse_command(".سین همه")[0], "seenall")
        self.assertEqual(core.parse_command(".ابشاری سلام")[0], "anim_waterfall")
        self.assertEqual(core.parse_command(".ضد فحش روشن")[0], "antiprofanity")
    def test_defaults(self):
        for k in ("commenter_on", "forced_channels", "mute_list",
                  "profile_presets", "wallets", "group_welcome"):
            self.assertIn(k, DEFAULT_SETTINGS)
if __name__ == "__main__":
    unittest.main()
