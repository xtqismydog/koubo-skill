const ink = "#142d42",
  blue = "#2560dc",
  mint = "#76d6b1",
  gold = "#ffbe37",
  red = "#f86a42",
  paper = "#fbf3df";
module.exports = function (c, font) {
  c.lineCap = c.lineJoin = "round";
  function paint(f, k, l) {
    if (f) {
      c.fillStyle = f;
      c.fill();
    }
    if (k && l > 0) {
      c.strokeStyle = k;
      c.lineWidth = l;
      c.stroke();
    }
  }
  function box(x, y, w, h, f, r = 12, k = ink, l = 3) {
    c.beginPath();
    c.roundRect(x, y, w, h, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2));
    paint(f, k, l);
  }
  function disc(x, y, r, f, k = ink, l = 3) {
    c.beginPath();
    c.arc(x, y, Math.max(r, 0), 0, 6.28319);
    paint(f, k, l);
  }
  function line(x, y, X, Y, col = ink, l = 3) {
    c.beginPath();
    c.moveTo(x, y);
    c.lineTo(X, Y);
    paint(null, col, l);
  }
  function txt(
    x,
    y,
    t,
    size = 24,
    col = ink,
    weight = 700,
    align = "center",
    max = 480,
  ) {
    c.font = weight + " " + size + 'px "' + font + '"';
    c.textAlign = align;
    c.textBaseline = "middle";
    c.fillStyle = col;
    c.fillText(String(t), x, y - 1, max);
  }
  function group(x, y, scale, a, fn) {
    c.save();
    c.translate(x, y);
    c.rotate(a);
    c.scale(scale, scale);
    fn();
    c.restore();
  }
  function ease(v) {
    v = Math.max(0, Math.min(1, v));
    return v * v * (3 - 2 * v);
  }
  return {
    txt,
    box,
    line,
    disc,
    group,
    ease,
    ink,
    blue,
    mint,
    gold,
    red,
    paper,
  };
};
