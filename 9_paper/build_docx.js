// Build the manuscript .docx from build/spec.json (written by build_paper.py).
//   node build_docx.js build/spec.json out/PulseBridge_Manuscript.docx
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, TabStopType, Footer, PageNumber, LevelFormat, HeadingLevel, VerticalAlign,
} = require("docx");

const [, , specPath, outPath] = process.argv;
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
const FONT = "Times New Roman";
const PAGE_W = 11906, MARGIN = 1440, CONTENT = PAGE_W - 2 * MARGIN; // A4, 1-inch margins

const run = (r, size, extra = {}) => new TextRun({
  text: r.t, bold: r.b || extra.bold, italics: extra.italics, size, font: FONT,
  superScript: r.sup, subScript: r.sub,
});

function para(runs, opts = {}) {
  return new Paragraph({
    alignment: opts.align || AlignmentType.JUSTIFIED,
    spacing: { after: opts.after ?? 120, before: opts.before ?? 0, line: opts.line ?? 276 },
    keepNext: opts.keepNext, indent: opts.indent,
    children: runs,
  });
}

function caption(label, runs, keepNext) {
  return para([new TextRun({ text: label + " ", bold: true, size: 18, font: FONT }), ...runs.map(r => run(r, 18))],
    { align: AlignmentType.LEFT, after: 160, before: keepNext ? 200 : 60, line: 240, keepNext });
}

const thin = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

function table(b) {
  const total = b.widths.reduce((a, x) => a + x, 0);
  const cols = b.widths.map(w => Math.floor(CONTENT * w / total));
  cols[cols.length - 1] += CONTENT - cols.reduce((a, x) => a + x, 0);
  const many = b.head.length >= 9;
  const size = many ? 14 : 16;
  const small = b.rows.length <= 16;
  const cell = (text, i, head, keep) => new TableCell({
    width: { size: cols[i], type: WidthType.DXA },
    shading: head ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 70, right: 70 },
    verticalAlign: VerticalAlign.TOP,
    borders: { top: head ? thin : none, bottom: thin, left: none, right: none },
    children: [new Paragraph({
      alignment: i > 0 && /^[\d.,%±+−\-–\s()]+$/.test(String(text)) || /^\d+ of \d+$/.test(String(text)) ? AlignmentType.CENTER : AlignmentType.LEFT,
      keepNext: keep,
      spacing: { after: 0, line: 230 },
      children: [new TextRun({ text: String(text), bold: head, size, font: FONT })],
    })],
  });
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA },
    columnWidths: cols,
    borders: { top: thin, bottom: thin, left: none, right: none, insideHorizontal: thin, insideVertical: none },
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: b.head.map((t, i) => cell(t, i, true, true)) }),
      ...b.rows.map((r, k) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, small ? k < b.rows.length - 1 : k < 3)) })),
    ],
  });
}

function figure(b) {
  let w = b.wide ? 590 : 420;
  let h = Math.round(w * b.h / b.w);
  if (h > 720) { w = Math.round(w * 720 / h); h = 720; }
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(b.path), transformation: { width: w, height: h },
        altText: { title: `Figure ${b.n}`, description: b.cap.map(r => r.t).join(""), name: `Figure ${b.n}` } })],
    }),
    caption(`Fig. ${b.n}.`, b.cap, false),
  ];
}

function equation(b) {
  return b.lines.map((line, i) => new Paragraph({
    tabStops: [{ type: TabStopType.CENTER, position: CONTENT / 2 }, { type: TabStopType.RIGHT, position: CONTENT }],
    spacing: { before: i === 0 ? 120 : 0, after: i === b.lines.length - 1 ? 160 : 40 },
    keepNext: i < b.lines.length - 1,
    children: [new TextRun({ text: "\t", font: FONT }), ...line.map(r => new TextRun({
      text: r.t, size: 22, font: "Cambria Math", superScript: r.sup, subScript: r.sub })),
    ...(i === b.lines.length - 1 ? [new TextRun({ text: `\t(${b.n})`, size: 22, font: FONT })] : [])],
  }));
}

const m = spec.meta;
const children = [
  para([new TextRun({ text: m.TITLE, bold: true, size: 32, font: FONT })], { align: AlignmentType.CENTER, after: 240, line: 300 }),
  para([new TextRun({ text: m.AUTHORS, size: 22, font: FONT })], { align: AlignmentType.CENTER, after: 80 }),
  para([new TextRun({ text: m.AFFILIATION, italics: true, size: 20, font: FONT })], { align: AlignmentType.CENTER, after: 80 }),
  para([new TextRun({ text: m.CORRESPONDING, size: 20, font: FONT })], { align: AlignmentType.CENTER, after: 360 }),
];

for (const b of spec.blocks) {
  if (b.k === "h1") children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: b.t })] }));
  else if (b.k === "h2") children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: b.t })] }));
  else if (b.k === "p") children.push(para(b.runs.map(r => run(r, 22))));
  else if (b.k === "bullet") children.push(new Paragraph({
    numbering: { reference: "bullets", level: 0 }, alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 80, line: 276 }, children: b.runs.map(r => run(r, 22)) }));
  else if (b.k === "fig") children.push(...figure(b));
  else if (b.k === "table") { children.push(caption(`Table ${b.n}.`, b.cap, true)); children.push(table(b)); children.push(para([], { after: 120 })); }
  else if (b.k === "eq") children.push(...equation(b));
}
children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "References" })] }));
for (const r of spec.refs) children.push(new Paragraph({
  alignment: AlignmentType.LEFT, spacing: { after: 60, line: 240 }, indent: { left: 540, hanging: 540 },
  children: [new TextRun({ text: r, size: 18, font: FONT })] }));

const doc = new Document({
  creator: "PulseBridge team", title: m.TITLE, description: "PulseBridge manuscript",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true }, paragraph: { spacing: { before: 300, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true, italics: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, font: FONT })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(outPath, buf); console.log("wrote " + outPath); });
