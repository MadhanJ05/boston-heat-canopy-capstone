// Builds an APA-style Word document with the Northeastern cover page.
// Usage: node build_doc.js <content.json> <out.docx>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Header, AlignmentType, PageNumber, PageBreak, ImageRun,
  Table, TableRow, TableCell, WidthType, BorderStyle,
} = require("docx");

const FONT = "Times New Roman";
const SIZE = 24; // 12 pt
const TEXT_W = 9026; // A4 width minus 1" margins, in DXA
const DOUBLE = { line: 480, before: 0, after: 0 };
const SINGLE = { line: 240, before: 0, after: 0 };
const dir = __dirname;

// *italic* and **bold** spans
function runs(text, opts = {}) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).filter(Boolean).map((s) => {
    const base = { font: FONT, size: opts.size || SIZE, ...opts };
    if (s.startsWith("**")) return new TextRun({ ...base, text: s.slice(2, -2), bold: true });
    if (s.startsWith("*")) return new TextRun({ ...base, text: s.slice(1, -1), italics: true });
    return new TextRun({ ...base, text: s });
  });
}
const P = (t) => new Paragraph({ children: runs(t), spacing: DOUBLE, indent: { firstLine: 720 } });
const center = (t, o = {}) => new Paragraph({ children: runs(t, o), alignment: AlignmentType.CENTER, spacing: DOUBLE });
const blank = () => new Paragraph({ children: [new TextRun({ text: "", font: FONT, size: SIZE })], spacing: DOUBLE });
const H1 = (t) => new Paragraph({ children: runs(t, { bold: true }), alignment: AlignmentType.CENTER, spacing: DOUBLE, keepNext: true });
const H2 = (t) => new Paragraph({ children: runs(t, { bold: true }), spacing: DOUBLE, keepNext: true });
const cite = (t) => new Paragraph({ children: runs(t), spacing: DOUBLE, indent: { left: 720, hanging: 720 } });
const note = (t) => new Paragraph({ children: runs("*Note.* " + t, { size: 20 }), spacing: { line: 240, before: 120, after: 240 } });

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

// APA table: horizontal rules only
const rule = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
function dataTable(t) {
  const total = t.widths.reduce((a, b) => a + b, 0);
  const W = t.widths.map((w) => Math.round((w / total) * TEXT_W));
  W[W.length - 1] += TEXT_W - W.reduce((a, b) => a + b, 0);
  const cell = (text, i, head, last) => new TableCell({
    width: { size: W[i], type: WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    borders: { top: head ? rule : none, bottom: head || last ? rule : none, left: none, right: none },
    children: [new Paragraph({ children: runs(text, { size: 20, bold: head }), spacing: SINGLE, keepNext: !last })],
  });
  return new Table({
    width: { size: TEXT_W, type: WidthType.DXA },
    columnWidths: W,
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: t.header.map((h, i) => cell(h, i, true, false)) }),
      ...t.rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false, ri === t.rows.length - 1)) })),
    ],
  });
}

const C = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const seal = path.join(dir, "seal.png");
const kids = [
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new ImageRun({
      type: "png", data: fs.readFileSync(seal), transformation: { width: 211, height: 211 },
      altText: { title: "Northeastern University seal", description: "Northeastern University seal", name: "seal" },
    })],
  }),
  blank(), blank(), blank(), blank(),
  H1(C.coverTitle), blank(),
  ...C.titleBlock.map((t) => center(t)),
  new Paragraph({ children: [new PageBreak()] }),
  H1(C.title),
];

function pushBlock(b) {
  if (b.h1) kids.push(H1(b.h1));
  else if (b.h2) kids.push(H2(b.h2));
  else if (b.p) kids.push(P(b.p));
  else if (b.table) {
    kids.push(new Paragraph({ children: runs(b.label, { bold: true }), spacing: DOUBLE, keepNext: true }));
    kids.push(new Paragraph({ children: runs("*" + b.caption + "*"), spacing: DOUBLE, keepNext: true }));
    kids.push(dataTable(b.table));
    if (b.note) kids.push(note(b.note));
  } else if (b.figure) {
    const f = path.join(dir, b.figure);
    const { w, h } = pngSize(f);
    const width = Math.min(602, Math.round((400 * w) / h)); // full text width at 96 dpi, height capped
    kids.push(new Paragraph({ children: runs(b.label, { bold: true }), spacing: DOUBLE, keepNext: true }));
    kids.push(new Paragraph({ children: runs("*" + b.caption + "*"), spacing: DOUBLE, keepNext: true }));
    kids.push(new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true,
      children: [new ImageRun({
        type: "png", data: fs.readFileSync(f), transformation: { width, height: Math.round((width * h) / w) },
        altText: { title: b.caption, description: b.caption, name: b.figure },
      })],
    }));
    if (b.note) kids.push(note(b.note));
  }
}
C.body.forEach(pushBlock);
kids.push(new Paragraph({ children: [new PageBreak()] }));
kids.push(H1("References"));
C.refs.slice().sort((a, b) => a.replace(/[^A-Za-z]/g, "").localeCompare(b.replace(/[^A-Za-z]/g, ""))).forEach((r) => kids.push(cite(r)));
if (C.appendix) {
  kids.push(new Paragraph({ children: [new PageBreak()] }));
  C.appendix.forEach(pushBlock);
}

const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: SIZE } } } },
  sections: [{
    properties: { titlePage: true, page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    headers: {
      first: new Header({ children: [new Paragraph({ children: [] })] }),
      default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: SIZE })] })] }),
    },
    children: kids,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(process.argv[3], buf); console.log("wrote", process.argv[3]); });
