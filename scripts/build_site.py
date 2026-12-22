"""Static blog & course generator for naeim-tech.ir (DevOps & Infrastructure Journey).

Reads Markdown courses from docs/ and labs/ and builds a clean Persian RTL static
website directly into the repository root for GitHub Pages (with .nojekyll & CNAME).

Usage:
    python scripts/build_site.py            # build static site
    python scripts/build_site.py --serve    # build and preview on http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import html
import http.server
import math
import re
import shutil
import socketserver
from pathlib import Path
from typing import Any

import markdown

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
LABS = ROOT / "labs"
ASSETS_OUT = ROOT / "assets"
COURSES_OUT = ROOT / "courses"

SITE_NAME = "نعیم تک | Naeim Tech"
SITE_DOMAIN = "naeim-tech.ir"
SITE_TAGLINE = "یادداشت‌ها، دوره‌های منظم و لابراتوارهای عملی شبکه، لینوکس و DevOps"

COURSES = [
    {
        "slug": "network-plus",
        "dir": DOCS / "01-network-plus",
        "title": "دوره‌ی جامع CompTIA Network+ (N10-009)",
        "short": "Network+ (N10-009)",
        "badge": "دوره‌ی ۱ • فعال",
        "status": "active",
        "desc": "از تعریف شبکه و سابنتینگ تا VLAN، مسیریابی، IPv6، امنیت، مانیتورینگ و عیب‌یابی — بر پایه‌ی جزوات دست‌نویس، سرفصل‌های رسمی CompTIA N10-009 و سناریوی یکپارچه‌ی شرکت NovaTech.",
    },
    {
        "slug": "linux",
        "dir": DOCS / "02-linux",
        "title": "دوره‌ی مدیریت سیستم لینوکس (LPIC-1 & Admin)",
        "short": "Linux & LPIC-1",
        "badge": "دوره‌ی ۲ • به‌زودی",
        "status": "soon",
        "desc": "راه‌اندازی سرورهای لینوکسی شرکت NovaTech، مدیریت سرویس‌ها، systemd، فایروال، اسکریپت‌نویسی Bash و امن‌سازی.",
    },
    {
        "slug": "devops",
        "dir": DOCS / "03-devops",
        "title": "دوره‌ی مهندسی DevOps و زیرساخت",
        "short": "DevOps & CI/CD",
        "badge": "دوره‌ی ۳ • به‌زودی",
        "status": "soon",
        "desc": "کانتینرسازی با Docker، خودکارسازی با Ansible و Terraform، پایپ‌لاین CI/CD و مانیتورینگ زیرساخت NovaTech.",
    },
]

CSS_CONTENT = r"""/* Naeim Tech — Persian RTL Technical Blog & Course Platform */
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-2: #f1f5f9;
  --fg: #0f172a;
  --fg-muted: #475569;
  --border: #e2e8f0;
  --accent: #0284c7;
  --accent-hover: #0369a1;
  --accent-soft: #e0f2fe;
  --success: #059669;
  --success-soft: #d1fae5;
  --warn: #d97706;
  --warn-soft: #fef3c7;
  --code-bg: #0f172a;
  --code-fg: #e2e8f0;
  --inline-code-bg: #e2e8f0;
  --inline-code-fg: #0f172a;
  --shadow: 0 1px 3px rgba(15, 23, 42, .06), 0 4px 12px rgba(15, 23, 42, .04);
  --radius: 12px;
  --nav-w: 290px;
}

[data-theme="dark"] {
  --bg: #0b1120;
  --surface: #111827;
  --surface-2: #1e293b;
  --fg: #f1f5f9;
  --fg-muted: #94a3b8;
  --border: #1e293b;
  --accent: #38bdf8;
  --accent-hover: #7dd3fc;
  --accent-soft: rgba(56, 189, 248, .12);
  --success: #34d399;
  --success-soft: rgba(52, 211, 153, .12);
  --warn: #fbbf24;
  --warn-soft: rgba(251, 191, 36, .12);
  --code-bg: #020617;
  --code-fg: #e2e8f0;
  --inline-code-bg: #1e293b;
  --inline-code-fg: #7dd3fc;
  --shadow: 0 1px 3px rgba(0, 0, 0, .35), 0 4px 14px rgba(0, 0, 0, .25);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: 'Vazirmatn', Tahoma, 'Segoe UI', sans-serif;
  background: var(--bg);
  color: var(--fg);
  line-height: 1.95;
  font-size: 16px;
}

/* Header */
.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: color-mix(in srgb, var(--surface) 88%, transparent);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 1320px;
  margin: 0 auto;
  padding: .75rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
.brand {
  display: flex;
  align-items: center;
  gap: .65rem;
  text-decoration: none;
  color: var(--fg);
  font-weight: 800;
  font-size: 1.05rem;
}
.brand-logo {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: linear-gradient(135deg, #0284c7, #06b6d4);
  color: #fff;
  display: grid;
  place-items: center;
  font-family: 'JetBrains Mono', monospace;
  font-size: .9rem;
  font-weight: 700;
}
.top-links {
  display: flex;
  align-items: center;
  gap: .4rem;
  flex-wrap: wrap;
}
.top-links a, .theme-btn, .menu-btn {
  text-decoration: none;
  color: var(--fg-muted);
  padding: .35rem .7rem;
  border-radius: 8px;
  font-size: .9rem;
  font-weight: 500;
  border: 1px solid transparent;
  background: transparent;
  cursor: pointer;
  font-family: inherit;
}
.top-links a:hover, .top-links a.active, .theme-btn:hover, .menu-btn:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.menu-btn { display: none; }

/* Landing / Home */
.container {
  max-width: 1120px;
  margin: 0 auto;
  padding: 2rem 1.25rem 4rem;
}
.hero {
  background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 12%, var(--surface)), var(--surface));
  border: 1px solid var(--border);
  border-radius: 18px;
  padding: 2.6rem 2.2rem;
  box-shadow: var(--shadow);
  margin-bottom: 2.2rem;
}
.hero-tag {
  display: inline-block;
  font-size: .82rem;
  font-weight: 600;
  padding: .25rem .75rem;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  margin-bottom: .9rem;
}
.hero h1 {
  margin: 0 0 .8rem;
  font-size: clamp(1.6rem, 3vw, 2.3rem);
  line-height: 1.4;
}
.hero p {
  margin: 0 0 1.4rem;
  color: var(--fg-muted);
  max-width: 720px;
  font-size: 1.02rem;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: .75rem;
}
.btn {
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  padding: .6rem 1.15rem;
  border-radius: 10px;
  font-weight: 600;
  font-size: .95rem;
  text-decoration: none;
  transition: transform .15s ease, background .15s ease;
}
.btn-primary { background: var(--accent); color: #fff; }
.btn-primary:hover { background: var(--accent-hover); transform: translateY(-1px); }
.btn-outline { border: 1px solid var(--border); color: var(--fg); background: var(--surface); }
.btn-outline:hover { border-color: var(--accent); color: var(--accent); }

.section-title {
  font-size: 1.35rem;
  margin: 2.2rem 0 1rem;
  display: flex;
  align-items: center;
  gap: .5rem;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 1.15rem;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.35rem;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  gap: .6rem;
  text-decoration: none;
  color: inherit;
  transition: border-color .15s ease, transform .15s ease;
}
a.card:hover { border-color: var(--accent); transform: translateY(-2px); }
.card-badge {
  align-self: flex-start;
  font-size: .78rem;
  font-weight: 600;
  padding: .18rem .6rem;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
}
.card-badge.soon { background: var(--surface-2); color: var(--fg-muted); }
.card-badge.lab { background: var(--success-soft); color: var(--success); }
.card h3 { margin: .2rem 0 0; font-size: 1.08rem; line-height: 1.5; }
.card p { margin: 0; font-size: .92rem; color: var(--fg-muted); }
.card-meta { margin-top: auto; padding-top: .5rem; font-size: .82rem; color: var(--fg-muted); display: flex; justify-content: space-between; }

/* Course / Article Layout */
.layout {
  max-width: 1320px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: var(--nav-w) minmax(0, 1fr);
  gap: 1.5rem;
  padding: 1.5rem 1.25rem 4rem;
}
.sidebar {
  position: sticky;
  top: 72px;
  align-self: start;
  max-height: calc(100vh - 90px);
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem;
  box-shadow: var(--shadow);
}
.sidebar h3 { margin: 0 0 .65rem; font-size: .95rem; color: var(--fg); }
.sidebar input[type="search"] {
  width: 100%;
  padding: .48rem .7rem;
  margin-bottom: .75rem;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg);
  color: var(--fg);
  font-family: inherit;
  font-size: .88rem;
}
.sidebar ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: .2rem; }
.sidebar li a {
  display: block;
  padding: .38rem .6rem;
  border-radius: 8px;
  text-decoration: none;
  color: var(--fg-muted);
  font-size: .88rem;
  line-height: 1.55;
}
.sidebar li a:hover { background: var(--surface-2); color: var(--fg); }
.sidebar li a.active { background: var(--accent-soft); color: var(--accent); font-weight: 700; }
.sidebar-sep {
  margin: .8rem 0 .4rem;
  font-size: .78rem;
  font-weight: 700;
  color: var(--fg-muted);
  padding: 0 .4rem;
}

.article-wrap {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 2rem 2.3rem;
  box-shadow: var(--shadow);
  min-width: 0;
}
.article-meta {
  display: flex;
  flex-wrap: wrap;
  gap: .6rem;
  align-items: center;
  margin-bottom: 1.2rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border);
  font-size: .84rem;
  color: var(--fg-muted);
}
.pill {
  background: var(--accent-soft);
  color: var(--accent);
  padding: .15rem .6rem;
  border-radius: 999px;
  font-weight: 600;
}
.article h1 { margin-top: 0; font-size: clamp(1.5rem, 2.6vw, 2rem); line-height: 1.45; }
.article h2 {
  margin-top: 2.2rem;
  padding-bottom: .35rem;
  border-bottom: 1px solid var(--border);
  font-size: 1.32rem;
}
.article h3 { margin-top: 1.5rem; font-size: 1.1rem; color: var(--accent); }
.article a { color: var(--accent); text-decoration: none; }
.article a:hover { text-decoration: underline; }
.article hr { border: 0; border-top: 1px solid var(--border); margin: 2rem 0; }
.article ul, .article ol { padding-right: 1.4rem; }
.article li { margin: .35rem 0; }

/* Inline & Block Code */
.article code {
  font-family: 'JetBrains Mono', Consolas, monospace;
  direction: ltr;
  unicode-bidi: isolate;
  font-size: .87em;
  background: var(--inline-code-bg);
  color: var(--inline-code-fg);
  padding: .12rem .38rem;
  border-radius: 6px;
}
.code-wrap { position: relative; margin: 1.1rem 0; }
.article pre {
  direction: ltr;
  text-align: left;
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 1rem 1.1rem;
  border-radius: 10px;
  overflow-x: auto;
  line-height: 1.65;
  margin: 0;
}
.article pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: .86rem;
}
.copy-btn {
  position: absolute;
  top: .55rem;
  right: .55rem;
  background: rgba(255, 255, 255, .1);
  color: #e2e8f0;
  border: 1px solid rgba(255, 255, 255, .18);
  border-radius: 6px;
  padding: .2rem .55rem;
  font-size: .74rem;
  font-family: inherit;
  cursor: pointer;
}
.copy-btn:hover { background: rgba(255, 255, 255, .2); }

/* Mermaid diagrams */
.mermaid {
  direction: ltr;
  text-align: center;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1rem;
  margin: 1.25rem 0;
  overflow-x: auto;
}

/* Tables */
.table-wrap { overflow-x: auto; margin: 1.2rem 0; }
.article table {
  border-collapse: collapse;
  width: 100%;
  font-size: .92rem;
}
.article th, .article td {
  border: 1px solid var(--border);
  padding: .55rem .75rem;
  text-align: right;
}
.article th { background: var(--surface-2); font-weight: 700; }
.article tr:nth-child(even) td { background: color-mix(in srgb, var(--surface-2) 45%, transparent); }

/* Blockquotes & Callouts */
.article blockquote {
  margin: 1.25rem 0;
  padding: .75rem 1.1rem;
  border-right: 4px solid var(--accent);
  background: var(--accent-soft);
  border-radius: 8px;
  color: var(--fg);
}
.article blockquote p { margin: .3rem 0; }

/* Collapsible exercise answers */
.article details {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: .75rem 1rem;
  margin: .9rem 0;
}
.article summary {
  cursor: pointer;
  font-weight: 700;
  color: var(--accent);
}

/* Prev/Next navigation */
.pager {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-top: 2.5rem;
  padding-top: 1.5rem;
  border-top: 1px solid var(--border);
}
.pager a {
  display: block;
  padding: .85rem 1rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  text-decoration: none;
  color: var(--fg);
  background: var(--surface-2);
}
.pager a:hover { border-color: var(--accent); color: var(--accent); }
.pager small { display: block; color: var(--fg-muted); font-size: .78rem; }
.pager .next { text-align: left; }

/* Footer */
footer {
  border-top: 1px solid var(--border);
  padding: 1.6rem 1.25rem;
  text-align: center;
  color: var(--fg-muted);
  font-size: .88rem;
  background: var(--surface);
}
footer a { color: var(--accent); text-decoration: none; }

@media (max-width: 920px) {
  .layout { grid-template-columns: 1fr; }
  .menu-btn { display: inline-flex; }
  .sidebar { display: none; position: static; max-height: none; }
  .sidebar.open { display: block; }
  .article-wrap { padding: 1.35rem 1.15rem; }
  .pager { grid-template-columns: 1fr; }
}
"""

JS_CONTENT = r"""(() => {
  const root = document.documentElement;
  const saved = localStorage.getItem('theme');
  if (saved) root.setAttribute('data-theme', saved);
  else if (window.matchMedia('(prefers-color-scheme: dark)').matches) root.setAttribute('data-theme', 'dark');

  const btn = document.getElementById('themeToggle');
  const syncIcon = () => {
    if (!btn) return;
    btn.textContent = root.getAttribute('data-theme') === 'dark' ? '☀️ روشن' : '🌙 تیره';
  };
  syncIcon();
  if (btn) {
    btn.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      syncIcon();
    });
  }

  const menuBtn = document.getElementById('menuToggle');
  const sidebar = document.getElementById('sidebar');
  if (menuBtn && sidebar) {
    menuBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
  }

  const search = document.getElementById('navSearch');
  if (search) {
    search.addEventListener('input', () => {
      const q = search.value.trim().toLowerCase();
      document.querySelectorAll('#sidebar li').forEach(li => {
        li.style.display = li.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
  }

  // Wrap tables for mobile scroll
  document.querySelectorAll('.article table').forEach(t => {
    const w = document.createElement('div');
    w.className = 'table-wrap';
    t.parentNode.insertBefore(w, t);
    w.appendChild(t);
  });

  // Convert fenced ```mermaid code blocks into <div class="mermaid">
  document.querySelectorAll('.article pre > code.language-mermaid').forEach(code => {
    const pre = code.parentElement;
    const div = document.createElement('div');
    div.className = 'mermaid';
    div.textContent = code.textContent;
    pre.replaceWith(div);
  });

  // Add copy buttons to remaining code blocks
  document.querySelectorAll('.article pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const b = document.createElement('button');
    b.className = 'copy-btn';
    b.textContent = 'کپی';
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText);
        b.textContent = 'کپی شد ✓';
        setTimeout(() => (b.textContent = 'کپی'), 1400);
      } catch {}
    });
    wrap.appendChild(b);
  });
})();
"""


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    """Parse simple key: value YAML frontmatter if present."""
    if not raw.startswith("---\n") and not raw.startswith("---\r\n"):
        return {}, raw
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$", raw)
    if not m:
        return {}, raw
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, m.group(2)


def extract_title(body: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", body, re.M)
    return m.group(1).strip() if m else fallback


def reading_minutes(text: str) -> int:
    words = len(re.findall(r"\S+", text))
    return max(2, math.ceil(words / 180))


def render_shell(
    title: str,
    body_html: str,
    root_prefix: str,
    active_nav: str = "",
    description: str = SITE_TAGLINE,
    include_mermaid: bool = False,
    include_math: bool = False,
) -> str:
    mermaid_tag = ""
    if include_mermaid:
        mermaid_tag = (
            '<script type="module">'
            "import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';"
            "const dark = document.documentElement.getAttribute('data-theme') === 'dark';"
            "mermaid.initialize({ startOnLoad: true, theme: dark ? 'dark' : 'default' });"
            "</script>"
        )
    math_head = ""
    math_script = ""
    if include_math:
        math_head = '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">'
        math_script = (
            '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>'
            '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" '
            """onload="renderMathInElement(document.querySelector('.article'),{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],ignoredTags:['script','noscript','style','textarea','pre','code']});"></script>"""
        )

    def nav_cls(key: str) -> str:
        return ' class="active"' if active_nav == key else ""

    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{html.escape(description)}">
  <title>{html.escape(title)} | {SITE_NAME}</title>
  <link rel="stylesheet" href="{root_prefix}assets/style.css">
  {math_head}
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="{root_prefix}index.html">
        <span class="brand-logo">NT</span>
        <span>{SITE_NAME}</span>
      </a>
      <nav class="top-links">
        <button id="menuToggle" class="menu-btn" type="button">☰ فهرست</button>
        <a{nav_cls('home')} href="{root_prefix}index.html">خانه</a>
        <a{nav_cls('network-plus')} href="{root_prefix}courses/network-plus/00-roadmap-and-scenario.html">دوره‌ی Network+</a>
        <a{nav_cls('labs')} href="{root_prefix}courses/labs/novatech-capstone-lab.html">لابراتوار NovaTech</a>
        <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener">GitHub</a>
        <button id="themeToggle" class="theme-btn" type="button">🌙 تیره</button>
      </nav>
    </div>
  </header>
  {body_html}
  <footer>
    ساخته‌شده با علاقه در مسیر مهندسی زیرساخت و DevOps • دامنه‌ی <strong>{SITE_DOMAIN}</strong> •
    <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener">مخزن متن‌باز در GitHub</a>
  </footer>
  <script src="{root_prefix}assets/app.js"></script>
  {mermaid_tag}
  {math_script}
</body>
</html>
"""


def convert_markdown(body: str) -> str:
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "attr_list", "md_in_html", "sane_lists"]
    )
    rendered = md.convert(body)
    # Rewrite internal .md links to .html
    rendered = re.sub(
        r'href="((?!https?:|mailto:)[^"#]+)\.md(#[^"]*)?"',
        r'href="\1.html\2"',
        rendered,
    )
    return rendered


def collect_pages(folder: Path, url_prefix: str) -> list[dict[str, Any]]:
    if not folder.exists():
        return []
    pages: list[dict[str, Any]] = []
    for p in sorted(folder.glob("*.md")):
        if p.name.startswith("_"):
            continue
        raw = p.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        title = meta.get("title") or extract_title(body, p.stem)
        pages.append(
            {
                "src": p,
                "slug": p.stem,
                "href": f"{url_prefix}/{p.stem}.html",
                "title": title,
                "domain": meta.get("domain", ""),
                "summary": meta.get("summary", ""),
                "notes_ref": meta.get("notes", ""),
                "minutes": reading_minutes(body),
                "body": body,
                "has_mermaid": "```mermaid" in body,
                "has_math": bool(re.search(r"(?<!\\)\$[^$\n]+\$", body)),
            }
        )
    return pages


def build_site() -> int:
    ASSETS_OUT.mkdir(parents=True, exist_ok=True)
    (ASSETS_OUT / "style.css").write_text(CSS_CONTENT, encoding="utf-8")
    (ASSETS_OUT / "app.js").write_text(JS_CONTENT, encoding="utf-8")

    if COURSES_OUT.exists():
        shutil.rmtree(COURSES_OUT)
    COURSES_OUT.mkdir(parents=True, exist_ok=True)

    net_pages = collect_pages(DOCS / "01-network-plus", "courses/network-plus")
    lab_pages = collect_pages(LABS / "network-plus", "courses/labs")
    all_course_pages = net_pages + lab_pages

    built = 0

    # Render Network+ & Lab pages
    for idx, page in enumerate(all_course_pages):
        is_lab = page in lab_pages
        out_path = ROOT / page["href"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        root_prefix = "../../"

        nav_items = ['<div class="sidebar-sep">📘 دوره‌ی CompTIA Network+</div>']
        for item in net_pages:
            cls = ' class="active"' if item is page else ""
            nav_items.append(
                f'<li><a{cls} href="{root_prefix}{item["href"]}">{html.escape(item["title"])}</a></li>'
            )
        if lab_pages:
            nav_items.append('<div class="sidebar-sep">🧪 لابراتوار یکپارچه</div>')
            for item in lab_pages:
                cls = ' class="active"' if item is page else ""
                nav_items.append(
                    f'<li><a{cls} href="{root_prefix}{item["href"]}">{html.escape(item["title"])}</a></li>'
                )

        meta_pills = [f'<span>⏱ حدود {page["minutes"]} دقیقه مطالعه</span>']
        if page["domain"]:
            meta_pills.insert(0, f'<span class="pill">{html.escape(page["domain"])}</span>')
        if page["notes_ref"]:
            meta_pills.append(f'<span>📓 {html.escape(page["notes_ref"])}</span>')

        prev_link = ""
        if idx > 0:
            prev_p = all_course_pages[idx - 1]
            prev_link = (
                f'<a href="{root_prefix}{prev_p["href"]}">'
                f'<small>← درس قبلی</small>{html.escape(prev_p["title"])}</a>'
            )
        else:
            prev_link = "<div></div>"

        next_link = ""
        if idx + 1 < len(all_course_pages):
            next_p = all_course_pages[idx + 1]
            next_link = (
                f'<a class="next" href="{root_prefix}{next_p["href"]}">'
                f'<small>درس بعدی →</small>{html.escape(next_p["title"])}</a>'
            )
        else:
            next_link = "<div></div>"

        content_html = convert_markdown(page["body"])
        main_html = f"""
  <div class="layout">
    <aside id="sidebar" class="sidebar">
      <h3>فهرست دوره</h3>
      <input id="navSearch" type="search" placeholder="جستجو در فصل‌ها…" autocomplete="off">
      <ul>{"".join(nav_items)}</ul>
    </aside>
    <main class="article-wrap">
      <div class="article-meta">{"".join(meta_pills)}</div>
      <article class="article">
        {content_html}
      </article>
      <nav class="pager">{prev_link}{next_link}</nav>
    </main>
  </div>
"""
        full_html = render_shell(
            title=page["title"],
            body_html=main_html,
            root_prefix=root_prefix,
            active_nav="labs" if is_lab else "network-plus",
            description=page["summary"] or page["title"],
            include_mermaid=page["has_mermaid"],
            include_math=page["has_math"],
        )
        out_path.write_text(full_html, encoding="utf-8")
        built += 1

    # Render Landing Page (index.html)
    course_cards = []
    for c in COURSES:
        if c["status"] == "active" and net_pages:
            course_cards.append(
                f'<a class="card" href="{net_pages[0]["href"]}">'
                f'<span class="card-badge">{html.escape(c["badge"])}</span>'
                f'<h3>{html.escape(c["title"])}</h3>'
                f'<p>{html.escape(c["desc"])}</p>'
                f'<div class="card-meta"><span>{len(net_pages)} فصل آموزشی + لابراتوار</span><span>شروع مطالعه ←</span></div>'
                f"</a>"
            )
        else:
            course_cards.append(
                f'<div class="card">'
                f'<span class="card-badge soon">{html.escape(c["badge"])}</span>'
                f'<h3>{html.escape(c["title"])}</h3>'
                f'<p>{html.escape(c["desc"])}</p>'
                f'<div class="card-meta"><span>در دست تهیه</span><span>به‌زودی</span></div>'
                f"</div>"
            )

    chapter_cards = []
    for item in net_pages:
        badge = item["domain"] or "Network+"
        chapter_cards.append(
            f'<a class="card" href="{item["href"]}">'
            f'<span class="card-badge">{html.escape(badge)}</span>'
            f'<h3>{html.escape(item["title"])}</h3>'
            f'<p>{html.escape(item["summary"])}</p>'
            f'<div class="card-meta"><span>⏱ {item["minutes"]} دقیقه</span><span>مطالعه ←</span></div>'
            f"</a>"
        )
    for item in lab_pages:
        chapter_cards.append(
            f'<a class="card" href="{item["href"]}">'
            f'<span class="card-badge lab">🧪 سناریوی نهایی یکپارچه</span>'
            f'<h3>{html.escape(item["title"])}</h3>'
            f'<p>{html.escape(item["summary"])}</p>'
            f'<div class="card-meta"><span>⏱ {item["minutes"]} دقیقه</span><span>مشاهده‌ی لابراتوار ←</span></div>'
            f"</a>"
        )

    first_href = net_pages[0]["href"] if net_pages else "#"
    lab_href = lab_pages[0]["href"] if lab_pages else first_href
    home_body = f"""
  <main class="container">
    <section class="hero">
      <span class="hero-tag">🚀 naeim-tech.ir • مسیر مهندسی شبکه، لینوکس و DevOps</span>
      <h1>یادداشت‌های دست‌نویس، تبدیل‌شده به دوره‌های منظم و پروژه‌محور</h1>
      <p>
        این وبلاگ حاصل تبدیل جزوات دست‌نویس من به مقالات ساختارمند، مثال‌های واقعی و تمرین‌های عملی است.
        تمام مباحث بر پایه‌ی استانداردهای جهانی (شروع از <strong>CompTIA Network+ N10-009</strong>) تکمیل شده‌اند
        و در قالب یک سناریوی واحد — طراحی و راه‌اندازی شبکه‌ی واقعی شرکت <strong>NovaTech</strong> — به هم متصل می‌شوند.
      </p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="{first_href}">شروع دوره‌ی Network+</a>
        <a class="btn btn-outline" href="{lab_href}">🧪 مشاهده‌ی پروژه‌ی نهایی NovaTech</a>
      </div>
    </section>

    <h2 class="section-title">📚 نقشه و دوره‌های آموزشی</h2>
    <div class="grid">{"".join(course_cards)}</div>

    <h2 class="section-title">🧭 فصل‌های دوره‌ی CompTIA Network+ (N10-009)</h2>
    <div class="grid">{"".join(chapter_cards)}</div>
  </main>
"""
    (ROOT / "index.html").write_text(
        render_shell(title="خانه", body_html=home_body, root_prefix="", active_nav="home"),
        encoding="utf-8",
    )
    built += 1

    # 404 page
    not_found = """
  <main class="container">
    <section class="hero">
      <span class="hero-tag">404</span>
      <h1>صفحه‌ی مورد نظر پیدا نشد</h1>
      <p>آدرسی که باز کردید در سایت وجود ندارد یا جابه‌جا شده است.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="/index.html">بازگشت به صفحه‌ی اصلی</a>
      </div>
    </section>
  </main>
"""
    (ROOT / "404.html").write_text(
        render_shell(title="صفحه پیدا نشد", body_html=not_found, root_prefix="/"),
        encoding="utf-8",
    )
    built += 1

    print(f"Built {built} HTML page(s) in {ROOT}")
    return built


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    build_site()
    if args.serve:
        handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=str(ROOT), **kw)
        with socketserver.TCPServer(("127.0.0.1", args.port), handler) as httpd:
            print(f"Serving naeim-tech.ir preview on http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
            httpd.serve_forever()


if __name__ == "__main__":
    main()
