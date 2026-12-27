"""Offline EN/FA synthesis and local microphone transcription."""
import ctypes as c
import os
import re
import threading
import time
from pathlib import Path

import numpy as np

from . import models


class Voice:
    """Render speech synchronously into PCM before sending it to the output device."""

    def __init__(self):
        import espeakng_loader as loader
        self.lib = c.CDLL(loader.get_library_path())
        self.rate = self.lib.espeak_Initialize(2, 0, os.fsencode(Path(loader.get_data_path()).parent), 0)
        if self.rate <= 0:
            raise RuntimeError("CAP could not load its voices.")
        self.neural = {}
        self.parts = []
        callback = c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
        self.receive = callback(self._receive)
        self.lib.espeak_SetSynthCallback(self.receive)
        self.lib.espeak_Synth.argtypes = [c.c_char_p, c.c_size_t, c.c_uint, c.c_int,
                                          c.c_uint, c.c_uint, c.c_void_p, c.c_void_p]
        self.lock = threading.Lock()

    def _receive(self, data, count, events):
        if data and count:
            self.parts.append(c.string_at(data, count * 2))
        return 0

    def render(self, text, fa):
        with self.lock:
            self.parts.clear()
            if self.lib.espeak_SetVoiceByName(b"fa" if fa else b"en-us") != 0:
                raise RuntimeError("Requested voice unavailable.")
            encoded = text.encode("utf-8")
            if self.lib.espeak_Synth(encoded, len(encoded)+1, 0, 1, 0, 1, None, None):
                raise RuntimeError("Speech synthesis failed.")
            return np.frombuffer(b"".join(self.parts), dtype=np.int16)

    @staticmethod
    def play(pcm, rate):
        import sounddevice as sd
        try:
            sd.check_output_settings(channels=1, dtype="int16", samplerate=rate)
        except sd.PortAudioError:
            native_rate = int(sd.query_devices(kind="output")["default_samplerate"])
            pcm = np.interp(np.arange(0, len(pcm), rate / native_rate),
                            np.arange(len(pcm)), pcm).astype(np.int16)
            rate = native_rate
        sd.play(pcm, rate, blocking=True)

    def speak(self, text, fa, cancelled):
        for line in re.split(r"(?<=[.!?؟])\s+|\n+", text):
            if cancelled.is_set():
                break
            if line.strip():
                if fa not in self.neural:
                    try:
                        from piper_tts import PiperVoice
                        self.neural[fa] = PiperVoice.load(models.voice_model(fa))
                    except (ImportError, OSError, RuntimeError, ValueError):
                        self.neural[fa] = None
                voice = self.neural[fa]
                if voice:
                    for part in voice.synthesize(line.strip()):
                        if cancelled.is_set():
                            return
                        self.play(part.audio_int16_array, part.sample_rate)
                else:
                    pcm = self.render(line, fa)
                    if len(pcm) and not cancelled.is_set():
                        self.play(pcm, self.rate)


def addressed(text, follow):
    match = re.match(r"^\s*(?:(?:hey|hi|سلام)\s+)?(?:cap|کپ|کاپ)(?=$|[\s،,.!?؟])", text, re.I)
    if match:
        return text[match.end():].strip(" ،,.!?؟") or "cap"
    if re.fullmatch(r"(?:farsi|english|فارسی|انگلیسی|انگلیش)\s*(?:cap|کپ|کاپ)[.!?؟]*", text, re.I):
        return text.replace("کاپ", "کپ")
    return text if follow else None


def listen(events, paused, closing, follow_until, muted, enrolling, device=None, language=lambda: "en"):
    """Segment microphone bursts by energy, then run multilingual Whisper locally."""
    try:
        from . import voice_id
        import sounddevice as sd
        from faster_whisper import WhisperModel
        model = WhisperModel(models.microphone_model(), device="cpu", compute_type="int8", cpu_threads=4)
        selected = device if device is not None else sd.default.device[0]
        if selected is None or selected < 0:
            raise OSError("No default input. Choose a microphone in Audio.")
        rate = int(sd.query_devices(selected, "input")["default_samplerate"])
        block = round(rate * .08)
        with sd.InputStream(device=selected, samplerate=rate, channels=1, dtype="float32", blocksize=block) as mic:
            events.put(("mic", 'Say “Cap”'))
            frames, lead = [], []
            quiet = 0
            clips = []
            floor = 0.001
            while not closing.is_set():
                chunk = mic.read(block)[0][:, 0].copy()
                if paused.is_set() or muted.is_set():
                    frames.clear()
                    lead.clear()
                    quiet = 0
                    continue
                energy = float(np.sqrt(np.mean(chunk ** 2)))
                loud = energy > max(0.002, floor * 2.8)
                if not frames and not loud:
                    floor = 0.98 * floor + 0.02 * energy
                    lead = (lead + [chunk])[-3:]
                    continue
                if not frames:
                    events.put(("mic", "Hearing you…"))
                    frames.extend(lead)
                    lead.clear()
                frames.append(chunk)
                quiet = 0 if loud else quiet + 1
                if quiet < 9 and len(frames) < 225:
                    continue
                audio = np.concatenate(frames)
                if rate != 16000:
                    positions = np.arange(0, len(audio), rate / 16000)
                    audio = np.interp(positions, np.arange(len(audio)), audio).astype(np.float32)
                frames.clear()
                quiet = 0
                if enrolling.is_set():
                    if voice_id.PRINT.exists():
                        enrolling.clear()
                        continue
                    if voice_id._speech_seconds(audio) >= 1.5:
                        clips.append(audio)
                    if len(clips) < 3:
                        events.put(("mic", f"Voice setup · speak a full sentence, then pause ({len(clips)}/3)"))
                        continue
                    events.put(("mic", "Preparing your local voiceprint…"))
                    if voice_id.ensure_model():
                        voice_id.enroll(clips)
                        events.put(("mic", "Voice ID on · say Cap with your request"))
                    else:
                        events.put(("mic", "Voice setup failed · check connection and retry"))
                    clips.clear()
                    enrolling.clear()
                    continue
                if voice_id.PRINT.exists():
                    score = voice_id.score(audio)
                    if score is None or not score >= voice_id.THRESHOLD:
                        events.put(("mic", "Voice ID · say a longer request"))
                        continue
                follow = time.monotonic() < follow_until()
                events.put(("mic", "Recognizing speech…"))
                segments, _ = model.transcribe(audio, language=None if language() == "fa" else "en", beam_size=3,
                                               condition_on_previous_text=False)
                text = " ".join(s.text.strip() for s in segments).strip()
                command = addressed(text, follow)
                if command and not paused.is_set() and not muted.is_set():
                    events.put(("heard", command))
                    events.put(("mic", 'Say “Cap”'))
                else:
                    events.put(("mic", 'Wake word missed · click the spider and speak again'))
    except Exception as exc:
        events.put(("mic", f"Microphone unavailable · {str(exc)[:110]}"))
