# CAP

CAP lives on your desktop as a red spider. Launch it and it speaks. Say **“Cap, tell me a joke”** and it answers through your speakers. The spider walks across its web, casts silk toward the edges, and moves its legs faster while CAP talks. Your conversation stays off the screen.

![CAP's native desktop spider moving across its web](docs/cap-agent.gif)

## Install on Linux

On Ubuntu, Debian, or Fedora with a desktop session, run:

```sh
curl -fsSL https://raw.githubusercontent.com/ocicap/CAP/v0.3.1/install.sh -o /tmp/install-cap.sh && sh /tmp/install-cap.sh
```

Open **CAP** from your applications menu, or run `~/.local/bin/cap`. The installer uses an available Python 3.10–3.13 with Tk, or downloads Python 3.12 into CAP’s own directory. Ubuntu systems with Python 3.14 can use the same command. Your system Python stays in place. CAP needs PortAudio for sound and uses Poppler for PDF extraction.

## Download for Windows

[Download CAP Setup for Windows x64](https://raw.githubusercontent.com/ocicap/CAP/downloads-v0.3.1/CAP-Setup.exe). Run the installer and open the **CAP** desktop shortcut. Setup downloads a per-user Python runtime if needed and installs the speech dependencies. The installer is unsigned. The Windows build has been packaged on Linux and awaits a real Windows audio test.

## What hears you and what speaks

The installers download three models once (roughly 270 MB combined). **Faster Whisper base multilingual** recognizes microphone audio locally on CPU with INT8 inference. CAP opens the selected microphone at its native rate and resamples its audio to 16 kHz. **Piper Lessac Medium** speaks English and **Piper Amir Medium** speaks Persian, both at 22,050 Hz. Neither voice requires a subscription or transmits your reply text. eSpeak NG is the backup if a neural voice cannot load. [English model card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/medium/MODEL_CARD) · [Persian model card](https://huggingface.co/rhasspy/piper-voices/blob/main/fa/fa_IR/amir/medium/MODEL_CARD)

Select your actual input under **Microphone**. Say **“Cap, open YouTube and search Shakira.”** The status moves from *Hearing you* to *Recognizing speech* to *Speaking*. If the wake word is missed, click the spider and say the request directly. That gives you a 30-second listening window. Choose **Retry system default** after plugging in a new device.

## Desktop actions

| Say | What CAP does |
| --- | --- |
| “Open YouTube and search Shakira” | Opens a YouTube results page in your default browser. “Open YouTube” followed by “search for Shakira” also works. |
| “Type meeting at noon” | Types the words into the currently focused text field and leaves them as a draft. Put the cursor in the destination first. |
| “Ask ChatGPT why the sky is blue” | Asks you to confirm, then opens ChatGPT with that question in the URL. Sign-in and the site's response depend on your browser. The prompt may appear in browser history. |
| “Type meeting notes and then ask ChatGPT for an agenda” | Types “meeting notes” in the focused field and asks before sending the separate question. |
| “Launch Calculator” | Opens the matching installed application by display name. |
| “List buttons” then “click Settings” | Reads named buttons in the active app. CAP asks before invoking a unique match and rechecks the window on confirmation. |
| “Open Telegram and go to @username” | Opens the public username through Telegram’s link handler. |

These commands work without a chat model. Linux desktop typing uses X11's xdotool or Wayland accessibility (with wtype on compatible compositors). Named buttons require the app to expose accessibility information through AT-SPI or Windows UI Automation. Games, custom canvases and some browser content may expose few or no controls.

## Talk to it

- **“Cap.”** Hear a greeting. You have eight seconds after a reply to speak a follow-up. Later, start your next request with “Cap.”
- **“FarsiCap.”** CAP switches to Persian and remembers the setting. Say **«کپ، ساعت چنده؟»** or switch back with **“EnglishCap.”** The language button also works.
- **“Remember that my project is called Atlas.”** CAP acknowledges the note. **“What did I say last time?”** works after a restart. **“Forget our conversations”** clears saved exchanges.
- **“Cap, list my downloads.”** Hear up to twenty filenames, without opening a terminal.
- **“Cap, open notes.pdf and read it.”** CAP reads a passage aloud. Say **“keep reading”**, ask a question, or **“close the file.”** It can also read plain text, Markdown, CSV, JSON, HTML source, and text from DOCX. For PDF install `pdftotext` on your PATH. Scanned pages require OCR.
- **“History mode: trade in the Indian Ocean.”** With a chat model, CAP tells a longer story. Ask for a short account when you prefer one.

Click the spider to listen without the wake word, **Mute mic** to pause listening, or **Stop voice** to interrupt speech. **Type privately** opens a masked command field. Enter submits it and hides it again. The window shows agent status, never a chat transcript.

### Set up open-ended conversation

Start [Ollama](https://ollama.com/download) and run `ollama pull qwen3:4b`. CAP uses it for open-ended chat, contextual jokes, document questions and long history. No network is needed after the local models are downloaded. The greeting, language controls, notes, clock, Downloads listing, and starter knowledge work without a chat model. Set `CAP_LOCAL_MODEL` to choose another installed model.

For cloud chat, set `CAP_API_KEY` before launch. The defaults use OpenAI's chat completions API and `gpt-4o-mini`. Override with `CAP_API_URL` (HTTPS) and `CAP_CLOUD_MODEL`. General questions and recent context go to that provider. Document questions use local Ollama.

### Memory and microphone

Conversation memory is a local SQLite file under `${XDG_CONFIG_HOME:-~/.config}/cap/`. CAP uses the five most recent saved exchanges as model context. Document passages stay out of general chat memory. This database contains readable text. Keep passwords in a password manager.

Microphone transcription runs locally. **Voice ID** lets you enroll with three sentences and pauses. This optional setup downloads the upstream speaker model and keeps a voiceprint on the device. Once enrolled, say “Cap” together with your request so CAP hears enough speech to compare. Short or uncertain voice matches are ignored. Speaker matching has false accepts and false rejects. Physical access to your unlocked desktop still permits typed input.

## Running from source

```sh
git clone https://github.com/ocicap/CAP.git
cd CAP
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m cap
```

The default entry point opens a native Tk window. CAP uses its own audio input/output pipeline. On Linux, confirm that your chosen Python includes Tk and that PortAudio is installed. On Windows the installer handles desktop launch. Set `CAP_WHISPER_MODEL` to another faster-whisper model name or an existing local model directory if needed.

If CAP is silent, check the **status under the spider**, the system default speaker, and application volume. If only input fails, check microphone permissions, the default capture device, and whether the model has finished downloading. The companion can still accept masked typed commands and speak replies.

CAP builds on [OpenUltron](https://github.com/codeWithNitish01/OpenUltron) and [OpenJarvis](https://github.com/open-jarvis/OpenJarvis). The earlier desktop runtime is preserved in [desktop](desktop/). The spider art and motion are original to CAP. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
