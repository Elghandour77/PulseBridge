// Build the manuscript .docx in IEEE two-column format from build/spec.json (written by build_paper.py).
//   node build_docx.js build/spec.json out/PulseBridge_Manuscript.docx
// Layout of the IEEE conference template (US Letter): margins 0.75 in top, 1 in bottom, 0.625 in left and right;
// two columns of 3.5 in with a 0.25 in gap; Times New Roman 10 pt body, 24 pt title, 9 pt bold abstract,
// small-caps section headings numbered I, II, ...; italic subsection headings A, B, ...; tables captioned
// "TABLE I" above, figures captioned "Fig. 1." below in 8 pt; 8 pt references. Items marked wide span both columns.
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, TabStopType, LevelFormat, HeadingLevel, VerticalAlign, SectionType,
} = require("docx");

const [, , specPath, outPath] = process.argv;
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
const FONT = "Times New Roman";
const PAGE_W = 12240, PAGE_H = 15840;
const M = { top: 1080, bottom: 1440, left: 900, right: 900 };
const TEXT_W = PAGE_W - M.left - M.right;            // 7.25 in
const GAP = 360;
const COL_W = (TEXT_W - GAP) / 2;                    // 3.5 in

const run = (r, size, extra = {}) => new TextRun({
  text: r.t, bold: extra.bold, italics: r.b || extra.italics, size, font: FONT,
  superScript: r.sup, subScript: r.sub, smallCaps: extra.smallCaps,
});

function body(runs, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 0, before: 0, line: 240 },
    indent: { firstLine: opts.noIndent ? 0 : 288 },
    children: runs.map(r => run(r, 20)),
  });
}

function tableCaption(n, capRuns) {
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 200, after: 0 },
      children: [new TextRun({ text: `TABLE ${n}`, size: 16, font: FONT, smallCaps: true })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 0, after: 80, line: 220 },
      children: capRuns.map(r => run(r, 16, { smallCaps: true })) }),
  ];
}

const rule = (size) => ({ style: BorderStyle.SINGLE, size, color: "000000" });
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

function table(b, width) {
  const total = b.widths.reduce((a, x) => a + x, 0);
  const cols = b.widths.map(w => Math.floor(width * w / total));
  cols[cols.length - 1] += width - cols.reduce((a, x) => a + x, 0);
  const size = b.head.length >= 9 ? 13 : 15;
  const keepAll = b.rows.length <= 16;
  const numeric = t => /^[\d.,%±+−\-–\s()\[\]—]+$/.test(String(t)) || /^\d+ of \d+$/.test(String(t));
  const cell = (text, i, head, last, keep) => new TableCell({
    width: { size: cols[i], type: WidthType.DXA },
    margins: { top: 15, bottom: 15, left: 45, right: 45 },
    verticalAlign: VerticalAlign.TOP,
    borders: { top: head ? rule(8) : none, bottom: head ? rule(4) : last ? rule(8) : none, left: none, right: none },
    children: [new Paragraph({
      alignment: i > 0 && (head || numeric(text)) ? AlignmentType.CENTER : AlignmentType.LEFT,
      keepNext: keep, spacing: { after: 0, line: 210 },
      children: [new TextRun({ text: String(text), size, font: FONT, italics: false })],
    })],
  });
  return new Table({
    width: { size: width, type: WidthType.DXA },
    columnWidths: cols,
    borders: { top: rule(8), bottom: rule(8), left: none, right: none, insideHorizontal: none, insideVertical: none },
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: b.head.map((t, i) => cell(t, i, true, false, true)) }),
      ...b.rows.map((r, k) => new TableRow({ cantSplit: true,
        children: r.map((t, i) => cell(t, i, false, k === b.rows.length - 1, keepAll ? k < b.rows.length - 1 : k < 3)) })),
    ],
  });
}

function figure(b) {
  const px = (twips) => Math.round(twips / 15);     // 1 px = 15 twips at 96 dpi
  let w = px(b.wide ? TEXT_W : COL_W) - 4;
  let h = Math.round(w * b.h / b.w);
  const maxH = b.wide ? 400 : 380;
  if (h > maxH) { w = Math.round(w * maxH / h); h = maxH; }
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(b.path), transformation: { width: w, height: h },
        altText: { title: `Figure ${b.n}`, description: b.cap.map(r => r.t).join(""), name: `Figure ${b.n}` } })],
    }),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 0, after: 160, line: 220 },
      children: [new TextRun({ text: `Fig. ${b.n}. `, size: 16, font: FONT }), ...b.cap.map(r => run(r, 16))] }),
  ];
}

function equation(b) {
  return b.lines.map((line, i) => new Paragraph({
    tabStops: [{ type: TabStopType.CENTER, position: COL_W / 2 }, { type: TabStopType.RIGHT, position: COL_W }],
    spacing: { before: i === 0 ? 80 : 0, after: i === b.lines.length - 1 ? 80 : 20 },
    keepNext: i < b.lines.length - 1,
    children: [new TextRun({ text: "\t", font: FONT }), ...line.map(r => new TextRun({
      text: r.t, size: 19, font: "Cambria Math", superScript: r.sup, subScript: r.sub })),
    ...(i === b.lines.length - 1 ? [new TextRun({ text: `\t(${b.n})`, size: 20, font: FONT })] : [])],
  }));
}

// ---------------------------------------------------------------- content, split into one- and two-column sections
const segments = [];
const seg = (cols) => {
  if (!segments.length || segments[segments.length - 1].cols !== cols) segments.push({ cols, children: [] });
  return segments[segments.length - 1].children;
};

const m = spec.meta;
seg(1).push(
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200, line: 240 },
    children: [new TextRun({ text: m.TITLE, size: 48, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 }, children: [new TextRun({ text: m.AUTHORS, size: 22, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 }, children: [new TextRun({ text: m.AFFILIATION, italics: true, size: 20, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 280 }, children: [new TextRun({ text: m.CORRESPONDING, size: 18, font: FONT })] }),
);

let firstAfterHeading = false;
for (const b of spec.blocks) {
  if (b.wide) {
    const out = seg(1);
    if (b.k === "fig") out.push(...figure(b));
    else { out.push(...tableCaption(b.n, b.cap)); out.push(table(b, TEXT_W)); out.push(new Paragraph({ spacing: { after: 120 }, children: [] })); }
    continue;
  }
  const out = seg(2);
  if (b.k === "abstract") out.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120, line: 230 },
    children: [new TextRun({ text: "Abstract—", bold: true, italics: true, size: 18, font: FONT }), ...b.runs.map(r => run(r, 18, { bold: true }))] }));
  else if (b.k === "keywords") out.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 160, line: 230 },
    children: [new TextRun({ text: "Index Terms—", bold: true, italics: true, size: 18, font: FONT }), new TextRun({ text: b.t, bold: true, size: 18, font: FONT })] }));
  else if (b.k === "h1") out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: b.t })] }));
  else if (b.k === "h2") out.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: b.t })] }));
  else if (b.k === "p") out.push(body(b.runs));
  else if (b.k === "bullet") out.push(new Paragraph({
    numbering: { reference: "bullets", level: 0 }, alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 0, line: 240 }, children: b.runs.map(r => run(r, 20)) }));
  else if (b.k === "fig") out.push(...figure(b));
  else if (b.k === "table") { out.push(...tableCaption(b.n, b.cap)); out.push(table(b, COL_W)); out.push(new Paragraph({ spacing: { after: 80 }, children: [] })); }
  else if (b.k === "eq") out.push(...equation(b));
}
const refs = seg(2);
refs.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "References" })] }));
for (const r of spec.refs) refs.push(new Paragraph({
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 0, line: 200 }, indent: { left: 400, hanging: 400 },
  tabStops: [{ type: TabStopType.LEFT, position: 400 }],
  children: [new TextRun({ text: r.replace(/^(\[\d+\]) /, "$1\t"), size: 16, font: FONT })] }));
segments.push({ cols: 2, children: [new Paragraph({ children: [] })] });   // a closing continuous break balances the last columns

const doc = new Document({
  creator: "PulseBridge team", title: m.TITLE, description: "PulseBridge manuscript (IEEE format)",
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20, smallCaps: true, bold: false },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20, italics: true, bold: false },
        paragraph: { spacing: { before: 120, after: 60 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 216 } } } }] }] },
  sections: segments.map((s, i) => ({
    properties: {
      ...(i ? { type: SectionType.CONTINUOUS } : {}),
      page: { size: { width: PAGE_W, height: PAGE_H }, margin: M },
      column: s.cols === 2 ? { count: 2, space: GAP, equalWidth: true } : { count: 1 },
    },
    children: s.children,
  })),
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(outPath, buf); console.log(`wrote ${outPath} (${segments.length} sections)`); });
