#!/usr/bin/env python3
"""Assemble the two stories into one EPUB 3 and one print-style PDF.

Run with: .venv/bin/python build_book.py
Dark theme (white text on black background, PDF only): DARK=1 .venv/bin/python build_book.py
"""

from __future__ import annotations

import html
import os
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from weasyprint import HTML

ROOT = Path(__file__).resolve().parent
SRC_ROOT = Path(os.environ.get("BOOK_SRC_ROOT", ROOT)).resolve()
SRC = SRC_ROOT / "long"
LOVE = SRC_ROOT / "short"
PHOTOS = ROOT / "photos"
SUFFIX = "" if SRC_ROOT == ROOT else "_" + SRC_ROOT.name
DARK = os.environ.get("DARK", "0").strip().lower() not in ("", "0", "false", "no")
DARK_SUFFIX = "_dark" if DARK else ""
BUILD = ROOT / "build"
OUT = ROOT / "output"

BOOK_TITLE = "在控制与自由之间"
BOOK_SUBTITLE = "关于身体、关系、死亡与自我意识的思考记录"
AUTHOR = "白雨"
YEAR = "2026"

COVER_ALL = "cover_overall_contrast.png"
COVER_LOVE = "cover_love_mirror.png"
COVER_CONTROL = "cover_control_room.png"



@dataclass
class Block:
    kind: str
    text: str
    anchor: str | None = None


@dataclass
class Section:
    id: str
    title: str
    heading: str | None
    heading_class: str | None
    blocks: list[Block] = field(default_factory=list)
    subs: list[dict] = field(default_factory=list)


def load_lines(path: Path) -> list[str]:
    return [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()]


HEAD_PATTERNS = [
    ("section", re.compile(r"^(序言|尾声|后记)")),
    ("part", re.compile(r"^第[一二三四五六七八九十]+部分")),
    ("chapter", re.compile(r"^[一二三四五六七八九十]+、")),
]

NUMBER_PREFIX = re.compile(r"^(?:第[一二三四五六七八九十]+部分[：:]?\s*|[一二三四五六七八九十]+、\s*)")


def clean_heading(text: str) -> str:
    return NUMBER_PREFIX.sub("", text).strip()


def parse_blocks(lines: list[str]) -> list[Block]:
    blocks: list[Block] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            text = "".join(buf)
            if text.strip():
                blocks.append(Block("paragraph", text))
            buf.clear()

    for line in lines:
        s = line.strip()
        if not s:
            flush()
            continue
        kind = None
        for k, pat in HEAD_PATTERNS:
            if pat.match(s):
                kind = k
                break
        if kind:
            flush()
            blocks.append(Block(f"{kind}-title", clean_heading(s)))
        else:
            buf.append(s)
    flush()
    return blocks


def make_sections(blocks: list[Block], prefix: str, group_parts: bool) -> list[Section]:
    sections: list[Section] = []
    cur: Section | None = None
    counter = 0

    def new_section(block: Block) -> Section:
        nonlocal counter
        counter += 1
        sid = f"{prefix}_{counter:02d}"
        sec = Section(sid, block.text, block.text, block.kind.replace("-title", ""))
        block.anchor = f"{sid}_head"
        sec.blocks.append(block)
        sections.append(sec)
        return sec

    for b in blocks:
        if b.kind == "part-title" and group_parts:
            cur = new_section(b)
        elif b.kind == "chapter-title" and group_parts and cur and cur.heading_class == "part":
            b.anchor = f"{cur.id}_c{len(cur.subs) + 1}"
            cur.subs.append({"id": b.anchor, "title": b.text})
            cur.blocks.append(b)
        elif b.kind.endswith("-title"):
            cur = new_section(b)
        else:
            if cur is None:
                counter += 1
                cur = Section(f"{prefix}_{counter:02d}", "正文", None, None)
                sections.append(cur)
            cur.blocks.append(b)
    return sections


def story_title_from_love() -> tuple[str, str]:
    first = load_lines(LOVE / "rewrite.md")[0]
    if "：" in first:
        a, b = first.split("：", 1)
        return a, b
    return first, ""


def collect() -> dict:
    love_lines = load_lines(LOVE / "rewrite.md")
    love_title, love_subtitle = story_title_from_love()
    love_sections = make_sections(parse_blocks(love_lines[1:]), "love", False)

    start_lines = load_lines(SRC / "start.md")
    long_title = start_lines[0]
    long_subtitle = start_lines[1]
    preface = make_sections(parse_blocks(start_lines[2:]), "preface", True)

    long_sections: list[Section] = []
    long_sections.extend(preface)
    for n in range(1, 7):
        long_sections.extend(make_sections(parse_blocks(load_lines(SRC / f"{n}.md")), f"long{n}", True))
    long_sections.extend(make_sections(parse_blocks(load_lines(SRC / "end.md")), "epilogue", True))

    return {
        "love_title": love_title,
        "love_subtitle": love_subtitle,
        "long_title": long_title,
        "long_subtitle": long_subtitle,
        "love_sections": love_sections,
        "long_sections": long_sections,
    }


def render_section_body(sec: Section, chapter_tag: str = "h3") -> str:
    out = []
    for b in sec.blocks:
        text = html.escape(b.text)
        anchor = f' id="{html.escape(b.anchor)}"' if b.anchor else ""
        if b.kind == "paragraph":
            out.append(f"<p>{text}</p>")
        else:
            cls = b.kind.replace("-title", "")
            tag = chapter_tag if b.kind == "chapter-title" else "h2"
            out.append(f'<{tag} class="{cls}"{anchor}>{text}</{tag}>')
    return "\n".join(out)


FONT_STACK = '"Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "SimSun", serif'

EPUB_CSS = f"""@charset "utf-8";
html {{ font-family: {FONT_STACK}; font-size: 1em; line-height: 1.75; }}
body {{ margin: 0; padding: 0 1.2em; }}
p {{ margin: 0; text-indent: 2em; text-align: justify; widows: 2; orphans: 2; }}
h1, h2, h3 {{ font-weight: normal; margin: 0; }}
.part {{ font-size: 1.35em; font-weight: bold; text-align: center; margin: 1.6em 0 1.2em; text-indent: 0; break-before: page; break-after: avoid; }}
.chapter {{ font-size: 1.12em; font-weight: bold; text-align: center; margin: 1.6em 0 1em; text-indent: 0; break-after: avoid; }}
.section {{ font-size: 1.35em; font-weight: bold; text-align: center; margin: 1.2em 0 1.2em; text-indent: 0; break-after: avoid; }}
.cover-img, .opener-img {{ display: block; margin: 1.5em auto; max-width: 100%; height: auto; }}
.opener {{ text-align: center; }}
.opener .name {{ font-size: 1.6em; font-weight: bold; margin-bottom: 0.4em; }}
.opener .sub {{ font-size: 0.9em; color: #555; }}
.title-page {{ text-align: center; padding-top: 18%; }}
.title-page .main {{ font-size: 2em; font-weight: bold; letter-spacing: 0.06em; }}
.title-page .sub {{ font-size: 0.95em; color: #555; margin-top: 1.5em; }}
.title-page .author {{ margin-top: 4em; font-size: 1em; }}
.title-page .year {{ margin-top: 0.6em; color: #666; font-size: 0.9em; }}
"""

PDF_CSS = f"""@page {{
  size: A5;
  margin: 20mm 18mm 18mm 22mm;
  @top-center {{ content: "{BOOK_TITLE}"; font-family: {FONT_STACK}; font-size: 8.5pt; color: #999; }}
  @bottom-center {{ content: counter(page); font-family: {FONT_STACK}; font-size: 9pt; color: #777; }}
}}
@page cover {{
  size: A5;
  margin: 0;
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
@page frontmatter {{
  size: A5;
  margin: 24mm 18mm 20mm 22mm;
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
@page partopen {{
  size: A5;
  margin: 22mm 18mm 20mm 22mm;
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
@page toc {{
  size: A5;
  margin: 20mm 18mm 18mm 22mm;
  @top-center {{ content: none; }}
  @bottom-center {{ content: none; }}
}}
html {{ font-family: {FONT_STACK}; font-size: 10.5pt; line-height: 1.7; }}
body {{ margin: 0; }}
p {{ margin: 0; text-indent: 2em; text-align: justify; widows: 2; orphans: 2; }}
h1, h2, h3 {{ font-weight: normal; margin: 0; }}
.cover {{
  page: cover;
  position: relative;
  width: 148mm;
  height: 210mm;
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  break-after: page;
  color: #fff;
  text-align: center;
}}
.cover-text {{
  display: inline-block;
  margin-top: 24mm;
  padding: 5mm 9mm;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 2mm;
}}
.cover-title {{
  font-size: 27pt;
  font-weight: bold;
  letter-spacing: 0.08em;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.95), 0 0 28px rgba(0, 0, 0, 0.85);
}}
.cover-author {{
  margin-top: 5mm;
  font-size: 12pt;
  letter-spacing: 0.3em;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.95), 0 0 20px rgba(0, 0, 0, 0.8);
}}
.toc {{ page: toc; break-after: page; }}
.toc h1 {{ font-size: 18pt; font-weight: bold; text-align: center; margin-bottom: 10mm; }}
.toc ul {{ list-style: none; margin: 0; padding: 0; }}
.toc > ul > li {{ font-weight: bold; margin-top: 3mm; }}
.toc ul ul {{ padding-left: 9mm; margin-top: 1mm; }}
.toc ul ul ul {{ padding-left: 6mm; }}
.toc li li {{ font-weight: normal; }}
.toc li {{ margin: 1.2mm 0; font-size: 10pt; line-height: 1.45; }}
.toc a {{ color: inherit; text-decoration: none; }}
.toc a::after {{ content: leader('.') target-counter(attr(href), page); }}
.title-page {{ page: frontmatter; text-align: center; padding-top: 34mm; break-after: page; }}
.title-page .main {{ font-size: 26pt; font-weight: bold; letter-spacing: 0.08em; }}
.title-page .sub {{ font-size: 11.5pt; color: #555; margin-top: 9mm; }}
.title-page .author {{ font-size: 12pt; margin-top: 32mm; }}
.title-page .year {{ font-size: 10.5pt; color: #666; margin-top: 4mm; }}
.opener {{ page: partopen; text-align: center; padding-top: 12mm; break-after: page; }}
.opener img {{ display: block; margin: 0 auto 9mm; max-width: 100%; max-height: 112mm; }}
.opener .name {{ font-size: 19pt; font-weight: bold; margin-top: 6mm; }}
.opener .sub {{ font-size: 10.5pt; color: #555; margin-top: 4mm; }}
.part {{ font-size: 15pt; font-weight: bold; text-align: center; margin: 0 0 8mm; text-indent: 0; break-before: page; break-after: avoid; }}
.section {{ font-size: 15pt; font-weight: bold; text-align: center; margin: 0 0 8mm; text-indent: 0; break-before: page; break-after: avoid; }}
.chapter {{ font-size: 12.5pt; font-weight: bold; text-align: center; margin: 9mm 0 5mm; text-indent: 0; break-after: avoid; }}
"""

DARK_CSS = """
@page { background: #000; }
@page cover { background: #000; }
@page frontmatter { background: #000; }
@page partopen { background: #000; }
@page toc { background: #000; }
html, body { background: #000; color: #ddd; }
p { color: #ddd; }
h1, h2, h3 { color: #eee; }
.toc, .toc a { color: #ddd; }
.title-page .sub { color: #999; }
.title-page .year { color: #888; }
.opener .sub { color: #999; }
@top-center { color: #888; }
@bottom-center { color: #888; }
"""


def opener_html(doc_id: str, img_src: str, name: str, sub: str) -> str:
    sub_html = f'<div class="sub">{html.escape(sub)}</div>' if sub else ""
    return (
        f'<div class="opener" id="{doc_id}">'
        f'<img src="{img_src}" alt=""/>'
        f'<h1 class="name">{html.escape(name)}</h1>'
        f'{sub_html}'
        f"</div>"
    )


def title_html() -> str:
    return (
        '<div class="title-page" id="title">'
        f'<h1 class="main">{html.escape(BOOK_TITLE)}</h1>'
        f'<div class="sub">{html.escape(BOOK_SUBTITLE)}</div>'
        f'<div class="author">{html.escape(AUTHOR)}</div>'
        f'<div class="year">{html.escape(YEAR)}</div>'
        "</div>"
    )


def cover_html(img_src: str) -> str:
    return (
        f'<div class="cover" id="cover" style="background-image: url(\'{img_src}\')">'
        '<div class="cover-text">'
        f'<div class="cover-title">{html.escape(BOOK_TITLE)}</div>'
        f'<div class="cover-author">{html.escape(AUTHOR)}</div>'
        "</div></div>"
    )


def toc_html(book: dict) -> str:
    items = [
        ("part1", book["love_title"],
         [(f"{s.id}_head", s.title, []) for s in book["love_sections"]]),
        ("part2", book["long_title"],
         [(f"{s.id}_head", s.title, [(sub["id"], sub["title"], []) for sub in s.subs])
          for s in book["long_sections"]]),
    ]

    def render(items: list) -> str:
        out = ["<ul>"]
        for anchor, name, subs in items:
            out.append(f'<li><a href="#{html.escape(anchor)}">{html.escape(name)}</a>')
            if subs:
                out.append(render(subs))
            out.append("</li>")
        out.append("</ul>")
        return "\n".join(out)

    return '<nav class="toc" id="toc"><h1>目录</h1>' + render(items) + "</nav>"


def build_pdf(book: dict, with_toc: bool) -> Path:
    css = PDF_CSS + DARK_CSS if DARK else PDF_CSS
    chunks = [
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
        f"<style>{css}</style></head><body>",
        cover_html((PHOTOS / COVER_ALL).as_uri()),
        title_html(),
    ]
    if with_toc:
        chunks.append(toc_html(book))
    chunks.append(opener_html("part1", (PHOTOS / COVER_LOVE).as_uri(), book["love_title"], book["love_subtitle"]))
    for sec in book["love_sections"]:
        chunks.append(render_section_body(sec, chapter_tag="h2"))
    chunks.append(opener_html("part2", (PHOTOS / COVER_CONTROL).as_uri(), book["long_title"], book["long_subtitle"]))
    for sec in book["long_sections"]:
        chunks.append(render_section_body(sec))
    chunks.append("</body></html>")

    suffix = "with_toc" if with_toc else "no_toc"
    path = BUILD / f"book_{suffix}{SUFFIX}{DARK_SUFFIX}.html"
    path.write_text("\n".join(chunks), encoding="utf-8")
    name = f"在控制与自由之间{SUFFIX}{DARK_SUFFIX}.pdf" if with_toc else f"在控制与自由之间_无目录{SUFFIX}{DARK_SUFFIX}.pdf"
    out = OUT / name
    HTML(string=path.read_text(encoding="utf-8"), base_url=str(ROOT)).write_pdf(out)
    return out


def xhtml_doc(title: str, body: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="zh-CN" lang="zh-CN">'
        "<head><meta charset=\"utf-8\"/>"
        f"<title>{html.escape(title)}</title>"
        '<link rel="stylesheet" type="text/css" href="../style.css"/></head>'
        f"<body>{body}</body></html>\n"
    )


def build_epub(book: dict) -> Path:
    epub = OUT / f"在控制与自由之间{SUFFIX}.epub"
    if epub.exists():
        epub.unlink()
    oeb = BUILD / "epub" / "OEBPS"
    if (BUILD / "epub").exists():
        shutil.rmtree(BUILD / "epub")
    (oeb / "text").mkdir(parents=True)
    (oeb / "images").mkdir(parents=True)
    for name in (COVER_ALL, COVER_LOVE, COVER_CONTROL):
        shutil.copy2(PHOTOS / name, oeb / "images" / name)
    (oeb / "style.css").write_text(EPUB_CSS, encoding="utf-8")

    docs: list[tuple[str, str, str]] = []

    def add(doc_id: str, title: str, body: str) -> None:
        docs.append((doc_id, title, body))
        (oeb / "text" / f"{doc_id}.xhtml").write_text(xhtml_doc(title, body), encoding="utf-8")

    add("cover", "封面", f'<div class="cover-img"><img src="../images/{COVER_ALL}" alt=""/></div>')
    add("title", BOOK_TITLE, title_html())
    add("part1", book["love_title"],
        opener_html("part1", f"../images/{COVER_LOVE}", book["love_title"], book["love_subtitle"]))
    add("part2", book["long_title"],
        opener_html("part2", f"../images/{COVER_CONTROL}", book["long_title"], book["long_subtitle"]))

    nav_entries: list[dict] = []

    love_nav = []
    for sec in book["love_sections"]:
        add(sec.id, sec.title, f'<h2 class="{sec.heading_class or "section"}">{html.escape(sec.heading or sec.title)}</h2>\n'
            + render_section_body(Section(sec.id, sec.title, None, None, sec.blocks[1:], [])))
        love_nav.append({"id": sec.id, "title": sec.title, "subs": []})
    nav_entries.append({"id": "part1", "title": book["love_title"], "subs": love_nav})

    long_nav = []
    for sec in book["long_sections"]:
        body = render_section_body(sec)
        add(sec.id, sec.title, body)
        long_nav.append({"id": sec.id, "title": sec.title,
                         "subs": [{"id": s["id"], "title": s["title"]} for s in sec.subs]})
    nav_entries.append({"id": "part2", "title": book["long_title"], "subs": long_nav})

    def nav_ol(items: list[dict], level: int = 0) -> str:
        out = ["<ol>"]
        for it in items:
            out.append(f'<li><a href="text/{it["id"]}.xhtml">{html.escape(it["title"])}</a>')
            if it.get("subs"):
                out.append(nav_ol(it["subs"], level + 1))
            out.append("</li>")
        out.append("</ol>")
        return "\n".join(out)

    nav_body = (
        '<nav epub:type="toc" id="toc"><h1>目录</h1>'
        + nav_ol([
            {"id": "title", "title": BOOK_TITLE, "subs": []},
            *nav_entries,
        ])
        + "</nav>"
    )
    (oeb / "nav.xhtml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
        'xml:lang="zh-CN" lang="zh-CN">'
        '<head><meta charset="utf-8"/><title>目录</title></head>'
        f"<body>{nav_body}</body></html>\n",
        encoding="utf-8",
    )

    manifest = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="cover_img" href="images/cover_overall_contrast.png" media-type="image/png" properties="cover-image"/>',
        '<item id="cover_love" href="images/cover_love_mirror.png" media-type="image/png"/>',
        '<item id="cover_control" href="images/cover_control_room.png" media-type="image/png"/>',
    ]
    for doc_id, _, _ in docs:
        manifest.append(f'<item id="{doc_id}" href="text/{doc_id}.xhtml" media-type="application/xhtml+xml"/>')
    spine = "\n".join(f'<itemref idref="{doc_id}"/>' for doc_id, _, _ in docs)

    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="zh-CN">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="bookid">urn:uuid:zai-kongzhi-yu-ziyou-zhijian-{YEAR}</dc:identifier>'
        f'<dc:title>{html.escape(BOOK_TITLE)}</dc:title>'
        f'<dc:creator>{html.escape(AUTHOR)}</dc:creator>'
        f'<dc:date>{YEAR}</dc:date>'
        '<dc:language>zh-CN</dc:language>'
        '<meta name="cover" content="cover_img"/>'
        '</metadata>'
        f'<manifest>{"".join(manifest)}</manifest>'
        f'<spine>{spine}</spine>'
        "</package>\n"
    )
    (oeb / "content.opf").write_text(opf, encoding="utf-8")
    (BUILD / "epub" / "META-INF").mkdir(parents=True, exist_ok=True)
    (BUILD / "epub" / "META-INF" / "container.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>'
        "</container>\n",
        encoding="utf-8",
    )

    with zipfile.ZipFile(epub, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for f in sorted((BUILD / "epub").rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(BUILD / "epub").as_posix(), compress_type=zipfile.ZIP_DEFLATED)
    return epub


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    book = collect()
    pdf_toc = build_pdf(book, with_toc=True)
    pdf_plain = build_pdf(book, with_toc=False)
    print(f"PDF (TOC)   : {pdf_toc}")
    print(f"PDF (no TOC): {pdf_plain}")
    if DARK:
        print("EPUB        : skipped (DARK=1 builds PDFs only)")
    else:
        epub = build_epub(book)
        print(f"EPUB        : {epub}")
    print(f"sections: short={len(book['love_sections'])}, long={len(book['long_sections'])}")


if __name__ == "__main__":
    main()
