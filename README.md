# CAP

A desktop companion that speaks English and فارسی. Open a paper and ask where the author makes a claim. Hear the story of a city on the Silk Road. Ask for a joke when the footnotes start winning.

![CAP's Linux home screen with its red spider emblem, navy web, three starter prompts and message box](docs/cap-desktop.png)

## Start CAP on Linux

You need **Python 3.10 or newer**, Git, and a web browser. The home screen, language switch, jokes and small built-in reference collection run with Python’s standard library.

```bash
git clone https://github.com/ocicap/Genius-CAP.git
cd Genius-CAP
python3 -m cap
```

Using a downloaded ZIP? Extract it, open a terminal in the folder containing this README, and run the last command. CAP opens a private loopback address in your browser. Leave the terminal running and press **Ctrl+C** there to quit. If your browser didn’t open, click the address printed in the terminal.

**First conversation:** choose **Break the ice**, then **Send**. Click **EN → فارسی** or type `farsiCap` to switch languages. Type `EnglishCap` to switch back. **Read replies aloud** uses the voices installed in your browser or operating system. Persian voice availability varies by system.

### Give CAP a local model

For open-ended conversation, PDF questions and history, install [Ollama for Linux](https://ollama.com/download/linux). With Ollama running, download the default model once:

```bash
ollama pull qwen3:4b
ollama run qwen3:4b "Say hello in Persian"
```

Exit the model session with `/bye`, then launch CAP. The model stays on disk for offline use. To use an already-installed model, start CAP with `CAP_LOCAL_MODEL=your-model-name python3 -m cap`. Speed and answer quality depend on your hardware and model.

### Read a PDF

Install Poppler. On Ubuntu or Debian run `sudo apt install poppler-utils`. On Fedora use `sudo dnf install poppler-utils`. Put a text-based PDF in Downloads, then try these in sequence:

> Open lecture-notes.pdf and read it  
> Keep reading  
> Which page explains the main assumption?  
> Close the PDF

CAP opens the file in your viewer and reads it in passages. Questions use page excerpts and the local Ollama model. Check citations in the original document. Image-only scans need OCR first. For duplicate names, give the full path.

## What to try

| Ask CAP | What happens |
| --- | --- |
| **History mode: trade in the Indian Ocean** | CAP asks the model for a long account covering chronology, two episodes and the consequences. Add “keep it short” for a brief version. |
| **تاریخچهٔ چاپ در کره را بگو** | In Farsi mode, CAP narrates in Persian. The mode survives a restart. |
| **What is progressive overload?** | Get a built-in training explanation even before installing a model. |
| **Tell me a joke** | CAP can answer immediately. In a conversation, a configured model can riff on the subject you were discussing. |
| **What changes if I cut my study time in half?** | CAP uses recent turns so you can refine a plan. The default launcher keeps those turns in memory until you quit. |

## How it works

The page sends your message to a Python process bound to `127.0.0.1`. Language commands and built-in answers run there. The PDF reader extracts page text with Poppler. Open-ended questions go to Ollama by default. CAP starts with an empty conversation and learns your interests from what you share.

**Optional cloud chat.** Set `CAP_API_KEY` in your environment to use the OpenAI API for general chat and history. You can set `CAP_CLOUD_MODEL` (default `gpt-4o-mini`) and `CAP_API_URL` for another compatible HTTPS chat-completions provider. When cloud mode is active, general prompts and recent general chat turns go to that provider and its usage charges apply. PDF questions in the default launcher always use Ollama. Keep keys out of Git.

**Language preference** lives under `${XDG_CONFIG_HOME:-~/.config}/cap/`. The lightweight interface recognizes Persian script for its language reminder. The full desktop runtime also uses speech-language detection.

## Hands-free desktop runtime

The lightweight launcher above takes typed input. The [full desktop source](desktop/) also includes the microphone listener, “Cap” wake word, tray controls, voice enrollment and the alternate dashboard. It has a separate installation and a larger dependency set.

On Linux, this runtime expects Python 3.11, uv, Node.js 22.22 or newer, npm 11.19.x, a working microphone, PortAudio and Tk. Install `espeak-ng` for private speech output. From the repository root:

```bash
cd desktop
uv sync --extra desktop --extra voice --extra ultron-desktop --extra browser --python 3.11
(cd frontend && npx -y npm@11.19.0 ci)
.venv/bin/python -m ultron.ultron_desktop --open
```

The Python module retains its upstream import name. This installation is experimental on Linux. In the release workspace the dashboard dependencies failed npm integrity checks, so the complete hands-free installation and microphone flow remain unverified. The starter interface runs independently. Voice identification in the inherited runtime is a convenience feature and cannot protect passwords. Linux-wide Pilot automation, a password vault, and persistent wake-up challenges remain development goals.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Model unavailable | Run `ollama list` and confirm your chosen model is installed. Check the Ollama service on port 11434. |
| Browser didn’t open | Run `python3 -m cap --no-browser` and open the printed URL on the same PC. |
| PDF won’t open | Run `pdftotext -v`, check the filename, then try its absolute path. |
| A reply sounds wrong in Persian | Install a Persian system voice or turn off **Read replies aloud** to use text. |

## Development and credits

Run `python3 -m unittest discover -s tests` for the starter tests. The lightweight UI lives in [cap/web](cap/web/), the conversation service in [cap/__main__.py](cap/__main__.py), and the earlier desktop runtime in [desktop](desktop/).

CAP builds on [OpenUltron](https://github.com/codeWithNitish01/OpenUltron) and [OpenJarvis](https://github.com/open-jarvis/OpenJarvis). The spider emblem and web treatment were created for CAP. See the [Apache 2.0 license](LICENSE) and [upstream notices](NOTICE).
