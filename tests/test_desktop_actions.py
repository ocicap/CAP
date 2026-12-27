import unittest
from unittest.mock import patch
from cap.actions import DesktopActions
from cap.controls import operate


class Commands(unittest.TestCase):
    def setUp(self):
        self.agent = DesktopActions()

    @patch("webbrowser.open", return_value=True)
    def test_browser_search(self, opened):
        self.agent.handle("Cap, open YouTube, and search Shakira.", False)
        opened.assert_called_once_with("https://www.youtube.com/results?search_query=Shakira", new=2)
        self.agent.handle("search for R&B", False)
        self.assertIn("R%26B", opened.call_args.args[0])

    @patch("webbrowser.open", return_value=True)
    def test_chat_confirmation(self, opened):
        self.agent.handle("ask why is the sea blue from ChatGPT", False)
        opened.assert_not_called()
        self.agent.handle("yes", False)
        self.agent.handle("yes", False)
        opened.assert_called_once_with("https://chatgpt.com/?q=why+is+the+sea+blue", new=2)

    @patch("cap.actions.type_text")
    def test_persian_dictation(self, enter):
        self.agent.handle("کپ، تایپ کن جلسه ساعت پنج", True)
        enter.assert_called_once_with("جلسه ساعت پنج")

    @patch("webbrowser.open", return_value=True)
    @patch("cap.actions.type_text")
    def test_dictate_then_ask(self, enter, browser):
        self.agent.handle("Type buy milk and ask what does pasteurization do from ChatGPT.", False)
        enter.assert_called_once_with("buy milk")
        browser.assert_not_called()
        self.agent.handle("yes", False)
        self.assertIn("what+does+pasteurization+do", browser.call_args.args[0])

    @patch("cap.actions.type_text", side_effect=OSError("no field"))
    def test_failed_first_action_does_not_queue_second(self, enter):
        self.agent.handle("type agenda and then ask ChatGPT for suggestions", False)
        self.assertIsNone(self.agent.pending)

    def test_focus_and_ambiguity(self):
        def unexpected(_):
            self.fail("unexpected activation")
        self.assertIn("error", operate("other", [("Send",1)], "click", "Send", "first", unexpected))
        self.assertIn("error", operate("first", [("Send",1),("Send",2)], "click", "Send", "first", unexpected))
