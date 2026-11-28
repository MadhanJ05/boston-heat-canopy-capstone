// Midterm update deck (Assignment 8.5), built with pptxgenjs.
// Usage: cd deck && node build.js   ->  deck/Midterm_Update_Jothimani.pptx
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const THEME = {
  name: "Measured or Modeled",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "142026", lt1: "FFFFFF", dk2: "15232B", lt2: "F2F4F5",
    accent1: "EB6834", // heat orange: estimated / extrapolated
    accent2: "2A78D6", // measured blue: real readings / trust
    accent3: "1D7A3E", // tree green
    accent4: "B8C0C6", // caution grey
    accent5: "56646C", // muted ink
    accent6: "F08A4B", // orange on dark
    hlink: "2A78D6", folHlink: "56646C",
  },
};
const HEX = THEME.colors;
const A = f => path.join(__dirname, "assets", f);

async function icon(name, hex, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + hex, size }));
  const buf = await sharp(Buffer.from(svg)).resize(size, size).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = "Measured or Modeled? Midterm update";
  pres.author = "Group 7: Madhan Jothimani, Vaibhavi Bogaraja Raj, Soutrik Roy";
  const C = pres.SchemeColor;
  const W = 13.333;

  // ---------------- layouts
  pres.defineSlideMaster({
    title: "TITLE",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.7, y: 1.45, w: 6.0, h: 0.32, fontSize: 12, bold: true, color: C.accent1, charSpacing: 2, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.85, w: 6.0, h: 1.9, fontSize: 48, bold: true, align: "left", color: C.text1, fontFace: THEME.headFontFace, valign: "top", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.85, w: 5.8, h: 1.2, fontSize: 20, color: C.accent5, valign: "top", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "meta", type: "body", x: 0.7, y: 5.6, w: 6.15, h: 1.25, fontSize: 13, color: C.accent5, valign: "bottom", margin: 0 }, text: "" } },
    ],
  });
  const footer = dark => ({ text: { text: "Midterm update  ·  ALY6980 Capstone  ·  Group 7", options: { x: 0.6, y: 7.02, w: 8, h: 0.3, fontSize: 10, color: dark ? C.accent4 : C.accent5, margin: 0 } } });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.6, y: 0.32, w: 9, h: 0.32, fontSize: 12, bold: true, color: C.accent5, charSpacing: 2, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.66, w: 12.1, h: 0.8, fontSize: 34, bold: true, align: "left", color: C.text1, fontFace: THEME.headFontFace, valign: "top", margin: 0 }, text: "" } },
      footer(false),
    ],
    slideNumber: { x: 12.3, y: 7.02, w: 0.45, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
  });

  // ---------------- helpers
  const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, valign: "top", color: C.text1, fontSize: 14 }, o));
  async function badge(s, x, y, d, name, fill, ico = "FFFFFF", id) {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: id + "-circle" });
    const p = d * 0.25;
    s.addImage({ data: await icon(name, ico), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: id + "-icon" });
  }
  function chip(s, x, y, text, fill, color, w = 1.15) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.3, rectRadius: 0.15, fill: { color: fill }, line: { type: "none" } });
    T(s, text, { x, y, w, h: 0.3, fontSize: 11, bold: true, color, align: "center", valign: "middle", charSpacing: 1 });
  }
  const arrow = (s, x1, y, x2, color) => s.addShape(pres.shapes.LINE, { x: x1, y, w: x2 - x1, h: 0, line: { color, width: 1.75, endArrowType: "triangle" } });

  // ============ 1. Title
  pres.addSection({ title: "Context" });
  let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Context" });
  s.addText("MIDTERM UPDATE  ·  ALY6980 CAPSTONE", { placeholder: "kicker" });
  s.addText("Measured or Modeled?", { placeholder: "title" });
  s.addText("Checking Boston's published heat map before it is used to decide where trees go", { placeholder: "body" });
  s.addText([
    { text: "Group 7", options: { bold: true, color: C.text1, fontSize: 15, breakLine: true } },
    { text: "Madhan Jothimani  ·  Vaibhavi Bogaraja Raj  ·  Soutrik Roy", options: { breakLine: true } },
    { text: "29 October 2026" },
  ], { placeholder: "meta" });
  s.addImage({ path: A("map_readings_light.png"), x: 6.95, y: 0.75, w: 6.0, h: 6.0 / 1.145, objectName: "readings-map" });
  T(s, "Every dot is a 3 pm thermometer reading from volunteers' cars, 29 to 30 July 2019. Everything else on the City's heat map is estimated by a computer.",
    { x: 7.05, y: 6.15, w: 5.8, h: 0.6, fontSize: 11, color: C.accent5, italic: true });
  s.addNotes("About 15 seconds. We are Group 7. Our project checks the heat numbers in the City's tree canopy dataset before anyone uses them to plan planting. The blue dots are the only places where temperature was actually measured.");

  // ============ 2. The problem
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Context" });
  s.addText("CONTEXT", { placeholder: "kicker" });
  s.addText("The City's heat numbers are mostly guesses", { placeholder: "title" });
  const rowY = [1.95, 3.45];
  const rows = [
    { fill: C.accent3, hex: HEX.accent3, icons: ["FaCameraRetro", "FaLayerGroup"], boxes: ["Aerial photos and laser scans of the whole city", "Every small square labelled: tree, grass, road, roof"], tag: "Tree columns:\nseen from above" },
    { fill: C.accent1, hex: HEX.accent1, icons: ["FaCarSide", "FaMicrochip"], boxes: ["57,000 thermometer readings, on streets only", "A computer model fills in everywhere else"], tag: "Heat columns:\nestimated" },
  ];
  for (let r = 0; r < 2; r++) {
    const R = rows[r], y = rowY[r];
    for (let k = 0; k < 2; k++) {
      const x = 0.6 + k * 2.85;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.45, h: 1.15, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, objectName: `flow-${r}-${k}` });
      await badge(s, x + 0.15, y + 0.32, 0.5, R.icons[k], R.fill, "FFFFFF", `flow-${r}-${k}`);
      T(s, R.boxes[k], { x: x + 0.78, y: y + 0.12, w: 1.6, h: 0.92, fontSize: 13, valign: "middle" });
      arrow(s, x + 2.5, y + 0.575, x + 2.8, C.accent5);
    }
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.3, y, w: 2.1, h: 1.15, rectRadius: 0.08, fill: { color: R.fill }, line: { type: "none" }, objectName: `tag-${r}` });
    T(s, R.tag, { x: 6.42, y: y + 0.1, w: 1.9, h: 0.95, fontSize: 14, bold: true, color: C.background1, valign: "middle" });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.0, w: 7.8, h: 1.25, rectRadius: 0.08, fill: { color: C.background1 }, line: { color: C.text1, width: 1.5 }, objectName: "table-box" });
  await badge(s, 0.8, 5.3, 0.62, "FaTableCells", C.text1, "FFFFFF", "table");
  T(s, [{ text: "One table, 682 hexagons", options: { bold: true, breakLine: true } },
        { text: "Tree columns and heat columns side by side, as if both were measured. Heat exists for July 2019 only." }],
    { x: 1.6, y: 5.12, w: 6.6, h: 1.0, fontSize: 14, valign: "middle" });
  T(s, "0.5%", { x: 9.0, y: 1.75, w: 3.8, h: 1.2, fontSize: 72, bold: true, color: C.accent1, fontFace: THEME.headFontFace });
  T(s, "of the mapped area had a thermometer reading in it. The other 99.5% is estimated.", { x: 9.0, y: 2.95, w: 3.75, h: 0.9, fontSize: 15 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.0, y: 4.2, w: 3.75, h: 2.05, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, objectName: "question" });
  T(s, [{ text: "Research question", options: { bold: true, color: C.accent2, breakLine: true } },
        { text: "How good is this heat map when it is tested fairly, and where in Boston can its numbers be trusted?", options: { italic: true } }],
    { x: 9.2, y: 4.35, w: 3.4, h: 1.8, fontSize: 15, valign: "middle" });
  s.addNotes("About 1 minute. The sponsor's table looks like one dataset, but it is two recipes glued together. Tree columns were mapped from photos and laser scans of the whole city. Heat columns started as 57,000 street readings, and a computer estimated everything else. Only half a percent of the map had a reading. So my question: how good is that heat map when tested fairly, and where can it be trusted?");

  // ============ 3. Data wrangling
  pres.addSection({ title: "Progress" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Progress" });
  s.addText("1  ·  WHERE THE DATA WRANGLING STANDS", { placeholder: "kicker" });
  s.addText("All the data is in, cleaned and joined", { placeholder: "title" });
  const srcs = [
    ["FaTableCells", "City canopy and heat table", "Analyze Boston · 682 hexagons, 2019 and 2024", "DONE", C.accent3],
    ["FaDatabase", "Heat Watch raw readings", "NOAA archive (OSF) · 57,000 readings, 6 heat maps", "DONE", C.accent3],
    ["FaSatellite", "Sentinel-2 satellite images", "27 July 2019 · 10 m detail, 10 colour bands", "DONE", C.accent3],
  ];
  for (let i = 0; i < srcs.length; i++) {
    const y = 1.95 + i * 1.5, [ic, name, sub, st, col] = srcs[i];
    await badge(s, 0.6, y + 0.1, 0.7, ic, C.accent2, "FFFFFF", "src" + i);
    T(s, name, { x: 1.5, y: y + 0.05, w: 4.0, h: 0.4, fontSize: 17, bold: true });
    T(s, sub, { x: 1.5, y: y + 0.45, w: 4.4, h: 0.4, fontSize: 13, color: C.accent5 });
    chip(s, 5.85, y + 0.25, st, col, C.background1, st === "DONE" ? 0.85 : 1.35);
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.65, y: 1.7, w: 5.1, h: 4.9, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, objectName: "fixed-card" });
  await badge(s, 7.95, 1.95, 0.55, "FaBroom", C.text1, "FFFFFF", "fixed");
  T(s, "What cleaning fixed", { x: 8.65, y: 2.0, w: 3.9, h: 0.45, fontSize: 18, bold: true });
  T(s, [
    { text: "37 hexagons showing 0°F were really \"no data\"", options: { bullet: true, breakLine: true } },
    { text: "Areas are in square feet, not acres as documented", options: { bullet: true, breakLine: true } },
    { text: "The \"all-day average\" heat column is 3 pm only", options: { bullet: true, breakLine: true } },
    { text: "The vendor's \"measured\" maximum was a model estimate", options: { bullet: true, breakLine: true } },
    { text: "Duplicate readings removed; three files joined on all 682 hexagons", options: { bullet: true } },
  ], { x: 7.95, y: 2.7, w: 4.6, h: 3.1, fontSize: 14, paraSpaceAfter: 8 });
  T(s, "Still to write: provenance and data-audit memos", { x: 7.95, y: 5.95, w: 4.6, h: 0.4, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("About 1.5 minutes. All three sources are downloaded, checksummed and joined. Cleaning caught real problems in the documentation: zeros that mean no data, wrong units, an afternoon column described as an all-day average, and a vendor report that calls a model estimate 'measured'. The two memos documenting this are still to be written.");

  // ============ 4. Approaches
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Progress" });
  s.addText("2  ·  ANALYTICAL APPROACHES, AND WHY", { placeholder: "kicker" });
  s.addText("Five analyses, each chosen for a reason", { placeholder: "title" });
  const steps = [
    ["FaFlask", C.accent2, "Fair test", "Rebuild the heat model, hide whole areas, see how well it predicts them.", "The brief requires geographic splits. Random splits flatter map models (Ploton et al., 2020)."],
    ["FaMapLocationDot", C.accent2, "Trust label", "Mark each hexagon trust, caution or extrapolated.", "Shows where a heat value is backed by readings (Meyer and Pebesma, 2021)."],
    ["FaScaleBalanced", C.accent3, "Trees vs heat", "Regression, then a spatial model picked by diagnostic tests.", "Neighbouring hexagons are alike; ignoring that overstates certainty."],
    ["FaSeedling", C.accent3, "Canopy change", "Gain, loss and net change, 2019 to 2024.", "\"+67%\" can mean a few trees, so we rank by percentage points."],
    ["FaFilter", C.accent1, "Screening tool", "Two screens, tested across 10,000 random weightings.", "Weights are a policy choice; we show how much rankings depend on them."],
  ];
  for (let i = 0; i < steps.length; i++) {
    const x = 0.6 + i * 2.47, [ic, col, name, what, why] = steps[i];
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.75, w: 2.3, h: 4.45, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" }, objectName: "step" + i });
    await badge(s, x + 0.2, 1.97, 0.62, ic, col, "FFFFFF", "step" + i);
    T(s, String(i + 1), { x: x + 1.55, y: 1.95, w: 0.55, h: 0.65, fontSize: 30, bold: true, color: C.accent4, align: "right", fontFace: THEME.headFontFace });
    T(s, name, { x: x + 0.2, y: 2.8, w: 1.95, h: 0.45, fontSize: 18, bold: true });
    T(s, what, { x: x + 0.2, y: 3.3, w: 1.95, h: 1.3, fontSize: 15 });
    T(s, [{ text: "Why: ", options: { bold: true, color: C.accent5 } }, { text: why, options: { color: C.accent5 } }], { x: x + 0.2, y: 4.65, w: 1.95, h: 1.45, fontSize: 12 });
    if (i < steps.length - 1) arrow(s, x + 2.31, 3.95, x + 2.46, C.accent5);
  }
  s.addNotes("About 1.5 minutes. One: the fair test, because the brief requires geographic splits and research shows random splits flatter map models. Two: a trust label for every hexagon, from the fair test. Three: the required trees-versus-heat model, with a spatial model because neighbouring hexagons are alike. Four: canopy change in percentage points. Five: the screening tool, where we vary the weights thousands of times because weights are a policy choice.");

  // ============ 5. Early results
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Progress" });
  s.addText("WORK IN PROGRESS  ·  EARLY RESULTS", { placeholder: "kicker" });
  s.addText("Tested fairly, the 3 pm heat map is much weaker", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "3 pm accuracy (R²)", labels: ["CAPA's test: random 30% hidden", "250 m areas hidden", "500 m areas", "1 km areas", "2 km areas", "4 km areas"], values: [0.95, 0.62, 0.42, 0.29, 0.20, 0.09] }], {
    x: 0.6, y: 1.65, w: 7.6, h: 4.55, barDir: "col", barGapWidthPct: 45,
    chartColors: [HEX.accent2, HEX.accent1, HEX.accent1, HEX.accent1, HEX.accent1, HEX.accent1],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0.00", valAxisLabelColor: HEX.accent5, valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { color: "E3E8EB", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Share of 3 pm temperature differences the model gets right (R²)", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
  });
  T(s, "Same model, two tests. CAPA reported 0.96. Simply copying the nearest reading also scores 0.95 on CAPA's test.", { x: 0.6, y: 6.3, w: 7.6, h: 0.5, fontSize: 12, italic: true, color: C.accent5 });
  const stats = [
    ["2", "neighbourhoods, East Boston and Charlestown, never measured at any time of day"],
    ["±1.5°F", "same car, same spot, minutes apart at 3 pm: the readings themselves are noisy"],
    ["38% → 64%", "how much land cover explains the map on driven streets vs away from them: the tree pattern is cleanest where nobody measured"],
  ];
  for (let i = 0; i < stats.length; i++) {
    const y = 1.7 + i * 1.67;
    T(s, stats[i][0], { x: 8.7, y, w: 4.05, h: 0.7, fontSize: 36, bold: true, color: C.accent1, fontFace: THEME.headFontFace });
    T(s, stats[i][1], { x: 8.7, y: y + 0.72, w: 4.05, h: 0.85, fontSize: 13 });
  }
  s.addNotes("About 1 minute. I rebuilt the vendor's model from free satellite images. On the vendor's own test, a random 30% hidden, it scores 0.95, matching their 0.96. When whole areas are hidden, as the brief asks, it drops to 0.09: barely better than guessing the city average. Copying the nearest reading scores just as well on the easy test. Three more findings: two neighbourhoods were never measured; afternoon readings are noisy by about 1.5 degrees; and the tree-heat pattern is cleanest exactly where nobody measured.");

  // ============ 6. Outputs so far
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Progress" });
  s.addText("3  ·  OUTPUTS SO FAR  ·  WORKING PROTOTYPE", { placeholder: "kicker" });
  s.addText("A screening tool that shows what to trust", { placeholder: "title" });
  s.addImage({ path: A("dashboard_crop.png"), x: 0.6, y: 1.65, w: 6.7, h: 6.7 / 1.308, objectName: "dashboard-shot" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.65, w: 6.7, h: 6.7 / 1.308, fill: { type: "none" }, line: { color: "D6DDE1", width: 0.75 }, objectName: "dashboard-frame" });
  T(s, "Heat trust at 3 pm", { x: 8.0, y: 1.65, w: 4.75, h: 0.4, fontSize: 17, bold: true });
  s.addImage({ path: A("map_trust_af.png"), x: 8.0, y: 2.15, w: 2.6, h: 2.6 / 1.167, objectName: "trust-map" });
  const leg = [[C.accent2, "73 trust"], [C.accent4, "200 caution"], [C.accent1, "363 extrapolated"]];
  for (let i = 0; i < leg.length; i++) {
    const y = 2.4 + i * 0.6;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.75, y, w: 0.32, h: 0.32, rectRadius: 0.05, fill: { color: leg[i][0] }, line: { type: "none" } });
    T(s, leg[i][1], { x: 11.17, y: y - 0.02, w: 1.6, h: 0.36, fontSize: 14, valign: "middle" });
  }
  T(s, "Deliverables", { x: 8.0, y: 4.75, w: 4.75, h: 0.4, fontSize: 17, bold: true });
  const deliv = [["Dashboard prototype, live", "DONE", C.accent3], ["Trust label for all 682 hexagons", "DONE", C.accent3], ["Provenance and audit memos", "NEXT", C.accent5], ["Report, talk, code", "LATER", C.accent5]];
  for (let i = 0; i < deliv.length; i++) {
    const y = 5.22 + i * 0.42;
    T(s, deliv[i][0], { x: 8.0, y, w: 3.55, h: 0.36, fontSize: 14, valign: "middle" });
    chip(s, 11.65, y + 0.03, deliv[i][1], deliv[i][2], C.background1, 1.1);
  }
  s.addNotes("About 1 minute. This is the working dashboard. Two screens: where to add canopy, and where to protect it. You can change the weights live, and every hexagon shows a trust label and a plain recommendation, for example 'verify before funding' where the heat value is extrapolated. The map on the right is the trust label at 3 pm: only 73 of 682 hexagons are trusted.");

  // ============ 7. What the transformed data lets us answer
  pres.addSection({ title: "Next" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Next" });
  s.addText("3  ·  EXPECTED OUTPUTS  ·  NEXT PHASE", { placeholder: "kicker" });
  s.addText("What the transformed data will let us answer", { placeholder: "title" });
  T(s, "With the City's table alone", { x: 0.6, y: 1.7, w: 4.5, h: 0.4, fontSize: 16, bold: true, color: C.accent5 });
  T(s, "With our transformed data", { x: 5.85, y: 1.7, w: 4.2, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
  chip(s, 9.95, 1.73, "PLANNED", C.accent2, C.background1, 1.05);
  const comp = [
    ["FaTree", "\"More trees, cooler\", but partly built into the heat numbers", "Canopy questions answered from 57,000 real readings: trees vs grass, which distance matters, 3 pm vs 7 pm"],
    ["FaChartLine", "One heat number per hexagon, accuracy unknown", "A rebuilt heat map with a ± range for every hexagon, scored on the same fair test"],
    ["FaFilter", "One ranked list that hides its weights", "Priorities that account for both the weights and the heat uncertainty"],
    ["FaRoute", "No view of where data is missing", "Where to measure next: routes that shrink the estimated area most"],
    ["FaPeopleGroup", "No view of who is affected", "Equity check: do gaps and low canopy fall on particular communities?"],
  ];
  for (let i = 0; i < comp.length; i++) {
    const y = 2.25 + i * 0.86;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 4.6, h: 0.72, rectRadius: 0.06, fill: { color: C.background2 }, line: { type: "none" }, objectName: "before" + i });
    T(s, comp[i][1], { x: 0.78, y, w: 4.3, h: 0.72, fontSize: 13, color: C.accent5, valign: "middle" });
    arrow(s, 5.28, y + 0.36, 5.78, C.accent2);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.85, y, w: 6.9, h: 0.72, rectRadius: 0.06, fill: { color: C.background1 }, line: { color: C.accent2, width: 1 }, objectName: "after" + i });
    await badge(s, 6.0, y + 0.13, 0.46, comp[i][0], C.accent2, "FFFFFF", "after" + i);
    T(s, comp[i][2], { x: 6.62, y, w: 6.0, h: 0.72, fontSize: 14, valign: "middle" });
  }
  T(s, "If the rebuilt map only beats CAPA's modestly, that is a finding too: the limit is how the data was collected, not the model.", { x: 0.6, y: 6.6, w: 12.1, h: 0.35, fontSize: 12, italic: true, color: C.accent5 });
  s.addNotes("About 1.5 minutes. This is why the wrangling was worth it. With the City's table alone, the tree-heat link is partly circular, there is no accuracy, one ranked list, and no view of gaps or who is affected. With the transformed data: canopy questions answered from the real readings, a rebuilt heat map with a plus-or-minus range, priorities that account for that uncertainty, a plan for where to measure next, and an equity check. If the rebuilt map only improves a little, that tells the City the bottleneck is data collection.");

  // ============ 8. Open questions
  pres.addSection({ title: "Discussion" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Discussion" });
  s.addText("4  ·  OPEN QUESTIONS AND CONCERNS", { placeholder: "kicker" });
  s.addText("Questions for you", { placeholder: "title" });
  // numbered so the room can refer to "question 2" in discussion
  const qs = [
    ["What matters more to planners: the 3 pm peak or evening heat at 7 pm?", "3 pm readings are noisy (about ±1.5°F), which caps any model; the 7 pm map holds up better."],
    ["We also want to know who gets affected: whose neighbourhoods have the thinnest heat data and least canopy?", "East Boston and Charlestown were never measured at any time of day."],
    ["How sure should a heat value be before it guides where money is spent?", "Set the bar high and only 24 of Boston's 682 hexagons count as trusted; set it lower and 149 do."],
  ];
  for (let i = 0; i < qs.length; i++) {
    const y = 1.8 + i * 1.65;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.12, w: 0.75, h: 0.75, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "qnum-circle" + i });
    T(s, String(i + 1), { x: 0.6, y: y + 0.12, w: 0.75, h: 0.75, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, qs[i][0], { x: 1.7, y: y + 0.1, w: 11.0, h: 0.75, fontSize: 20, bold: true, valign: "middle" });
    T(s, qs[i][1], { x: 1.7, y: y + 0.9, w: 11.0, h: 0.4, fontSize: 15, color: C.accent5 });
    if (i < qs.length - 1) s.addShape(pres.shapes.LINE, { x: 1.7, y: y + 1.5, w: 11.0, h: 0, line: { color: "E3E8EB", width: 1 }, objectName: "qdiv" + i });
  }
  s.addNotes("About 1 minute. I'll end with three questions, because they are what I most need feedback on. One: do planners care more about the 3 pm peak or evening heat? The afternoon readings are noisy, and the evening map holds up better. Two: we also want to know who gets affected, for example whose neighbourhoods have the thinnest heat data and least canopy; East Boston and Charlestown were never measured. Three: how sure should a heat value be before it guides where money is spent? If we set the bar high, only 24 of 682 hexagons count as trusted; if we set it lower, 149 do, so where we draw that line changes the map. Everything here is association only, no claims that trees cause cooling.");

  const out = path.join(__dirname, "Midterm_Update_Jothimani.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})().catch(e => { console.error(e); process.exit(1); });
