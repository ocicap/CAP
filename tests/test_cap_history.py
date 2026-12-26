import unittest

from cap.cap_history import narrate, requested


class HistoryTests(unittest.TestCase):
    def test_world_topics_and_desktop_commands(self):
        for question in (
            "gimme a summery about changiz khan and what he did",
            "Who was Queen Nzinga?",
            "Tell me the history of the Andean road system",
            "History mode: trade in the Indian Ocean",
            "درباره تاریخچه چاپ در کره بگو",
        ):
            self.assertTrue(requested(question), question)
        self.assertFalse(requested("Open my history of Peru PDF"))

    def test_short_and_long_accounts(self):
        calls = []

        def complete(messages):
            calls.append(messages[-1]["content"])
            self.assertIn("Persian", messages[0]["content"])
            return "روایت " * 220

        parts = list(narrate("تاریخ جهان", True, complete))
        self.assertGreaterEqual(len(" ".join(parts).split()), 1000)
        self.assertEqual(len(calls), 5)
        self.assertEqual(len(list(narrate("یک روایت کوتاه", True, complete))), 1)
