import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.quick_setup import (  # noqa: E402
    parse_app_credentials, parse_create_form_hash)

APPS_PAGE = """
<label for="app_id">App api_id:</label>
<div class="col-md-7"><span class="form-control input-xlarge uneditable-input">
<strong>1234567</strong></span></div>
<label for="app_hash">App api_hash:</label>
<div class="col-md-7"><span class="form-control input-xlarge uneditable-input">
0123456789abcdef0123456789abcdef</span></div>
"""

CREATE_PAGE = '<input type="hidden" name="hash" value="abc123hash">'


class TestParsing(unittest.TestCase):
    def test_credentials(self):
        self.assertEqual(
            parse_app_credentials(APPS_PAGE),
            (1234567, "0123456789abcdef0123456789abcdef"))

    def test_no_credentials_yet(self):
        self.assertEqual(parse_app_credentials(CREATE_PAGE), (None, None))

    def test_form_hash(self):
        self.assertEqual(parse_create_form_hash(CREATE_PAGE), "abc123hash")


if __name__ == "__main__":
    unittest.main()
