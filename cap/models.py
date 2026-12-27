"""Install CAP's versioned speech models once, on the user's own machine."""
import hashlib
import os
import tempfile
from pathlib import Path
from urllib.request import urlopen

CACHE = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "cap" / "models"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/6992629d6fdfcf57cbf19cae34e747a532a390f6"
WHISPER = "https://huggingface.co/Systran/faster-whisper-base/resolve/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"


def fetch(base, folder, name, digest=None):
    target = folder / name
    if target.is_file():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as file:
        temporary = Path(file.name)
        try:
            with urlopen(f"{base}/{name}", timeout=45) as response:
                while chunk := response.read(1024 * 1024):
                    checksum.update(chunk)
                    file.write(chunk)
            file.close()
            if digest and digest != checksum.hexdigest():
                raise OSError(f"Incomplete or invalid model download: {name}")
            temporary.replace(target)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)
    return target


def voice_model(farsi):
    lang, region, speaker, digest = (
        ("fa", "fa_IR", "amir", "e8c2f4c8381bec787bec81cedf6d0b32ddeb5eaeb136cc1c554014614eefe443")
        if farsi else
        ("en", "en_US", "lessac", "5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f")
    )
    base = f"{PIPER}/{lang}/{region}/{speaker}/medium"
    name = f"{region}-{speaker}-medium.onnx"
    folder = CACHE / speaker
    fetch(base, folder, name + ".json")
    return fetch(base, folder, name, digest)


def microphone_model():
    if custom := os.getenv("CAP_WHISPER_MODEL"):
        return custom
    folder = CACHE / "whisper-base"
    for name in ("config.json", "tokenizer.json", "vocabulary.txt"):
        fetch(WHISPER, folder, name)
    fetch(WHISPER, folder, "model.bin", "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9")
    return str(folder)


if __name__ == "__main__":
    for label, load in (("English voice", lambda: voice_model(False)),
                        ("Persian voice", lambda: voice_model(True)),
                        ("multilingual speech recognition", microphone_model)):
        print(f"Preparing {label}…", flush=True)
        print(load(), flush=True)
