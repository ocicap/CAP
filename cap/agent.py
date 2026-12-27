"""CAP's native, transcript-free desktop window."""
import queue
import threading
import time
import tkinter as tk

from .audio import Voice, listen
from .companion import CONFIG, Companion
from .spider import Spider


class Agent:
    def __init__(self, root):
        self.root = root
        self.brain = Companion()
        self.events = queue.Queue()
        self.busy = threading.Event()
        self.cancel = threading.Event()
        self.closing = threading.Event()
        self.muted = threading.Event()
        self.enrolling = threading.Event()
        self.follow = 0.0
        self.mic = "Preparing local microphone model…"
        self.output_error = ""
        self.listen_stop = threading.Event()
        self.listen_epoch = 0
        self.speaking = False
        self.voice = None
        root.title("CAP")
        root.geometry("800x560")
        root.minsize(480, 360)
        bg = "#0b1120"
        root.configure(bg=bg)
        root.option_add("*Button.Background", "#172239")
        root.option_add("*Button.Foreground", "#dce6f6")
        root.option_add("*Button.ActiveBackground", "#313b53")
        root.option_add("*Button.ActiveForeground", "#ff7088")
        root.option_add("*Button.Relief", "flat")
        root.option_add("*Button.BorderWidth", 0)
        root.option_add("*Button.PadX", 12)
        root.option_add("*Button.PadY", 7)
        header = tk.Frame(root, bg=bg)
        header.pack(fill="x", padx=25, pady=(17, 7))
        tk.Label(header, text="CAP", font=("TkDefaultFont", 24, "bold italic"),
                 bg=bg, fg="#ff4a64").pack(side="left")
        self.lang = tk.Button(header, text="EN / فارسی", command=self.switch)
        self.lang.pack(side="right")
        tk.Button(header,text="Voice ID",command=self.enroll).pack(side="right",padx=5)
        self.inputs = tk.Menubutton(header, text="Microphone", bg="#172239", fg="#dce6f6")
        self.input_menu = tk.Menu(self.inputs, tearoff=False, postcommand=self.microphones)
        self.inputs.configure(menu=self.input_menu)
        self.inputs.pack(side="right", padx=5)
        self.canvas = tk.Canvas(root, bg=bg, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.spider = Spider(self.canvas)
        self.status = tk.StringVar(value="Starting CAP…")
        tk.Label(root,textvariable=self.status,wraplength=640,bg=bg,fg="#bbcbe3",
                 font=("TkDefaultFont",11)).pack(pady=5)
        self.entry = tk.Entry(root, bg="#19263c",fg="white",insertbackground="white",
                              relief="flat", show="•", font=("TkDefaultFont",14))
        self.entry.bind("<Return>", self.submit)
        controls = tk.Frame(root,bg=bg)
        controls.pack(side="bottom",pady=(4,16))
        self.mic_button = tk.Button(controls,text="Mute mic",command=self.toggle_mic)
        self.mic_button.pack(side="left")
        for label, fn in [("Type privately", self.type_privately), ("Stop voice", self.stop)]:
            tk.Button(controls,text=label,command=fn).pack(side="left",padx=4)
        self.canvas.bind("<Button-1>", lambda e: self.listen_now())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.call(None)
        self.start_listener()
        self.tick()

    def microphones(self):
        self.input_menu.delete(0, "end")
        self.input_menu.add_command(label="Listen to my next request", command=self.listen_now)
        self.input_menu.add_command(label="Test speaker", command=lambda: self.call(None))
        self.input_menu.add_command(label="Retry system default", command=lambda: self.start_listener(""))
        try:
            import sounddevice as sd
            for index, info in enumerate(sd.query_devices()):
                if info["max_input_channels"]:
                    name = info["name"]
                    self.input_menu.add_command(label=name, command=lambda n=name: self.start_listener(n))
        except (OSError, ImportError):
            self.input_menu.add_command(label="No input devices available", state="disabled")

    def start_listener(self, device_name=None):
        saved = CONFIG / "microphone"
        if device_name is not None:
            saved.write_text(device_name, encoding="utf-8")
        elif saved.is_file():
            device_name = saved.read_text(encoding="utf-8")
        self.listen_stop.set()
        self.listen_stop = threading.Event()
        self.listen_epoch += 1
        epoch = self.listen_epoch
        stop = self.listen_stop
        self.mic = "Preparing local microphone model…"
        self.idle()

        def run():
            class ListenerEvents:
                def put(_, item):
                    if not stop.is_set():
                        self.events.put(("listener", (epoch, item)))
            device = None
            if device_name:
                try:
                    import sounddevice as sd
                    device = next(i for i, d in enumerate(sd.query_devices())
                                  if d["max_input_channels"] and d["name"] == device_name)
                except (StopIteration, OSError, ImportError):
                    ListenerEvents().put(("mic", "Saved microphone unavailable · choose Microphone"))
                    return
            listen(ListenerEvents(), self.busy, stop, lambda: self.follow, self.muted,
                   self.enrolling, device, lambda: "fa" if self.brain.fa else "en")
        threading.Thread(target=run, daemon=True).start()

    def listen_now(self):
        if self.busy.is_set():
            self.stop()
        if self.muted.is_set():
            self.toggle_mic()
        self.follow = time.monotonic() + 30
        self.status.set("Listening · speak your request")

    def type_privately(self):
        self.entry.pack(fill="x",padx=60,pady=4)
        self.entry.focus_set()

    def submit(self, event):
        if self.busy.is_set():
            return
        text = self.entry.get().strip()
        self.entry.delete(0, "end")
        self.entry.pack_forget()
        if text:
            self.call(text)

    def toggle_mic(self):
        if self.muted.is_set():
            self.muted.clear()
        else:
            self.muted.set()
        self.mic_button.configure(text="Unmute mic" if self.muted.is_set() else "Mute mic")
        self.idle()

    def enroll(self):
        from . import voice_id
        if voice_id.PRINT.exists():
            self.status.set("Voice ID is enabled · say Cap with a full request")
            return
        if self.muted.is_set():
            self.toggle_mic()
        self.enrolling.set()
        self.mic = "Voice setup · speak three different sentences, pausing between them"
        self.idle()

    def switch(self):
        self.call("EnglishCap" if self.brain.fa else "farsiCap")

    def idle(self):
        if not self.busy.is_set():
            self.status.set(self.output_error or ("Mic muted" if self.muted.is_set() else self.mic))

    def stop(self):
        self.cancel.set()
        try:
            import sounddevice as sd
            sd.stop()
        except (ImportError, OSError):
            pass

    def close(self):
        self.closing.set()
        self.listen_stop.set()
        self.stop()
        if hasattr(self, "tick_id"):
            self.root.after_cancel(self.tick_id)
        self.root.destroy()

    def call(self, text):
        if self.busy.is_set():
            return
        self.busy.set()
        self.cancel.clear()
        self.status.set("Thinking…" if text else "Starting voice…")
        threading.Thread(target=self.respond,args=(text,),daemon=True).start()

    def respond(self, text):
        try:
            if text is None:
                reply = "سلام، کپ آماده‌ست." if self.brain.fa else "CAP online. I'm listening."
            else:
                try:
                    reply = self.brain.ask(text)
                except (OSError, ValueError, KeyError, IndexError):
                    reply = ("مدل در دسترس نیست. لطفاً اولاما را بررسی کن." if self.brain.fa else
                             "I can't reach my chat model. Please check Ollama or your cloud settings.")
            if not self.cancel.is_set():
                self.events.put(("speaking", None))
                if self.voice is None:
                    self.voice = Voice()
                self.voice.speak(reply, self.brain.fa, self.cancel)
                self.output_error = ""
        except Exception as exc:
            self.output_error = "Voice output unavailable · " + str(exc)[:120]
        finally:
            time.sleep(.25)  # let the speaker tail clear before rearming the microphone
            self.events.put(("done", None))

    def tick(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "listener":
                epoch, (kind, value) = value
                if epoch != self.listen_epoch:
                    continue
            if kind == "speaking":
                self.speaking = True
                self.status.set("Speaking…" if not self.brain.fa else "در حال صحبت…")
            elif kind == "done":
                self.speaking = False
                self.busy.clear()
                self.follow = time.monotonic() + 8
                self.idle()
            elif kind == "mic":
                self.mic = value
                self.idle()
            elif kind == "heard" and not self.muted.is_set():
                self.call(value)
        self.spider.draw(self.speaking)
        self.tick_id = self.root.after(36,self.tick)


def main():
    root = tk.Tk()
    Agent(root)
    root.mainloop()
