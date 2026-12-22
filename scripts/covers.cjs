// Two independent compositions. Run only a trusted, reviewed drawing module.
const { createCanvas, GlobalFonts, loadImage } = require("@napi-rs/canvas");
const fs = require("node:fs"), path = require("node:path");
const [config, code, dest] = process.argv.slice(2);
const post = JSON.parse(fs.readFileSync(config, "utf8").replace(/^\uFEFF/, ""));
const font = post.font || [
  "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC",
  "Source Han Sans SC", "WenQuanYi Zen Hei",
].find((name) => GlobalFonts.has(name));
if (!font || !GlobalFonts.has(font)) throw Error("Set post.font to an installed CJK font");
const draw = require(path.resolve(code));
const layouts = [
  ["portrait", 1080, 1920, "cover.final.png"],
  ["landscape", 1440, 1080, "cover.landscape.png"],
];

async function main() {
  for (const [layout, width, height, name] of layouts) {
    const canvas = createCanvas(width, height);
    const c = canvas.getContext("2d");
    const pen = require("./pen.cjs")(c, font);
    await draw({ c, pen, width, height, layout, font, title: post.title, loadImage });
    fs.writeFileSync(path.join(dest, name), canvas.toBuffer("image/png"), { flag: "wx" });
  }
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
