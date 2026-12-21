# 在控制与自由之间

《在控制与自由之间——关于身体、关系、死亡与自我意识的思考记录》，白雨 著。

本仓库包含书稿源文件（Markdown）和两个构建脚本：

- `build_book.py`：把书稿打包成 **EPUB + PDF**（需要 WeasyPrint）
- `build_web.py`：把书稿生成**分章静态网站**（只用 Python 标准库）

---

## 目录结构

```
control_and_freedom/
├── build_book.py      # 脚本 1：生成 EPUB / PDF
├── build_web.py       # 脚本 2：生成静态网站
├── README.md
├── LICENSE            # Apache License 2.0
├── .gitignore
│
├── src/                       # 书稿源文件（Markdown，UTF-8）
│   ├── long/                  # 长篇
│   │   ├── start.md           # 第 1 行=书名，第 2 行=副标题，第 3 行起是「序言」
│   │   ├── 1.md … 6.md        # 第一部分 ~ 第六部分（章标题形如「一、xxx」）
│   │   └── end.md             # 尾声
│   └── short/
│       └── rewrite.md         # 第 1 行=「标题：副标题」，第 2 行起是各章（一、二、…）
│
├── photos/                    # 封面图（PNG，需自备，build_book.py 必需）
│   ├── cover_overall_contrast.png   # 总封面
│   ├── cover_love_mirror.png        # 短篇卷首图
│   └── cover_control_room.png       # 长篇卷首图
│
├── html/                      # 已生成的静态网站成品（82 个文件，可直接打开/部署）
│   ├── index.html             # 首页
│   ├── s01.html … s08.html    # 短篇各章（8 章）
│   ├── l00.html               # 长篇序言
│   ├── l101.html … l610.html  # 长篇各章（69 章）
│   ├── lend.html              # 长篇尾声
│   ├── style.css / nav.js     # 样式与侧栏/主题脚本
│
├── build/                     # 构建中间 HTML（自动生成，已忽略）
├── output/                    # PDF / EPUB 输出（自动生成，已忽略）
├── output_html/               # build_web.py 的输出目录（自动生成，已忽略）
│
└── 在控制与自由之间_chatgpt_v13.pdf   # 用某个源目录构建出的 PDF 示例
```

### 章节页命名规律（`html/` 与 `output_html/` 通用）

| 文件 | 含义 |
| --- | --- |
| `index.html` | 首页 |
| `s01.html` … `s08.html` | 短篇第 1 ~ 8 章 |
| `l00.html` | 长篇序言 |
| `l{部分}{章:02d}.html` | 长篇章节，如 `l101` = 第 1 部分第 1 章、`l610` = 第 6 部分第 10 章 |
| `lend.html` | 长篇尾声 |

### 输出后缀规则（重要）

两个脚本都用环境变量 `BOOK_SRC_ROOT` 指向源目录，输出文件名会带上**源目录名**做后缀，方便多版本共存：

- `BOOK_SRC_ROOT=src` → 后缀是 `_src` → `output_html/_src/`、`在控制与自由之间_src.pdf`
- 若 `BOOK_SRC_ROOT` 指向的目录就是仓库根目录本身 → 后缀为空
- 根目录那个 `在控制与自由之间_chatgpt_v13.pdf`，就是 `BOOK_SRC_ROOT=chatgpt_v13` 构建出来的

---

## 环境准备

需要 **Python 3.9+**。

```bash
python3 -m venv .venv
.venv/bin/pip install weasyprint
```

- `build_web.py` 只用标准库，**不需要装任何依赖**。
- `build_book.py` 依赖 [WeasyPrint](https://weasyprint.org)，它还需要系统的 Pango：

```bash
# macOS
brew install pango
# Debian / Ubuntu
sudo apt install libpango-1.0-0 libpangocairo-1.0-0
```

- `build_book.py` 还要求 `photos/` 下存在那三个封面 PNG，否则会报文件不存在。

---

## 环境变量怎么传

下面以 bash / zsh（macOS 默认）为例。

```bash
# 写法 1：命令前缀，只对这一条命令生效（推荐）
BOOK_SRC_ROOT=src .venv/bin/python build_web.py

# 写法 2：先 export，对当前 shell 里后续所有命令生效
export BOOK_SRC_ROOT=src
export WEB_GITHUB_URL=https://github.com/james4ever0/control_and_freedom
.venv/bin/python build_web.py
unset BOOK_SRC_ROOT WEB_GITHUB_URL     # 用完清除

# 写法 3：PowerShell（Windows）
$env:BOOK_SRC_ROOT = "src"
.venv\Scripts\python.exe build_web.py
```

多个变量就连续写：`VAR1=a VAR2=b .venv/bin/python build_web.py`。

---

## build_web.py —— 生成静态网站

### 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `BOOK_SRC_ROOT` | **是** | 源目录，里面必须有 `long/` 和 `short/`；本仓库填 `src`。不设会直接 assert 报错 |
| `WEB_PDF_URL` | 否 | 顶栏「⬇ PDF 下载」图标的链接。不设则自动找 `output/` 里对应的 PDF，用相对路径；找不到就是 `#` |
| `WEB_GITHUB_URL` | 否 | 顶栏 GitHub 图标的链接，默认 `#` |

脚本启动时会检查 `short/rewrite.md`、`long/start.md`、`long/end.md`、`long/1.md` … `long/6.md` 是否齐全，缺一个就报错退出。

### 用法

```bash
BOOK_SRC_ROOT=src \
WEB_PDF_URL=https://github.com/james4ever0/control_and_freedom/releases \
WEB_GITHUB_URL=https://github.com/james4ever0/control_and_freedom \
.venv/bin/python build_web.py
```

输出到 `output_html/_src/`（80 个 HTML 页面 + `style.css` + `nav.js`）。本地预览：

```bash
python3 -m http.server -d output_html/_src 8000
# 打开 http://localhost:8000
```

仓库里的 `html/` 就是这样构建出来的成品，要把最新结果同步过去：

```bash
cp -R output_html/_src/. html/
```

网站特性：响应式（桌面侧栏 / 移动抽屉）、明暗色自动跟随系统 + 手动切换、上一章/下一章导航，主题和侧栏状态存 localStorage。

---

## build_book.py —— 生成 EPUB + PDF

### 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `BOOK_SRC_ROOT` | 本仓库**必填 `src`** | 源目录。默认值是脚本所在目录（即找根目录下的 `long/`、`short/`），本仓库结构下不设会报 `FileNotFoundError` |
| `DARK` | 否 | `DARK=1` 生成黑底白字 PDF，文件名加 `_dark` 后缀，且**跳过 EPUB**。接受 `1/true/yes` 等，`0/false/no/空` 视为关 |

### 用法

```bash
# 正常构建：带目录 PDF + 无目录 PDF + EPUB
BOOK_SRC_ROOT=src .venv/bin/python build_book.py

# 暗色 PDF（只出 PDF，不出 EPUB）
DARK=1 BOOK_SRC_ROOT=src .venv/bin/python build_book.py
```

输出：

| 文件 | 说明 |
| --- | --- |
| `output/在控制与自由之间_src.pdf` | A5 开本、带目录页、页眉页码 |
| `output/在控制与自由之间_src_无目录.pdf` | 同上但没有目录页 |
| `output/在控制与自由之间_src.epub` | EPUB 3（`DARK=1` 时不生成） |
| `output/在控制与自由之间_src_dark.pdf` | 仅 `DARK=1` 时生成 |
| `build/book_with_toc_src.html` 等 | 中间 HTML，可用来排查排版问题 |

---

## 常见问题

| 现象 | 原因 / 解决 |
| --- | --- |
| `FileNotFoundError: .../long/start.md` | `BOOK_SRC_ROOT` 没设或设错，本仓库要设成 `src` |
| `AssertionError: Please set BOOK_SRC_ROOT` | `build_web.py` 必须显式设置该变量 |
| `ModuleNotFoundError: No module named 'weasyprint'` | 没用虚拟环境里的 Python，改用 `.venv/bin/python` |
| WeasyPrint 报找不到 pango | `brew install pango`（或 apt 安装对应包），装完重开终端 |
| `EPUB : skipped (DARK=1 builds PDFs only)` | 正常，`DARK=1` 只出 PDF |
| 找不到封面 PNG | 补齐 `photos/` 下三个 PNG |

---

## License

代码与书稿均按 [Apache License 2.0](LICENSE) 授权，版权 © 2026 白雨。
