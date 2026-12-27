# CAP

CAP lives on your desktop as a red spider. Launch it and it speaks. Say **“Cap, tell me a joke”** and it answers through your speakers. The spider walks across its web, casts silk toward the edges, and moves its legs faster while CAP talks. Your conversation stays off the screen.

![CAP's native desktop spider moving across its web](docs/cap-agent.gif)

## Install on Linux

On Ubuntu, Debian, or Fedora with a desktop session, run:

```sh
curl -fsSL https://raw.githubusercontent.com/ocicap/CAP/v0.2.2/install.sh -o /tmp/install-cap.sh && sh /tmp/install-cap.sh
```

Open **CAP** from your applications menu, or run `~/.local/bin/cap`. The installer uses an available Python 3.10–3.13 with Tk, or downloads Python 3.12 into CAP’s own directory. Ubuntu systems with Python 3.14 can use the same command. Your system Python stays in place. CAP needs PortAudio for sound and uses Poppler for PDF extraction.

## Download for Windows

[Download CAP Setup for Windows x64](https://raw.githubusercontent.com/ocicap/CAP/downloads-v0.2.1/CAP-Setup.exe). Run the installer and open the **CAP** desktop shortcut. Setup downloads a per-user Python runtime if needed and installs the speech dependencies. The installer is unsigned. The Windows build has been packaged on Linux and awaits a real Windows audio test.

Both installers need the internet for setup. On first launch the microphone listener downloads a multilingual Whisper model. **Speech output works independently** using the bundled eSpeak NG engine, including a Persian voice. There is no speech subscription. The voice is synthetic. First-run model preparation may take several minutes.

## Talk to it

- **“Cap.”** Hear a greeting. You have eight seconds after a reply to speak a follow-up. Later, start your next request with “Cap.”
- **“FarsiCap.”** CAP switches to Persian and remembers the setting. Say **«کپ، ساعت چنده؟»** or switch back with **“EnglishCap.”** The language button also works.
- **“Remember that my project is called Atlas.”** CAP acknowledges the note. **“What did I say last time?”** works after a restart. **“Forget our conversations”** clears saved exchanges.
- **“Cap, list my downloads.”** Hear up to twenty filenames, without opening a terminal.
- **“Cap, open notes.pdf and read it.”** CAP reads a passage aloud. Say **“keep reading”**, ask a question, or **“close the file.”** It can also read plain text, Markdown, CSV, JSON, HTML source, and text from DOCX. For PDF install `pdftotext` on your PATH. Scanned pages require OCR.
- **“History mode: trade in the Indian Ocean.”** With a chat model, CAP tells a longer story. Ask for a short account when you prefer one.

Click the spider to call CAP, **Mute mic** to pause listening, or **Stop voice** to interrupt speech. **Type privately** opens a masked command field. Enter submits it and hides it again. The window shows agent status, never a chat transcript.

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
