import unittest
from app import features
from app.panel import verify_init_data
import hashlib, hmac, json
from urllib.parse import urlencode

class Features(unittest.TestCase):
    def test_calc(self):
        self.assertEqual(features.calc("2+3*4"), 14)
    def test_calc_rejects_code(self):
        with self.assertRaises(Exception):
            features.calc("__import__('os')")
    def test_encrypt_roundtrip(self):
        self.assertEqual(features.decrypt(features.encrypt("سلام")), "سلام")
    def test_profanity(self):
        self.assertTrue(features.contains_profanity("این فحش است"))
        self.assertFalse(features.contains_profanity("سلام دوست من"))
    def test_init_data(self):
        user = json.dumps({"id": 42})
        pairs = {"auth_date": "1", "user": user}
        check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
        secret = hmac.new(b"WebAppData", b"token", hashlib.sha256).digest()
        pairs["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        self.assertEqual(verify_init_data(urlencode(pairs), "token")["id"], 42)
        self.assertIsNone(verify_init_data(urlencode(pairs), "wrong"))
