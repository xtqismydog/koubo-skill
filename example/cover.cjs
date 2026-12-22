// The parcel from scenes.cjs, recomposed around the address on its label.
module.exports = ({ c, pen, layout, width, height, title }) => {
  const { ink, paper, blue, red, gold, box, group, txt, line, disc } = pen;
  const tall = layout === "portrait";
  c.fillStyle = paper;
  c.fillRect(0, 0, width, height);

  function parcel() {
    // Kraft carton, folded lid and packing tape.
    box(-318, -185, 660, 436, ink, 30, null);
    box(-335, -205, 660, 436, "#ed9d3f", 30, ink, 13);
    box(-335, -68, 660, 299, "#ffc35d", 30, ink, 13);
    box(-57, -204, 110, 201, "#ffe29b", 6, ink, 9);
    line(-319, -68, 308, -68, ink, 10);
    line(-285, 133, -195, 133, ink, 13);
    line(-285, 170, -144, 170, ink, 13);
    group(91, 81, 1, 0.07, () => {
      box(-202, -103, 404, 211, "#fffef7", 15, ink, 10);
      for (let i = 0; i < 24; i++) {
        const x = -164 + i * 10;
        line(x, -75, x, -43, ink, [3, 6, 4, 8, 3][i % 5]);
      }
      txt(-19, 29, "A-21", 116, ink, 900);
      line(110, -30, 193, 68, "#e54127", 24);
      line(110, 68, 193, -30, "#e54127", 24);
    });
  }
  function arrow() {
    c.beginPath();
    c.moveTo(146, 58);
    c.bezierCurveTo(254, -40, 180, -159, -140, -99);
    c.strokeStyle = red;
    c.lineWidth = 56;
    c.stroke();
    line(-65, -201, -165, -98, red, 56);
    line(-165, -98, -32, -34, red, 56);
  }
  function headline(x, y, scale) {
    group(x, y, scale, 0, () => {
      box(-374, -172, 180, 40, gold, 20, null);
      txt(0, -61, title.slice(0, 4), 166, ink, 900, "center", 820);
      txt(17, 135, title.slice(4), 165, blue, 900, "center", 825);
    });
  }

  if (tall) {
    headline(540, 532, 1.09);
    disc(540, 1235, 395, "#ffe7aa", null);
    group(530, 1312, 1.13, -0.11, parcel);
    group(532, 1007, 0.95, -0.05, arrow);
  } else {
    disc(1130, 540, 455, "#ffe7aa", null);
    headline(406, 475, 0.836);
    group(1098, 621, 0.84, -0.11, parcel);
    group(1081, 390, 0.79, -0.05, arrow);
  }
};
