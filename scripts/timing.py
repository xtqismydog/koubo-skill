"""Strict SRT parsing and one shared clock for voice, scene cues and captions."""

from pathlib import Path
import re, json, math


def parse_time(s):
    m = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})", s.strip())
    if not m:
        raise ValueError("Invalid timestamp " + s)
    h, a, b, c = map(int, m.groups())
    return 3600 * h + 60 * a + b + c / 1000


def read_srt(file):
    cues = []
    for block in re.split(r"\n[ \t]*\n+", Path(file).read_text("utf-8-sig").strip()):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isdigit():
            raise ValueError("Invalid SRT block " + block[:64])
        start, end = map(parse_time, lines[1].split("-->"))
        if not start < end or (cues and start < cues[-1]["end"]):
            raise ValueError("Overlapping or reversed SRT at " + lines[1])
        cues.append(dict(start=start, end=end, text="\n".join(lines[2:])))
    return cues


def units(text):
    return len(re.findall(r"[\u3400-\u9fff]|[A-Za-z0-9]+", text))


def pace(cues, duration):
    rows = []
    for a in range(0, max(1, math.ceil(duration - 15)), 15):
        b = min(duration, a + 30)
        weight = sum(
            units(c["text"])
            * max(0, min(c["end"], b) - max(c["start"], a))
            / (c["end"] - c["start"])
            for c in cues
        )
        rows.append([a, b, round(weight * 60 / (b - a), 1)])
        if b == duration:
            break
    return {
        "units_per_min": round(sum(units(c["text"]) for c in cues) * 60 / duration, 1),
        "windows": rows,
    }


def validate(d):
    dur = d["duration"]
    if not math.isfinite(dur) or dur <= 0:
        raise ValueError("Duration")
    d["fps"] = 25
    d["frames"] = math.ceil(dur * 25 - 1e-7)
    for group in ["shots", "chapters"]:
        xs = d[group]
        if not xs or xs[0]["start"] != 0:
            raise ValueError(group + " must start at 0")
        for i, x in enumerate(xs):
            a, b = x["start"], xs[i + 1]["start"] if i + 1 < len(xs) else dur
            if not 0 <= a < b <= dur or math.ceil(25 * a) >= math.ceil(25 * b):
                raise ValueError("Invalid span " + str(x))
            if group == "shots":
                if not x.get("id") or not x.get("marks"):
                    raise ValueError("Each shot needs an id and trigger time")
                for k, v in x["marks"].items():
                    if not a <= v < b:
                        raise ValueError("Out of shot: " + k)
            elif not x.get("title"):
                raise ValueError("Missing chapter title")
    if d["cues"][-1]["end"] > dur + 0.001:
        raise ValueError("Subtitles outlast the audio")
    return d


def load(file):
    d = json.loads(file.read_text("utf-8-sig"))
    d["cues"] = read_srt(file.parent / d["srt"])
    return validate(d)
