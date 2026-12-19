import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from santa.pairing import Impossible, Pair, assign, verify  # noqa: E402


class PairingTests(unittest.TestCase):
    def test_everyone_gives_and_receives_once(self):
        names = ["Asha", "Bilal", "Chitra", "Dev", "Esha"]
        pairs = assign(names)
        self.assertEqual(verify(pairs, names), [])

    def test_nobody_is_paired_with_themselves(self):
        names = ["Asha", "Bilal", "Chitra"]
        for p in assign(names, seed=3):
            self.assertNotEqual(p.giver, p.receiver)

    def test_same_seed_gives_the_same_draw(self):
        names = ["Asha", "Bilal", "Chitra", "Dev"]
        self.assertEqual(assign(names, seed=11), assign(names, seed=11))

    def test_different_seed_gives_a_different_draw(self):
        names = ["Asha", "Bilal", "Chitra", "Dev", "Esha", "Farid"]
        self.assertNotEqual(assign(names, seed=1), assign(names, seed=2))

    def test_avoids_last_years_pairs(self):
        names = ["Asha", "Bilal", "Chitra"]
        previous = [Pair("Asha", "Bilal")]
        pairs = assign(names, previous=previous)
        self.assertNotIn(Pair("Asha", "Bilal"), pairs)
        self.assertEqual(verify(pairs, names, previous), [])

    def test_refuses_a_group_too_small_to_draw(self):
        with self.assertRaises(Impossible):
            assign(["Asha", "Bilal"])

    def test_refuses_duplicate_names(self):
        with self.assertRaises(Impossible):
            assign(["Asha", "Asha", "Bilal"])

    def test_verify_catches_a_repeated_pair(self):
        names = ["Asha", "Bilal", "Chitra"]
        pairs = [Pair("Asha", "Bilal"), Pair("Bilal", "Chitra"), Pair("Chitra", "Asha")]
        problems = verify(pairs, names, [Pair("Asha", "Bilal")])
        self.assertTrue(any("repeat" in p for p in problems))
