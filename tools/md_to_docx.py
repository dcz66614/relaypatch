
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor

FONT = "Noto Sans CJK SC"
MONO = "DejaVu Sans Mono"
PAGE_WIDTH_IN = 8.5
PAGE_HEIGHT_IN = 11
MARGIN_IN = 0.78
TEXT_WIDTH_IN = PAGE_WIDTH_IN - 2 * MARGIN_IN
BT = chr(96)


def font_xml(run, *, size=11, bold=None, italic=None, code=False):
    run.font.name = MONO if code else FONT
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    props = run._element.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        props.insert(0, fonts)
    for name in ("ascii", "hAnsi", "cs"):
        fonts.set(qn("w:" + name), MONO if code else FONT)
    fonts.set(qn("w:eastAsia"), FONT)
    lang = props.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        props.append(lang)
    lang.set(qn("w:val"), "zh-CN")
    lang.set(qn("w:eastAsia"), "zh-CN")


def style_font(style, size, *, bold=False):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    props = style.element.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        props.insert(0, fonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn("w:" + attr), FONT)
    for attr in ("asciiTheme", "hAnsiTheme", "csTheme", "eastAsiaTheme"):
        fonts.attrib.pop(qn("w:" + attr), None)
    color = props.find(qn("w:color"))
    if color is not None:
        for attr in ("themeColor", "themeTint", "themeShade"):
            color.attrib.pop(qn("w:" + attr), None)
    return style


def append_field(paragraph, name):
    run = paragraph.add_run()
    font_xml(run, size=9)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " " + name + " "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)


def setup_doc(title):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(PAGE_WIDTH_IN)
    sec.page_height = Inches(PAGE_HEIGHT_IN)
    sec.top_margin = Inches(0.72)
    sec.bottom_margin = Inches(0.72)
    sec.left_margin = Inches(MARGIN_IN)
    sec.right_margin = Inches(MARGIN_IN)
    sec.header_distance = Inches(0.26)
    sec.footer_distance = Inches(0.30)
    style_font(doc.styles["Normal"], 11)
    normal = doc.styles["Normal"].paragraph_format
    normal.space_after = Pt(5)
    normal.line_spacing = 1.14
    normal.widow_control = True

    style_font(doc.styles["Title"], 22, bold=True)
    doc.styles["Title"].paragraph_format.space_after = Pt(10)
    doc.styles["Title"].paragraph_format.keep_with_next = True
    doc.styles["Title"].paragraph_format.line_spacing = 1.15
    for name, size, before, after in (
        ("Heading 1", 15, 13, 7),
        ("Heading 2", 12.5, 10, 5),
        ("Heading 3", 11.5, 8, 4),
    ):
        s = style_font(doc.styles[name], size, bold=True)
        p = s.paragraph_format
        p.space_before = Pt(before)
        p.space_after = Pt(after)
        p.keep_with_next = True
        p.keep_together = True
        p.widow_control = True
        p.line_spacing = 1.15
    for name in ("List Bullet", "List Number", "Quote"):
        style_font(doc.styles[name], 11)
        doc.styles[name].paragraph_format.line_spacing = 1.14
        doc.styles[name].paragraph_format.space_after = Pt(5)
    if "CodeBlock" not in doc.styles:
        from docx.enum.style import WD_STYLE_TYPE
        doc.styles.add_style("CodeBlock", WD_STYLE_TYPE.PARAGRAPH)
    code = doc.styles["CodeBlock"]
    style_font(code, 10)
    cp = code.paragraph_format
    cp.left_indent = Inches(0.16)
    cp.right_indent = Inches(0.10)
    cp.space_before = Pt(3)
    cp.space_after = Pt(7)
    cp.line_spacing = 1.12
    cp.keep_together = True

    for name in ("Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3"):
        s = doc.styles[name]
        ppr = s.element.find(qn("w:pPr"))
        if ppr is not None:
            border = ppr.find(qn("w:pBdr"))
            if border is not None:
                ppr.remove(border)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    for text in ("第 ",):
        font_xml(fp.add_run(text), size=9)
    append_field(fp, "PAGE")
    font_xml(fp.add_run(" 页  共 "), size=9)
    append_field(fp, "NUMPAGES")
    font_xml(fp.add_run(" 页"), size=9)

    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)
    doc.core_properties.title = title
    doc.core_properties.subject = "RelayPatch project and execution documentation"
    doc.core_properties.author = "RelayPatch"
    doc.core_properties.keywords = "RelayPatch multiagent handoff"
    return doc


def spans(text, bold=False, italic=False, code=False, link=None):
    result = []
    i = 0
    plain = []

    def flush():
        if plain:
            result.append(("".join(plain), bold, italic, code, link))
            plain.clear()

    while i < len(text):
        if text.startswith("**", i):
            end = text.find("**", i + 2)
            if end != -1:
                flush()
                result.extend(spans(text[i+2:end], True, italic, code, link))
                i = end + 2
                continue
        if text[i] == BT:
            end = text.find(BT, i + 1)
            if end != -1:
                flush()
                result.append((text[i+1:end], bold, italic, True, link))
                i = end + 1
                continue
        if text[i] == "[":
            label_end = text.find("](", i + 1)
            if label_end != -1:
                url_start = label_end + 2
                depth = 1
                j = url_start
                while j < len(text) and depth:
                    if text[j] == "(":
                        depth += 1
                    elif text[j] == ")":
                        depth -= 1
                    j += 1
                if depth == 0:
                    flush()
                    result.extend(spans(text[i+1:label_end], bold, italic, code, text[url_start:j-1]))
                    i = j
                    continue
        if text[i] == "*" and not text.startswith("**", i):
            end = text.find("*", i + 1)
            if end != -1:
                flush()
                result.extend(spans(text[i+1:end], bold, True, code, link))
                i = end + 1
                continue
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] in "_*[]|":
            plain.append(text[i + 1])
            i += 2
            continue
        plain.append(text[i])
        i += 1
    flush()
    return result


def add_inline(paragraph, text, size=11, force_bold=False):
    for value, bold, italic, code, link in spans(text):
        run = paragraph.add_run(value)
        font_xml(run, size=10.3 if code and size == 11 else size, bold=bold or force_bold, italic=italic, code=code)
        if link:
            relationship = paragraph.part.relate_to(link, RT.HYPERLINK, is_external=True)
            anchor = OxmlElement("w:hyperlink")
            anchor.set(qn("r:id"), relationship)
            paragraph._p.remove(run._r)
            anchor.append(run._r)
            paragraph._p.append(anchor)
            run.font.underline = True


def visible(text):
    return "".join(s[0] for s in spans(text))


def table_row(line):
    raw = line.strip().strip("|")
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", raw)]


def is_separator(line):
    cells = table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def parse_blocks(markdown):
    lines = markdown.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith(BT * 3):
            content = []
            i += 1
            while i < len(lines) and not lines[i].startswith(BT * 3):
                content.append(lines[i])
                i += 1
            if i >= len(lines):
                raise ValueError("unterminated fenced code block")
            blocks.append(("code", "\n".join(content)))
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            blocks.append(("heading", (len(heading[1]), heading[2])))
            i += 1
            continue
        if line.lstrip().startswith("|") and i+1 < len(lines) and is_separator(lines[i+1]):
            rows = [table_row(line)]
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(table_row(lines[i]))
                i += 1
            if not all(len(row) == len(rows[0]) for row in rows):
                raise ValueError("ragged markdown table")
            blocks.append(("table", rows))
            continue
        if re.fullmatch(r"\s*[-_*]{3,}\s*", line):
            i += 1
            continue
        if line.startswith("> "):
            blocks.append(("quote", line[2:]))
            i += 1
            continue
        bullet = re.match(r"^\s*[-+]\s+(.+)$", line)
        if bullet:
            blocks.append(("bullet", bullet[1]))
            i += 1
            continue
        numbered = re.match(r"^\s*(\d+[.)])\s+(.+)$", line)
        if numbered:
            blocks.append(("number", numbered[1] + " " + numbered[2]))
            i += 1
            continue
        content = [line]
        i += 1
        while i < len(lines) and lines[i].strip():
            if re.match(r"^(#{1,6})\s", lines[i]) or lines[i].startswith(BT*3) or lines[i].lstrip().startswith("|") or re.match(r"^\s*[-+]\s", lines[i]):
                break
            content.append(lines[i])
            i += 1
        blocks.append(("paragraph", " ".join(content)))
    return blocks


def set_cell_margins(cell):
    pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for edge, value in (("top", 80), ("bottom", 80), ("left", 100), ("right", 100)):
        node = OxmlElement("w:" + edge)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    pr.append(mar)


def add_table(doc, rows):
    ncol = len(rows[0])
    if ncol == 4:
        weights = [1.30, 1.90, 1.65, 2.09]
    elif ncol == 3:
        weights = [1.45, 2.25, 3.24]
    elif ncol == 2:
        weights = [2.0, 4.94]
    else:
        weights = [1.0] * ncol
    widths = [TEXT_WIDTH_IN * w / sum(weights) for w in weights]
    table = doc.add_table(rows=len(rows), cols=ncol)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for col, width in zip(table.columns, widths):
        col.width = Inches(width)
    pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement("w:" + edge)
        for key, value in (("val", "single"), ("sz", "4"), ("color", "D9D9D9")):
            border.set(qn("w:" + key), value)
        borders.append(border)
    pr.append(borders)
    for ri, row_values in enumerate(rows):
        row = table.rows[ri]
        trpr = row._tr.get_or_add_trPr()
        if ri == 0:
            repeat = OxmlElement("w:tblHeader")
            repeat.set(qn("w:val"), "true")
            trpr.append(repeat)
        no_split = OxmlElement("w:cantSplit")
        trpr.append(no_split)
        for ci, value in enumerate(row_values):
            cell = row.cells[ci]
            cell.width = Inches(widths[ci])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.16
            paragraph.paragraph_format.keep_with_next = False
            paragraph.paragraph_format.widow_control = True
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(paragraph, value, size=10.5, force_bold=ri == 0)
            if ri == 0:
                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), "F0F0F0")
                cell._tc.get_or_add_tcPr().append(shading)
    return table


def paragraph_text(element):
    pieces = []
    for node in element.iter():
        if node.tag == qn("w:t"):
            pieces.append(node.text or "")
        elif node.tag == qn("w:br"):
            pieces.append("\n")
        elif node.tag == qn("w:tab"):
            pieces.append("\t")
    return "".join(pieces)


def actual_blocks(doc):
    result = []
    for child in doc.element.body:
        if child.tag == qn("w:p"):
            text = paragraph_text(child)
            if text:
                result.append(("p", text))
        elif child.tag == qn("w:tbl"):
            for row in child.findall(qn("w:tr")):
                texts = []
                for cell in row.findall(qn("w:tc")):
                    texts.append("\n".join(paragraph_text(p) for p in cell.findall(qn("w:p"))))
                result.append(("row", texts))
    return result


def convert(source, target):
    markdown = source.read_text(encoding="utf-8")
    blocks = parse_blocks(markdown)
    title = next(data[1] for kind, data in blocks if kind == "heading" and data[0] == 1)
    doc = setup_doc(title)
    expected = []
    for kind, data in blocks:
        if kind == "table":
            add_table(doc, data)
            expected.extend(("row", [visible(cell) for cell in row]) for row in data)
            continue
        if kind == "heading":
            level, value = data
            style = "Title" if level == 1 else "Heading " + str(min(level - 1, 3))
            p = doc.add_paragraph(style=style)
            size = 22 if level == 1 else {2:15, 3:12.5}.get(level, 11.5)
            add_inline(p, value, size=size, force_bold=True)
            expected.append(("p", visible(value)))
        elif kind == "code":
            p = doc.add_paragraph(style="CodeBlock")
            run = p.add_run(data)
            font_xml(run, size=10, code=True)
            expected.append(("p", data))
        else:
            style = {"bullet":"List Bullet", "quote":"Quote"}.get(kind, "Normal")
            p = doc.add_paragraph(style=style)
            if kind == "number":
                p.paragraph_format.left_indent = Inches(0.18)
                p.paragraph_format.first_line_indent = Inches(-0.18)
            add_inline(p, data)
            expected.append(("p", visible(data)))
    if actual_blocks(doc) != expected:
        raise ValueError("source-to-DOCX text parity failed before save")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(target)
    reopened = Document(target)
    if actual_blocks(reopened) != expected:
        raise ValueError("source-to-DOCX text parity failed after save")
    links_expected = sorted(set(link for kind, data in blocks if kind != "table" for value in ([data[1]] if kind == "heading" else [data]) for _, _, _, _, link in spans(value) if link))
    for kind, data in blocks:
        if kind == "table":
            links_expected += [link for row in data for cell in row for _,_,_,_,link in spans(cell) if link]
    links_expected = sorted(set(links_expected))
    links_actual = sorted({r.target_ref for r in reopened.part.rels.values() if r.reltype == RT.HYPERLINK})
    if links_expected != links_actual:
        raise ValueError("hyperlink target parity failed")
    return {
        "source": str(source),
        "target": str(target),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "docx_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "content_blocks": len(expected),
        "tables": sum(kind == "table" for kind, _ in blocks),
        "hyperlinks": len(links_actual),
        "text_parity": "PASS",
        "hyperlink_parity": "PASS",
        "font": FONT,
        "body_pt": 11,
        "paper": "Letter portrait",
        "visual_qa": "PENDING",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", nargs="+", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    args = parser.parse_args()
    reports = [convert(source, args.output_dir / (source.stem + ".docx")) for source in args.sources]
    args.audit.parent.mkdir(parents=True, exist_ok=True)
    args.audit.write_text(json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(reports, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

