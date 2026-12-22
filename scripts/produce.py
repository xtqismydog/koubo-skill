"""Build into a new output folder. Excerpts preserve the original full-film clock."""

import argparse, json, shutil, subprocess as sp
from pathlib import Path
from timing import load
from audio import read, mix, sr
from review import check


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--width", type=int, choices=(360, 540, 720, 1080), default=1080)
    ap.add_argument("--range", type=float, nargs=2, metavar=("FROM", "TO"))
    ap.add_argument("--encoder", choices=["libx264", "h264_nvenc"], default="libx264")
    ap.add_argument(
        "--publish",
        type=Path,
        metavar="POST",
        help="Build local delivery after review checks",
    )
    ap.add_argument("--draw", type=Path, help="Trusted local cover.cjs for --publish")
    a = ap.parse_args()
    base = a.film.resolve().parent
    out = a.out.resolve()
    d = load(a.film)
    if not (base / "scenes.cjs").is_file():
        raise ValueError("Author scenes.cjs first")
    demo = d.get("demo", False)
    if a.draw and not a.publish:
        ap.error("--draw needs --publish")
    if a.publish and (a.range or (not demo and a.width != 1080)):
        ap.error("Use --publish only for a full master or the complete demo")
    if not demo and not d.get("voice"):
        raise ValueError(
            "No narration. Use demo:true only for a clearly marked storyboard."
        )
    voice = read(base / d["voice"]) if d.get("voice") else None
    if voice is not None and abs(len(voice) / sr - d["duration"]) > 0.0001:
        raise ValueError("Voice length differs from film.duration")
    first, last = 0, d["frames"]
    if a.range:
        first, last = round(a.range[0] * 25), round(a.range[1] * 25)
        if not 0 <= first < last <= d["frames"]:
            raise ValueError("Invalid sample range")
    d.update(firstFrame=first, lastFrame=last)
    out.mkdir(parents=True, exist_ok=False)
    clock = out / "timeline.json"
    clock.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    mix(d, base, out, voice)
    if not a.range:
        shutil.copyfile(base / d["srt"], out / "captions.srt")
    pic = out / "picture.mp4"
    sp.run(
        [
            "node",
            str(Path(__file__).with_name("render.cjs")),
            str(clock),
            str(base / "scenes.cjs"),
            str(pic),
            str(a.width),
            a.encoder,
        ],
        check=True,
    )
    movie = out / ("sample.mp4" if demo or a.range or a.width != 1080 else "film.mp4")
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-i",
            str(pic),
            "-i",
            str(out / "mix.wav"),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-af",
            f"atrim=start_sample={first * 1920}:end_sample={last * 1920},asetpts=PTS-STARTPTS",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(movie),
        ],
        check=True,
    )
    check(out, d, movie, a.width, first, last)
    print("Review encoded motion, timing and mix before delivery:", movie)
    if a.publish:
        from publish import build

        build(out, a.publish, out / "delivery", draw=a.draw)


if __name__ == "__main__":
    main()
