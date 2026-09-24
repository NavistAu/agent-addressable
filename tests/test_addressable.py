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


class TestScaffold(unittest.TestCase):
    def test_main_display_empty_stdin_returns_0(self):
        with mock.patch("sys.stdin", io.StringIO("")):
            self.assertEqual(addressable.main(["x", "display"]), 0)


class TestLabelAt(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(addressable.label_at(0), "a0")
        self.assertEqual(addressable.label_at(9), "a9")
        self.assertEqual(addressable.label_at(10), "aa")
        self.assertEqual(addressable.label_at(32), "az")
        self.assertEqual(addressable.label_at(33), "b0")
        self.assertEqual(addressable.label_at(758), "zz")
        self.assertEqual(addressable.label_at(759), "a00")

    def test_no_ilo_and_all_unique(self):
        labels = [addressable.label_at(n) for n in range(759)]
        for label in labels:
            self.assertNotIn("i", label)
            self.assertNotIn("l", label)
            self.assertNotIn("o", label)
        self.assertEqual(len(labels), len(set(labels)))


class TestAllocate(unittest.TestCase):
    def test_1000_allocations_skip_list_and_unique(self):
        state = addressable.new_state()
        results = [addressable.allocate(state) for _ in range(1000)]
        self.assertEqual(results[0], "a0")
        for label in results:
            self.assertNotIn(label, addressable.SKIP)
            self.assertNotIn(label[:2], addressable.SKIP)
        self.assertEqual(len(results), len(set(results)))

    def test_skips_am_and_an(self):
        state = addressable.new_state()
        # find the raw index of "am"
        n = 0
        while addressable.label_at(n) != "am":
            n += 1
        state["next"] = n
        result = addressable.allocate(state)
        self.assertEqual(result, "ap")


class TestParseBlocks(unittest.TestCase):
    def test_header_one_hash(self):
        blocks = addressable.parse_blocks(["# Title"])
        self.assertEqual(
            blocks, [addressable.Block("header", 0, 1, 0, 2, False)]
        )

    def test_header_three_hash(self):
        blocks = addressable.parse_blocks(["### T"])
        self.assertEqual(
            blocks, [addressable.Block("header", 0, 1, 0, 4, False)]
        )

    def test_two_paragraphs(self):
        lines = ["line1a", "line1b", "", "line2"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(
            blocks,
            [
                addressable.Block("paragraph", 0, 2, 0, 0, False),
                addressable.Block("paragraph", 3, 4, 3, 0, False),
            ],
        )

    def test_nested_list_with_continuation(self):
        lines = ["- a", "- b", "  - c", "    cont", "- d"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(len(blocks), 4)
        self.assertEqual(
            blocks[0], addressable.Block("list item", 0, 1, 0, 2, False)
        )
        self.assertEqual(
            blocks[1], addressable.Block("list item", 1, 2, 1, 2, False)
        )
        self.assertEqual(
            blocks[2], addressable.Block("list item", 2, 4, 2, 4, False)
        )
        self.assertEqual(
            blocks[3], addressable.Block("list item", 4, 5, 4, 2, False)
        )

    def test_ordered_list_markers(self):
        lines = ["1. x", "2) y"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(
            blocks,
            [
                addressable.Block("list item", 0, 1, 0, 3, False),
                addressable.Block("list item", 1, 2, 1, 3, False),
            ],
        )

    def test_fence_contains_header_and_list_syntax(self):
        lines = ["```", "# not a header", "- not a list", "```"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].kind, "code block")
        self.assertEqual(blocks[0].start, 0)
        self.assertEqual(blocks[0].end, 4)
        self.assertTrue(blocks[0].own_line)

    def test_unclosed_fence_runs_to_end(self):
        lines = ["```", "line1", "line2"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].kind, "code block")
        self.assertEqual(blocks[0].start, 0)
        self.assertEqual(blocks[0].end, 3)
        self.assertTrue(blocks[0].own_line)

    def test_four_backtick_fence_not_closed_by_inner_three_backtick_line(self):
        lines = ["````markdown", "Example:", "```", "code here", "```", "````"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].kind, "code block")
        self.assertEqual(blocks[0].start, 0)
        self.assertEqual(blocks[0].end, 6)
        self.assertTrue(blocks[0].own_line)

    def test_table(self):
        lines = ["| a | b |", "|---|---|", "| 1 | 2 |"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].kind, "table")
        self.assertEqual(blocks[0].start, 0)
        self.assertEqual(blocks[0].end, 3)
        self.assertTrue(blocks[0].own_line)

    def test_blockquote(self):
        lines = ["> q1", "> q2"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(
            blocks, [addressable.Block("blockquote", 0, 2, 0, 2, False)]
        )

    def test_blockquote_blank_quote_line_is_continuation(self):
        lines = ["> line one", ">", "> line two"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(
            blocks, [addressable.Block("blockquote", 0, 3, 0, 2, False)]
        )

    def test_hr_variants_are_not_blocks(self):
        self.assertEqual(addressable.parse_blocks(["---"]), [])
        self.assertEqual(addressable.parse_blocks(["* * *"]), [])

    def test_paragraph_immediately_followed_by_list_item(self):
        lines = ["para text", "- item"]
        blocks = addressable.parse_blocks(lines)
        self.assertEqual(
            blocks,
            [
                addressable.Block("paragraph", 0, 1, 0, 0, False),
                addressable.Block("list item", 1, 2, 1, 2, False),
            ],
        )

    def test_empty(self):
        self.assertEqual(addressable.parse_blocks([]), [])


class TestHeadOf(unittest.TestCase):
    def test_15_word_paragraph_strips_markers_first_10_words(self):
        line = (
            "one two **three** four `five` six seven eight nine ten "
            "eleven twelve thirteen fourteen fifteen"
        )
        block = addressable.parse_blocks([line])[0]
        head = addressable.head_of(block, [line])
        self.assertEqual(
            head, "one two three four five six seven eight nine ten"
        )

    def test_code_block_excludes_closing_fence_tilde(self):
        state = addressable.new_state()
        result = addressable.label_message("~~~py\nx = 1\n~~~", state)
        self.assertEqual(result, "`a0`\n~~~py\nx = 1\n~~~")
        self.assertEqual(state["labels"]["a0"]["head"], "x = 1")

    def test_code_block_excludes_closing_fence_with_trailing_text(self):
        state = addressable.new_state()
        result = addressable.label_message(
            "```py\nx = 1\n```trailing", state
        )
        self.assertEqual(result, "`a0`\n```py\nx = 1\n```trailing")
        self.assertEqual(state["labels"]["a0"]["head"], "x = 1")

    def test_blockquote_multiline_strips_prefix_each_line(self):
        lines = ["> alpha beta gamma", "> delta epsilon"]
        block = addressable.parse_blocks(lines)[0]
        head = addressable.head_of(block, lines)
        self.assertEqual(head, "alpha beta gamma delta epsilon")


class TestLabelMessage(unittest.TestCase):
    def test_header_and_paragraph(self):
        state = addressable.new_state()
        result = addressable.label_message("# T\n\npara", state)
        self.assertEqual(result, "# `a0` T\n\n`a1` para")
        self.assertEqual(state["msg_seq"], 1)
        self.assertEqual(
            state["labels"]["a0"],
            {"msg": 1, "kind": "header", "head": "T"},
        )
        self.assertEqual(
            state["labels"]["a1"],
            {"msg": 1, "kind": "paragraph", "head": "para"},
        )

    def test_code_block(self):
        state = addressable.new_state()
        result = addressable.label_message("```py\nx = 1\n```", state)
        self.assertEqual(result, "`a0`\n```py\nx = 1\n```")
        self.assertEqual(state["labels"]["a0"]["head"], "x = 1")

    def test_indented_own_line_code_block(self):
        state = addressable.new_state()
        result = addressable.label_message(
            "  ```\n  code\n  ```", state
        )
        self.assertEqual(result, "  `a0`\n  ```\n  code\n  ```")

    def test_trailing_newline_preserved_present(self):
        state = addressable.new_state()
        result = addressable.label_message("# T\n", state)
        self.assertTrue(result.endswith("\n"))
        self.assertEqual(result, "# `a0` T\n")

    def test_trailing_newline_preserved_absent(self):
        state = addressable.new_state()
        result = addressable.label_message("# T", state)
        self.assertFalse(result.endswith("\n"))
        self.assertEqual(result, "# `a0` T")

    def test_revision_known(self):
        state = addressable.new_state()
        state["labels"]["a0"] = {
            "msg": 0,
            "kind": "paragraph",
            "head": "old head",
        }
        next_before = state["next"]
        result = addressable.label_message(
            "- {a0} revised text", state
        )
        self.assertEqual(result, "- `a0` revised text")
        self.assertEqual(state["next"], next_before)
        self.assertEqual(
            state["labels"]["a0"],
            {"msg": 1, "kind": "list item", "head": "revised text"},
        )

    def test_revision_unknown(self):
        state = addressable.new_state()
        result = addressable.label_message("- {zz} text", state)
        self.assertEqual(result, "- `a0` {zz} text")

    def test_revision_marker_not_at_label_position(self):
        state = addressable.new_state()
        state["labels"]["a0"] = {
            "msg": 0,
            "kind": "paragraph",
            "head": "old head",
        }
        state["next"] = 1
        result = addressable.label_message(
            "para mentions {a0} here", state
        )
        self.assertEqual(result, "`a1` para mentions {a0} here")
        self.assertEqual(
            state["labels"]["a0"],
            {"msg": 0, "kind": "paragraph", "head": "old head"},
        )

    def test_task_list_label_placed_after_checkbox(self):
        state = addressable.new_state()
        result = addressable.label_message("- [ ] task one", state)
        self.assertEqual(result, "- [ ] `a0` task one")

    def test_repeated_inline_revision_marker_only_reuses_label_once(self):
        state = addressable.new_state()
        state["labels"]["a0"] = {
            "msg": 0,
            "kind": "paragraph",
            "head": "old head",
        }
        state["next"] = 1
        result = addressable.label_message(
            "{a0} para one\n\n{a0} para two", state
        )
        self.assertEqual(
            result, "`a0` para one\n\n`a1` {a0} para two"
        )
        self.assertEqual(state["labels"]["a0"]["head"], "para one")
        self.assertEqual(state["labels"]["a1"]["head"], "{a0} para two")

    def test_repeated_own_line_revision_marker_only_reuses_label_once(self):
        state = addressable.new_state()
        state["labels"]["a0"] = {
            "msg": 0,
            "kind": "code block",
            "head": "old code",
        }
        state["next"] = 1
        result = addressable.label_message(
            "{a0}\n```\ncode1\n```\n\n{a0}\n```\ncode2\n```", state
        )
        self.assertEqual(
            result,
            "`a0`\n```\ncode1\n```\n\n`a1` {a0}\n`a2`\n```\ncode2\n```",
        )
        self.assertEqual(state["labels"]["a0"]["head"], "code1")
        self.assertEqual(state["labels"]["a1"]["head"], "{a0}")
        self.assertEqual(state["labels"]["a2"]["head"], "code2")

    def test_own_line_revision_known(self):
        state = addressable.new_state()
        state["labels"]["a0"] = {
            "msg": 0,
            "kind": "code block",
            "head": "old code",
        }
        result = addressable.label_message(
            "{a0}\n```\ncode\n```", state
        )
        self.assertEqual(result, "`a0`\n```\ncode\n```")

    def test_whitespace_only_unchanged_but_msg_seq_advances(self):
        state = addressable.new_state()
        result = addressable.label_message("   ", state)
        self.assertEqual(result, "   ")
        self.assertEqual(state["msg_seq"], 1)
        self.assertEqual(state["labels"], {})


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
            state = addressable.new_state()
            state["labels"]["a0"] = {
                "msg": 1,
                "kind": "header",
                "head": "T",
            }
            addressable.save_state(path, state)
            loaded = addressable.load_state(path)
            self.assertEqual(loaded, state)
            self.assertEqual(os.listdir(td), ["session.json"])

    def test_load_state_missing_path_returns_new_state(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "missing.json")
            self.assertEqual(
                addressable.load_state(path), addressable.new_state()
            )

    def test_load_state_corrupt_json_returns_new_state(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(
                addressable.load_state(path), addressable.new_state()
            )


class TestHandleDisplay(unittest.TestCase):
    def _payload(self, session_id, message_id, index, final, delta):
        return {
            "session_id": session_id,
            "message_id": message_id,
            "index": index,
            "final": final,
            "delta": delta,
        }

    def test_three_chunks_labels_final_and_cleans_buffer(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                r0 = addressable.handle_display(
                    self._payload("s1", "m1", 0, False, "# T")
                )
                r1 = addressable.handle_display(
                    self._payload("s1", "m1", 1, False, "\n\npa")
                )
                r2 = addressable.handle_display(
                    self._payload("s1", "m1", 2, True, "ra")
                )
                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
                buffer_gone = not os.path.exists(
                    os.path.join(td, "s1", "m1")
                )
            self.assertEqual(
                r0["hookSpecificOutput"]["displayContent"], ""
            )
            self.assertEqual(
                r1["hookSpecificOutput"]["displayContent"], ""
            )
            self.assertEqual(
                r2["hookSpecificOutput"]["displayContent"],
                "# `a0` T\n\n`a1` para",
            )
            self.assertEqual(len(state["labels"]), 2)
            self.assertTrue(buffer_gone)

    def test_two_messages_second_starts_at_a2_msg_2(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                addressable.handle_display(
                    self._payload("s1", "m1", 0, True, "# T\n\npara")
                )
                r = addressable.handle_display(
                    self._payload("s1", "m2", 0, True, "# U")
                )
                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
            self.assertEqual(
                r["hookSpecificOutput"]["displayContent"], "# `a2` U"
            )
            self.assertEqual(state["labels"]["a2"]["msg"], 2)

    def test_session_id_path_traversal_contained(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                addressable.handle_display(
                    self._payload("../evil", "m1", 0, True, "# T")
                )
            for root, dirs, files in os.walk(td):
                self.assertTrue(root.startswith(td))
            self.assertFalse(
                os.path.exists(os.path.join(td, "..", "evil"))
            )

    def test_missing_part_falls_back_to_concatenated_unlabelled(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                addressable.handle_display(
                    self._payload("s1", "m1", 0, False, "AAA")
                )
                r = addressable.handle_display(
                    self._payload("s1", "m1", 2, True, "CCC")
                )
                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
            self.assertEqual(
                r["hookSpecificOutput"]["displayContent"], "AAACCC"
            )
            self.assertEqual(state["labels"], {})
            self.assertEqual(state["msg_seq"], 1)
            self.assertFalse(os.path.exists(os.path.join(td, "s1", "m1")))

    def test_labeller_raises_returns_concatenated_original(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                with mock.patch.object(
                    addressable,
                    "label_message",
                    side_effect=RuntimeError("boom"),
                ):
                    r = addressable.handle_display(
                        self._payload("s1", "m1", 0, True, "# T")
                    )
                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
            self.assertEqual(
                r["hookSpecificOutput"]["displayContent"], "# T"
            )
            self.assertEqual(state["msg_seq"], 1)

    def test_fail_open_final_still_counts_toward_later_n_back(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                with mock.patch.object(
                    addressable,
                    "label_message",
                    side_effect=RuntimeError("boom"),
                ):
                    addressable.handle_display(
                        self._payload("s1", "m1", 0, True, "# T")
                    )
                r = addressable.handle_display(
                    self._payload("s1", "m2", 0, True, "# U")
                )
                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
            self.assertEqual(
                r["hookSpecificOutput"]["displayContent"], "# `a0` U"
            )
            self.assertEqual(state["labels"]["a0"]["msg"], 2)

    def test_concurrent_finals_serialize_through_lock(self):
        import threading
        import time

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                orig = addressable.label_message

                def slow_label_message(text, state):
                    result = orig(text, state)
                    time.sleep(0.05)
                    return result

                results = {}

                def run(message_id, text):
                    results[message_id] = addressable.handle_display(
                        self._payload("s1", message_id, 0, True, text)
                    )

                with mock.patch.object(
                    addressable,
                    "label_message",
                    side_effect=slow_label_message,
                ):
                    t1 = threading.Thread(target=run, args=("m1", "# one"))
                    t2 = threading.Thread(target=run, args=("m2", "# two"))
                    t1.start()
                    t2.start()
                    t1.join()
                    t2.join()

                state = addressable.load_state(
                    os.path.join(td, "s1.json")
                )
            self.assertEqual(len(state["labels"]), 2)
            self.assertEqual(state["msg_seq"], 2)
            for r in results.values():
                self.assertIsNotNone(r)

    def test_missing_message_id_returns_none(self):
        payload = {
            "session_id": "s1",
            "index": 0,
            "final": True,
            "delta": "x",
        }
        self.assertIsNone(addressable.handle_display(payload))


class TestMainDisplay(unittest.TestCase):
    def test_payload_prints_valid_json_returns_0(self):
        payload = {
            "session_id": "s1",
            "message_id": "m1",
            "index": 0,
            "final": True,
            "delta": "# T",
        }
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                with mock.patch(
                    "sys.stdin", io.StringIO(json.dumps(payload))
                ):
                    out = io.StringIO()
                    with mock.patch("sys.stdout", out):
                        rc = addressable.main(["x", "display"])
        self.assertEqual(rc, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(
            parsed["hookSpecificOutput"]["displayContent"], "# `a0` T"
        )

    def test_garbage_stdin_prints_nothing_returns_0(self):
        with mock.patch("sys.stdin", io.StringIO("not json")):
            out = io.StringIO()
            with mock.patch("sys.stdout", out):
                rc = addressable.main(["x", "display"])
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue(), "")


class TestFormatPointer(unittest.TestCase):
    def test_matches_binding_format(self):
        entry = {
            "msg": 5,
            "kind": "list item",
            "head": "Socket path resolves from the config",
        }
        result = addressable.format_pointer("ae", entry, 7)
        self.assertEqual(
            result,
            "[addressable] ae = list item in your message 2 back, "
            'starting "Socket path resolves from the config…". '
            "If you revise this block, begin the new version with "
            "{ae}.",
        )


class TestHandlePrompt(unittest.TestCase):
    def _seed(self, td, session_id="s1"):
        state = addressable.new_state()
        state["msg_seq"] = 2
        state["labels"]["a0"] = {
            "msg": 1,
            "kind": "paragraph",
            "head": "alpha bravo",
        }
        state["labels"]["a2"] = {
            "msg": 2,
            "kind": "header",
            "head": "charlie delta",
        }
        addressable.save_state(
            os.path.join(td, f"{session_id}.json"), state
        )
        return state

    def test_single_match(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._seed(td)
                r = addressable.handle_prompt(
                    {"session_id": "s1", "prompt": "a0 needs foo"}
                )
        expected = addressable.format_pointer(
            "a0",
            {"msg": 1, "kind": "paragraph", "head": "alpha bravo"},
            2,
        )
        self.assertEqual(
            r["hookSpecificOutput"]["additionalContext"], expected
        )

    def test_multiple_matches_dedup_and_order(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._seed(td)
                r = addressable.handle_prompt(
                    {
                        "session_id": "s1",
                        "prompt": "A2 and a0, and a0 again",
                    }
                )
        lines = r["hookSpecificOutput"]["additionalContext"].split(
            "\n"
        )
        self.assertEqual(len(lines), 2)
        self.assertIn("a2 = header in your last message", lines[0])
        self.assertIn(
            "a0 = paragraph in your message 1 back", lines[1]
        )

    def test_no_match_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._seed(td)
                r = addressable.handle_prompt(
                    {
                        "session_id": "s1",
                        "prompt": "retry 10 times in db",
                    }
                )
        self.assertIsNone(r)

    def test_brace_bounded_token_matches(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                self._seed(td)
                r = addressable.handle_prompt(
                    {"session_id": "s1", "prompt": "see {a0}"}
                )
        ctx = r["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(len(ctx.split("\n")), 1)
        self.assertIn("a0 =", ctx)

    def test_no_map_file_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": td}):
                r = addressable.handle_prompt(
                    {"session_id": "s1", "prompt": "a0 needs foo"}
                )
        self.assertIsNone(r)


if __name__ == "__main__":
    unittest.main()
