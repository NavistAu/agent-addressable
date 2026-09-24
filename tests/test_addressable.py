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


if __name__ == "__main__":
    unittest.main()
