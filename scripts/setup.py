"""Install dependencies inside this checkout, without modifying shell settings."""

import argparse, subprocess as sp, sys, shutil, venv, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--check",
        action="store_true",
        help="Read-only. Check the active Python or existing local environment",
    )
    ap.add_argument(
        "--asr",
        action="store_true",
        help="Also install faster-whisper, without model weights",
    )
    args = ap.parse_args()
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9+ required")
    for name in ["ffmpeg", "ffprobe", "npm", "node"]:
        if not shutil.which(name):
            raise SystemExit("Missing from PATH: " + name)

    def run(*cmd, quiet=False):
        return (
            sp.check_output(cmd, cwd=ROOT, text=True, encoding="utf8", errors="replace")
            if quiet
            else sp.check_call(cmd, cwd=ROOT)
        )

    if int(run("node", "-p", 'process.versions.node.split(".")[0]', quiet=True)) < 18:
        raise SystemExit("Node 18+ required")
    if "libx264" not in run("ffmpeg", "-hide_banner", "-encoders", quiet=True):
        raise SystemExit("FFmpeg with libx264 required")
    v = ROOT / ".venv"
    py = v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not args.check:
        if not v.exists():
            venv.create(str(v), with_pip=True)
        if not py.is_file():
            raise SystemExit("Check existing .venv before continuing")
        run(
            str(py),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            "requirements.txt",
            *(["faster-whisper"] if args.asr else []),
        )
        # Do not erase an existing dependency tree on repeated setup.
        run(
            shutil.which("npm"),
            "install" if (ROOT / "node_modules").exists() else "ci",
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
        )
    exe = str(py) if py.exists() else sys.executable
    run(exe, "-c", "import numpy,scipy,PIL" + (",faster_whisper" if args.asr else ""))
    run(
        "node",
        "-e",
        """const f = require('@napi-rs/canvas').GlobalFonts
    const names = f.families.map(x=>x.family).filter(n=>/YaHei|PingFang|Noto Sans CJK|Source Han Sans|WenQuanYi/.test(n))
    console.log("CJK font candidates:",names.join(", ") || "set film.font to your installed family")""",
    )
    print("Python for future commands:", exe)


if __name__ == "__main__":
    main()
