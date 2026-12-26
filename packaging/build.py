"""Build the portable source ZIP and, with makensis on PATH, Windows setup."""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--windows", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        payload = stage / "payload"
        payload.mkdir()
        shutil.copytree(ROOT / "cap", payload / "cap", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in ("pyproject.toml", "README.md", "LICENSE", "NOTICE", "Install-CAP.cmd"):
            shutil.copyfile(ROOT / name, payload / name)
        shutil.copyfile(ROOT / "cap/web/spider.svg", payload / "spider.svg")
        (payload / "packaging").mkdir()
        shutil.copyfile(ROOT / "packaging/setup.ps1", payload / "packaging/setup.ps1")
        with ZipFile(out / "CAP-desktop.zip", "w", ZIP_DEFLATED) as bundle:
            for file in sorted(payload.rglob("*")):
                if file.is_file():
                    bundle.write(file, Path("CAP") / file.relative_to(payload))
        if args.windows:
            shutil.copyfile(ROOT / "packaging/windows.nsi", stage / "windows.nsi")
            subprocess.run(["makensis", "-V2", "windows.nsi"], cwd=stage, check=True)
            shutil.copyfile(stage / "CAP-Setup.exe", out / "CAP-Setup.exe")


if __name__ == "__main__":
    main()
