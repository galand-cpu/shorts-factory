"""Voice samples for the owner to choose from. No uploads, nothing saved."""
import shutil, subprocess

from ci import voice_lab

ROOT, OUT = voice_lab.ROOT, voice_lab.OUT


def main() -> int:
    shutil.rmtree(ROOT / "config" / "secrets", ignore_errors=True)
    d = OUT / "audition"
    r = subprocess.run([voice_lab.setup(), str(ROOT / "worker" / "audition.py"), str(d)], env=voice_lab._env())
    for f in sorted(d.glob("*.wav")):
        o = OUT / f"audition-{f.stem}"
        o.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-c:a", "alac", str(o / "preview.mp4")], check=True)      # lossless
    return r.returncode
