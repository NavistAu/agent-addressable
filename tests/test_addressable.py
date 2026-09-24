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


if __name__ == "__main__":
    unittest.main()
