import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "plugin", "hooks")
)

import addressable  # noqa: E402


class TestPrefixAt(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(addressable.prefix_at(0), "a")
        self.assertEqual(addressable.prefix_at(22), "z")
        self.assertEqual(addressable.prefix_at(23), "aa")
        self.assertEqual(addressable.prefix_at(24), "ab")
        self.assertEqual(addressable.prefix_at(23 + 23 * 23 - 1), "zz")

    def test_no_ilo_and_all_unique(self):
        prefixes = [addressable.prefix_at(n) for n in range(23 + 23 * 23)]
        for p in prefixes:
            self.assertFalse(set(p) & set("ilo"))
        self.assertEqual(len(prefixes), len(set(prefixes)))


class TestSanitize(unittest.TestCase):
    def test_sanitize_replaces_disallowed_chars(self):
        self.assertEqual(addressable.sanitize("ab/../c d"), "ab____c_d")

    def test_sanitize_empty_string(self):
        self.assertEqual(addressable.sanitize(""), "_")


class TestStateDir(unittest.TestCase):
    def test_state_dir_uses_claude_plugin_data_and_creates(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "nested", "state")
            with mock.patch.dict(
                os.environ, {"CLAUDE_PLUGIN_DATA": target}
            ):
                result = addressable.state_dir()
            self.assertEqual(result, target)
            self.assertTrue(os.path.isdir(target))


class TestStateIO(unittest.TestCase):
    def test_save_then_load_round_trips_no_stray_temp_files(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "session.json")
            addressable.save_next(path, 7)
            self.assertEqual(addressable.load_next(path), 7)
            self.assertEqual(os.listdir(td), ["session.json"])

    def test_missing_path_returns_0(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "missing.json")
            self.assertEqual(addressable.load_next(path), 0)

    def test_corrupt_json_returns_0(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(addressable.load_next(path), 0)


class TestHandleSession(unittest.TestCase):
    def test_injects_directive(self):
        r = addressable.handle_session({"session_id": "s1"})
        out = r["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "SessionStart")
        self.assertEqual(out["additionalContext"], addressable.DIRECTIVE)


class TestHandlePrompt(unittest.TestCase):
    def _prompt(self, session_id="s1"):
        r = addressable.handle_prompt(
            {"session_id": session_id, "prompt": "x"}
        )
        return r["hookSpecificOutput"]["additionalContext"]

    def test_prefix_advances_per_turn(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                first = self._prompt()
                second = self._prompt()
        self.assertEqual(
            first, "[addressable] label prefix for this turn: a"
        )
        self.assertEqual(
            second, "[addressable] label prefix for this turn: b"
        )

    def test_sessions_count_independently(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._prompt("s1")
                other = self._prompt("s2")
        self.assertTrue(other.endswith(": a"))

    def test_session_id_path_traversal_contained(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._prompt("../escape")
            self.assertEqual(os.listdir(td), ["___escape.json"])

    def test_missing_session_id_returns_none(self):
        self.assertIsNone(addressable.handle_prompt({"prompt": "x"}))


class TestMain(unittest.TestCase):
    def test_prompt_prints_valid_json_returns_0(self):
        payload = {"session_id": "s1", "prompt": "hi"}
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                with mock.patch(
                    "sys.stdin", io.StringIO(json.dumps(payload))
                ):
                    out = io.StringIO()
                    with mock.patch("sys.stdout", out):
                        rc = addressable.main(["x", "prompt"])
        self.assertEqual(rc, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(
            parsed["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit"
        )

    def test_garbage_stdin_prints_nothing_returns_0(self):
        with mock.patch("sys.stdin", io.StringIO("not json")):
            out = io.StringIO()
            with mock.patch("sys.stdout", out):
                rc = addressable.main(["x", "session"])
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
