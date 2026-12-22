"""Public demo and synthetic evidence fixtures. No network or clipboard access."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from post import prepare, read_json
from publish import COVERS, build, sources
from review import checksum
from timing import load

ROOT = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), "utf8")


class Publish(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.path = self.base / "post.json"
        self.dest = self.base / "delivery"
        self.post = read_json(ROOT / "example/post.json")
        self.post.pop("demo")
        self.metrics = {"as_of": "2026-01-01"}
        for key in ["douyin", "xiaohongshu"]:
            self.metrics[key] = [
                dict(
                    tag=tag,
                    fit="fixture",
                    evidence="topic_count",
                    views=i,
                    source=f"https://www.{key}.com/topic/{i}",
                )
                for i, tag in enumerate(self.post[key]["tags"])
            ]
        self.metrics["xiaohongshu"][0].update(
            evidence="explicit_hashtag",
            views=None,
            subject="fixture",
            source="https://www.xiaohongshu.com/explore/" + "a" * 24,
        )
        self.save()

    def save(self):
        write(self.path, self.post)
        write(self.base / "topic-metrics.json", self.metrics)

    def media(self):
        movie = self.base / "export.mp4"
        shutil.copyfile(ROOT / "example/preview.mp4", movie)
        shutil.copyfile(ROOT / "example/sample.srt", movie.with_suffix(".srt"))
        for name, size in COVERS:
            image = Image.new("RGB", size, "white")
            image.paste("navy", (30, 30, 90, 90))
            image.save(self.base / name)
        return movie

    def test_existing_movie_two_platforms(self):
        movie = self.media()
        self.post["douyin"]["body"] = "A < B & C > D"
        self.save()
        folder = build(movie, self.path, self.dest)
        self.assertEqual(folder.parent.name, "publish_ready")
        self.assertEqual(len(list(folder.iterdir())), 5)
        self.assertEqual(checksum(movie), checksum(next(folder.glob("*.mp4"))))
        self.assertEqual(
            checksum(movie.with_suffix(".srt")), checksum(next(folder.glob("*.srt")))
        )
        text = (folder / "publishing-package.md").read_text("utf8")
        title, dy, xhs = text.strip().split("\n\n")
        self.assertEqual(title, self.post["title"])
        for label, part in zip(["抖音", "小红书"], [dy, xhs]):
            self.assertTrue(part.startswith(label + "\n"))
            self.assertIn(self.post["music"]["credit"], part)
            self.assertEqual(part.splitlines()[-1].count("#"), 5)
        page = (self.dest / "复制文案.html").read_text("utf8")
        self.assertEqual(page.count("<button "), 3)
        self.assertIn("A &lt; B &amp; C &gt; D", page)
        with Image.open(self.dest / "work/landscape-112x84.png") as img:
            self.assertEqual(img.size, (112, 84))
        with self.assertRaises(FileExistsError):
            build(movie, self.path, self.dest)

    def test_exactly_five_and_normalized_duplicates(self):
        for tags in [list("abcd"), list("abcdef"), ["AI", "Ａｉ", "a", "b", "c"]]:
            self.post["douyin"]["tags"] = tags
            self.save()
            with self.assertRaisesRegex(ValueError, "five different"):
                prepare(self.path, False)

    def test_reject_cross_site_missing_or_misreported_evidence(self):
        row = self.metrics["xiaohongshu"][0]
        original = row.copy()
        for bad in [
            dict(source="https://douyin.com/video/123"),
            dict(source=original["source"].replace(".com/", ".com.invalid/")),
            dict(source=original["source"] + "?xsec_token=placeholder"),
            dict(views=88),
            dict(subject=""),
            dict(evidence="topic_count", views=88),
            dict(tag="unrelated"),
        ]:
            self.metrics["xiaohongshu"][0] = {**original, **bad}
            self.save()
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prepare(self.path, False)

    def test_title_credit_and_no_notes(self):
        for change in [
            dict(title="字" * 21),
            dict(stem="../escape"),
            dict(stem="CON"),
            dict(music={"mode": "file"}),
            dict(music={"mode": "off", "credit": "配乐旧版"}),
            dict(douyin={**self.post["douyin"], "body": "正文\n备注"}),
        ]:
            write(self.path, {**self.post, **change})
            with self.subTest(change=change), self.assertRaises(ValueError):
                prepare(self.path, False)

    def test_no_music_single_platform(self):
        self.post["music"] = {"mode": "off"}
        del self.post["douyin"], self.metrics["douyin"]
        self.save()
        blocks = prepare(self.path, False, "xiaohongshu")[2]
        self.assertEqual(len(blocks), 2)
        self.assertNotIn("配乐", blocks[1][1])

    def test_no_partial_output_on_invalid_cover_or_subs(self):
        movie = self.media()
        path = self.base / "cover.landscape.png"
        shutil.copyfile(self.base / "cover.final.png", path)
        with self.assertRaisesRegex(ValueError, "landscape"):
            build(movie, self.path, self.dest)
        self.assertFalse(self.dest.exists())
        self.media()
        movie.with_suffix(".srt").write_text(
            "1\n00:00:00,000 --> 00:01:00,000\nA", "utf8"
        )
        with self.assertRaisesRegex(ValueError, "outlast"):
            build(movie, self.path, self.dest)
        self.assertFalse(self.dest.exists())

    def test_sample_and_partial_master_guard(self):
        movie = self.media()
        clock = load(ROOT / "example/film.json")
        with self.assertRaisesRegex(ValueError, "Demo post"):
            prepare(self.path, True)
        sample = self.base / "sample.mp4"
        movie.rename(sample)
        with self.assertRaises(ValueError):
            sources(sample, None)
        clock.update(firstFrame=0, lastFrame=25)
        write(self.base / "timeline.json", clock)
        write(self.base / "review.json", {"decoded_frames": 25})
        with self.assertRaisesRegex(ValueError, "full film"):
            sources(self.base, None)

    def test_reviewed_movie_and_credit_must_match(self):
        movie = self.media()
        clock = load(ROOT / "example/film.json")
        clock.update(firstFrame=0, lastFrame=clock["frames"], demo=False, voice="test")
        movie.rename(self.base / "film.mp4")
        movie.with_suffix(".srt").rename(self.base / "captions.srt")
        write(
            self.base / "review.json",
            {"decoded_frames": clock["frames"], "movie_sha256": "0" * 64},
        )
        clock["music"]["credit"] = "配乐旧版"
        write(self.base / "timeline.json", clock)
        with self.assertRaisesRegex(ValueError, "Credit differs"):
            build(self.base, self.path, self.dest)
        clock["music"]["credit"] = self.post["music"]["credit"]
        write(self.base / "timeline.json", clock)
        with self.assertRaisesRegex(ValueError, "changed since review"):
            build(self.base, self.path, self.dest)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
