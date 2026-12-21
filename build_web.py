#!/usr/bin/env python3
"""Build a responsive, chapter-wise static website from <BOOK_SRC_ROOT> markdown.

Standalone: does NOT import build_book.py. Reads <BOOK_SRC_ROOT>/ (read-only source),
writes one HTML file per chapter plus index.html, style.css, nav.js into
output_html/<suffix>/. No cover images. Light/dark auto-adapts
(prefers-color-scheme) with a manual toggle; sidebar collapses on desktop and
becomes an off-canvas drawer on mobile.

Env:
  BOOK_SRC_ROOT   (required) source book dir containing long/ and short/
  WEB_PDF_URL     optional absolute/relative URL for the PDF download icon
  WEB_GITHUB_URL  optional URL for the GitHub icon

Run with: BOOK_SRC_ROOT=chatgpt_v13 .venv/bin/python build_web.py
"""

from __future__ import annotations

import html
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
assert os.environ.get("BOOK_SRC_ROOT"), "Please set BOOK_SRC_ROOT"
SRC = Path(os.environ["BOOK_SRC_ROOT"]).resolve()
assert SRC.is_dir(), f"BOOK_SRC_ROOT is not a directory: {SRC}"
_REQUIRED = ["short/rewrite.md", "long/start.md", "long/end.md"] + [f"long/{i}.md" for i in range(1, 7)]
for _rel in _REQUIRED:
    assert (SRC / _rel).is_file(), f"missing source file: {SRC / _rel}"

SUFFIX = "" if SRC == ROOT else "_" + SRC.name
OUT = ROOT / "output_html" / SUFFIX

BOOK_TITLE = "在控制与自由之间"
AUTHOR = "白雨"
YEAR = "2026"

HEAD_PATTERNS = [
    ("section", re.compile(r"^(序言|尾声|后记)")),
    ("part", re.compile(r"^第[一二三四五六七八九十]+部分")),
    ("chapter", re.compile(r"^[一二三四五六七八九十]+、")),
]
NUMBER_PREFIX = re.compile(r"^(?:第[一二三四五六七八九十]+部分[：:]?\s*|[一二三四五六七八九十]+、\s*)")


def load_lines(p: Path) -> list[str]:
    return [line.rstrip() for line in p.read_text(encoding="utf-8").splitlines()]


def clean(text: str) -> str:
    return NUMBER_PREFIX.sub("", text).strip()


def parse_blocks(lines: list[str]):
    out = []
    buf = []

    def flush():
        if buf:
            t = "".join(buf).strip()
            if t:
                out.append(("paragraph", t))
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
            out.append((kind, clean(s)))
        else:
            buf.append(s)
    flush()
    return out


def paragraphs_html(blocks) -> str:
    return "\n".join(f"<p>{html.escape(t)}</p>" for k, t in blocks if k == "paragraph")


class Page:
    def __init__(self, pid: str, story: str, part: str | None, title: str, kicker: str, body: str):
        self.id = pid
        self.story = story
        self.part = part
        self.title = title
        self.kicker = kicker
        self.body = body


def collect() -> tuple[list[Page], str, str]:
    pages: list[Page] = []

    # ---- short story ----
    love = load_lines(SRC / "short" / "rewrite.md")
    love_title = love[0].split("：", 1)[0]
    blocks = parse_blocks(love[1:])
    n = 0
    i = 0
    while i < len(blocks):
        kind, text = blocks[i]
        if kind == "chapter":
            n += 1
            j = i + 1
            paras = []
            while j < len(blocks) and blocks[j][0] == "paragraph":
                paras.append(blocks[j])
                j += 1
            pages.append(Page(f"s{n:02d}", "short", None, text, "短篇", paragraphs_html(paras)))
            i = j
        else:
            i += 1

    # ---- long story ----
    start = load_lines(SRC / "long" / "start.md")
    long_title = start[0]
    blocks = parse_blocks(start[2:])
    title = "序言"
    paras = []
    for kind, text in blocks:
        if kind == "section":
            title = text
        else:
            paras.append((kind, text))
    pages.append(Page("l00", "long", None, title, "长篇", paragraphs_html(paras)))

    for part_no in range(1, 7):
        lines = load_lines(SRC / "long" / f"{part_no}.md")
        part_title = lines[0]
        blocks = parse_blocks(lines[1:])
        n = 0
        i = 0
        while i < len(blocks):
            kind, text = blocks[i]
            if kind == "chapter":
                n += 1
                j = i + 1
                paras = []
                while j < len(blocks) and blocks[j][0] == "paragraph":
                    paras.append(blocks[j])
                    j += 1
                pid = f"l{part_no}{n:02d}"
                pages.append(Page(pid, "long", part_title, text, f"长篇 · {part_title}",
                                  paragraphs_html(paras)))
                i = j
            else:
                i += 1

    end = load_lines(SRC / "long" / "end.md")
    blocks = parse_blocks(end[1:])
    pages.append(Page("lend", "long", None, "尾声", "长篇", paragraphs_html(blocks)))

    return pages, love_title, long_title


def build_nav(pages: list[Page], current: str) -> str:
    def link(p: Page) -> str:
        cls = ' class="active"' if p.id == current else ""
        return f'<a href="{p.id}.html"{cls}>{html.escape(p.title)}</a>'

    out = ['<div class="nav-book">', f'<a class="nav-book-title" href="index.html">{html.escape(BOOK_TITLE)}</a>']

    out.append('<div class="nav-group"><div class="nav-group-title">短篇</div><ul>')
    for p in pages:
        if p.story == "short":
            out.append(f"<li>{link(p)}</li>")
    out.append("</ul></div>")

    out.append('<div class="nav-group"><div class="nav-group-title">长篇</div>')
    l00 = next(p for p in pages if p.id == "l00")
    out.append(f"<ul><li>{link(l00)}</li></ul>")
    seen_parts = []
    for p in pages:
        if p.story == "long" and p.part and p.part not in seen_parts:
            seen_parts.append(p.part)
    for part in seen_parts:
        out.append(f'<div class="nav-part-group"><div class="nav-part">{html.escape(part)}</div><ul class="nav-sub">')
        for p in pages:
            if p.story == "long" and p.part == part:
                out.append(f"<li>{link(p)}</li>")
        out.append("</ul></div>")
    ep = next(p for p in pages if p.id == "lend")
    out.append(f"<ul><li>{link(ep)}</li></ul>")
    out.append("</div></div>")
    return "\n".join(out)


_GITHUB_SVG = (
    '<svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true">'
    '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
    "0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 "
    "1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 "
    "0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 "
    "2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 "
    "0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z\"/></svg>"
)

TOPBAR = """<header class="topbar">
  <div class="tb-left">
    <button class="icon-btn" id="menuBtn" aria-label="显示/隐藏侧栏" title="侧栏">☰</button>
    <a class="icon-btn desktop-only" href="index.html" aria-label="首页" title="首页">⌂</a>
  </div>
  <span class="site-title">{book}</span>
  <div class="tb-right">
    <a class="icon-btn desktop-only" href="{pdf}" aria-label="PDF 下载" title="PDF 下载">⬇</a>
    <a class="icon-btn desktop-only" href="{gh}" aria-label="GitHub" title="GitHub">{gh_svg}</a>
    <button class="icon-btn desktop-only" id="themeBtn" aria-label="切换主题" title="主题">◐</button>
    <div class="more-wrap mobile-only">
      <button class="icon-btn" id="moreBtn" aria-label="更多" title="更多">⋮</button>
      <div class="more-menu" id="moreMenu" hidden>
        <a href="index.html">⌂ 首页</a>
        <a href="{pdf}">⬇ PDF 下载</a>
        <a href="{gh}">{gh_svg_small} GitHub</a>
        <button type="button" id="themeBtnM">◐ 切换主题</button>
      </div>
    </div>
  </div>
</header>"""

PAGE_TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {book}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
{topbar}
<div class="overlay" id="overlay"></div>
<nav class="sidebar" id="sidebar">
{nav}
</nav>
<main class="content">
  <article class="page">
    <p class="kicker">{kicker}</p>
    <h1 class="page-title">{title}</h1>
{body}
  </article>
  <nav class="prevnext">
    {prevnext}
  </nav>
</main>
<script src="nav.js"></script>
</body>
</html>
"""

INDEX_TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{book}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
{topbar}
<div class="overlay" id="overlay"></div>
<nav class="sidebar" id="sidebar">
{nav}
</nav>
<main class="content">
  <article class="page hero">
    <h1 class="page-title">{book}</h1>
    <p class="lede">关于身体、关系、死亡与自我意识的思考记录。</p>
    <p class="lede">{author} 著</p>
    <a class="btn-primary" href="{first}">开始阅读</a>
  </article>
</main>
<script src="nav.js"></script>
</body>
</html>
"""

CSS = """
:root{
  --bg:#ffffff; --fg:#1c1c1c; --muted:#6b6b6b; --border:#e2e2e2;
  --sidebar:#f7f7f5; --accent:#9a3b3b; --code:#f2f2f0;
}
:root[data-theme="dark"]{
  --bg:#121212; --fg:#e6e6e6; --muted:#9a9a9a; --border:#2c2c2c;
  --sidebar:#181818; --accent:#d98b8b; --code:#1e1e1e;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme]){
    --bg:#121212; --fg:#e6e6e6; --muted:#9a9a9a; --border:#2c2c2c;
    --sidebar:#181818; --accent:#d98b8b; --code:#1e1e1e;
  }
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  background:var(--bg); color:var(--fg);
  font-family:"Noto Serif CJK SC","Source Han Serif SC","Songti SC",serif;
  line-height:1.85; font-size:16px;
}
.topbar{
  position:sticky; top:0; z-index:30; display:flex; align-items:center; gap:8px;
  height:48px; padding:0 12px; background:var(--bg); border-bottom:1px solid var(--border);
}
.tb-left,.tb-right{display:flex;align-items:center;gap:8px}
.tb-right{margin-left:auto}
.site-title{font-weight:700; letter-spacing:.05em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis}
.icon-btn{
  display:inline-flex; align-items:center; justify-content:center;
  background:none; border:1px solid var(--border); color:var(--fg); border-radius:6px;
  width:34px; height:34px; font-size:16px; cursor:pointer; line-height:1;
  text-decoration:none; padding:0;
}
.icon-btn:hover{border-color:var(--accent); color:var(--accent)}
.mobile-only{display:none}
.more-wrap{position:relative}
.more-menu{
  position:absolute; right:0; top:42px; min-width:170px; z-index:40;
  background:var(--bg); border:1px solid var(--border); border-radius:8px;
  box-shadow:0 4px 16px rgba(0,0,0,.15); padding:6px;
  display:flex; flex-direction:column;
}
.more-menu[hidden]{display:none}
.more-menu a,.more-menu button{
  display:flex; align-items:center; gap:8px; padding:8px 10px;
  border:none; background:none; color:var(--fg); text-decoration:none;
  font-size:14px; border-radius:6px; cursor:pointer; text-align:left; width:100%;
  font-family:inherit;
}
.more-menu a:hover,.more-menu button:hover{background:var(--code); color:var(--accent)}
.overlay{display:none}
.sidebar{
  position:fixed; top:0; left:0; bottom:0; width:280px; z-index:20;
  background:var(--sidebar); border-right:1px solid var(--border);
  overflow-y:auto; padding:16px 12px 40px; transition:transform .2s ease;
}
.nav-book-title{display:block;font-weight:700; font-size:18px; margin:4px 8px 16px; color:var(--fg); text-decoration:none}
.nav-group{margin-bottom:18px}
.nav-group-title{font-size:12px; color:var(--muted); letter-spacing:.1em; margin:0 8px 6px}
.nav-part{font-size:13px; font-weight:700; margin:10px 8px 4px; color:var(--muted)}
.nav-sub{padding-left:16px; border-left:1px solid var(--border); margin-left:14px}
.sidebar ul{list-style:none; margin:0; padding:0}
.sidebar li{margin:0}
.sidebar a{
  display:block; padding:5px 10px; border-radius:6px; text-decoration:none;
  color:var(--fg); font-size:14px;
}
.sidebar a:hover{background:var(--code); color:var(--accent)}
.sidebar a.active{background:var(--accent); color:#fff}
.content{max-width:760px; margin:0 auto; padding:32px 20px 60px}
@media (min-width:900px){
  .content{margin-left:300px; margin-right:auto; max-width:720px}
  body.nav-collapsed .sidebar{display:none}
  body.nav-collapsed .content{margin-left:auto; margin-right:auto}
}
.kicker{margin:0 0 6px; text-align:center; color:var(--muted); font-size:13px; letter-spacing:.08em}
.page-title{font-size:24px; margin:0 0 24px; line-height:1.4; text-align:center}
.page p{margin:0 0 14px; text-indent:2em; text-align:justify}
.lede{color:var(--muted)}
.hero .lede{text-align:center; text-indent:0; margin:0 auto}
.hero{text-align:center; padding:72px 20px 40px}
.hero .page-title{margin-bottom:12px}
.hero-author{margin-top:10px; color:var(--muted); letter-spacing:.2em; font-size:15px}
.hero-hint{margin-top:18px; color:var(--muted); font-size:13px}
.btn-primary{
  display:inline-block; margin-top:28px; padding:12px 32px;
  background:var(--accent); color:#fff; border-radius:999px;
  text-decoration:none; font-size:16px; letter-spacing:.05em;
}
.btn-primary:hover{opacity:.88}
.prevnext{display:flex; justify-content:space-between; gap:12px; margin:40px 0 20px}
.prevnext a{
  flex:1; text-align:center; padding:10px; border:1px solid var(--border);
  border-radius:8px; text-decoration:none; color:var(--fg); font-size:14px;
}
.prevnext a:hover{border-color:var(--accent); color:var(--accent)}
.pagefoot{margin-top:48px; padding-top:16px; border-top:1px solid var(--border);
  color:var(--muted); font-size:12px; text-align:center}
.toc-group{margin:28px 0}
.toc-group h2{font-size:17px; margin:0 0 10px}
.toc-list{list-style:none; margin:0; padding:0; columns:2; column-gap:24px}
.toc-list li{margin:0 0 6px; break-inside:avoid}
.toc-list a{color:var(--fg); text-decoration:none; font-size:14px}
.toc-list a:hover{color:var(--accent)}
@media (max-width:899px){
  .desktop-only{display:none}
  .mobile-only{display:block}
  .sidebar{transform:translateX(-100%); box-shadow:2px 0 12px rgba(0,0,0,.2)}
  body.nav-open .sidebar{transform:translateX(0)}
  body.nav-open .overlay{display:block; position:fixed; inset:0; background:rgba(0,0,0,.4); z-index:15}
  .content{margin:0 auto}
  .toc-list{columns:1}
  .site-title{font-size:14px}
}
"""

JS = """
(function(){
  var root=document.documentElement;
  var saved=localStorage.getItem('theme');
  if(saved){root.setAttribute('data-theme',saved);}
  if(localStorage.getItem('navCollapsed')==='1'){
    document.body.classList.add('nav-collapsed');
  }
  function toggleTheme(){
    var cur=root.getAttribute('data-theme');
    var auto=!cur||(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
    var next=cur?(cur==='dark'?'light':'dark'):(auto==='dark'?'light':'dark');
    root.setAttribute('data-theme',next);
    localStorage.setItem('theme',next);
  }
  var t=document.getElementById('themeBtn');
  if(t)t.addEventListener('click',toggleTheme);
  var tm=document.getElementById('themeBtnM');
  if(tm)tm.addEventListener('click',toggleTheme);
  var mb=document.getElementById('moreBtn'),mm=document.getElementById('moreMenu');
  if(mb&&mm){
    mb.addEventListener('click',function(e){e.stopPropagation(); mm.hidden=!mm.hidden;});
    mm.addEventListener('click',function(e){e.stopPropagation();});
    document.addEventListener('click',function(){mm.hidden=true;});
  }
  var m=document.getElementById('menuBtn'),o=document.getElementById('overlay'),s=document.getElementById('sidebar');
  function closeNav(){document.body.classList.remove('nav-open');}
  if(m)m.addEventListener('click',function(){
    if(window.matchMedia('(min-width:900px)').matches){
      var collapsed=document.body.classList.toggle('nav-collapsed');
      localStorage.setItem('navCollapsed', collapsed?'1':'0');
    }else{
      document.body.classList.toggle('nav-open');
    }
  });
  if(o)o.addEventListener('click',closeNav);
  if(s)s.addEventListener('click',function(e){if(e.target.tagName==='A')closeNav();});
})();
"""


def _pdf_href() -> str:
    url = os.environ.get("WEB_PDF_URL")
    if url:
        return url
    cand = ROOT / "output" / f"在控制与自由之间{SUFFIX}.pdf"
    if cand.exists():
        return os.path.relpath(cand, OUT).replace(os.sep, "/")
    return "#"


def _gh_href() -> str:
    return os.environ.get("WEB_GITHUB_URL", "#")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pages, love_title, long_title = collect()

    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "nav.js").write_text(JS, encoding="utf-8")

    topbar = TOPBAR.format(book=html.escape(BOOK_TITLE), pdf=_pdf_href(), gh=_gh_href(),
                           gh_svg=_GITHUB_SVG, gh_svg_small=_GITHUB_SVG)

    order = [p.id for p in pages]
    for idx, p in enumerate(pages):
        nav = build_nav(pages, p.id)
        prev = f'<a href="{order[idx-1]}.html">← 上一章</a>' if idx > 0 else "<span></span>"
        nxt = f'<a href="{order[idx+1]}.html">下一章 →</a>' if idx < len(order) - 1 else "<span></span>"
        html_out = PAGE_TMPL.format(
            title=html.escape(p.title), book=html.escape(BOOK_TITLE),
            topbar=topbar, nav=nav, kicker=html.escape(p.kicker), body=p.body,
            prevnext=prev + nxt,
        )
        (OUT / f"{p.id}.html").write_text(html_out, encoding="utf-8")

    nav = build_nav(pages, "")
    index = INDEX_TMPL.format(
        book=html.escape(BOOK_TITLE), topbar=topbar, nav=nav,
        first=f"{order[0]}.html", author=html.escape(AUTHOR),
    )
    (OUT / "index.html").write_text(index, encoding="utf-8")

    print(f"pages: {len(pages)} + index -> {OUT}")


if __name__ == "__main__":
    main()
