import unittest
from backend.advisory_tools import dna_learning, game_economy, messenger_draft


class AdvisoryToolsTests(unittest.TestCase):
    def test_messenger_draft_never_claims_delivery(self):
        draft = messenger_draft("123456", " Hello ")
        self.assertFalse(draft["sent"])
        self.assertEqual(draft["status"], "draft_only")
        self.assertEqual(draft["payload"]["message"]["text"], "Hello")

    def test_messenger_rejects_bad_recipient_and_empty_message(self):
        for recipient, message in [("Alice", "hello"), ("+1-202-555-0123", "hello"), ("123", "   "), ("123", "x" * 2001)]:
            with self.subTest(recipient=recipient):
                with self.assertRaises(ValueError):
                    messenger_draft(recipient, message)

    def test_deterministic_game_arithmetic(self):
        result = game_economy(100, 10, 8, 0, 30, 10, 42)
        self.assertEqual(result["mean_final_resources"], 160)
        self.assertEqual(result["depletion_percent"], 0)

    def test_game_depletion_and_reproducibility(self):
        self.assertEqual(game_economy(5, 0, 10, 0, 2, 10, 42)["depletion_percent"], 100)
        self.assertEqual(game_economy(50, 10, 12, 8, 20, 100, 9), game_economy(50, 10, 12, 8, 20, 100, 9))

    def test_game_rejects_unbounded_work_and_nonfinite_numbers(self):
        for args in [(1, 1, 1, 1, 201, 1, 1), (1, 1, 1, 1, 1, 1001, 1), (float("nan"), 1, 1, 1, 1, 1, 1), (-1, 1, 1, 1, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                game_economy(*args)

    def test_dna_counts_case_and_whitespace(self):
        result = dna_learning("ac gT\nGG")
        self.assertEqual(result["length"], 6)
        self.assertEqual(result["base_counts"], {"A": 1, "C": 1, "G": 3, "T": 1})
        self.assertEqual(result["gc_percent"], 66.67)

    def test_dna_rejects_invalid_and_oversized_inputs(self):
        for sequence in ["", "ACGU", "ACGN", "A" * 2001]:
            with self.assertRaises(ValueError):
                dna_learning(sequence)


if __name__ == "__main__":
    unittest.main()
