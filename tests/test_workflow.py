from pathlib import Path
import sys, unittest, tempfile, subprocess, json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audio import place, splice, sr, save
from foley import foley
from timing import load, validate, read_srt, pace


class Workflow(unittest.TestCase):
    def test_cue(self):
        d = load(ROOT / "example/film.json")
        self.assertEqual(d["frames"], 375)
        d["shots"][0]["marks"]["late"] = 5
        with self.assertRaises(ValueError):
            validate(d)

    def test_overlap(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "sub.srt"
            file.write_text(
                "1\n00:00:00,000 --> 00:00:01,700\nA\n\n2\n00:00:01,100 --> 00:00:02,000\nB",
                encoding="utf8",
            )
            with self.assertRaises(ValueError):
                read_srt(file)

    def test_count(self):
        self.assertEqual(
            pace([dict(start=0, end=30, text="AI 有 4 个 GPU")], 30)["units_per_min"],
            10,
        )

    def test_stems_and_join(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            a = np.ones((3 * sr, 2), dtype=np.float32) * 0.2
            save(base / "clip.wav", a)
            cfg = dict(
                mode="file",
                entry=1,
                end=4.5,
                source="clip.wav",
                cuts=[[0, 2, 0], [1, 3, 0.5]],
                db=-6,
                fade_in=0.1,
                fade_out=0.2,
            )
            x, _ = place(cfg, base, 5 * sr)
            self.assertFalse(x[:sr].any())
            self.assertFalse(x[int(4.5 * sr) :].any())
            self.assertTrue((x[2 * sr : 4 * sr] > 0.09).all())
            with self.assertRaises(ValueError):
                place({**cfg, "end": 5}, base, 5 * sr)
            with self.assertRaises(ValueError):
                splice(a, [[0, 2, 0.1]])

    def test_original_score(self):
        cfg = dict(mode="compose", entry=0.5, end=5, seed=5)
        s1, _ = place(cfg, Path("."), sr * 6)
        s2, _ = place(cfg, Path("."), sr * 6)
        np.testing.assert_array_equal(s1, s2)
        self.assertLess(np.max(abs(s1)), 1)
        self.assertGreater(np.max(abs(s1)), 0.01)
        self.assertFalse(s1[: sr // 2].any())
        self.assertFalse(s1[5 * sr :].any())

    def test_sound_bank(self):
        for key in (
            "key",
            "tap",
            "bell",
            "soft",
            "swish",
            "note",
            "clink",
            "pop",
            "wheel",
            "chalk",
            "slide",
        ):
            y = foley(key, 660 if key in ("bell", "soft") else 1)
            self.assertTrue(np.isfinite(y).all())
            self.assertGreater(np.std(y), 0)
        with self.assertRaises(ValueError):
            foley("missing")

    def test_voice_and_locked_srt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            tone = np.sin(np.arange(sr * 2) * 2 * np.pi * 330 / sr) * 0.12
            save(root / "voice.wav", np.column_stack((tone, tone)))
            captions = "1\n00:00:00,120 --> 00:00:01,600\n试音\n"
            (root / "locked.srt").write_text(captions, encoding="utf8")
            project = root / "scene"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/prepare.py"),
                    str(root / "voice.wav"),
                    str(project),
                    "--srt",
                    str(root / "locked.srt"),
                ],
                check=True,
            )
            d = json.loads((project / "film.json").read_text("utf8"))
            self.assertEqual(d["duration"], 2)
            self.assertEqual(
                (root / "locked.srt").read_bytes(),
                (project / "speech.srt").read_bytes(),
            )
            self.assertEqual(d["music"]["mode"], "off")


if __name__ == "__main__":
    unittest.main()
