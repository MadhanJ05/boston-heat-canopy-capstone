// Final presentation to sponsor (Assignment 14.2), built with pptxgenjs.
// Usage: NODE_PATH=deck/node_modules node deliverables/_build/build_final_deck.js  (from repo root)
const path = require("path");
const pptxgen = require("pptxgenjs");
const B = f => path.join(__dirname, f);
const INK = "142026", MUTED = "56646C", ORANGE = "EB6834", BLUE = "2A78D6", GREEN = "1D7A3E", LIGHT = "F2F4F5", VIOLET = "5B4BB7";
const HF = "Cambria", BF = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Where Boston Should Plant and Protect Trees";
pres.author = "Group 7: Soutrik Roy, Madhan Jothimani, Vaibhavi Bogaraja Raj";
let n = 0;

function slide(kicker, title, notes) {
  const s = pres.addSlide();
  n += 1;
  s.background = { color: "FFFFFF" };
  s.addText(kicker.toUpperCase(), { x: 0.6, y: 0.3, w: 10, h: 0.3, fontFace: BF, fontSize: 12, bold: true, color: ORANGE, charSpacing: 2, margin: 0 });
  s.addText(title, { x: 0.6, y: 0.62, w: 12.1, h: 0.9, fontFace: HF, fontSize: 24, bold: true, color: INK, valign: "top", margin: 0 });
  s.addText("Group 7  ·  ALY 6980 Capstone  ·  Final presentation to sponsor", { x: 0.6, y: 7.05, w: 8, h: 0.3, fontFace: BF, fontSize: 10, color: MUTED, margin: 0 });
  s.addText(String(n), { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontFace: BF, fontSize: 10, color: MUTED, align: "right", margin: 0 });
  s.addNotes(notes);
  return s;
}
const T = (s, text, o) => s.addText(text, Object.assign({ fontFace: BF, fontSize: 16, color: INK, margin: 0, valign: "top" }, o));
function img(s, file, pxW, pxH, x, y, maxW, maxH) {
  const r = Math.min(maxW / pxW, maxH / pxH);
  s.addImage({ path: B(file), x: x + (maxW - pxW * r) / 2, y, w: pxW * r, h: pxH * r });
}
function stat(s, x, y, w, big, label, color) {
  T(s, big, { x, y, w, h: 0.75, fontFace: HF, fontSize: 36, bold: true, color });
  T(s, label, { x, y: y + 0.8, w, h: 0.9, fontSize: 14, color: MUTED });
}
const src = (s, text) => T(s, text, { x: 0.6, y: 6.62, w: 12.1, h: 0.35, fontSize: 11, color: MUTED, italic: true });

// 1. Title
{
  const s = pres.addSlide(); n += 1;
  s.background = { color: "FFFFFF" };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 0.25, h: 7.5, fill: { color: GREEN }, line: { type: "none" } });
  T(s, "FINAL PRESENTATION TO SPONSOR", { x: 0.9, y: 1.3, w: 11, h: 0.35, fontSize: 13, bold: true, color: ORANGE, charSpacing: 2 });
  T(s, "Where Boston Should Plant and Protect Trees, and How Far to Trust the Heat Map", { x: 0.9, y: 1.8, w: 11.2, h: 2.0, fontFace: HF, fontSize: 40, bold: true });
  T(s, "A screening tool for the City of Boston's Tree Canopy Change Assessment", { x: 0.9, y: 3.95, w: 11, h: 0.5, fontSize: 20, color: MUTED });
  T(s, "Group 7: Soutrik Roy, Madhan Jothimani, Vaibhavi Bogaraja Raj\nALY 6980: Capstone, College of Professional Studies, Northeastern University\nInstructor: Dr. Roy Wada  ·  December 14, 2026", { x: 0.9, y: 5.2, w: 11, h: 1.2, fontSize: 15, color: MUTED });
  s.addNotes("Hello, we are Group 7. Over the term we built a screening tool for Boston's tree canopy data: where the City should plant new trees, where it should protect the trees it has, and, just as important, how far it can trust the heat map behind those choices. In the next ten minutes: the question, what we found about the heat data, the two priority lists and who they reach, the dashboard, and our recommendations.");
}

// 2. Problem
{
  const s = slide("The business problem", "The City asked where to plant and protect. The heat data needed a test first.",
    "The sponsor publishes canopy, land cover, and July 2019 heat values for 682 hexagons of about 25 hectares each, and asked for a tool that flags where canopy should be expanded or protected. Canopy and land cover are mapped from aerial imagery and LiDAR. The heat values are different: they are averages of a vendor's model, grown from about 57,000 street readings taken on two July days. Only about half a percent of the mapped area contains a reading. So before ranking places by heat, we asked two questions: how good is the heat map when tested the way the sponsor's brief requires, and given that, where should Boston plant and protect, and whom does each list reach?");
  stat(s, 0.6, 1.9, 3.7, "682", "hexagons of about 25 ha, with canopy, land cover, and heat values", GREEN);
  stat(s, 4.6, 1.9, 3.7, "~57,000", "street-level heat readings from two July 2019 days", BLUE);
  stat(s, 8.6, 1.9, 3.9, "0.5%", "of the mapped area actually contains a reading; the rest is modeled", ORANGE);
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 4.1, w: 12.1, h: 2.2, fill: { color: LIGHT }, line: { type: "none" } });
  T(s, [
    { text: "Question 1 (diagnostic): ", options: { bold: true } },
    { text: "How well does the published heat surface perform under geographic validation, and where can its values be trusted?", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Question 2 (prescriptive): ", options: { bold: true } },
    { text: "Given that answer, where should Boston prioritize canopy expansion and protection, and whom does each list reach?" },
  ], { x: 0.9, y: 4.35, w: 11.5, h: 1.8, fontSize: 18 });
  src(s, "Data: City of Boston Parks and Recreation (2026); CAPA Strategies (2019).");
}

// 3. Method
{
  const s = slide("Approach", "Four sources, one audited layer, four analyses, two outputs",
    "Here is the pipeline. On the left, the four public sources: the City's canopy package, the Heat Watch campaign, Sentinel-2 satellite imagery, and the census. Each was audited and loaded into one documented layer. Then four analyses: A, a fair test of the heat model; B, a heat confidence label for every hexagon; C, the plant and protect screening; and D, where residents live. The outputs are a confidence label on every value and an offline dashboard. Every step is a numbered script, so the whole thing can be rerun.");
  img(s, "method_final.png", 2055, 1210, 0.6, 1.55, 12.1, 5.0);
  src(s, "32 numbered Python scripts; cleaned data, outputs, and the dashboard are in the deliverable package.");
}

// 4. Fair test
{
  const s = slide("Finding 1: the fair test", "Tested on places it has not seen, the 3 p.m. heat model drops from 0.96 to 0.29",
    "This is the key finding about the data. We rebuilt the vendor's model from satellite imagery. Tested the vendor's way, with a random split of readings, it scores an R squared of 0.945, close to the published 0.96. But random splits put test points right next to training points on the same street. When we hold out whole areas, as the brief requires, the afternoon model falls to 0.62 for 250 meter blocks and 0.29 for 1 kilometer blocks. In planners' units, on the right: within 25 meters of a reading the typical error is about half a degree. Beyond about 250 meters it is 1.4 to 1.5 degrees, barely better than using one citywide number. And 66 percent of the mapped area is more than 250 meters from any 3 p.m. reading.");
  img(s, "fair_test_degf.png", 2080, 768, 0.6, 1.6, 12.1, 4.5);
  T(s, "Random split: R² 0.945 (published 0.96)   ·   250 m blocks: 0.62   ·   1 km blocks: 0.29   ·   66% of the area is > 250 m from a 3 p.m. reading", { x: 0.6, y: 6.15, w: 12.1, h: 0.4, fontSize: 15, bold: true, color: INK, align: "center" });
  src(s, "Method follows Ploton et al. (2020) and Meyer and Pebesma (2021).");
}

// 5. Confidence map
{
  const s = slide("Finding 2: heat confidence", "Every hexagon now carries a label: trust, caution, or extrapolated",
    "So we turned the test into a label. For each hexagon we compute the skill the model is expected to have there, based on its distance from readings and whether it is inside the area the model can speak for. Trust means skill of at least 0.5, extrapolated means below 0.2, and a hexagon with no reading inside can be at most caution. The gaps are geographic, not random. East Boston, 79 hexagons, and Charlestown, 26, had no readings at any time of day, yet the published data gives each of them six heat values. The afternoon is extrapolated over 74 percent of Mattapan, 61 percent of Dorchester, and 57 percent of Roslindale.");
  img(s, "trust_map.png", 2267, 1008, 0.6, 1.55, 12.1, 4.75);
  T(s, "No readings at any time: East Boston (79 hexagons), Charlestown (26).  Extrapolated at 3 p.m.: Mattapan 74%, Dorchester 61%, Roslindale 57%.", { x: 0.6, y: 6.3, w: 12.1, h: 0.35, fontSize: 14, bold: true, align: "center" });
}

// 6. Lists
{
  const s = slide("Finding 3: from land to people", "Counting residents turns the plant list toward where people live",
    "Next, the priority lists. Our first plant list ranked land only: hot, paved, low-canopy places. It included 17 hexagons with fewer than 100 residents, and reached about 46,500 people. The people-first plant list weighs need and residents per hectare equally. It reaches 180,201 residents, 26 percent of Boston, almost four times as many. And it barely depends on the weak heat layer: 40 of its 49 priorities stay the same with heat removed. The protect list ranks places where canopy is being lost. It reaches about 107,000 residents, concentrated in Dorchester and Mattapan. We kept that one land-based, because adding residents there would be a value choice rather than a fix.");
  img(s, "lists_map.png", 2418, 863, 0.6, 1.55, 12.1, 4.3);
  stat(s, 0.9, 5.75, 3.6, "46,541", "", MUTED);
  T(s, "land-only plant list", { x: 0.9, y: 6.35, w: 3.6, h: 0.3, fontSize: 13, color: MUTED });
  stat(s, 4.85, 5.75, 3.6, "180,201", "", VIOLET);
  T(s, "people-first plant list (26.3% of Boston)", { x: 4.85, y: 6.35, w: 3.8, h: 0.3, fontSize: 13, color: MUTED });
  stat(s, 8.8, 5.75, 3.6, "106,849", "", GREEN);
  T(s, "protect list (Dorchester, Mattapan)", { x: 8.8, y: 6.35, w: 3.8, h: 0.3, fontSize: 13, color: MUTED });
}

// 7. Who each list reaches
{
  const s = slide("Finding 4: who each list reaches", "The two lists reach different communities, and the thin evidence is not spread evenly",
    "The lists reach different communities. The plant list reaches 39 percent of Asian and 27 percent of Hispanic residents, against 26 percent of everyone. The protect list reaches 32 percent of Black residents, against under 8 percent of White residents. On the City's figures, Black residents are the only group whose neighborhoods lost canopy on average between 2019 and 2024, down 0.29 points, while canopy rose where other groups live. That decline comes from Mattapan, Hyde Park, and Dorchester together. The same neighborhoods hold the thinnest afternoon evidence: 54 percent of Black and 56 percent of Hispanic residents live where the 3 p.m. value is extrapolated, against 42 percent of White residents. To be clear, that is where the measurement routes ran thin; it does not mean the map was designed against any group.");
  const rows = [
    ["", "All", "White", "Black", "Hispanic", "Asian"],
    ["Reached by the plant list", "26.3%", "31.3%", "11.0%", "26.9%", "39.3%"],
    ["Reached by the protect list", "15.6%", "7.6%", "31.9%", "16.7%", "11.4%"],
    ["Live where 3 p.m. heat is extrapolated", "47.5%", "42.2%", "53.7%", "55.7%", "41.8%"],
    ["Canopy change where they live, 2019 to 2024", "+0.28", "+0.53", "−0.29", "+0.27", "+0.45"],
  ];
  const hdr = { bold: true, color: "FFFFFF", fill: { color: INK } };
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: Object.assign({ fontFace: BF, fontSize: 16, align: j ? "center" : "left", valign: "middle", color: INK }, i === 0 ? hdr : {}, (i === 4 && j === 3) || (i === 2 && j === 3) ? { bold: true, color: ORANGE } : {}) }))),
    { x: 0.6, y: 1.75, w: 12.1, colW: [4.6, 1.5, 1.5, 1.5, 1.5, 1.5], rowH: 0.62, border: { type: "solid", pt: 0.75, color: "D5DADD" } });
  T(s, "Canopy change in percentage points, residents placed on all buildings. Groups are reported separately; no list is weighted by race.", { x: 0.6, y: 5.05, w: 12.1, h: 0.4, fontSize: 13, color: MUTED });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 5.55, w: 12.1, h: 0.95, fill: { color: LIGHT }, line: { type: "none" } });
  T(s, "Thin 3 p.m. evidence falls on neighborhoods whose residents are mostly Black or Hispanic. The modeled heat where each group lives differs by only 0.4°F, and that answer rests on extrapolated values.", { x: 0.85, y: 5.67, w: 11.6, h: 0.75, fontSize: 15 });
  src(s, "Residents: U.S. Census Bureau (2020), ACS 2015–2019 tract counts placed on home buildings. Canopy: City of Boston Parks and Recreation (2026).");
}

// 8. Dashboard
{
  const s = slide("The tool", "An offline dashboard that re-ranks live and shows how far to trust each value",
    "This is the dashboard. It is a single HTML file that works offline, with no server. You pick the plant or protect list, move the sliders to change how much each criterion counts, including residents, and the map, table, and reach panel update live. Each hexagon card shows the recommendation, who lives there, the criteria, room to plant, and its heat confidence. A worked example: L-11 and AC-5 both rank in the top ten of the plant list. L-11 has 195 afternoon readings, half its area within 39 meters of one, and expected skill 0.72, so it is labeled trust and goes straight to a site visit. AC-5 in East Boston has no reading at any time, and skill 0.09, so it is extrapolated: it stays on the list, but its heat should be verified before money is committed. A built-in self-test confirms that the dashboard reproduces our Python results exactly.");
  img(s, "dashboard_v2_crop.png", 2040, 1440, 0.6, 1.55, 6.9, 4.95);
  T(s, [
    { text: "Plant or protect, with live weights", options: { bold: true, breakLine: true } },
    { text: "Sliders re-rank the 493 eligible hexagons; robustness over 10,000 weightings.", options: { breakLine: true, color: MUTED } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Heat confidence on every priority", options: { bold: true, breakLine: true } },
    { text: "Cut-off presets relabel the map live.", options: { breakLine: true, color: MUTED } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Worked example", options: { bold: true, breakLine: true } },
    { text: "L-11 (rank 8): 195 readings, skill 0.72, trust: go to site visit.", options: { breakLine: true, color: MUTED } },
    { text: "AC-5 (rank 10, East Boston): no readings, skill 0.09, extrapolated: verify heat first.", options: { color: MUTED } },
  ], { x: 7.8, y: 1.7, w: 4.9, h: 4.8, fontSize: 15 });
}

// 9. Recommendations
{
  const s = slide("Recommendations", "Six steps for the City",
    "Our recommendations. One: use the two lists as a starting shortlist, beginning with priorities that hold under almost any weighting and have trust or caution heat confidence, and expect most new trees on the plant list to be street trees, because 18 of the 49 have under 5 percent open ground. Two: where the heat evidence is thin, keep the priority but verify before spending. Three: re-measure afternoon heat in Dorchester, Mattapan, East Boston, Charlestown, and Fenway, ideally timed with the next canopy assessment. Four: fix the published dataset: flag modeled values, publish readings and distance per hexagon, and replace the zero-degree placeholders. Five: ask heat-model vendors for geographic accuracy, not only random holdouts. Six: extend the tool to where people wait outdoors, starting with a shade audit of busy bus stops.");
  const recs = [
    ["1", "Use the lists as a shortlist, with site checks", "Start with robust priorities with trust or caution heat; 18 of 49 plant sites have < 5% open ground, so plan street trees.", GREEN],
    ["2", "Verify before spending where evidence is thin", "Keep extrapolated priorities, but add a quick temperature check first.", ORANGE],
    ["3", "Re-measure afternoon heat where the gaps are", "Dorchester, Mattapan, East Boston, Charlestown, Fenway and Longwood.", BLUE],
    ["4", "Fix the published dataset", "Flag modeled values; publish readings and distance per hexagon; blank the 0°F placeholders.", MUTED],
    ["5", "Ask vendors for geographic accuracy", "Report accuracy on held-out areas, with a map of where readings were taken.", MUTED],
    ["6", "Extend the tool to where people wait outdoors", "Next step: a shade audit of busy bus stops.", MUTED],
  ];
  recs.forEach(([k, h, b, c], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.7 + Math.floor(i / 2) * 1.6;
    s.addShape(pres.shapes.OVAL, { x, y, w: 0.6, h: 0.6, fill: { color: c }, line: { type: "none" } });
    T(s, k, { x, y, w: 0.6, h: 0.6, fontSize: 20, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    T(s, h, { x: x + 0.8, y: y - 0.02, w: 5.1, h: 0.4, fontSize: 17, bold: true });
    T(s, b, { x: x + 0.8, y: y + 0.42, w: 5.1, h: 0.9, fontSize: 14, color: MUTED });
  });
}

// 10. Limits and ethics
{
  const s = slide("Limits and responsibility", "What this work does and does not claim",
    "A word on limits and ethics. The main risk with a map like this is false precision: it looks equally detailed everywhere, and the confidence labels exist to counter that. We make no claim that trees cause cooling, no health claims, and no comparison with any operational system. Residents are counted where they sleep, and the home-building allocation is approximate. The lists use 2024 canopy while the main census window ends in 2019, though results barely change with the newer release. Open ground is a rough proxy for room to plant. How much weight residents deserve against need, and how much uncertainty is acceptable, are the City's choices, and the dashboard lets the City make them in the open.");
  const col = (x, head, items, c) => {
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.75, w: 5.9, h: 0.08, fill: { color: c }, line: { type: "none" } });
    T(s, head, { x, y: 1.95, w: 5.9, h: 0.45, fontSize: 19, bold: true, fontFace: HF });
    T(s, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8 } })), { x, y: 2.55, w: 5.9, h: 3.9, fontSize: 16 });
  };
  col(0.6, "We do", ["Label how far each heat value can be trusted", "Report every group separately; weight no list by race", "Show robustness to the weighting choice", "Ship code, data, and checks so the City can rerun everything"], GREEN);
  col(6.8, "We do not", ["Claim that trees cause cooling, or any health effect", "Compare with any operational City system", "Treat modeled heat as measured", "Decide the value trade-offs: weights and cut-offs are the City's call"], ORANGE);
}

// 11. Close + references
{
  const s = slide("Takeaway", "Plant where people live, protect where canopy is falling, and verify heat where it was never measured",
    "To close: the plant list reaches four times as many people as a land-only list and barely depends on the weak heat layer. The protect list points to Dorchester and Mattapan, where canopy is being lost. And the confidence labels tell the City exactly where the heat map needs checking before money is spent. Everything is in the deliverable package: the report, the offline dashboard, the code, and the data. Thank you. We are happy to take questions.");
  T(s, "References", { x: 0.6, y: 2.2, w: 12, h: 0.4, fontSize: 16, bold: true, fontFace: HF });
  const refs = [
    "CAPA Strategies. (2019). Heat Watch report: Boston, Massachusetts. https://osf.io/tdsy7",
    "City of Boston Parks and Recreation. (2026). Tree canopy change assessment [Data set]. Analyze Boston. https://data.boston.gov/dataset/tree-canopy-change-assessment",
    "Meyer, H., & Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. Methods in Ecology and Evolution, 12(9), 1620–1633. https://doi.org/10.1111/2041-210X.13650",
    "Ploton, P., Mortier, F., Réjou-Méchain, M., Barbier, N., Picard, N., Rossi, V., Dormann, C., Cornu, G., Viennois, G., Bayol, N., Lyapustin, A., Gourlet-Fleury, S., & Pélissier, R. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. Nature Communications, 11, Article 4540. https://doi.org/10.1038/s41467-020-18321-y",
    "U.S. Census Bureau. (2020). American Community Survey 5-year estimates, 2015–2019 [Data set]. https://api.census.gov/data/2019/acs/acs5",
  ];
  T(s, refs.map((r, i) => ({ text: r, options: { breakLine: i < refs.length - 1, paraSpaceAfter: 6, indentLevel: 0 } })), { x: 0.6, y: 2.7, w: 12.1, h: 3.8, fontSize: 12, color: MUTED });
  T(s, "Thank you. Questions?", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 18, bold: true, color: GREEN });
}

pres.writeFile({ fileName: path.join(__dirname, "..", "Final_Presentation_Group7.pptx") }).then(f => console.log("wrote", f));
