"""Apply two editable presentation styles to the frozen regression candidate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
BASE = HERE / "input" / "academic_deck.pptx"
MAP = HERE / "input" / "evidence_map.json"
ORIGINAL = HERE.parent / "evidence" / "archived-deck.pptx"
OUT = HERE / "output"
PALETTES = {
    "journal": dict(background="F8F0DC", ink="193C64", muted="355879", accent="A63634",
                    table="E8EDF4", stripe="FCF7EA", table_ink="193C64", table_header="F3E0DB"),
    "screen": dict(background="F4E8CA", ink="123662", muted="2E537C", accent="9F252A",
                   table="DAE5F2", stripe="FCF3DF", table_ink="123662", table_header="EFCFCA"),
}


def rgb(token):
    return RGBColor.from_string(token)


def text_font(font, *, color, size, weight=None):
    font.name = "Microsoft YaHei"
    font.size = Pt(size)
    font.color.rgb = rgb(color)
    if weight is not None:
        font.bold = weight
    props = font._element
    ea = props.find(qn("a:ea"))
    if ea is None:
        ea = OxmlElement("a:ea")
        props.append(ea)
    ea.set("typeface", "Microsoft YaHei")


def box(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = map(Inches, (x, y, w, h))


def format_text(shape, color, size, *, bold=None, left=False, gaps=0):
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.03)
    frame.vertical_anchor = MSO_ANCHOR.TOP
    for paragraph in frame.paragraphs:
        if left:
            paragraph.alignment = PP_ALIGN.LEFT
        if gaps:
            paragraph.space_after = Pt(gaps)
        text_font(paragraph.font, color=color, size=size, weight=bold)
        for run in paragraph.runs:
            text_font(run.font, color=color, size=size, weight=bold)


def add_label(slide, name, value, rect, color, size, align=PP_ALIGN.LEFT):
    textbox = slide.shapes.add_textbox(*map(Inches, rect))
    textbox.name = name
    textbox.text = value
    format_text(textbox, color, size)
    for paragraph in textbox.text_frame.paragraphs:
        paragraph.alignment = align


def pictures(slide):
    return [shape for shape in slide.shapes if shape._element.tag == qn("p:pic")]


def snapshot(presentation):
    recorded = []
    for slide in presentation.slides:
        recorded.append({
            "text": [(s.name, s.text) for s in slide.shapes if s.has_text_frame and not s.name.startswith("review-")],
            "tables": [[[cell.text for cell in row.cells] for row in s.table.rows]
                       for s in slide.shapes if s.has_table],
            "pictures": [hashlib.sha256(s.image.blob).hexdigest() for s in pictures(slide)],
            "notes": slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else None,
        })
    return recorded


def crop_bounds(slide):
    return [dict(shape=s.name, width_in=round(s.width / 914400, 3),
                 height_in=round(s.height / 914400, 3),
                 crop=[s.crop_left, s.crop_top, s.crop_right, s.crop_bottom])
            for s in pictures(slide)]


def title_for(slide):
    return slide.shapes.title


def style_deck(style, palette, sources):
    deck = Presentation(BASE)
    before = snapshot(deck)
    page_size = [deck.slide_width, deck.slide_height]
    source_labels = []
    for page, slide in enumerate(deck.slides, 1):
        slide._element.set("showMasterSp", "0")
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(palette["background"])
        title = title_for(slide)
        source = sources.get(title.text.strip(), "") if title else ""
        if source:
            add_label(slide, "review-source", "出处  " + source, (0.62, 6.92, 11, 0.34), palette["muted"], 10.5)
            source_labels.append(page)
        add_label(slide, "review-page", f"{page:02d}", (12.05, 6.92, 0.62, 0.32),
                  palette["muted"], 10.5, align=PP_ALIGN.RIGHT)

        if page == 1 and title is not None:
            box(title, 0.72, 2.05, 11.6, 2.15)
            format_text(title, palette["ink"], 33, bold=True, left=True)
            add_label(slide, "review-demo", "论文转学术 PPT · 教学示例", (0.74, 1.43, 11, 0.35),
                      palette["accent"], 15)
            continue
        if title is not None:
            box(title, 0.64, 0.44, 12.05, 0.66)
            format_text(title, palette["ink"], 31 if style == "screen" else 27, bold=True, left=True)
        rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.19), Inches(0.94), Inches(0.034))
        rule.name = "review-rule"
        rule.fill.solid()
        rule.fill.fore_color.rgb = rgb(palette["accent"])
        rule.line.fill.background()
        graph = pictures(slide)
        table = any(shape.has_table for shape in slide.shapes)
        for shape in slide.shapes:
            if shape.has_table:
                for i, row in enumerate(shape.table.rows):
                    for cell in row.cells:
                        cell.fill.solid()
                        key = "table_header" if i == 0 else "table" if i % 2 else "stripe"
                        cell.fill.fore_color.rgb = rgb(palette[key])
                        for paragraph in cell.text_frame.paragraphs:
                            text_font(paragraph.font, color=palette["table_ink"], size=13, weight=(i == 0))
                            for run in paragraph.runs:
                                text_font(run.font, color=palette["table_ink"], size=13, weight=(i == 0))
            if not shape.has_text_frame or (title is not None and shape.shape_id == title.shape_id) or shape.name.startswith("review-") or not shape.text.strip():
                continue
            if shape.name.startswith("Content Placeholder"):
                box(shape, 0.65, 1.62, 5.5 if table else 11.6, 4.86)
            elif shape.name.startswith("closing-"):
                box(shape, 0.74, 1.62, 11.8, 4.86)
                shape.fill.background()
                shape.line.fill.background()
            elif graph:
                box(shape, 0.65, 6.15, 11.6, 0.44)
            char_count = len(shape.text)
            if char_count > 280:
                sizes = [run.font.size.pt for paragraph in shape.text_frame.paragraphs
                         for run in paragraph.runs if run.font.size is not None]
                format_text(shape, palette["ink"], min([15, *sizes]), left=True)
            else:
                size = (22 if style == "screen" else 19) if char_count < 200 and not graph else 17
                format_text(shape, palette["ink"], size, left=True, gaps=10 if not graph else 0)
        for picture in graph:
            pixel_w, pixel_h = picture.image.size
            scale = min(11.5 / pixel_w, 4.65 / pixel_h)
            w, h = scale * pixel_w, scale * pixel_h
            box(picture, (13.333 - w) / 2, 1.35 + (4.65 - h) / 2, w, h)
            picture.crop_left = picture.crop_right = picture.crop_top = picture.crop_bottom = 0

    path = OUT / f"academic-deck-{style}.pptx"
    deck.save(path)
    loaded = Presentation(path)
    assert snapshot(loaded) == before, "the style layer changed source text, table, image or notes"
    assert [loaded.slide_width, loaded.slide_height] == page_size
    for slide in loaded.slides:
        for item in slide.shapes:
            if item.name.startswith("review-") or item.has_table or item in pictures(slide):
                assert item.width > 0 and item.height > 0
                assert 0 <= item.left and item.left + item.width <= loaded.slide_width
                assert 0 <= item.top and item.top + item.height <= loaded.slide_height
    return {
        "file": path.name, "styles": style, "slides": len(loaded.slides),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "text_tables_image_blobs_notes_equal_to_candidate": True,
        "pages_with_visible_source_footer": source_labels, "picture_frames": {i: crop_bounds(s) for i,s in enumerate(loaded.slides,1) if pictures(s)},
    }


def main():
    OUT.mkdir(exist_ok=True)
    sources = {row["title"].strip(): row["location"] for row in json.loads(MAP.read_bytes())["rows"]}
    versions = [style_deck(name, palette, sources) for name,palette in PALETTES.items()]
    archived = Presentation(ORIGINAL)
    data = {
        "input_sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(),
        "evidence_map_sha256": hashlib.sha256(MAP.read_bytes()).hexdigest(),
        "archived_original_picture_frames": {i: crop_bounds(s) for i,s in enumerate(archived.slides,1) if pictures(s)},
        "versions": versions,
    }
    (OUT / "build-receipt.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Built " + ", ".join(x["file"] for x in versions))


if __name__ == "__main__":
    main()
