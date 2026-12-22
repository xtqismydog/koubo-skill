"""Package a reviewed master or an existing MP4/SRT pair without changing either."""

import argparse
import filecmp
import json
import math
import os
import re
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

from PIL import Image
from post import PLATFORMS, prepare, read_json, write_copy
from review import checksum
from timing import read_srt

COVERS = [
    ("cover.final.png", (1080, 1920)),
    ("cover.landscape.png", (1440, 1080)),
]


def sources(src, srt):
    if src.is_dir():
        if srt:
            raise ValueError("Use the master's locked captions.srt")
        clock = read_json(src / "timeline.json")
        review = read_json(src / "review.json")
        if (
            clock["firstFrame"] != 0
            or clock["lastFrame"] != clock["frames"]
            or review["decoded_frames"] != clock["frames"]
        ):
            raise ValueError("Render and review the full film before packaging")
        demo = clock.get("demo", False)
        movie = src / ("sample.mp4" if demo else "film.mp4")
        if not movie.is_file() or (not demo and not clock.get("voice")):
            raise ValueError("A complete narrated master is required")
        return movie, src / "captions.srt", clock, review.get("movie_sha256")
    if (
        src.suffix.lower() != ".mp4"
        or src.name.lower() in {"sample.mp4", "picture.mp4"}
        or not src.is_file()
    ):
        raise ValueError("Expected a master folder or a finished MP4")
    if src.name.lower() == "film.mp4" and (src.parent / "timeline.json").exists():
        return sources(src.parent, srt)
    return src, srt or src.with_suffix(".srt"), {}, None


def copy_checked(src, dst):
    shutil.copyfile(src, dst)
    if not filecmp.cmp(src, dst, shallow=False):
        raise ValueError("Copy verification failed: " + dst.name)


def inspect_media(movie, subs, clock, reviewed_hash):
    cues = read_srt(subs)
    if any(not cue["text"].strip() for cue in cues):
        raise ValueError("Empty subtitle")
    meta = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_streams",
                "-show_format",
                str(movie),
            ]
        )
    )
    streams = meta["streams"]
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video" and not s["disposition"].get("attached_pic")
        ),
        None,
    )
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video or not audio:
        raise ValueError("Need finished video and audio streams")
    duration = float(video.get("duration", meta["format"]["duration"]))
    if not math.isfinite(duration) or cues[-1]["end"] > duration + 0.05:
        raise ValueError("Subtitles outlast the video")
    if clock and (clock["cues"] != cues or abs(clock["duration"] - duration) > 0.05):
        raise ValueError("Master timing or captions changed since rendering")
    digest = checksum(movie)
    if reviewed_hash and digest != reviewed_hash:
        raise ValueError("Movie changed since review")
    # External movies and older masters have no reviewed file hash.
    if not reviewed_hash:
        decoded = sp.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-v",
                "info",
                "-xerror",
                "-i",
                str(movie),
                "-map",
                f"0:{video['index']}",
                "-map",
                f"0:{audio['index']}",
                "-af",
                "volumedetect",
                "-f",
                "null",
                "-",
            ],
            stderr=sp.PIPE,
        )
        log = decoded.stderr.decode("utf8", "replace")
        peak = re.search(r"max_volume:\s*(-?[\d.]+) dB", log)
        if decoded.returncode or not peak or float(peak[1]) < -90:
            raise ValueError("Cannot decode or silent soundtrack:\n" + log[-600:])
    return {
        "seconds": duration,
        "cues": len(cues),
        "video": [video["width"], video["height"]],
        "audio": audio["codec_name"],
        "movie_sha256": digest,
        "source": "master" if clock else "external",
    }


def covers(post, draw, folder, work):
    if draw:
        sp.run(
            [
                "node",
                str(Path(__file__).with_name("covers.cjs")),
                str(post),
                str(draw),
                str(folder),
            ],
            check=True,
        )
    for name, size in COVERS:
        if not draw:
            copy_checked(post.parent / name, folder / name)
        with Image.open(folder / name) as img:
            if img.format != "PNG" or img.size != size or img.is_animated:
                raise ValueError(f"{name} must be a still PNG of size {size}")
            img.load()
            lo, hi = img.convert("L").getextrema()
            if lo == hi or img.convert("RGBA").getchannel("A").getextrema()[1] == 0:
                raise ValueError(f"Empty cover: {name}")
            if size[0] < size[1]:
                view = img.crop((0, 240, 1080, 1680)).resize(
                    (360, 480), Image.Resampling.LANCZOS
                )
                view.save(work / "portrait-3x4.png")
            else:
                img.resize((112, 84), Image.Resampling.LANCZOS).save(
                    work / "landscape-112x84.png"
                )


def build(src, post, dest, *, draw=None, srt=None, platform=None):
    if os.path.lexists(dest):
        raise FileExistsError(f"Use a new staging directory: {dest}")
    movie, subs, clock, reviewed_hash = sources(src, srt)
    demo = clock.get("demo", False)
    data, stem, blocks, evidence = prepare(post, demo, platform)
    music = data["music"]
    final_music = clock.get("music", {})
    if clock and final_music.get("mode", "off") != music["mode"]:
        raise ValueError("Check credit against final music mode")
    if final_music.get("credit") and final_music["credit"] != music.get("credit"):
        raise ValueError("Credit differs from the final mix")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".koubo-") as tmp:
        stage = Path(tmp) / "delivery"
        folder = stage / ("demo_only" if demo else "publish_ready") / stem
        folder.mkdir(parents=True)
        work = stage / "work"
        work.mkdir()
        write_copy(folder, stage / "复制文案.html", blocks, demo)
        covers(post, draw, folder, work)
        mp4, srt_copy = folder / (stem + ".mp4"), folder / (stem + ".srt")
        copy_checked(movie, mp4)
        copy_checked(subs, srt_copy)
        report = inspect_media(mp4, srt_copy, clock, reviewed_hash)
        report.update(demo=demo, music=music, platforms=[b[0] for b in blocks[1:]])
        if evidence is not None:
            (work / "topic-metrics.json").write_text(
                json.dumps(evidence, ensure_ascii=False, indent=2), "utf8"
            )
        (work / "checks.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), "utf8"
        )
        expected = {
            mp4.name,
            srt_copy.name,
            "publishing-package.md",
            *(x[0] for x in COVERS),
        }
        if {p.name for p in folder.iterdir()} != expected:
            raise ValueError("Unexpected files in bundle")
        if os.path.lexists(dest):
            raise FileExistsError(dest)
        stage.rename(dest)
    result = dest / folder.relative_to(stage)
    print("Demo only:" if demo else "Review before posting:", result)
    print("Copy page:", dest / "复制文案.html")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, help="Master folder or finished MP4")
    ap.add_argument("post", type=Path, help="Editorial post.json")
    ap.add_argument("dest", type=Path, help="New delivery directory")
    ap.add_argument(
        "--draw", type=Path, help="Trusted local cover.cjs instead of two PNGs"
    )
    ap.add_argument(
        "--srt", type=Path, help="External movie only, default is same-stem SRT"
    )
    ap.add_argument(
        "--platform", choices=PLATFORMS, help="Only if requested, default both"
    )
    args = ap.parse_args()
    build(
        args.source,
        args.post,
        args.dest,
        draw=args.draw,
        srt=args.srt,
        platform=args.platform,
    )
