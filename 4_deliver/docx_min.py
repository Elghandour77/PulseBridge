"""A very small .docx writer (headings, paragraphs, bullets, tables), so no extra package is needed.
A .docx file is a zip of a few XML files; this writes the minimum Word needs to open it."""
import zipfile
from xml.sax.saxutils import escape

CT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""
STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="21"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="80"/></w:pPr>
<w:rPr><w:b/><w:sz w:val="40"/><w:color w:val="1D1D1F"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
<w:pPr><w:keepNext/><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="30"/><w:color w:val="0A4EA8"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
<w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="table" w:styleId="Grid"><w:name w:val="Grid"/><w:tblPr><w:tblBorders>
<w:top w:val="single" w:sz="4" w:color="C7C7CC"/><w:left w:val="single" w:sz="4" w:color="C7C7CC"/><w:bottom w:val="single" w:sz="4" w:color="C7C7CC"/>
<w:right w:val="single" w:sz="4" w:color="C7C7CC"/><w:insideH w:val="single" w:sz="4" w:color="C7C7CC"/><w:insideV w:val="single" w:sz="4" w:color="C7C7CC"/>
</w:tblBorders><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
</w:styles>"""


def _run(text, bold=False, size=None, color=None, mono=False):
    props = ("<w:b/>" if bold else "") + (f'<w:sz w:val="{size}"/>' if size else "") + (f'<w:color w:val="{color}"/>' if color else "") \
        + ('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>' if mono else "")
    return f'<w:r>{"<w:rPr>" + props + "</w:rPr>" if props else ""}<w:t xml:space="preserve">{escape(str(text))}</w:t></w:r>'


class Doc:
    def __init__(self):
        self.body = []

    def title(self, text, sub=None):
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr>{_run(text)}</w:p>')
        if sub:
            self.body.append(f"<w:p>{_run(sub, color='6E6E73')}</w:p>")

    def h1(self, text):
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{_run(text)}</w:p>')

    def h2(self, text):
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>{_run(text)}</w:p>')

    def p(self, *parts):
        """parts: plain strings, or (text, 'b') for bold, (text, 'm') for monospace"""
        runs = "".join(_run(x) if isinstance(x, str) else _run(x[0], bold="b" in x[1], mono="m" in x[1]) for x in parts)
        self.body.append(f"<w:p>{runs}</w:p>")

    def bullet(self, *parts):
        runs = "".join(_run(x) if isinstance(x, str) else _run(x[0], bold="b" in x[1], mono="m" in x[1]) for x in parts)
        self.body.append(f'<w:p><w:pPr><w:ind w:left="360" w:hanging="240"/></w:pPr>{_run("•  ")}{runs}</w:p>')

    def table(self, header, rows, widths=None, font=17):
        widths = widths or [int(9000 / len(header))] * len(header)
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

        def cell(v, w, head=False):
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="EEF2F7"/>' if head else ""
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}</w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:after="0"/></w:pPr>{_run("" if v is None else v, bold=head, size=font)}</w:p></w:tc>')
        trs = [f'<w:tr><w:trPr><w:tblHeader/></w:trPr>{"".join(cell(h, w, True) for h, w in zip(header, widths))}</w:tr>']
        trs += [f'<w:tr>{"".join(cell(v, w) for v, w in zip(r, widths))}</w:tr>' for r in rows]
        self.body.append(f'<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="{sum(widths)}" w:type="dxa"/></w:tblPr>'
                         f'<w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl><w:p/>')

    def save(self, path):
        doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
               + "".join(self.body) +
               '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
               'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", CT)
            z.writestr("_rels/.rels", RELS)
            z.writestr("word/_rels/document.xml.rels", DOC_RELS)
            z.writestr("word/styles.xml", STYLES)
            z.writestr("word/document.xml", doc)
