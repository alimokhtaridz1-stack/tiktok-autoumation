import unittest

from tiktok_batch.textutil import split_script, wrap_text


class TextUtilTests(unittest.TestCase):
    def test_wrap_breaks_long_lines(self) -> None:
        wrapped = wrap_text("one two three four five", 9)
        self.assertEqual(wrapped, "one two\nthree\nfour five")

    def test_split_blank_lines(self) -> None:
        cards = split_script("First card.\n\nSecond card.")
        self.assertEqual(cards, ["First card.", "Second card."])

    def test_split_separator(self) -> None:
        cards = split_script("Alpha line\n---\nBeta line")
        self.assertEqual(cards, ["Alpha line", "Beta line"])


if __name__ == "__main__":
    unittest.main()
