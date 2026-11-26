import io
import json
import unittest
from contextlib import redirect_stdout

from tap_saascity.cli import main


class TestTapSaaSCity(unittest.TestCase):
    def test_about_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--about", "--format=json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["name"], "tap-saascity")
        self.assertIn("discover", parsed["capabilities"])

    def test_discover(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--discover"])
        self.assertEqual(rc, 0)
        cat = json.loads(buf.getvalue())
        self.assertEqual(len(cat["streams"]), 2)


if __name__ == "__main__":
    unittest.main()
