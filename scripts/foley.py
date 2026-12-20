"""Original transient synthesis. Bell and soft take Hz, others a pitch ratio."""

import numpy as np
from scipy import signal

sr = 48000
rng = np.random.default_rng(215)


def tm(t):
    return np.arange(round(sr * t)) / sr


def noise(t, l, h):
    return signal.sosfilt(
        signal.butter(2, [l, h], btype="band", fs=sr, output="sos"),
        rng.normal(size=len(t)),
    )


def env(t, a, decay):
    return np.minimum(t / a, 1) * np.exp(-t / decay)


def sin(f, t):
    return np.sin(2 * np.pi * f * t)


def foley(typ, F=1):
    if typ == "key":
        t = tm(0.126)
        return (
            noise(t, 750, 8400) * 0.87
            + sin(715 * F, t) * 0.58
            + sin(1780 * F, t) * 0.19
        ) * env(t, 0.001, 0.011) + (noise(t, 130, 1250) + 0.22 * sin(415 * F, t)) * env(
            np.maximum(0, t - 0.027), 0.002, 0.015
        )
    if typ == "tap":
        t = tm(0.24)
        torso = sin(128 + 65 * np.exp(-t * 80), t) * env(t, 0.0019, 0.031) + 0.4 * sin(
            244, t
        ) * env(t, 0.001, 0.017)
        raw = (
            noise(t, 720, 8200) * 1.91 * env(t, 0.0008, 0.019)
            + noise(t, 220, 1200) * 3.8 * env(t, 0.002, 0.019)
            + noise(t, 2100, 9000) * env(np.maximum(t - 0.009, 0), 0.001, 0.018)
        )
        return (
            torso * 0.94
            + 0.95 * raw
            + 0.3 * np.roll(raw, round(0.032 * sr))
            + 0.08 * np.roll(raw, round(0.063 * sr))
        )
    if typ == "bell":
        t = tm(1.28)
        return (
            sin(F, t)
            + 0.24 * sin(2.001 * F, t) * np.exp(-7 * t)
            + 0.23 * sin(3.05 * F, t) * np.exp(-16 * t)
            + 0.15 * sin(0.5 * F, t)
        ) * env(t, 0.003, 0.21)
    if typ == "soft":
        t = tm(0.54)
        return (sin(F, t) + 0.20 * sin(2 * F, t) + 0.11 * sin(3 * F, t)) * env(
            t, 0.006, 0.089
        )
    if typ == "swish":
        t = tm(0.35)
        return (
            noise(t, 500, 2300) * 0.8 + noise(t, 180, 740) + noise(t, 2800, 7200) * 0.11
        ) * np.exp(-(((t - 0.194) / 0.083) ** 2))
    if typ == "note":
        t = tm(0.28)
        return (
            noise(t, 1580, 6650) * 0.44 + noise(t, 410, 1400) + 0.14 * sin(260 * F, t)
        ) * (env(t, 0.005, 0.048) + 0.48 * env(np.maximum(t - 0.062, 0), 0.012, 0.042))
    if typ == "clink":
        t = tm(0.42)
        return (
            0.38 * sin(2060 * F, t)
            + 0.47 * sin(1432 * F, t)
            + 0.36 * sin(821 * F, t)
            + sin(325 * F, t)
            + 0.3 * noise(t, 1100, 3100)
        ) * env(t, 0.001, 0.039)
    if typ == "pop":
        t = tm(0.27)
        return sin((315 + 276 * (1 - np.exp(-t * 33))) * F, t) * env(t, 0.004, 0.041)
    if typ == "wheel":
        t = tm(0.62)
        return (
            noise(t, 72, 560) * (0.3 + np.cos(70 * t - 20 * t * t) ** 6)
            + 0.028 * sin(857 - 615 * t + 40 * sin(8, t), t)
        ) * np.sin(t * 0.99 * np.pi / 0.62) ** 1.7
    if typ == "chalk":
        t = tm(0.77)
        return (
            (
                noise(t, 890, 4300) * (0.65 + 0.34 * sin(12, t))
                + noise(t, 648, 2880) * 0.33
            )
            * np.sin(t / 0.77 * np.pi) ** 1.5
            * np.abs(np.sin(t * 9.5)) ** 1.3
        )
    if typ == "slide":
        t = tm(0.4)
        return (sin(476 - 380 * t, t) + 0.32 * sin(952 - 760 * t, t)) * env(
            t, 0.014, 0.071
        )
    raise ValueError("Unknown effect " + typ)
