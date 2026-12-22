"""Decode the actual MP4. Machine checks are separate from listening and visual review."""

import hashlib
import subprocess as sp
import json, math
import numpy as np
from PIL import Image
from audio import read, sr
from timing import pace


def checksum(movie):
    digest = hashlib.sha256()
    with movie.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check(out, d, movie, w, first, last):
    meta = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)]
        )
    )
    vid, au = meta["streams"]
    if (
        vid["codec_name"],
        au["codec_name"],
        vid["width"],
        vid["height"],
        vid["pix_fmt"],
        vid["avg_frame_rate"],
    ) != ("h264", "aac", w, w * 16 // 9, "yuv420p", "25/1"):
        raise ValueError("Unexpected output streams")
    for stream in (vid, au):
        if (
            abs(float(stream["duration"]) - (last - first) / 25) > 0.05
            or abs(float(stream.get("start_time", 0))) > 0.03
        ):
            raise ValueError("Duration or start mismatch")
    src = read(out / "mix.wav", allow_silent=d.get("demo", False))[
        first * 1920 : last * 1920
    ]
    dec = read(movie, allow_silent=True)
    if abs(len(src) - len(dec)) > 2400:
        raise ValueError("Decoded samples")
    sync = []
    for a in np.linspace(
        0, max(0, len(src) - sr), min(15, max(1, math.ceil(len(src) / sr)))
    ).astype(int):
        n = min(sr, len(dec) - a, len(src) - a)
        if n <= 0 or np.std(src[a : a + n]) < 0.0005:
            continue
        score = float(np.corrcoef(src[a : a + n].ravel(), dec[a : a + n].ravel())[0, 1])
        if not np.isfinite(score) or score < 0.90:
            raise ValueError("Low mix correlation at " + str(a / sr))
        sync.append([round(a / sr, 2), round(score, 4)])
    if not sync and np.std(src) > 0.0005:
        raise ValueError("No audible audio windows to compare")
    moments = set([first, last - 1])
    for shot in d["shots"]:
        for t in [shot["start"], *shot["marks"].values()]:
            frame = math.ceil(t * 25 - 1e-7)
            moments.update(
                f
                for f in (frame - 1, frame, frame + 6, frame + 16)
                if first <= f < last
            )
    proc = sp.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-vf",
            "scale=180:320:flags=area",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    )
    count = tiles = 0
    prev = None
    lastdiff = 0
    flashes = []
    sheets = []
    blank = []
    grid = Image.new("RGB", (180 * 5, 320 * 4))
    while True:
        raw = proc.stdout.read(180 * 320 * 3)
        if not raw:
            break
        img = np.frombuffer(raw, np.uint8).reshape(320, 180, 3)
        if count + first in moments:
            grid.paste(Image.fromarray(img), (tiles % 5 * 180, tiles // 5 * 320))
            tiles += 1
            if tiles == 20:
                name = f"frames-{len(sheets) + 1:02d}.jpg"
                grid.save(out / name, quality=92)
                sheets.append(name)
                grid = Image.new("RGB", (180 * 5, 320 * 4))
                tiles = 0
        roi = img[37:246].astype(np.int16)
        if np.std(roi, axis=(0, 1)).mean() < 2:
            blank.append(count + first)
        if prev is not None:
            diff = np.abs(roi - prev).mean()
            if lastdiff > 20 and diff > 20:
                flashes.append(count + first - 1)
            lastdiff = diff
        prev = roi
        count += 1
    if proc.wait() or count != last - first:
        raise ValueError("Decoded frame count mismatch")
    if tiles:
        name = f"frames-{len(sheets) + 1:02d}.jpg"
        grid.crop((0, 0, 180 * 5, math.ceil(tiles / 5) * 320)).save(
            out / name, quality=92
        )
        sheets.append(name)
    loud = sp.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-i",
            str(movie),
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        stderr=sp.PIPE,
        check=True,
    )
    report = {
        "movie_sha256": checksum(movie),
        "decoded_frames": count,
        "duration": [vid["duration"], au["duration"]],
        "audio_correlations": sync,
        "frame_numbers_in_order": sorted(moments),
        "sheets": sheets,
        "check_for_flashes": flashes,
        "check_for_blank_frames": blank,
        "speech_pace": pace(d["cues"], d["duration"]) if not d.get("demo") else None,
        "loudness": loud.stderr.decode("utf8", "replace").split("Summary:")[-1].strip(),
    }
    (out / "review.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
    print(
        "Decoded",
        count,
        "frames. Review sheets:",
        len(sheets),
        "possible flashes:",
        len(flashes),
        "flat frames:",
        len(blank),
    )
