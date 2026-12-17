"""Qwen3-TTS on a free GitHub machine: sets up its own Python environment; `design` makes new invented voices."""
import os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"


def _env() -> dict:      # third-party packages never see our logins
    return {k: v for k, v in os.environ.items() if not any(x in k for x in ("TOKEN", "GATEWAY", "SECRET"))}


def setup() -> str:
    """Create the voice environment once per run and tell worker.story where it is."""
    venv = Path.home() / "qwen-venv"
    py = str(venv / "bin" / "python")
    if not Path(py).exists():
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        pip = [py, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
        subprocess.run([*pip, "torch", "torchaudio", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True, env=_env())
        subprocess.run([*pip, "qwen-tts==0.1.1", "faster-whisper", "num2words==0.5.14"], check=True, env=_env())
        subprocess.run("sudo apt-get install -y -qq sox > /dev/null", shell=True, env=_env())
    os.environ["QWEN_PY"] = py
    return py


def design() -> int:
    shutil.rmtree(ROOT / "config" / "secrets", ignore_errors=True)      # this test needs no logins
    r = subprocess.run([setup(), str(ROOT / "worker" / "qwen_say.py"), "design", str(OUT / "lab")], env=_env())
    for f in sorted((OUT / "lab").glob("*.wav")):
        d = OUT / f"voicelab-{f.stem}"
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-c:a", "alac", str(d / "preview.mp4")], check=True)
    return r.returncode
