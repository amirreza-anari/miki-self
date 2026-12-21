import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import core  # noqa: E402


class TestCommands(unittest.TestCase):
    def test_parse_persian(self):
        self.assertEqual(core.parse_command(".منو"), ("menu", ""))
        self.assertEqual(core.parse_command(".آنلاین روشن"), ("online", "روشن"))

    def test_parse_custom_prefix_and_alias(self):
        self.assertEqual(core.parse_command("!منو", "!"), ("menu", ""))
        self.assertEqual(
            core.parse_command(".ماشین", ".", {"ماشین": "menu"}), ("menu", ""))

    def test_non_command(self):
        self.assertIsNone(core.parse_command("سلام"))
        self.assertIsNone(core.parse_command(".ناموجود"))

    def test_on_off(self):
        self.assertTrue(core.parse_on_off("روشن"))
        self.assertFalse(core.parse_on_off("خاموش"))
        self.assertIsNone(core.parse_on_off("شاید"))


class TestClock(unittest.TestCase):
    def test_tehran_clock(self):
        # 22:00 UTC = 01:30 Tehran next day
        now = datetime(2026, 12, 21, 22, 0, tzinfo=timezone.utc)
        self.assertEqual(core.clock_text(now), "01:30")

    def test_name_and_bio(self):
        now = datetime(2026, 12, 21, 22, 0, tzinfo=timezone.utc)
        self.assertEqual(
            core.name_with_clock("Amirreza", "Anari", now),
            ("Amirreza", "Anari 01:30"))
        self.assertEqual(core.bio_with_clock("Android dev", now),
                         "Android dev | 01:30")


class TestRepliesAndTasks(unittest.TestCase):
    def test_quick_reply(self):
        self.assertEqual(
            core.expand_quick_reply("کارت", {"کارت": "6037..."}), "6037...")
        self.assertIsNone(core.expand_quick_reply("سلام", {"کارت": "x"}))

    def test_offline_cooldown(self):
        settings = {"enabled": True, "offline_reply_enabled": True,
                    "offline_reply_cooldown_min": 60}
        now = datetime.now(timezone.utc)
        self.assertTrue(core.should_offline_reply(settings, None, now))
        self.assertFalse(core.should_offline_reply(
            settings, now - timedelta(minutes=10), now))
        self.assertTrue(core.should_offline_reply(
            settings, now - timedelta(minutes=90), now))

    def test_due_and_advance(self):
        now = datetime.now(timezone.utc)
        task = {"text": "hi", "chat": "me",
                "at_iso": (now - timedelta(minutes=1)).isoformat(),
                "every_min": 30}
        settings = {"scheduled_tasks": [task]}
        self.assertEqual(core.due_tasks(settings, now), [task])
        advanced = core.advance_task(task, now)
        self.assertIsNotNone(advanced)
        one_shot = {"text": "x", "chat": "me", "at_iso": now.isoformat(),
                    "every_min": None}
        self.assertIsNone(core.advance_task(one_shot, now))


if __name__ == "__main__":
    unittest.main()
