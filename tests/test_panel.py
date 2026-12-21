import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import panel  # noqa: E402
from app.secrets_store import validate_setup  # noqa: E402


class TestSetupValidation(unittest.TestCase):
    def test_valid(self):
        clean, errors = validate_setup({
            "bot_token": "123456789:" + "A" * 35,
            "owner_id": "12345678",
            "api_id": "1234567",
            "api_hash": "a" * 32,
        })
        self.assertEqual(errors, [])
        self.assertEqual(clean["owner_id"], 12345678)

    def test_invalid(self):
        _, errors = validate_setup({
            "bot_token": "nope", "owner_id": "x",
            "api_id": "y", "api_hash": "short",
        })
        self.assertEqual(len(errors), 4)


class TestPanelAuth(unittest.TestCase):
    def test_token(self):
        self.assertTrue(panel.check_setup_token(panel.SETUP_TOKEN))
        self.assertFalse(panel.check_setup_token("wrong"))
        self.assertFalse(panel.check_setup_token(""))


if __name__ == "__main__":
    unittest.main()
