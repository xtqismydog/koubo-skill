"""Build the paste-ready text and its offline companion from one source."""

import html
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

PLATFORMS = {"douyin": "抖音", "xiaohongshu": "小红书"}


def read_json(path):
    return json.loads(Path(path).read_text("utf-8-sig"))


def line(value, name):
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1:
        raise ValueError(f"Expected one nonempty line for {name}")
    if re.search(r"[\x00-\x1f#＃]|\]\(|~~~|备选标题|置顶评论|风险提示", value):
        raise ValueError(f"Remove notes, formatting or hashtags from {name}")
    return value.strip()


def tag_key(tag):
    tag = unicodedata.normalize("NFKC", tag).casefold()
    if not tag or re.search(r"[\s#\x00-\x1f\u200b\ufeff]", tag):
        raise ValueError("Use bare tags without spaces or #")
    return tag


def verify_topic(platform, row):
    """Check the evidence type and platform. Reading the source is the editor's job."""
    if not isinstance(row.get("fit"), str) or not row["fit"].strip():
        raise ValueError("Record how each topic relates to the film")
    url = urlsplit(row.get("source") or "")
    host = url.hostname or ""
    domain = platform + ".com"
    if (
        url.scheme != "https"
        or url.username is not None
        or not (host == domain or host.endswith("." + domain))
        or url.path in ("", "/")
        or re.search(r"token|cookie|session", url.query, re.I)
    ):
        raise ValueError(f"Use a clean same-platform URL for {row['tag']}")
    pattern = (
        r"/video/[0-9]+/?"
        if platform == "douyin"
        else r"/(?:explore|discovery/item|search_result)/[a-f0-9]{24}/?"
    )
    is_post = re.fullmatch(pattern, url.path, re.I)
    if row.get("evidence") == "explicit_hashtag":
        if not isinstance(row.get("subject"), str) or not row["subject"].strip():
            raise ValueError("Provide the subject of the linked work")
        if is_post and "views" in row and row["views"] is None:
            return
    elif row.get("evidence") == "topic_count":
        views = row.get("views")
        if not is_post and type(views) is int and views >= 0:
            return
    raise ValueError(f"Check {platform} #{row['tag']} evidence and views")


def validate_topics(platform, tags, evidence):
    keys = [tag_key(t) for t in tags]
    if len(keys) != 5 or len(set(keys)) != 5:
        raise ValueError(f"Expected five different tags for {platform}")
    if evidence is None:  # Isolated demo only.
        return
    for key, tag in zip(keys, tags):
        rows = [r for r in evidence.get(platform, []) if tag_key(r["tag"]) == key]
        if len(rows) != 1:
            raise ValueError(f"Need one source for {platform} #{tag}")
        verify_topic(platform, rows[0])


def prepare(post, demo, platform=None):
    data = read_json(post)
    if data.get("demo", False) is not demo:
        raise ValueError("Demo post and footage must both be demos")
    title = line(data.get("title"), "title")
    if len(title) > 20:
        raise ValueError("Title exceeds 20 characters")
    stem = data.get("stem", re.sub(r'[<>:"/\\|?*]', "", title).strip(" ."))
    if (
        not stem
        or stem != stem.strip(" .")
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', stem)
        or re.match(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", stem, re.I)
    ):
        raise ValueError("Use a portable file name without extension for stem")
    music = data["music"]
    if music["mode"] not in ("off", "compose", "file"):
        raise ValueError("Invalid music mode")
    credit = music.get("credit")
    if music["mode"] == "off":
        if credit:
            raise ValueError("Remove stale music credit")
    else:
        credit = line(credit, "music credit")
        if not re.match(r"^(配乐|音乐|BGM).+", credit, re.I):
            raise ValueError("Include music credit with title and attribution")
    evidence = None
    if not demo:
        evidence = read_json(post.parent / data.get("evidence", "topic-metrics.json"))
        date.fromisoformat(evidence["as_of"])
    blocks = [("标题", title)]
    for key, label in PLATFORMS.items():
        if platform and key != platform:
            continue
        body = line(data[key].get("body"), label)
        tags = data[key]["tags"]
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            raise ValueError("Expected a list of tags")
        validate_topics(key, tags, evidence)
        suffix = " ".join("#" + t for t in tags)
        blocks.append((label, "\n".join(filter(None, [body, credit, suffix]))))
    return data, stem, blocks, evidence


def write_copy(folder, page, blocks, demo):
    parts = [blocks[0][1]] + [label + "\n" + text for label, text in blocks[1:]]
    (folder / "publishing-package.md").write_text("\n\n".join(parts) + "\n", "utf8")
    cards = ["<aside>工程演示 · 话题仅供排版测试</aside>"] if demo else []
    for i, (label, text) in enumerate(blocks):
        cards.append(
            f'<section><header><b>{label}</b><button type="button" '
            f'aria-controls="p{i}">复制{label}</button></header>'
            f'<p id="p{i}">{html.escape(text)}</p></section>'
        )
    template = Path(__file__).with_name("copy.html").read_text("utf8")
    page.write_text(template.replace("<!-- cards -->", "\n".join(cards)), "utf8")
