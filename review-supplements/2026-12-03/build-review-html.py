from html import escape
from pathlib import Path
import re
import sys

import fitz
from markdown import markdown

ROOT = Path(__file__).resolve().parent
WORKS = {
    "101181-apparatus-route": "实验装置与技术路线图",
    "97973-paper-to-ppt": "论文转学术 PPT",
    "97977-schematic": "科研示意图生成与编辑",
}
STYLESHEET = """
  :root {
    --paper: #f7ecd4; --panel: #fff8e9; --blue: #183956; --muted: #40596a;
    --rose: #9a3c59; --rose-soft: #f1d9dd; --rule: #cdbba4;
    background: #e5ddd0; color: var(--blue);
    font: 12.4pt/1.82 "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; }
  body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  a { color: var(--blue); text-decoration-thickness: 1px; text-underline-offset: 2px; }
  .sheet {
    width: 210mm; height: 296.6mm; padding: 16mm 19mm 13mm;
    display: flex; flex-direction: column; position: relative; margin: 22px auto;
    background: var(--paper); box-shadow: 0 2px 20px #20190e22;
  }
  .sheet::before, .sheet::after {
    content: ""; position: absolute; inset: 0 0 auto; height: 3mm; background: var(--blue);
  }
  .sheet::after { inset-inline-start: auto; width: 38mm; background: var(--rose); }
  .mast, footer { display: flex; justify-content: space-between; align-items: baseline; gap: 6mm; }
  .mast { color: var(--blue); font-size: 9.6pt; font-weight: 650; }
  .mast span, footer b { color: var(--rose); }
  .content { min-width: 0; }
  h1 { margin: 14mm 0 8mm; font-size: 28pt; line-height: 1.27; letter-spacing: -.026em; }
  .opening h1 { font-size: 34pt; margin-top: 15mm; }
  p { margin: 0 0 6.2mm; }
  .opening .content > p:first-of-type { color: var(--muted); font-size: 13.25pt; }
  .content > :last-child { margin-bottom: 0; }
  table {
    width: 100%; border-collapse: collapse; margin: 8mm 0;
    line-height: 1.6; font-size: 10.8pt; overflow-wrap: anywhere;
  }
  th, td { text-align: left; padding: 3.3mm 3mm; vertical-align: top; border-bottom: 1px solid var(--rule); }
  th { background: var(--blue); color: var(--panel); font-weight: 700; }
  td:first-child { font-weight: 650; }
  tr:nth-child(odd) td { background: #fff8e979; }
  figure { margin: 8mm 0; min-width: 0; }
  .frame {
    padding: 2mm; background: var(--panel); border: 1px solid var(--rule);
    display: grid; place-items: center;
  }
  .frame img { display: block; width: 100%; max-height: 101mm; object-fit: contain; }
  .tall img { max-height: 114mm; }
  figcaption { color: var(--muted); font-size: 9.7pt; line-height: 1.62; margin-top: 2mm; }
  .pair {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start; gap: 5mm; margin: 8mm 0;
  }
  .pair figure { margin: 0; }
  .pair .frame img { height: 66mm; }
  .stack { display: grid; gap: 5mm; margin: 8mm 0; }
  .stack figure { margin: 0; }
  .stack .frame img { max-height: 69mm; }
  .sources { font-size: 10pt; margin-top: 7mm; }
  .reading {
    padding: 3mm 4mm; border-left: 1mm solid var(--rose);
    background: var(--rose-soft); font-size: 10.75pt; line-height: 1.68;
  }
  footer {
    margin-top: auto; border-top: 1px solid var(--rule); padding-top: 2.8mm;
    font-size: 9pt; color: var(--muted); line-height: 1.4;
  }
  @page { size: A4; margin: 0; }
  @media print {
    :root { background: var(--paper); }
    .sheet { margin: 0; box-shadow: none; break-after: page; }
    .sheet:last-child { break-after: auto; }
  }
  @media screen and (max-width: 820px) {
    .sheet { width: 100%; height: auto; padding: 26px 17px 21px; margin: 0 auto 12px; }
    .mast { flex-wrap: wrap; }
    h1, .opening h1 { font-size: 27px; margin: 20px 0 14px; }
    .pair { grid-template-columns: 1fr; }
    .pair .frame img { height: auto; max-height: 400px; }
    footer { margin-top: 25px; }
  }
"""
LOCAL_LINK = re.compile(r'href="(?!https?://|#)([^"]+)"')


def local_path(work, target):
    path = ROOT / work / target
    if not path.resolve().is_relative_to(ROOT / work) or not path.exists():
        raise ValueError(f"Invalid reference in {work}: {target}")
    return escape(f"{work}/{target}", quote=True)


def figure(work, path, caption, tall=False):
    src = local_path(work, path)
    caption = escape(caption)
    style = ' class="tall"' if tall else ""
    return (
        f'<figure{style}><div class="frame">'
        f'<a href="{src}"><img src="{src}" alt="{caption}"></a>'
        f'</div><figcaption>{caption}</figcaption></figure>'
    )


def exhibit(work, line):
    command, fields = line.split(maxsplit=1)
    fields = [part.strip() for part in fields.split("|")]
    if command == "@fig":
        path, caption = fields
        return figure(work, path.removeprefix("tall "), caption, path.startswith("tall "))
    left_path, left_caption, right_path, right_caption = fields
    left = figure(work, left_path, left_caption)
    right = figure(work, right_path, right_caption)
    style = "stack" if command == "@stack" else "pair"
    return f'<div class="{style}">{left}{right}</div>'


def render_paragraphs(work, source):
    chunks = []
    for block in source.split("\n\n"):
        if block.startswith(("@fig ", "@pair ", "@stack ")):
            chunks.append(exhibit(work, block))
            continue
        html = markdown(block, extensions=["tables"])
        html = LOCAL_LINK.sub(lambda match: f'href="{local_path(work, match[1])}"', html)
        if block.startswith("[") and html.startswith("<p>"):
            html = html.replace("<p>", '<p class="sources">', 1)
        if block.startswith("**阅读顺序**"):
            html = html.replace("<p>", '<p class="reading">', 1)
        chunks.append(html)
    return "\n".join(chunks)


def work_sections(slug):
    text = (ROOT / slug / "review-manuscript.md").read_text(encoding="utf-8").strip()
    sections = text.split("\n\n---\n\n")
    if len(sections) != 12:
        raise ValueError(f"{slug}: expected 12 chapters, got {len(sections)}")
    return sections


def add_bookmarks():
    merged = []
    for slug in WORKS:
        sections = work_sections(slug)
        titles = [section.splitlines()[0].removeprefix("# ") for section in sections]
        local = [[1 if index == 1 else 2, title, index] for index, title in enumerate(titles, 1)]
        offset = len(merged)
        merged.extend([level, title, index + offset] for level, title, index in local)
        attempt = slug.split("-", 1)[0]
        save_bookmarks(ROOT / slug / f"supplement-{attempt}.pdf", local)
    save_bookmarks(ROOT / "review-supplement.pdf", merged)


def save_bookmarks(path, entries):
    with fitz.open(path) as pdf:
        if len(pdf) != len(entries):
            raise ValueError(f"Page count mismatch: {path}")
        pdf.set_toc(entries)
        pdf.saveIncr()


def render_work(slug, category):
    sections = work_sections(slug)
    work_title = sections[0].splitlines()[0].removeprefix("# ")
    attempt = slug.split("-", 1)[0]
    pages = []
    for index, section in enumerate(sections, 1):
        heading, body = section.split("\n\n", 1)
        page_title = heading.removeprefix("# ")
        role = "sheet opening" if index == 1 else "sheet"
        contents = render_paragraphs(slug, body)
        pages.append(
            f'<section class="{role}" id="p{attempt}-{index}">\n'
            f'<header class="mast">科研绘图与学术 PPT · 第三期补充说明<span>{category}</span></header>\n'
            f'<article class="content"><h1>{escape(page_title)}</h1>\n{contents}</article>\n'
            f'<footer><span>{escape(work_title)}</span><b>参评 #{attempt} · {index} / 12</b></footer>\n'
            '</section>'
        )
    return "\n".join(pages)


def main():
    works = "\n".join(render_work(slug, title) for slug, title in WORKS.items())
    document = (
        '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>北大效率赛第三期 · 作品补充说明</title>\n'
        f'<style>{STYLESHEET}</style></head><body>\n{works}\n</body></html>\n'
    )
    (ROOT / "review-document.html").write_text(document, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if "--bookmark-pdfs" in sys.argv:
        add_bookmarks()
    else:
        main()
