import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cap import companion as app


class CompanionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        config = patch.object(app, "CONFIG", Path(folder.name))
        config.start()
        self.addCleanup(config.stop)
        self.cap = app.Companion()

    def test_language_survives_restart(self):
        self.cap.ask("farsiCap")
        other = app.Companion()
        self.assertTrue(other.fa)
        self.assertEqual(other.ask("hello"), app.cap_reader.FARSI_REMINDER)
        other.ask("EnglishCap")
        self.assertFalse(app.Companion().fa)

    def test_memory_survives_restart_and_can_be_erased(self):
        self.cap.ask("Remember that my project is called Atlas.")
        reopened = app.Companion()
        self.assertIn("Atlas", reopened.ask("what did I say last time?"))
        reopened.ask("Forget our conversations")
        self.assertFalse(app.Companion().turns)

    def test_local_document_sessions(self):
        source = self.cap.db.parent / "notes.md"
        source.write_text("A local document", encoding="utf-8")
        self.assertEqual(self.cap.ask(f"read {source}"), "A local document")
        self.assertEqual(self.cap.turns, [])
        self.cap.ask("close the file")
        self.assertIsNone(self.cap.reader.path)

    def test_reference_answer_offline(self):
        with patch.object(app, "complete", side_effect=AssertionError):
            self.assertIn("muscles", self.cap.ask("What is progressive overload?"))

    def test_pdf_excerpts_stay_out_of_cloud_history(self):
        with patch.dict(os.environ, {"CAP_API_KEY": "fictional-test-value"}):
            self.cap.reader.pages = ["A private page."]
            with patch.object(app, "complete", return_value="Source: page one.") as model:
                self.cap.ask("What's on page one?")
                self.assertEqual(model.call_args.kwargs, {"local": True})
            self.assertEqual(self.cap.turns, [])
