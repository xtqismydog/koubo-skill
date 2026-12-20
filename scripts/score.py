"""Generate an instrumental bed locally. All times relative to music entry."""

import math
import numpy as np
from scipy import signal


def compose(length, cfg):
    sr = 24000
    seed = int(cfg.get("seed", 1712))
    r = np.random.default_rng(seed)
    bpm = float(cfg.get("bpm", 90))
    if not 52 <= bpm <= 156 or length < 2:
        raise ValueError("Use 52–156 BPM and at least two seconds of music")
    bars = max(1, round(length * bpm / 240))
    beat = length / (4 * bars)
    transpose = int(cfg.get("transpose", 0))
    if not -12 <= transpose <= 12:
        raise ValueError("transpose is in semitones, ±12")
    sections = cfg.get("sections", [])
    for t, style in sections:
        if not 0 <= t < length or style not in ("light", "pulse", "air"):
            raise ValueError("Invalid section offset or type")
    score = np.zeros((round(length * sr) + 5 * sr, 2), np.float32)

    def add(t, v, p):
        i = round((t + 1) * sr)
        n = min(len(v), len(score) - i)
        if n <= 0 or i < 0:
            return
        v = v[:n]
        score[i : i + n, 0] += v * np.sqrt(1 - p)
        score[i : i + n, 1] += v * np.sqrt(1 + p)

    def play(b, n, g, l, pan=0, mode="rhodes"):
        st = b * beat + r.uniform(-0.010, 0.009)
        dur = l * beat
        x = np.arange(int((dur + 0.42) * sr)) / sr
        f = 440 * 2 ** ((n + transpose - 69) / 12)
        q = 2 * math.pi * f * x
        tail = np.exp(-np.maximum(0, x - dur) * 15)
        if mode == "rhodes":
            v = (
                np.sin(q + 0.85 * np.sin(2 * q) * np.exp(-x * 6.5))
                + 0.18 * np.sin(q * 2.003 + 0.4)
                + 0.075 * np.sin(3.003 * q)
                + 0.12 * np.sin(q * 0.997)
            )
            v *= np.minimum(1, x / 0.011) * np.exp(-1.37 * x) * tail
        elif mode == "bass":
            v = (
                np.sin(q)
                + 0.34 * np.sin(q * 2 + 0.21)
                + 0.24 * np.sin(q * 3 + 0.4) * np.exp(-x * 2.6)
                + 0.075 * np.sin(q * 4) * np.exp(-x * 4)
            )
            v *= np.minimum(1, x / 0.013) * np.exp(-1.8 * x) * tail
        elif mode == "wood":
            v = (
                (
                    np.sin(q)
                    + 0.34 * np.sin(3.99 * q) * np.exp(-22 * x)
                    + 0.24 * np.sin(1.996 * q)
                )
                * np.minimum(1, x / 0.005)
                * np.exp(-x * 6.8)
                * tail
            )
        elif mode == "pad":
            v = (
                (np.sin(q * 0.997) + np.sin(q * 1.004) + 0.36 * np.sin(q * 2))
                * np.minimum(1, x / 0.38)
                * np.exp(-x * 0.36)
                * tail
            )
        add(st, g * r.uniform(0.91, 1.03) * v, pan)

    def drum(b, typ, g):
        x = np.arange(sr // 3) / sr
        if typ == "k":
            v = (
                np.sin(2 * np.pi * (61 * x + 1.15 * (1 - np.exp(-x * 57))))
                * np.exp(-x * 18)
                * np.minimum(1, x / 0.006)
            )
        elif typ == "h":
            v = (
                signal.sosfilt(
                    signal.butter(2, [4400, 9800], fs=sr, btype="band", output="sos"),
                    r.normal(0, 0.7, len(x)),
                )
                * np.exp(-x * 32)
                * np.minimum(1, x / 0.007)
            )
        else:
            v = (
                (
                    np.sin(2 * np.pi * 308 * x)
                    + signal.sosfilt(
                        signal.butter(
                            2, [470, 3700], fs=sr, btype="band", output="sos"
                        ),
                        r.normal(0, 0.8, len(x)),
                    )
                )
                * np.exp(-x * 36)
                * np.minimum(1, x / 0.003)
            )
        add(b * beat + r.uniform(-0.006, 0.006), v * g, 0.19 if typ == "h" else -0.08)

    # Four-bar conversations between soft keys and hollow mallets in E major
    harm = {
        "E": (40, [56, 59, 63, 66]),
        "A": (33, [52, 56, 59, 61]),
        "C": (37, [52, 56, 59, 63]),
        "F": (42, [52, 57, 61, 64]),
        "G": (44, [54, 59, 63, 66]),
        "B": (35, [54, 57, 61, 64]),
        "D": (39, [54, 59, 63, 66]),
        "H": (40, [52, 56, 59, 64]),
    }
    phrases = [
        "EACB",
        "EAGF",
        "AECB",
        "FGEA",
        "CAGB",
        "AEFB",
        "CGAB",
        "EAFB",
        "AEGB",
        "FAEB",
        "FAEG",
        "AGCB",
    ]
    motifs = [
        [(0.53, 76), (1.55, 80), (3, 75), (4.56, 73)],
        [(0.02, 71), (1.54, 73), (2.05, 76), (4.56, 68)],
        [(1, 73), (2.52, 71), (4.02, 68), (6.5, 66)],
        [(0.53, 71), (1.55, 68), (3, 66), (4.56, 64)],
    ]
    seq = "EACB"
    while len(seq) < bars:
        choices = [p for p in phrases if p != seq[-4:]]
        seq += r.choice(choices)
    seq = seq[: bars - 1] + "H"
    for i, k in enumerate(seq):
        b = 4 * i
        root, ch = harm[k]
        style = "light" if i < min(4, bars // 4) or (i // 4) % 5 == 3 else "pulse"
        for t, mode in sorted(sections):
            if b * beat >= t:
                style = mode
        if i >= bars - 1:
            style = "air"
        soft = style != "pulse"
        pulse = not soft
        if soft and i < bars - 1:
            ch = ch[:3]
        for j, key in enumerate(ch):
            play(
                b + j * (0.112 if soft else 0.022),
                key,
                0.20 if j < 3 else 0.14,
                2.4 if soft else 1.44,
                (j - 1.5) * 0.19,
            )
            if soft or i >= bars - 3:
                play(b + 0.15, key, 0.039, 3.6, (-1) ** j * 0.42, "pad")
        if i % 4 != 3 and i < bars - 1:
            for j, key in enumerate(ch[1:3]):
                play(
                    b + (2.56 if i % 2 == 0 else 2.04) + j * 0.05,
                    key,
                    0.108,
                    1.04,
                    0.24,
                )
        if style != "air":
            play(b, root, 0.42 if not soft else 0.33, 1.85, 0.025, "bass")
        if i % 4 in (0, 2) and pulse:
            play(b + 2.55, root + 7, 0.232, 0.95, -0.02, "bass")
        if i % 8 == 3 and i < bars - 1:
            play(b + 3.47, root + 12, 0.172, 0.42, 0.08, "bass")
        if pulse:
            drum(b, "k", 0.33)
            if i % 2 == 0:
                drum(b + 2, "k", 0.17)
            if i % 4 != 3:
                drum(b + 3.02, "r", 0.071)
            for j in [0.54, 1.53, 2.53, 3.54]:
                drum(b + j, "h", 0.047 if j < 3 else 0.028)
        if i % 4 == 0 and i < bars - 1:
            motif = motifs[(i // 4 + seed) % 4]
            if soft or i >= bars - 2:
                motif = motif[:2]
            for j, (u, key) in enumerate(motif):
                play(
                    b + u,
                    key,
                    0.145 if not soft else 0.114,
                    0.93,
                    0.16 * (-1) ** j,
                    "wood",
                )
        if i % 8 == 6 and pulse:
            for j, key in enumerate(ch[1:]):
                play(b + 0.56 + j * 0.5, key + 12, 0.086, 0.68, 0.19, "wood")
    # low, diffuse room reflections
    for k in range(2):
        delay = np.arange(int(0.73 * sr)) / sr
        ir = r.normal(size=len(delay)) * np.exp(-6.7 * delay)
        ir[:750] = 0
        ir /= np.sqrt((ir**2).sum())
        score[:, k] += signal.fftconvolve(score[:, k], ir, "full")[: len(score)] * 0.135
    score = score[sr : sr + round(length * sr)]
    score = signal.sosfilt(
        signal.butter(2, [45, 8000], btype="band", fs=sr, output="sos"), score, axis=0
    )
    score *= 0.75 / max(1e-7, np.max(abs(score)))
    return signal.resample_poly(score.astype(np.float32), 2, 1, axis=0), bars
