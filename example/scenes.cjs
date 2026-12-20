// A new episode gets its own props, movements and shot relations.
module.exports = ({ c, pen, shot, progress: P, t }) => {
  const { txt, box, line, disc, group, ink, blue, mint, gold, red, paper } =
    pen;
  const white = "#fffdf6",
    tan = "#f5b75a",
    dark = "#a03b23";
  function parcel(x, y, s, num, rot = 0) {
    group(x, y, s, rot, () => {
      box(-64, -55, 128, 110, tan, 7, ink, 4);
      box(-14, -55, 28, 31, "#fbe2a0", 1, ink, 2);
      line(-61, -30, 61, -30, ink, 2);
      box(-48, -17, 96, 56, white, 4, ink, 2);
      txt(0, 11, "A-" + num, 27, ink);
    });
  }
  function home(x, y, num, ok) {
    group(x, y, 1, 0, () => {
      box(-68, -66, 136, 150, ok ? mint : "#b8d3f5", 7, ink, 4);
      box(-79, -90, 158, 30, blue, 4, ink, 4);
      box(-32, 8, 64, 76, ink, 4);
      box(-48, -45, 96, 39, paper, 6);
      txt(0, -26, "A-" + num, 22);
      disc(20, 45, 4, gold, null);
      for (const i of [-1, 1]) line(i * 50, 28, i * 50, 48, ink, 4);
    });
  }
  function street(ok) {
    disc(425, 298, 36, gold, null);
    for (let j = 0; j < 7; j++) {
      const x = j * 86 - 21,
        y = 381 - ((j * 19) % 5) * 19;
      box(x, y, 74, 534 - y, "#e8dfcc", 5, null);
      for (let col = 0; col < 2; col++)
        box(x + 11 + col * 28, y + 15, 17, 24, paper, 2, null);
    }
    box(-10, 510, 560, 85, "#e3d8c0", 0, null);
    line(0, 510, 540, 510, ink, 4);
    for (let x = -25; x < 550; x += 98) line(x, 557, x + 58, 557, white, 7);
    home(407, 426, "12", ok);
  }
  function trolley(x, n, jolt, loaded = true) {
    group(x, 469, 1, 0, () => {
      for (const dx of [-36, 36]) {
        disc(dx, 27, 14, ink, null);
        disc(dx, 27, 6, white, null);
      }
      line(-58, -52, -58, 9, ink, 5);
      line(-58, -52, -71, -52, ink, 5);
      box(-66, 0, 130, 16, red, 5);
      if (loaded) parcel(0, -44 - 9 * jolt, 0.79, n, -0.07 * jolt);
    });
  }
  if (shot.id === "send") {
    const u = P("launch", 2.4),
      stop = P("stop", 0.18),
      jolt = Math.sin(Math.PI * P("stop", 0.45));
    txt(270, 177, "同一件包裹", 42);
    txt(270, 228, "为什么又退回来了？", 25, blue);
    street(false);
    trolley(98 + 170 * u - 15 * stop, "21", jolt);
    if (stop > 0)
      group(287, 343, stop, 0, () => {
        disc(0, 0, 24, red);
        line(-8, -8, 8, 8, white, 5);
        line(-8, 8, 8, -8, white, 5);
      });
    if (stop > 0) txt(270, 671, "A-21   ≠   A-12", 35, dark);
  } else if (shot.id === "check") {
    const u = P("inspect", 0.68),
      v = P("correct", 0.55),
      h = Math.sin(v * Math.PI);
    txt(270, 172, v === 1 ? "地址改好了" : "核对后两位", 42);
    group(253 + 17 * u, 425 + 9 * u, 0.79 + 1.88 * u, 0, () => {
      box(-64, -55, 128, 110, tan, 7, ink, 4);
      box(-14, -55, 28, 31, "#fbe2a0", 1, ink, 2);
      line(-61, -30, 61, -30, ink, 2);
      box(-48, -17, 96, 56, white, 4, ink, 2);
      txt(-14, 11, "A-", 27);
      txt(9 + 19 * v, 11 - 12 * h, "2", 27, v === 1 ? blue : dark);
      txt(28 - 19 * v, 11 + 12 * h, "1", 27, v === 1 ? blue : dark);
    });
    if (u === 1) {
      const y = 661;
      box(143, y - 27, 254, 54, v === 1 ? mint : white, 12);
      txt(270, y, "门牌号   A-12", 24);
    }
  } else if (shot.id === "deliver") {
    const u = P("move", 2.72),
      v = P("arrive", 0.38);
    txt(270, 177, "再送一次", 42);
    street(v > 0.5);
    trolley(
      95 + 217 * u - 66 * v,
      "12",
      Math.sin(u * Math.PI * 6) * 0.14,
      u < 1,
    );
    if (u === 1)
      parcel(
        312 + 96 * v,
        425 + 42 * v - 29 * Math.sin(v * Math.PI),
        0.79 - 0.44 * v,
        "12",
      );
    if (v > 0)
      group(270, 660, v, 0, () => {
        box(-108, -30, 216, 60, mint, 30);
        line(-75, -1, -66, 9, ink, 5);
        line(-66, 9, -48, -10, ink, 5);
        txt(18, 0, "已签收", 26);
      });
  } else throw Error("Missing drawing for " + shot.id);
};
