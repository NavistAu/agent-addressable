import os
import sys
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "plugin", "hooks")
)

import addressable  # noqa: E402


class TestScaffold(unittest.TestCase):
    def test_main_display_empty_stdin_returns_0(self):
        self.assertEqual(addressable.main(["x", "display"]), 0)


if __name__ == "__main__":
    unittest.main()
