"""Three 48 kHz stems on one clock, plus a non-ducked mix."""

import hashlib
import json
import math
import subprocess
import wave
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from foley import foley, sr
from score import compose


def read(path, allow_silent=False):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ar",
            str(sr),
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    x = np.frombuffer(raw, "<f4").reshape(-1, 2).copy()
    if (
        not len(x)
        or not np.isfinite(x).all()
        or (not allow_silent and np.max(abs(x)) < 1e-6)
    ):
        raise ValueError(f"Missing or silent audio: {path}")
    return x


def save(path, x):
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, sr, 0, "NONE", ""))
        for i in range(0, len(x), sr * 5):
            w.writeframes(
                np.rint(np.clip(x[i : i + sr * 5], -1, 1) * 32767)
                .astype("<i2")
                .tobytes()
            )


def gain(db):
    if not -90 <= db <= 24:
        raise ValueError(f"Check gain in dB: {db}")
    return 10 ** (db / 20)


def splice(src, cuts):
    """Selections [in, out, overlap_with_previous], seconds, equal-power join."""
    joined = src[:0]
    for start, end, overlap in cuts:
        a, b, n = [round(z * sr) for z in (start, end, overlap)]
        if not 0 <= a < b <= len(src) or not 0 <= n <= min(len(joined), b - a):
            raise ValueError("Invalid excerpt or crossfade")
        y = src[a:b]
        if n:
            t = np.linspace(0, math.pi / 2, n, dtype=np.float32)[:, None]
            joined = np.concatenate(
                [joined[:-n], joined[-n:] * np.cos(t) + y[:n] * np.sin(t), y[n:]]
            )
        else:
            joined = np.concatenate([joined, y])
    return joined


def place(cfg, base, n):
    result = np.zeros((n, 2), np.float32)
    mode = cfg.get("mode", "off")
    if mode == "off":
        return result, {"mode": mode}
    first = round(sr * cfg["entry"])
    last = round(sr * cfg["end"]) if "end" in cfg else n
    if not 0 <= first < last <= n:
        raise ValueError("Music entry/end outside master")
    size = last - first
    meta = dict(cfg)
    if mode == "compose":
        x, bars = compose(size / sr, cfg)
        meta.update(bars=bars, actual_bpm=round(bars * 240 * sr / size, 3))
    elif mode == "file":
        p = base / cfg["source"]
        src = read(p)
        x = splice(src, cfg["cuts"])
        meta["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        if len(x) < size:
            raise ValueError(
                "Music runs out early. Plan a phrase join or set a shorter end."
            )
        meta["trim_tail_seconds"] = round((len(x) - size) / sr, 5)
    else:
        raise ValueError("Music mode must be compose, file or off")
    x = x[:size].copy()
    a, b = [
        round(sr * cfg.get(key, min(default, size / sr / 4)))
        for key, default in [("fade_in", 2.65), ("fade_out", 3.65)]
    ]
    if min(a, b) < 0 or a + b > size:
        raise ValueError("Check fades")
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        x[-b:] *= np.linspace(1, 0, b)[:, None]
    result[first:last] = x * gain(cfg.get("db", -16))
    meta.update(
        entry=first / sr,
        end=last / sr,
        fade_in=a / sr,
        fade_out=b / sr,
        db=cfg.get("db", -16),
    )
    return result, meta


def mix(d, base, out, voice):
    n = round(d["duration"] * sr)
    if voice is None:
        voice = np.zeros((n, 2), np.float32)
    if abs(len(voice) - n) > sr / 25:
        raise ValueError("Voice duration changed. Rebuild timeline.")
    voice = np.pad(voice, ((0, max(0, n - len(voice))), (0, 0)))[:n] * gain(
        d.get("voice_db", 0)
    )
    music, meta = place(d.get("music", {}), base, n)
    fx = np.zeros_like(voice)
    for event in d.get("sounds", []):
        name = event["type"]
        pos = round(event["at"] * sr)
        pan = event.get("pan", 0)
        tone = event.get("pitch", 660 if name in ("bell", "soft") else 1)
        if not 0 <= pos < n or not -1 <= pan <= 1 or tone <= 0:
            raise ValueError(event)
        x = foley(name, tone)
        x = x[: n - pos] * gain(event["db"]) / max(1e-8, np.max(abs(x)))
        tail = min(len(x), 196)
        x[-tail:] *= np.linspace(1, 0, tail)
        fx[pos : pos + len(x)] += x[:, None] * np.sqrt([1 - pan, 1 + pan])
    for name, arr in [("voice", voice), ("effects", fx), ("music", music)]:
        if not np.isfinite(arr).all() or np.max(abs(arr)) > 1:
            raise ValueError("Reduce " + name + " gain")
        save(out / (name + ".wav"), arr)
    y = voice + fx + music
    peak = maximum_filter1d(np.max(np.abs(y), axis=1), size=1681)
    limit = uniform_filter1d(np.maximum(peak / 0.84, 1), size=1201)
    y /= limit[:, None]
    save(out / "mix.wav", y)
    record = {
        "music": meta,
        "effects": d.get("sounds", []),
        "voice_db": d.get("voice_db", 0),
        "peak_reduction_db": round(20 * math.log10(float(limit.max())), 2),
    }
    (out / "mix.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8"
    )
    (out / "music-placement.md").write_text(
        "# 配乐与音效\n\n三轨从零点对齐，固定增益，不随人声自动闪避。仅混音总线在峰值处限制电平。\n\n"
        + str(d.get("music", {}).get("reason", ""))
        + "\n\n~~~json\n"
        + json.dumps(meta, ensure_ascii=False, indent=2)
        + "\n~~~\n",
        encoding="utf8",
    )
