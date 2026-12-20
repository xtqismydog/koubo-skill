"""Prepare a local recording. No model download, voice generation or content cuts."""

import argparse, json, os
from pathlib import Path
import subprocess
from timing import read_srt, pace


def stamp(t):
    s, ms = divmod(round(t * 1000), 1000)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voice", type=Path)
    ap.add_argument("folder", type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--srt", type=Path)
    g.add_argument(
        "--model",
        type=Path,
        help="Local faster-whisper directory or trusted OpenAI Whisper .pt",
    )
    ap.add_argument("--terms", default="")
    a = ap.parse_args()
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(a.voice),
            "-map",
            "0:a:0",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    length = len(raw) / 96000
    del raw
    a.folder.mkdir(parents=True, exist_ok=False)
    sub = a.folder / "speech.srt"
    if a.srt:
        sub.write_bytes(a.srt.read_bytes())
    else:
        options = dict(
            language="zh",
            word_timestamps=True,
            condition_on_previous_text=False,
            initial_prompt=a.terms or None,
        )
        if a.model.is_file() and a.model.suffix == ".pt":
            import torch, whisper

            torch.set_num_threads(5)
            model = whisper.load_model(str(a.model), device="cpu")
            segments = model.transcribe(str(a.voice), fp16=False, **options)["segments"]
        elif a.model.is_dir():
            from faster_whisper import WhisperModel
            import numpy as np

            model = WhisperModel(
                str(a.model),
                device="cpu",
                compute_type="int8",
                cpu_threads=5,
                local_files_only=True,
            )
            # Provide samples to avoid binding the input path to PyAV's version-specific API.
            pcm = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-xerror",
                    "-i",
                    str(a.voice),
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "f32le",
                    "-",
                ]
            )
            parts, _ = model.transcribe(
                np.frombuffer(pcm, dtype="<f4").copy(), **options
            )
            segments = (
                dict(
                    start=p.start,
                    end=p.end,
                    text=p.text,
                    words=[
                        dict(
                            start=w.start,
                            end=w.end,
                            word=w.word,
                            probability=w.probability,
                        )
                        for w in p.words or []
                    ],
                )
                for p in parts
            )
        else:
            raise ValueError("Expected a local model directory or trusted .pt file")
        words = []
        blocks = []
        for part in segments:
            if not part["text"].strip():
                continue
            blocks.append(
                f"{len(blocks) + 1}\n{stamp(part['start'])} --> {stamp(part['end'])}\n{part['text'].strip()}\n"
            )
            words.extend(
                [
                    [w["start"], w["end"], w["word"], w.get("probability")]
                    for w in part.get("words", [])
                ]
            )
        (a.folder / "words.json").write_text(
            json.dumps(words, ensure_ascii=False), encoding="utf8"
        )
        sub.write_text("\n".join(blocks), encoding="utf8")
    cues = read_srt(sub)
    try:
        voice = os.path.relpath(a.voice.resolve(), a.folder.resolve())
    except ValueError:
        voice = str(a.voice.resolve())
    film = {
        "voice": voice,
        "duration": length,
        "srt": sub.name,
        "chapters": [],
        "shots": [],
        "music": {"mode": "off"},
        "sounds": [],
    }
    for k, x in [("film", film), ("pace", pace(cues, length))]:
        (a.folder / (k + ".json")).write_text(
            json.dumps(x, ensure_ascii=False, indent=2), encoding="utf8"
        )
    print(
        "Source duration",
        length,
        "cues",
        len(cues),
        "Review captions, then author chapters, shots, sounds and scenes.cjs.",
    )


if __name__ == "__main__":
    main()
