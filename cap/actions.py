"""Desktop actions directly requested by the current speaker."""
import configparser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import webbrowser
from urllib.parse import urlencode


def type_text(text):
    """Enter a single line without sending it. Never interpret text as shell or keys."""
    if not text or any(ord(char) < 32 for char in text):
        raise ValueError("Dictate one line at a time.")
    if sys.platform.startswith("linux") and os.environ.get("XDG_SESSION_TYPE") == "wayland":
        # AT-SPI inserts at the caret in the focused editable widget on GNOME/KDE.
        # The distribution's Python owns the GI bindings, outside our private venv.
        helper = os.path.join(os.path.dirname(__file__), "wayland_type.py")
        try:
            result = subprocess.run(["/usr/bin/python3", helper], input=text, text=True,
                                    capture_output=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            result = None
        if result is not None and result.returncode == 0:
            return
        if result is not None and result.returncode == 2:
            raise ValueError("Choose a non-password field.")
        if not shutil.which("wtype"):
            raise OSError("Focus an accessible text field, or install wtype on a compatible compositor.")
        subprocess.run(["wtype", "--", text], check=True, timeout=15)
    elif sys.platform.startswith("linux"):
        if not shutil.which("xdotool"):
            raise OSError("Install xdotool for typing on X11.")
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--", text], check=True, timeout=30)
    else:
        from pynput.keyboard import Controller
        Controller().type(text)


def launch_app(name, fa):
    """Match an installed launcher by display name. Its desktop handles its command."""
    if sys.platform == "win32":
        roots = [Path(os.environ[k]) / "Microsoft/Windows/Start Menu/Programs"
                 for k in ("APPDATA", "PROGRAMDATA") if k in os.environ]
        matches = [p for root in roots for p in root.rglob("*.lnk") if p.stem.casefold() == name.casefold()]
    else:
        roots = [Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share"),
                 *(Path(folder) for folder in os.getenv("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"))]
        matches = []
        for root in roots:
            for path in (root/"applications").glob("*.desktop"):
                entry = configparser.ConfigParser(interpolation=None, strict=False)
                try:
                    entry.read(path, encoding="utf-8")
                    label = entry["Desktop Entry"]
                    if label.get("Type") == "Application" and label.get("Name", "").casefold() == name.casefold():
                        matches.append(path)
                except (KeyError, ValueError, UnicodeError, configparser.Error):
                    continue
    if not matches:
        return "برنامه پیدا نشد." if fa else f"I couldn't find {name} among your installed apps."
    if sys.platform == "win32":
        os.startfile(matches[0])
    else:
        subprocess.run(["gio", "launch", str(matches[0])], check=True, timeout=8)
    return "برنامه اجرا شد." if fa else f"Launched {name}."


def control(action, name="", window=""):
    python = sys.executable if sys.platform == "win32" else "/usr/bin/python3"
    try:
        result = subprocess.run([python, str(Path(__file__).with_name("controls.py"))],
                                input=json.dumps([action, name, window]), text=True,
                                capture_output=True, check=True, timeout=8)
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"error":"unavailable"}


class DesktopActions:
    def __init__(self):
        self.pending = None
        self.site = None

    def open(self, url, fa):
        try:
            opened = webbrowser.open(url, new=2)
        except (OSError, webbrowser.Error):
            opened = False
        if opened:
            return "در مرورگر باز شد." if fa else "Opened in your browser."
        return "مرورگر باز نشد." if fa else "I couldn't open your default browser."

    def handle(self, request, fa):
        text = re.sub(r"^(?:(?:hey )?cap|کپ|کاپ)[،,]?\s+", "", request.strip(), flags=re.I)
        text = re.sub(r"^(?:pilot mode|حالت پایلوت)[،,:. ]+", "", text, flags=re.I)
        cmd = text.rstrip(".!?؟ ").casefold()
        pending, self.pending = self.pending, None
        if pending and cmd in {"yes", "yes please", "send it", "confirm", "بله", "بفرست", "آره"}:
            if time.monotonic() > pending[1]:
                return "دوباره درخواست کن." if fa else "That confirmation expired. Ask me again."
            if len(pending) == 3:
                result = control("click", pending[0], pending[2])
                if result.get("clicked"):
                    return "انجام شد." if fa else "Clicked."
                return "پنجره یا دکمه تغییر کرده است." if fa else "The window or button is no longer available."
            return self.open("https://chatgpt.com/?" + urlencode({"q":pending[0]}), fa)
        if pending and cmd in {"no", "cancel", "نه", "لغو"}:
            return "لغو شد." if fa else "Cancelled."
        if cmd in {"list buttons", "what buttons are here", "دکمه‌ها را بخوان"}:
            buttons = control("list").get("buttons", [])
            return ", ".join(buttons) or ("دکمه‌ای پیدا نشد." if fa else "I couldn't see any accessible buttons in the active window.")
        click = re.fullmatch(r"(?:click|press the button) (.+?)|روی (.+?) کلیک کن", text.rstrip(".!؟"), re.I)
        if click:
            info = control("inspect", click[1] or click[2])
            if "window" not in info:
                return "دکمهٔ یکتایی پیدا نشد." if fa else "I couldn't identify a unique visible button with that name."
            self.pending = (info["name"], time.monotonic()+45, info["window"])
            return (f"روی {info['name']} کلیک کنم؟" if fa else f"Click {info['name']} in the active window? Say yes or cancel.")
        youtube = re.fullmatch(
            r"(?:open\s+youtube[,;]?\s+(?:and\s+)?(?:search(?:\s+for)?|look\s+up)|search\s+youtube(?:\s+for)?)\s+(.+)"
            r"|(?:توی |در )?یوتیوب\s+(.+?)\s+(?:را |رو )?(?:جستجو|جست‌وجو|سرچ) کن",
            text, re.I)
        follow = re.fullmatch(r"(?:search(?: for)?|look up) (.+)", text, re.I) if self.site == "youtube" else None
        if youtube or follow:
            match = youtube or follow
            term = next(group for group in match.groups() if group).strip().rstrip(".")
            self.site = "youtube"
            return self.open("https://www.youtube.com/results?" + urlencode({"search_query":term}), fa)
        # In a two-part request, only the first part belongs in the focused field.
        # A plain "type ..." command still preserves the listener's literal words.
        combined = re.fullmatch(
            r"(?:type|dictate)\s+(.+?)\s+and (?:then )?"
            r"(ask (?:chat\s*gpt\s+.+|.+\s+(?:from|on) chat\s*gpt[.!?]?))",
            text, re.I,
        )
        chat_text = combined[2] if combined else text
        chat = re.fullmatch(
            r"(?:open (?:chat\s*gpt) and (?:ask|type)|ask (?:chat\s*gpt))\s*[,،:]?\s+(.+)"
            r"|ask\s+(.+)\s+(?:from|on) chat\s*gpt[.!?]?"
            r"|از چت\s*جی\s*پی\s*تی بپرس\s+(.+)", chat_text, re.I)
        if chat:
            if combined:
                error = self.dictate(combined[1], fa)
                if error:
                    return error
            prompt = next(group for group in chat.groups() if group)
            self.site = "chatgpt"
            self.pending = (prompt, time.monotonic()+45)
            confirm = "این پرسش را به چت‌جی‌پی‌تی بفرستم؟" if fa else "Send that question to ChatGPT? Say yes or cancel."
            return ("Typed. " if combined else "") + confirm
        telegram = re.fullmatch(r"(?:open telegram (?:and (?:go to|open) )?|open )@([a-z][a-z0-9_]{3,31})[.]?", text, re.I)
        if telegram:
            return self.open("https://t.me/" + telegram[1], fa)
        sites = {"open gmail":("gmail","https://mail.google.com/"),
                 "open telegram":("telegram","https://web.telegram.org/"),
                 "open youtube":("youtube","https://www.youtube.com/"),
                 "یوتیوب را باز کن":("youtube","https://www.youtube.com/"),
                 "open chatgpt":("chatgpt","https://chatgpt.com/"),
                 "open chat gpt":("chatgpt","https://chatgpt.com/")}
        if cmd in sites:
            self.site, url = sites[cmd]
            return self.open(url, fa)
        typing = re.fullmatch(r"(?:type|dictate|تایپ کن)\s+(.+)",text,re.I)
        if typing:
            return self.dictate(typing[1], fa) or ("تایپ شد." if fa else "Typed.")
        app = re.fullmatch(r"(?:launch|open app|open application) (.{1,80})|برنامه (.{1,80}?) را باز کن",text,re.I)
        if app:
            try:
                return launch_app((app[1] or app[2]).rstrip("."), fa)
            except (OSError, subprocess.SubprocessError):
                return "اجرای برنامه ممکن نشد." if fa else "Your desktop couldn't launch that app."
        return None


    @staticmethod
    def dictate(text, fa):
        try:
            type_text(text)
        except (OSError, ValueError, ImportError, subprocess.SubprocessError) as exc:
            return ("تایپ انجام نشد. " if fa else "Typing failed. ") + str(exc)[:160]
        return None
