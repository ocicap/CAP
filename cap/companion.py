"""Conversation, local memory and document handling for the CAP desktop agent."""
import sqlite3
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from .actions import DesktopActions
from . import cap_history, cap_knowledge, cap_reader, files

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "cap"


def complete(messages, *, local=False):
    key = None if local else os.getenv("CAP_API_KEY")
    model = os.getenv("CAP_LOCAL_MODEL", "qwen3:4b")
    if key:
        url = os.getenv("CAP_API_URL", "https://api.openai.com/v1/chat/completions")
        if not url.startswith("https://"):
            raise ValueError("CAP_API_URL requires HTTPS")
        model = os.getenv("CAP_CLOUD_MODEL", "gpt-4o-mini")
    else:
        url = "http://127.0.0.1:11434/api/chat"
    body = {"messages": messages, "model": model, "stream": False}
    if not key:
        body.update(think=False, options={"num_ctx": 8192, "num_predict": 1800})
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    with urlopen(Request(url, json.dumps(body).encode(), headers), timeout=180) as reply:
        data = json.load(reply)
    return (data["choices"][0]["message"] if key else data["message"])["content"]


class Companion:
    def __init__(self):
        self.desktop = DesktopActions()
        self.reader = cap_reader.Reader()
        CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = CONFIG / "conversation.sqlite3"
        self.db.touch(mode=0o600, exist_ok=True)
        with sqlite3.connect(self.db) as con:
            con.execute("CREATE TABLE IF NOT EXISTS conversation (question TEXT, answer TEXT)")
            rows = con.execute("SELECT question,answer FROM conversation ORDER BY rowid DESC LIMIT 5")
            self.turns = [turn for q,a in reversed(rows.fetchall()) for turn in (
                {"role":"user","content":q}, {"role":"assistant","content":a})]
        self.fa = (CONFIG / "farsi").exists()

    def ask(self, text):
        if text.casefold().strip(".!?؟ ") in {"forget our conversations", "گفتگوها را فراموش کن"}:
            with sqlite3.connect(self.db) as con:
                con.execute("PRAGMA secure_delete=ON")
                con.execute("DELETE FROM conversation")
            self.turns.clear()
            return "گفتگوها پاک شد." if self.fa else "Conversation memory cleared."
        if re.search(r"\b(password|passphrase|api key|recovery code)\b|رمز عبور|گذرواژه", text, re.I):
            return "برای این کار از مدیر رمز استفاده کن." if self.fa else "Please use your password manager for that."
        code = cap_reader.switch_code(text)
        if code:
            CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker = CONFIG / "farsi"
            if code == "fa":
                marker.touch()
            else:
                marker.unlink(missing_ok=True)
            self.fa = code == "fa"
            return "فارسی صحبت می‌کنم." if self.fa else "English mode is on."
        if text.casefold().strip(".!?؟ ") in {"cap", "کپ", "کاپ"}:
            return "بله، گوش می‌کنم." if self.fa else "Right here. What are we doing?"
        if self.fa and not re.search(r"[آ-ی]", text):
            return cap_reader.FARSI_REMINDER
        action = self.desktop.handle(text, self.fa)
        if action is not None:
            return action
        if text.casefold().strip(".!?؟ ") in {"what did i say last", "what did i say last time", "آخرین بار چی گفتم"}:
            if self.turns:
                return self.turns[-2]["content"]
            return "هنوز چیزی به خاطر ندارم." if self.fa else "I haven't saved a conversation yet."
        if text.casefold().strip(".!?؟ ") in {"close the file","close file","close the document"}:
            text = "close the pdf"
        reply = files.open_document(text, self.reader, self.fa)
        if reply is not None:
            return reply
        reply = self.reader.handle(text, self.fa, lambda m: complete(m, local=True))
        if reply is not None:
            return reply  # PDF text stays outside general chat history.
        clean = text.casefold().strip(".!?؟ ")
        if clean.startswith(("remember that ", "remember this ", "یادت باشه ", "به خاطر بسپار ")):
            reply = "یادم می‌ماند." if self.fa else "I'll remember that."
        elif clean in {"what time is it", "tell me the time", "ساعت چنده"}:
            reply = datetime.now().strftime("%H:%M")
        elif clean in {"what's in my downloads folder", "what is in my downloads folder",
                       "list my downloads", "توی پوشه دانلود چی دارم"}:
            folder = Path.home() / "Downloads"
            if folder.is_dir():
                names = sorted((p.name for p in folder.iterdir()), key=str.casefold)
                reply = ", ".join(names[:20]) or ("پوشه خالی است." if self.fa else "The folder is empty.")
                if len(names) > 20:
                    reply += f" (+{len(names)-20})"
            else:
                reply = "پوشه دانلود پیدا نشد." if self.fa else "I couldn't find your Downloads folder."
        elif cap_history.requested(text):
            reply = "".join(cap_history.narrate(text, self.fa, complete))
        if reply is None:
            reply = cap_knowledge.answer(text, self.fa)
            if self.turns and cap_knowledge.joke_requested(text):
                try:
                    reply = self.chat(text)
                except (URLError, TimeoutError):
                    pass
        if reply is None:
            reply = self.chat(text)
        with sqlite3.connect(self.db) as con:
            con.execute("INSERT INTO conversation VALUES (?,?)", (text, reply))
        self.turns = (self.turns + [{"role": "user", "content": text},
                                    {"role": "assistant", "content": reply}])[-10:]
        return reply

    def chat(self, text):
        language = "Persian" if self.fa else "English"
        prompt = (f"You are CAP. Answer in {language}. Be curious, funny and useful. Base jokes on "
                  "the current topic. Dry and dark wit is welcome when appropriate. Treat illness, "
                  "distress and first aid seriously. Never assume the user's background.")
        return complete([{"role": "system", "content": prompt}, *self.turns,
                         {"role": "user", "content": text}])


