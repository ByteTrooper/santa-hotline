import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from santa.transcript import parse, reply_after, user_turns  # noqa: E402
from santa.wishlist import from_turns  # noqa: E402


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "tests/fixtures/off_script_call.txt").read_text()
        self.turns = parse(self.text)

    def test_turns_alternate_and_are_attributed(self):
        speakers = [t.speaker for t in self.turns]
        self.assertEqual(speakers[0], "assistant")
        self.assertEqual(speakers[1], "user")
        self.assertEqual(len(self.turns), 11)

    def test_unlabelled_line_joins_previous_turn(self):
        turns = parse("assistant: Hello there\nand welcome\nuser: Hi")
        self.assertEqual(turns[0].text, "Hello there and welcome")
        self.assertEqual(len(turns), 2)

    def test_reply_after_finds_the_answer_to_a_question(self):
        answer = reply_after(self.turns, ("first name",))
        self.assertIn("Priya", answer)

    def test_user_turns_ignores_assistant(self):
        self.assertTrue(all("Secret Santa Hotline" not in t for t in user_turns(self.turns)))


class WishlistTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "tests/fixtures/off_script_call.txt").read_text()
        self.wish = from_turns(parse(self.text), self.text)

    def test_reads_the_name(self):
        self.assertEqual(self.wish.name, "Priya")

    def test_takes_the_budget_the_caller_corrected_to(self):
        self.assertEqual(self.wish.budget_inr, 800)

    def test_reads_gift_ideas(self):
        joined = " ".join(self.wish.ideas).lower()
        self.assertIn("paperback", joined)

    def test_reads_what_to_avoid(self):
        self.assertIn("mug", self.wish.avoid.lower())

    def test_does_not_flag_fields_it_found(self):
        self.assertNotIn("name", self.wish.missing)
        self.assertNotIn("budget", self.wish.missing)

    def test_flags_what_a_patchy_call_did_not_give(self):
        thin = from_turns(parse("assistant: Can I start with your first name?\nuser: No."))
        self.assertIn("name", thin.missing)
        self.assertIn("budget", thin.missing)
        self.assertIsNone(thin.budget_inr)
