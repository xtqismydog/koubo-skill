// Deterministic 540 × 960 drawing space. No wall-clock animation.
const { createCanvas, GlobalFonts } = require("@napi-rs/canvas");
const fs = require("node:fs"),
  path = require("node:path");
const { spawn } = require("node:child_process"),
  { once } = require("node:events");
const [config, code, dest, width = "1080", codec = "libx264"] =
  process.argv.slice(2);
const d = JSON.parse(fs.readFileSync(config, "utf8"));
const W = Number(width),
  H = (W * 16) / 9,
  FPS = d.fps;
const font =
  d.font ||
  [
    "Microsoft YaHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "WenQuanYi Zen Hei",
  ].find((f) => GlobalFonts.has(f));
if (!font || !GlobalFonts.has(font))
  throw Error("Install a CJK font or set film.font to a local family name");
const canvas = createCanvas(W, H),
  c = canvas.getContext("2d");
c.scale(W / 540, W / 540);
const pen = require("./pen.cjs")(c, font),
  { ink, paper, txt, box, red } = pen;
const draw = require(path.resolve(code));
const locate = (xs, t) => xs.findLastIndex((x) => x.start <= t + 1e-8);
function wrap(text) {
  c.font = '700 28px "' + font + '"';
  const lines = [];
  for (const part of text.split("\n")) {
    let line = "";
    for (const item of part.match(/[A-Za-z0-9._%+-]+|./gu) || []) {
      if (c.measureText(line + item).width > 440) {
        if (!line) throw Error("Long caption word " + item);
        lines.push(line);
        line = "";
      }
      line += item;
    }
    if (line) lines.push(line);
  }
  if (
    !lines.length ||
    lines.length > 2 ||
    lines.some((l) => c.measureText(l).width > 441)
  )
    throw Error("Split caption on the speech axis: " + text);
  return lines;
}
for (const q of d.cues) q.lines = wrap(q.text);
function paint(frame) {
  const sec = frame / FPS,
    i = locate(d.shots, sec),
    shot = d.shots[i],
    t = sec - shot.start;
  const at = (k) => {
    if (!Object.hasOwn(shot.marks, k))
      throw Error("Unknown action " + k + " in " + shot.id);
    return shot.marks[k] - shot.start;
  };
  const progress = (k, duration = 0.45, offset = 0) =>
    pen.ease((t - at(k) - offset) / duration);
  c.save();
  c.fillStyle = paper;
  c.fillRect(0, 0, 540, 960);
  c.save();
  c.beginPath();
  c.rect(0, 106, 540, 635);
  c.clip();
  draw({ c, pen, sec, t, frame, shot, i, at, progress, font });
  c.restore();
  const j = locate(d.chapters, sec);
  box(30, 45, 46, 34, ink, 9, null);
  txt(53, 62, String(j + 1).padStart(2, "0"), 18, paper);
  txt(88, 62, d.chapters[j].title, 20, ink, 700, "left", d.demo ? 277 : 390);
  if (d.demo) txt(504, 62, "无口播样片", 15, ink, 500, "right", 118);
  const room = 480 - 5 * (d.chapters.length - 1);
  for (let m = 0; m < d.chapters.length; m++) {
    const a = d.chapters[m].start,
      b = d.chapters[m + 1]?.start ?? d.duration;
    const x = 30 + 5 * m + (room * a) / d.duration,
      w = (room * (b - a)) / d.duration;
    box(x, 91, w, 5, "#e5d9bf", 2, null);
    const u = Math.max(0, Math.min(1, ((frame + 1) / FPS - a) / (b - a)));
    if (u > 0) box(x, 91, w * u, 5, red, 2, null);
  }
  const cue = d.cues[locate(d.cues, sec)];
  if (cue && sec < cue.end - 1e-8) {
    const lines = cue.lines;
    c.font = '700 28px "' + font + '"';
    const w = Math.max(...lines.map((l) => c.measureText(l).width)) + 32;
    box(262 - w / 2, 770, w, lines.length * 40 + 18, ink, 14, null);
    lines.forEach((l, n) =>
      txt(262, 800 + 40 * n, l, 28, "#fffef5", 700, "center", 442),
    );
  }
  c.restore();
}
async function main() {
  const encode =
    codec === "h264_nvenc"
      ? ["-c:v", codec, "-preset", "p4", "-rc", "vbr", "-cq", "16", "-b:v", "0"]
      : ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16"];
  const p = spawn(
    "ffmpeg",
    [
      "-v",
      "error",
      "-n",
      "-f",
      "rawvideo",
      "-pixel_format",
      "rgba",
      "-s",
      W + "x" + H,
      "-r",
      String(FPS),
      "-i",
      "pipe:0",
      "-vf",
      "scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p",
      "-colorspace",
      "bt709",
      "-color_trc",
      "bt709",
      "-color_primaries",
      "bt709",
      ...encode,
      "-g",
      String(FPS * 2),
      "-an",
      dest,
    ],
    { stdio: ["pipe", "ignore", "inherit"], windowsHide: true },
  );
  const done = once(p, "close");
  try {
    const first = d.firstFrame ?? 0,
      end = d.lastFrame ?? d.frames;
    for (let f = first; f < end; f++) {
      paint(f);
      const pixels = Buffer.from(canvas.data());
      if (!p.stdin.write(pixels)) await once(p.stdin, "drain");
    }
    p.stdin.end();
    const [status] = await done;
    if (status !== 0) throw Error("FFmpeg video encoder failed");
  } catch (e) {
    p.stdin.destroy();
    p.kill();
    throw e;
  }
}
main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
