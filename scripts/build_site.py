"""Static blog & course platform generator for naeim-tech.ir.

Sokan-inspired modern Persian RTL educational design (warm gold #fcbf17 +
deep midnight indigo #0b032d on crisp white with ambient glows, sticky glass
header, filterable lesson cards, sticky live TOC, dark Atom One code blocks,
Mermaid diagrams, KaTeX math, instant search modal, dark mode toggle) AND
full technical SEO (canonical URLs, Open Graph, Twitter Cards, JSON-LD
WebSite/Course/TechArticle/BreadcrumbList, sitemap.xml, robots.txt).

Usage:
    python scripts/build_site.py            # build static site into repo root
    python scripts/build_site.py --serve    # build and preview on http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import datetime
import html
import http.server
import json
import math
import re
import shutil
import socketserver
import struct
import zlib
from pathlib import Path
from typing import Any

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
LABS = ROOT / "labs"
ASSETS_OUT = ROOT / "assets"
COURSES_OUT = ROOT / "courses"

SITE_NAME = "نعیم تک"
SITE_NAME_EN = "Naeim Tech"
SITE_URL = "https://naeim-tech.ir"
SITE_DOMAIN = "naeim-tech.ir"
AUTHOR_NAME = "نعیم"
SITE_TAGLINE = "دوره‌های رایگان و پروژه‌محور شبکه (+Network)، لینوکس و DevOps به زبان فارسی"
TODAY_ISO = datetime.date.today().isoformat()

COURSES = [
    {
        "slug": "network-plus",
        "dir": DOCS / "01-network-plus",
        "title": "دوره‌ی جامع CompTIA Network+ (N10-009)",
        "short": "Network+ (N10-009)",
        "level": "مقدماتی تا پیشرفته",
        "format": "مقاله‌ای + لابراتوار عملی",
        "price_label": "رایگان",
        "status": "active",
        "accent": "#fcbf17",
        "icon": "NET",
        "desc": "یادگیری عمیق و اصولی شبکه بر پایه‌ی ۵ دامنه‌ی رسمی CompTIA N10-009؛ از سابنتینگ و VLSM تا VLAN، OSPF، IPv6، امنیت، مانیتورینگ و سناریوی واقعی شرکت NovaTech.",
    },
    {
        "slug": "linux",
        "dir": DOCS / "02-linux",
        "title": "دوره‌ی مدیریت سرور لینوکس (LPIC-1)",
        "short": "Linux & LPIC-1",
        "level": "مقدماتی تا متوسط",
        "format": "مقاله‌ای + تمرین خط فرمان",
        "price_label": "به‌زودی",
        "status": "soon",
        "accent": "#24099a",
        "icon": "LNX",
        "desc": "راه‌اندازی سرورهای لینوکسی شرکت NovaTech، مدیریت سیستم‌فایل و کاربران، systemd، فایروال UFW/nftables، اسکریپت‌نویسی Bash و امن‌سازی.",
    },
    {
        "slug": "devops",
        "dir": DOCS / "03-devops",
        "title": "دوره‌ی مهندسی DevOps و زیرساخت",
        "short": "DevOps & CI/CD",
        "level": "متوسط تا پیشرفته",
        "format": "پروژه‌محور واقعی",
        "price_label": "به‌زودی",
        "status": "soon",
        "accent": "#25b577",
        "icon": "OPS",
        "desc": "کانتینرسازی با Docker، خودکارسازی با Ansible و Terraform، پایپ‌لاین CI/CD و مانیتورینگ کامل زیرساخت NovaTech با Prometheus و Grafana.",
    },
]

# ---------------------------------------------------------------------------
# Minimal PNG generator for assets/og-banner.png (1200x630 crisp brand card)
# ---------------------------------------------------------------------------
def ensure_og_banner_png(path: Path) -> None:
    """Create a lightweight, valid 1200x630 PNG OG banner with brand gradient & accents."""
    w, h = 1200, 630
    rows = bytearray()
    for y in range(h):
        rows.append(0)  # PNG filter type 0 (None)
        t = y / h
        # Deep midnight indigo gradient (#0b032d -> #180b4f) with golden top/bottom accent bars
        if y < 14 or y >= h - 14:
            r, g, b = 252, 191, 23  # #fcbf17
            rows.extend(bytes([r, g, b]) * w)
        else:
            r = int(11 + 14 * t)
            g = int(3 + 12 * t)
            b = int(45 + 42 * t)
            row = bytearray([r, g, b] * w)
            # Subtle golden geometric accent block on the right (RTL start)
            if 110 <= y <= 520:
                for x in range(1060, 1076):
                    i = x * 3
                    row[i : i + 3] = b"\xfc\xbf\x17"
            # Subtle card frame outline
            if y in (60, 61, 568, 569):
                for x in range(70, 1130):
                    i = x * 3
                    row[i : i + 3] = b"\x36\x27\x6b"
            elif 60 < y < 569:
                for x in (70, 71, 1128, 1129):
                    i = x * 3
                    row[i : i + 3] = b"\x36\x27\x6b"
            rows.extend(row)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(rows), level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    path.write_bytes(png)


CSS_CONTENT = r"""/* ==========================================================================
   Naeim Tech (naeim-tech.ir) — Modern Persian Academy & Technical Blog
   Design System: Warm Gold (#fcbf17) + Deep Midnight Indigo (#0b032d) on Crisp White
   ========================================================================== */
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #ffffff;
  --surface: #ffffff;
  --surface-soft: #f5f6fa;
  --surface-tint: #fef2d1;
  --fg: #0b032d;
  --fg-secondary: rgba(11, 3, 45, 0.74);
  --fg-muted: #6c757d;
  --primary: #fcbf17;
  --primary-hover: #dfa81a;
  --primary-active: #cc991b;
  --primary-border: #fee5a2;
  --secondary: #0b032d;
  --secondary-hover: #1c114d;
  --link: #24099a;
  --success: #25b577;
  --success-soft: #e6f7ef;
  --pink-soft: #fde8ef;
  --pink-fg: #c2185b;
  --border: #eceef4;
  --border-strong: #e2e4ec;
  --code-bg: #282c34;
  --code-fg: #abb2bf;
  --inline-code-bg: #f6f3fb;
  --inline-code-fg: #c72566;
  --shadow-card: 0 18px 42px rgba(11, 3, 45, 0.055);
  --shadow-hover: 0 24px 54px rgba(11, 3, 45, 0.095);
  --shadow-sm: 0 4px 16px rgba(11, 3, 45, 0.04);
  --radius-xl: 28px;
  --radius-lg: 20px;
  --radius-md: 14px;
  --radius-sm: 10px;
}

[data-theme="dark"] {
  --bg: #08041c;
  --surface: #110b2e;
  --surface-soft: #18113d;
  --surface-tint: rgba(252, 191, 23, 0.13);
  --fg: #f8f9fc;
  --fg-secondary: rgba(248, 249, 252, 0.78);
  --fg-muted: #a1a6c2;
  --secondary: #fcbf17;
  --secondary-hover: #dfa81a;
  --link: #9d8cff;
  --success-soft: rgba(37, 181, 119, 0.16);
  --pink-soft: rgba(243, 65, 88, 0.16);
  --pink-fg: #ff7597;
  --border: rgba(255, 255, 255, 0.09);
  --border-strong: rgba(255, 255, 255, 0.16);
  --primary-border: rgba(252, 191, 23, 0.35);
  --code-bg: #0c091a;
  --code-fg: #e2e8f0;
  --inline-code-bg: #1f1747;
  --inline-code-fg: #fcbf17;
  --shadow-card: 0 18px 42px rgba(0, 0, 0, 0.35);
  --shadow-hover: 0 24px 54px rgba(0, 0, 0, 0.5);
  --shadow-sm: 0 4px 16px rgba(0, 0, 0, 0.25);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: 'Vazirmatn', Tahoma, 'Segoe UI', sans-serif;
  background: var(--bg);
  color: var(--fg);
  line-height: 2;
  font-size: 16px;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}

/* Ambient Soft Glows (signature airy academy feel) */
.ambient-wrap {
  position: relative;
  overflow-x: clip;
}
.ambient-wrap::before,
.ambient-wrap::after {
  content: "";
  position: absolute;
  border-radius: 50%;
  filter: blur(110px);
  pointer-events: none;
  z-index: 0;
}
.ambient-wrap::before {
  width: 520px;
  height: 520px;
  top: -120px;
  right: -120px;
  background: rgba(252, 191, 23, 0.22);
}
.ambient-wrap::after {
  width: 480px;
  height: 480px;
  top: 140px;
  left: -140px;
  background: rgba(36, 9, 154, 0.10);
}
[data-theme="dark"] .ambient-wrap::before { background: rgba(252, 191, 23, 0.09); }
[data-theme="dark"] .ambient-wrap::after { background: rgba(102, 74, 246, 0.16); }

/* ================= Sticky Glass Header (77px) ================= */
.site-header {
  position: sticky;
  top: 0;
  z-index: 90;
  height: 77px;
  display: flex;
  align-items: center;
  background: transparent;
  border-bottom: 2px solid transparent;
  transition: background .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.site-header.is-sticky {
  background: color-mix(in srgb, var(--bg) 82%, transparent);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom-color: var(--border-strong);
  box-shadow: var(--shadow-sm);
}
.header-inner {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: .7rem;
  text-decoration: none;
  color: var(--fg);
  font-weight: 900;
  font-size: 1.15rem;
  letter-spacing: -0.01em;
}
.brand-mark {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: #0b032d;
  color: #fcbf17;
  display: grid;
  place-items: center;
  font-family: 'JetBrains Mono', monospace;
  font-size: .95rem;
  font-weight: 700;
  box-shadow: 0 6px 16px rgba(11, 3, 45, 0.18);
}
[data-theme="dark"] .brand-mark {
  background: #fcbf17;
  color: #0b032d;
}
.brand-sub {
  display: block;
  font-size: .7rem;
  font-weight: 600;
  color: var(--fg-muted);
  line-height: 1.1;
  font-family: 'JetBrains Mono', monospace;
}

.main-nav {
  display: flex;
  align-items: center;
  gap: .35rem;
}
.main-nav a {
  text-decoration: none;
  color: var(--fg);
  font-weight: 600;
  font-size: .94rem;
  padding: .45rem .85rem;
  border-radius: 10px;
  transition: color .15s, background .15s;
}
.main-nav a:hover, .main-nav a.active {
  color: var(--link);
  background: var(--surface-tint);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: .55rem;
}
.icon-btn {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  border: 1.5px solid var(--border-strong);
  background: var(--surface);
  color: var(--fg);
  display: grid;
  place-items: center;
  cursor: pointer;
  font-size: 1rem;
  transition: border-color .15s, background .15s, transform .15s;
}
.icon-btn:hover {
  border-color: var(--primary);
  background: var(--surface-tint);
  transform: translateY(-1px);
}
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: .5rem;
  padding: .62rem 1.35rem;
  border-radius: 12px;
  font-family: inherit;
  font-weight: 700;
  font-size: .93rem;
  text-decoration: none;
  cursor: pointer;
  border: 1.5px solid transparent;
  transition: background .15s, border-color .15s, transform .15s, box-shadow .15s;
}
.btn-primary {
  background: var(--primary);
  color: #0b032d;
  box-shadow: 0 8px 20px rgba(252, 191, 23, 0.28);
}
.btn-primary:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}
.btn-dark {
  background: #0b032d;
  color: #ffffff;
}
.btn-dark:hover {
  background: #1c114d;
  transform: translateY(-1px);
}
[data-theme="dark"] .btn-dark {
  background: #fcbf17;
  color: #0b032d;
}
[data-theme="dark"] .btn-dark:hover { background: #dfa81a; }

.btn-outline {
  background: var(--surface);
  color: var(--fg);
  border-color: var(--border-strong);
}
.btn-outline:hover {
  border-color: var(--fg);
  background: var(--surface-soft);
}
.mobile-toggle { display: none; }

/* ================= Homepage Container & Hero ================= */
.container {
  position: relative;
  z-index: 1;
  max-width: 1240px;
  margin: 0 auto;
  padding: 2rem 1.5rem 5rem;
}

.hero-split {
  display: grid;
  grid-template-columns: 1.12fr 0.88fr;
  gap: 2.5rem;
  align-items: center;
  padding: 2rem 0 3.2rem;
}
.hero-pill {
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--fg);
  padding: .32rem .9rem;
  border-radius: 999px;
  font-size: .84rem;
  font-weight: 700;
  margin-bottom: 1.1rem;
}
.hero-title {
  margin: 0 0 1.1rem;
  font-size: clamp(1.9rem, 3.6vw, 2.7rem);
  font-weight: 900;
  line-height: 1.55;
  letter-spacing: -0.02em;
}
.hero-title mark {
  background: linear-gradient(180deg, transparent 58%, rgba(252, 191, 23, 0.55) 58%);
  color: inherit;
  padding: 0 .2rem;
}
.hero-desc {
  margin: 0 0 1.7rem;
  font-size: 1.04rem;
  color: var(--fg-secondary);
  line-height: 2.1;
  max-width: 600px;
}
.hero-cta {
  display: flex;
  flex-wrap: wrap;
  gap: .85rem;
  margin-bottom: 2rem;
}
.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border);
}
.stat-item {
  display: flex;
  align-items: center;
  gap: .6rem;
}
.stat-icon {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: var(--surface-soft);
  border: 1px solid var(--border);
  display: grid;
  place-items: center;
  font-size: 1.05rem;
}
.stat-item strong { display: block; font-size: .95rem; line-height: 1.3; }
.stat-item span { font-size: .8rem; color: var(--fg-muted); }

.hero-visual {
  background: var(--surface);
  border: 2px solid var(--border-strong);
  border-radius: 26px;
  padding: 1.25rem;
  box-shadow: var(--shadow-card);
}
.hero-visual svg {
  width: 100%;
  height: auto;
  display: block;
  border-radius: 18px;
}

/* ================= Section Headings (Sokan centered style) ================= */
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin: 3.5rem 0 1.75rem;
  flex-wrap: wrap;
}
.section-head-center {
  display: flex;
  align-items: center;
  gap: .85rem;
}
.section-head-center::before {
  content: "";
  width: 34px;
  height: 5px;
  border-radius: 999px;
  background: var(--primary);
  flex-shrink: 0;
}
.section-head h2 {
  margin: 0;
  font-size: clamp(1.35rem, 2.3vw, 1.75rem);
  font-weight: 900;
  line-height: 1.5;
}

/* ================= Course Cards (Sokan 3-col Elevated Cards) ================= */
.course-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.6rem;
}
.course-card {
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xl);
  overflow: hidden;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease;
}
.course-card:hover {
  transform: translateY(-5px);
  box-shadow: var(--shadow-hover);
  border-color: var(--primary);
}
.course-banner {
  position: relative;
  height: 175px;
  background: var(--surface-soft);
  display: grid;
  place-items: center;
  overflow: hidden;
}
.course-banner::before {
  content: "";
  position: absolute;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  border: 1.5px dashed var(--border-strong);
}
.course-banner::after {
  content: "";
  position: absolute;
  width: 140px;
  height: 140px;
  border-radius: 50%;
  background: radial-gradient(circle, color-mix(in srgb, var(--card-accent, #fcbf17) 24%, transparent), transparent 70%);
}
.course-emblem {
  position: relative;
  z-index: 1;
  width: 72px;
  height: 72px;
  border-radius: 20px;
  background: var(--surface);
  border: 2px solid var(--border-strong);
  box-shadow: var(--shadow-sm);
  display: grid;
  place-items: center;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 800;
  font-size: 1.2rem;
  color: var(--fg);
}
.course-body {
  position: relative;
  margin-top: -22px;
  background: var(--surface);
  border-radius: 24px 24px 0 0;
  padding: 1.4rem 1.45rem 1.5rem;
  display: flex;
  flex-direction: column;
  flex: 1;
  gap: .8rem;
}
.course-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: .6rem;
}
.course-title-row h3 {
  margin: 0;
  font-size: 1.08rem;
  font-weight: 800;
  line-height: 1.65;
}
.badge-free {
  flex-shrink: 0;
  background: var(--pink-soft);
  color: var(--pink-fg);
  padding: .18rem .7rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 700;
}
.badge-soon {
  flex-shrink: 0;
  background: var(--surface-soft);
  color: var(--fg-muted);
  padding: .18rem .7rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 700;
}
.course-desc {
  margin: 0;
  font-size: .9rem;
  color: var(--fg-secondary);
  line-height: 1.9;
}
.course-meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: .75rem 1.1rem;
  font-size: .82rem;
  color: var(--fg-muted);
  padding: .65rem 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  margin-top: auto;
}
.course-cta {
  width: 100%;
  margin-top: .25rem;
  border-radius: 14px;
}

/* ================= Featured Capstone Card (Career Path Horizontal Style) ================= */
.capstone-card {
  display: grid;
  grid-template-columns: 1.25fr 0.75fr;
  gap: 2rem;
  align-items: center;
  background: var(--surface);
  border: 1.5px solid var(--border-strong);
  border-radius: var(--radius-xl);
  padding: 2rem 2.2rem;
  box-shadow: var(--shadow-card);
  margin-top: 1rem;
}
.capstone-card h3 {
  margin: .5rem 0 .7rem;
  font-size: 1.45rem;
  font-weight: 900;
  line-height: 1.55;
}
.capstone-card p {
  margin: 0 0 1.2rem;
  color: var(--fg-secondary);
  font-size: .96rem;
}
.chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: .45rem;
  margin-bottom: 1.4rem;
}
.chip {
  background: var(--surface-soft);
  border: 1px solid var(--border-strong);
  color: var(--fg);
  padding: .22rem .75rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 600;
  font-family: 'JetBrains Mono', 'Vazirmatn', sans-serif;
}
.capstone-panel {
  background: #0b032d;
  color: #f8f9fc;
  border-radius: 20px;
  padding: 1.4rem;
  font-family: 'JetBrains Mono', monospace;
  direction: ltr;
  text-align: left;
  font-size: .82rem;
  line-height: 1.75;
  border: 2px solid rgba(252, 191, 23, 0.35);
}
.capstone-panel .k { color: #fcbf17; font-weight: 700; }
.capstone-panel .g { color: #34d399; }

/* ================= Domain Filter Pills & Article List (Blog Split Cards) ================= */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: .55rem;
  margin-bottom: 1.5rem;
}
.filter-btn {
  padding: .42rem 1rem;
  border-radius: 999px;
  border: 1.5px solid var(--border-strong);
  background: var(--surface);
  color: var(--fg-secondary);
  font-family: inherit;
  font-size: .86rem;
  font-weight: 700;
  cursor: pointer;
  transition: all .15s ease;
}
.filter-btn:hover { border-color: var(--primary); color: var(--fg); }
.filter-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #0b032d;
}

.lesson-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
}
.lesson-card {
  display: flex;
  gap: 1.1rem;
  align-items: flex-start;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-lg);
  padding: 1.25rem 1.35rem;
  text-decoration: none;
  color: inherit;
  box-shadow: var(--shadow-sm);
  transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
}
.lesson-card:hover {
  transform: translateY(-3px);
  border-color: var(--primary);
  box-shadow: var(--shadow-card);
}
.lesson-num {
  flex-shrink: 0;
  width: 52px;
  height: 52px;
  border-radius: 15px;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--fg);
  display: grid;
  place-items: center;
  font-weight: 900;
  font-size: 1.05rem;
  font-family: 'JetBrains Mono', 'Vazirmatn', sans-serif;
}
.lesson-info { min-width: 0; flex: 1; }
.lesson-domain {
  display: inline-block;
  font-size: .75rem;
  font-weight: 700;
  color: var(--link);
  margin-bottom: .25rem;
}
.lesson-info h3 {
  margin: 0 0 .35rem;
  font-size: 1rem;
  font-weight: 800;
  line-height: 1.6;
}
.lesson-info p {
  margin: 0 0 .65rem;
  font-size: .87rem;
  color: var(--fg-muted);
  line-height: 1.85;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.lesson-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: .8rem;
  color: var(--fg-muted);
  font-weight: 600;
}

/* ================= Article / Course Detail Two-Column Layout ================= */
.article-shell {
  position: relative;
  z-index: 1;
  max-width: 1240px;
  margin: 0 auto;
  padding: 1.4rem 1.5rem 5rem;
}
.breadcrumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .45rem;
  font-size: .85rem;
  color: var(--fg-muted);
  margin-bottom: 1.4rem;
}
.breadcrumbs a { color: var(--fg-muted); text-decoration: none; font-weight: 500; }
.breadcrumbs a:hover { color: var(--link); }
.breadcrumbs span[aria-current="page"] { color: var(--fg); font-weight: 700; }

.article-hero {
  background: var(--surface);
  border: 1.5px solid var(--border-strong);
  border-radius: var(--radius-xl);
  padding: 2rem 2.2rem;
  box-shadow: var(--shadow-card);
  margin-bottom: 2rem;
}
.article-hero-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .65rem;
  margin-bottom: .9rem;
}
.domain-chip {
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--fg);
  padding: .22rem .8rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 700;
}
.article-hero h1 {
  margin: 0 0 .85rem;
  font-size: clamp(1.55rem, 2.8vw, 2.15rem);
  font-weight: 900;
  line-height: 1.55;
}
.article-hero-summary {
  margin: 0 0 1.25rem;
  color: var(--fg-secondary);
  font-size: 1rem;
  max-width: 820px;
}
.article-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
  font-size: .86rem;
  color: var(--fg-muted);
  font-weight: 500;
}
.author-badge {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  color: var(--fg);
  font-weight: 700;
}
.author-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #0b032d;
  color: #fcbf17;
  display: grid;
  place-items: center;
  font-size: .78rem;
  font-weight: 800;
}

.article-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 330px;
  gap: 2rem;
  align-items: start;
}

/* Main Reading Area (Sokan generous line-height & crisp spacing) */
.article-main {
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xl);
  padding: 2.3rem 2.5rem;
  box-shadow: var(--shadow-sm);
  min-width: 0;
}
.article {
  max-width: 760px;
  margin: 0 auto;
  font-size: 1.02rem;
  line-height: 2.25;
}
.article > h1:first-child { display: none; } /* Rendered in .article-hero */
.article h2 {
  margin: 2.6rem 0 1rem;
  padding-bottom: .5rem;
  border-bottom: 2px solid var(--border);
  font-size: 1.48rem;
  font-weight: 900;
  line-height: 1.55;
  scroll-margin-top: 96px;
}
.article h3 {
  margin: 1.8rem 0 .7rem;
  font-size: 1.16rem;
  font-weight: 800;
  color: var(--link);
  scroll-margin-top: 96px;
}
.article p { margin: 0 0 1.45rem; }
.article ul, .article ol { padding-right: 1.5rem; margin: 0 0 1.45rem; }
.article li { margin: .45rem 0; }
.article a { color: var(--link); text-decoration: underline; text-underline-offset: 4px; font-weight: 600; }
.article a:hover { color: var(--primary-active); }
.article hr { border: 0; border-top: 1.5px solid var(--border); margin: 2.2rem 0; }

/* Code & Tables */
.article code {
  font-family: 'JetBrains Mono', Consolas, monospace;
  direction: ltr;
  unicode-bidi: isolate;
  font-size: .86em;
  background: var(--inline-code-bg);
  color: var(--inline-code-fg);
  padding: .15rem .42rem;
  border-radius: 7px;
  font-weight: 500;
}
.code-wrap { position: relative; margin: 1.5rem 0; }
.article pre {
  direction: ltr;
  text-align: left;
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 1.2rem 1.3rem;
  border-radius: 14px;
  overflow-x: auto;
  line-height: 1.75;
  margin: 0;
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.article pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: .87rem;
  font-weight: 400;
}
.copy-btn {
  position: absolute;
  top: .65rem;
  right: .65rem;
  background: rgba(255, 255, 255, .1);
  color: #f1f5f9;
  border: 1px solid rgba(255, 255, 255, .2);
  border-radius: 8px;
  padding: .24rem .65rem;
  font-size: .75rem;
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
}
.copy-btn:hover { background: var(--primary); color: #0b032d; border-color: var(--primary); }

.mermaid {
  direction: ltr;
  text-align: center;
  background: var(--surface-soft);
  border: 1.5px solid var(--border-strong);
  border-radius: 16px;
  padding: 1.25rem;
  margin: 1.6rem 0;
  overflow-x: auto;
}

.table-wrap { overflow-x: auto; margin: 1.5rem 0; border-radius: 14px; border: 1px solid var(--border-strong); }
.article table { border-collapse: collapse; width: 100%; font-size: .92rem; line-height: 1.8; }
.article th, .article td { border-bottom: 1px solid var(--border); padding: .7rem .95rem; text-align: right; }
.article th { background: var(--surface-soft); font-weight: 800; color: var(--fg); }
.article tr:last-child td { border-bottom: 0; }
.article tr:nth-child(even) td { background: color-mix(in srgb, var(--surface-soft) 45%, transparent); }

.article blockquote {
  margin: 1.6rem 0;
  padding: 1rem 1.3rem;
  border-right: 4px solid var(--primary);
  background: var(--surface-tint);
  border-radius: 14px;
  color: var(--fg);
}
.article blockquote p:last-child { margin-bottom: 0; }

.article details {
  background: var(--surface-soft);
  border: 1.5px solid var(--border-strong);
  border-radius: 16px;
  padding: 1rem 1.3rem;
  margin: 1.3rem 0;
  transition: border-color .15s, background .15s;
}
.article details[open] { border-color: var(--primary); background: var(--surface); box-shadow: var(--shadow-sm); }
.article summary {
  cursor: pointer;
  font-weight: 800;
  color: var(--link);
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.article summary::-webkit-details-marker { display: none; }
.article details[open] summary {
  padding-bottom: .75rem;
  margin-bottom: .9rem;
  border-bottom: 1px solid var(--border);
}
.article details ol, .article details ul { margin-bottom: 0; }
.article details li { margin: .65rem 0; line-height: 2.1; }
.article summary::after { content: "▾"; font-size: 1rem; color: var(--fg-muted); }
.article details[open] summary::after { content: "▴"; }

/* ================= Sticky Left Sidebar (Sokan Stacked Cards) ================= */
.article-aside {
  position: sticky;
  top: 94px;
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}
.side-card {
  background: var(--surface);
  border: 1.5px solid var(--border-strong);
  border-radius: var(--radius-lg);
  padding: 1.2rem 1.25rem;
  box-shadow: var(--shadow-sm);
}
.side-card.tinted {
  background: var(--surface-tint);
  border-color: var(--primary-border);
}
.side-card h3 {
  margin: 0 0 .85rem;
  font-size: .96rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  gap: .45rem;
}
.toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
  border-right: 2px solid var(--border-strong);
  max-height: 270px;
  overflow-y: auto;
}
.toc-list li a {
  display: block;
  padding: .34rem .85rem .34rem .3rem;
  font-size: .85rem;
  color: var(--fg-muted);
  text-decoration: none;
  line-height: 1.6;
  border-right: 2px solid transparent;
  margin-right: -2px;
}
.toc-list li a:hover, .toc-list li a.active {
  color: var(--fg);
  font-weight: 700;
  border-right-color: var(--primary);
}
.syllabus-list {
  list-style: none;
  margin: 0;
  padding: 0;
  max-height: 310px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: .2rem;
}
.syllabus-list li a {
  display: block;
  padding: .42rem .65rem;
  border-radius: 10px;
  text-decoration: none;
  font-size: .84rem;
  color: var(--fg-secondary);
  line-height: 1.6;
}
.syllabus-list li a:hover { background: var(--surface-soft); color: var(--fg); }
.syllabus-list li a.active {
  background: var(--surface-tint);
  color: var(--fg);
  font-weight: 800;
  border: 1px solid var(--primary-border);
}
.side-search {
  width: 100%;
  padding: .48rem .75rem;
  margin-bottom: .7rem;
  border: 1.5px solid var(--border-strong);
  border-radius: 10px;
  background: var(--bg);
  color: var(--fg);
  font-family: inherit;
  font-size: .84rem;
}
.share-row {
  display: flex;
  gap: .5rem;
}
.share-row button {
  flex: 1;
  padding: .5rem .7rem;
  border-radius: 10px;
  border: 1.5px solid var(--border-strong);
  background: var(--surface-soft);
  color: var(--fg);
  font-family: inherit;
  font-size: .82rem;
  font-weight: 700;
  cursor: pointer;
}
.share-row button:hover { border-color: var(--primary); background: var(--surface-tint); }

/* Pager */
.pager {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-top: 2.5rem;
  padding-top: 1.5rem;
  border-top: 1.5px solid var(--border);
}
.pager a {
  display: block;
  padding: 1rem 1.2rem;
  border: 1.5px solid var(--border-strong);
  border-radius: 16px;
  text-decoration: none;
  color: var(--fg);
  background: var(--surface-soft);
  font-weight: 700;
  font-size: .92rem;
  transition: border-color .15s, background .15s;
}
.pager a:hover { border-color: var(--primary); background: var(--surface-tint); }
.pager small { display: block; color: var(--fg-muted); font-size: .78rem; font-weight: 500; margin-bottom: .2rem; }
.pager .next { text-align: left; }

/* ================= Search Modal ================= */
.search-modal {
  position: fixed;
  inset: 0;
  z-index: 200;
  background: rgba(11, 3, 45, 0.55);
  backdrop-filter: blur(6px);
  display: none;
  place-items: start center;
  padding: 10vh 1rem 1rem;
}
.search-modal.open { display: grid; }
.search-box {
  width: 100%;
  max-width: 620px;
  background: var(--surface);
  border: 1.5px solid var(--border-strong);
  border-radius: 22px;
  padding: 1.25rem;
  box-shadow: var(--shadow-hover);
}
.search-box input {
  width: 100%;
  padding: .8rem 1rem;
  border: 2px solid var(--primary);
  border-radius: 14px;
  background: var(--bg);
  color: var(--fg);
  font-family: inherit;
  font-size: 1rem;
  outline: none;
}
.search-results {
  list-style: none;
  margin: .9rem 0 0;
  padding: 0;
  max-height: 55vh;
  overflow-y: auto;
}
.search-results li a {
  display: block;
  padding: .7rem .85rem;
  border-radius: 12px;
  text-decoration: none;
  color: var(--fg);
}
.search-results li a:hover { background: var(--surface-tint); }
.search-results strong { display: block; font-size: .95rem; }
.search-results small { color: var(--fg-muted); font-size: .82rem; }

/* ================= Footer (Sokan gradient + 10px #0b032d bottom bar) ================= */
.site-footer {
  background: linear-gradient(180deg, rgba(230,230,230,0.14), rgba(230,230,230,0.72) 52%, rgba(230,230,230,0.16));
  border-top: 1px solid var(--border-strong);
  padding: 4rem 1.5rem 2.2rem;
  border-bottom: 10px solid #0b032d;
}
[data-theme="dark"] .site-footer {
  background: linear-gradient(180deg, rgba(24,17,61,0.3), rgba(24,17,61,0.8) 52%, rgba(17,11,46,0.5));
  border-bottom-color: #fcbf17;
}
.footer-grid {
  max-width: 1240px;
  margin: 0 auto 2.5rem;
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: 2.5rem;
}
.footer-col h4 {
  margin: 0 0 .9rem;
  font-size: 1rem;
  font-weight: 800;
}
.footer-col p {
  margin: .75rem 0 0;
  font-size: .9rem;
  color: var(--fg-secondary);
  line-height: 2;
  max-width: 480px;
}
.footer-col ul { list-style: none; margin: 0; padding: 0; }
.footer-col li { margin: .45rem 0; }
.footer-col a { color: var(--fg-secondary); text-decoration: none; font-size: .9rem; font-weight: 500; }
.footer-col a:hover { color: var(--link); }
.footer-bottom {
  max-width: 1240px;
  margin: 0 auto;
  padding-top: 1.4rem;
  border-top: 1px solid var(--border-strong);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  font-size: .86rem;
  color: var(--fg-secondary);
}
.social-pill {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  background: #0b032d;
  padding: .35rem .7rem;
  border-radius: 999px;
}
[data-theme="dark"] .social-pill { background: var(--surface-soft); border: 1px solid var(--border-strong); }
.social-pill a {
  color: #ffffff;
  text-decoration: none;
  font-size: .8rem;
  font-weight: 700;
  padding: .2rem .55rem;
  border-radius: 999px;
}
.social-pill a:hover { background: #fcbf17; color: #0b032d; }

/* ================= Responsive ================= */
@media (max-width: 1024px) {
  .hero-split, .capstone-card, .article-grid { grid-template-columns: 1fr; }
  .course-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .article-aside { position: static; }
  .footer-grid { grid-template-columns: 1fr 1fr; }
}
@media (max-width: 720px) {
  .main-nav {
    display: none;
    position: absolute;
    top: 77px;
    right: 0;
    left: 0;
    background: var(--surface);
    border-bottom: 2px solid var(--border-strong);
    padding: 1rem 1.5rem;
    flex-direction: column;
    align-items: stretch;
    box-shadow: var(--shadow-card);
  }
  .main-nav.open { display: flex; }
  .mobile-toggle { display: grid; }
  .header-cta { display: none; }
  .course-grid, .lesson-grid, .footer-grid, .pager { grid-template-columns: 1fr; }
  .article-main, .article-hero { padding: 1.4rem 1.2rem; }
}
"""

JS_CONTENT = r"""(() => {
  const root = document.documentElement;
  const saved = localStorage.getItem('nt-theme');
  if (saved) root.setAttribute('data-theme', saved);

  // Sticky glass header
  const header = document.getElementById('siteHeader');
  const onScrollHeader = () => {
    if (!header) return;
    header.classList.toggle('is-sticky', window.scrollY > 12);
  };
  window.addEventListener('scroll', onScrollHeader, { passive: true });
  onScrollHeader();

  // Theme toggle
  const themeBtn = document.getElementById('themeToggle');
  const syncThemeIcon = () => {
    if (!themeBtn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    themeBtn.textContent = isDark ? '☀️' : '🌙';
    themeBtn.setAttribute('aria-label', isDark ? 'حالت روشن' : 'حالت تیره');
  };
  syncThemeIcon();
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('nt-theme', next);
      syncThemeIcon();
    });
  }

  // Mobile nav toggle
  const mobBtn = document.getElementById('mobileToggle');
  const mainNav = document.getElementById('mainNav');
  if (mobBtn && mainNav) {
    mobBtn.addEventListener('click', () => mainNav.classList.toggle('open'));
  }

  // Homepage Domain filter pills
  const filterBtns = document.querySelectorAll('.filter-btn');
  const lessonCards = document.querySelectorAll('.lesson-card[data-domain]');
  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.dataset.filter;
      lessonCards.forEach(card => {
        const show = target === 'all' || (card.dataset.domain || '').includes(target);
        card.style.display = show ? '' : 'none';
      });
    });
  });

  // Sidebar syllabus filter
  const sideSearch = document.getElementById('sideSearch');
  if (sideSearch) {
    sideSearch.addEventListener('input', () => {
      const q = sideSearch.value.trim().toLowerCase();
      document.querySelectorAll('#syllabusList li').forEach(li => {
        li.style.display = li.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
  }

  // Auto-generate Live Table of Contents (In this article)
  const tocList = document.getElementById('tocList');
  const articleEl = document.querySelector('.article');
  if (tocList && articleEl) {
    const headings = articleEl.querySelectorAll('h2, h3');
    if (headings.length === 0) {
      const card = tocList.closest('.side-card');
      if (card) card.style.display = 'none';
    } else {
      headings.forEach((h, i) => {
        if (!h.id) h.id = 'sec-' + (i + 1);
        const li = document.createElement('li');
        const a = document.createElement('a');
        a.href = '#' + h.id;
        a.textContent = h.textContent;
        if (h.tagName === 'H3') a.style.paddingRight = '1.5rem';
        li.appendChild(a);
        tocList.appendChild(li);
      });
      const tocLinks = tocList.querySelectorAll('a');
      const obs = new IntersectionObserver(entries => {
        entries.forEach(e => {
          if (e.isIntersecting) {
            tocLinks.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + e.target.id));
          }
        });
      }, { rootMargin: '-90px 0px -70% 0px' });
      headings.forEach(h => obs.observe(h));
    }
  }

  // Copy page link button
  const copyLinkBtn = document.getElementById('copyLinkBtn');
  if (copyLinkBtn) {
    copyLinkBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        copyLinkBtn.textContent = 'لینک کپی شد ✓';
        setTimeout(() => (copyLinkBtn.textContent = '🔗 کپی لینک'), 1600);
      } catch {}
    });
  }

  // Wrap tables for horizontal scroll
  document.querySelectorAll('.article table').forEach(t => {
    const w = document.createElement('div');
    w.className = 'table-wrap';
    t.parentNode.insertBefore(w, t);
    w.appendChild(t);
  });

  // Convert fenced ```mermaid into <div class="mermaid">
  document.querySelectorAll('.article pre > code.language-mermaid').forEach(code => {
    const pre = code.parentElement;
    const div = document.createElement('div');
    div.className = 'mermaid';
    div.textContent = code.textContent;
    pre.replaceWith(div);
  });

  // Add copy buttons to code blocks
  document.querySelectorAll('.article pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const b = document.createElement('button');
    b.className = 'copy-btn';
    b.type = 'button';
    b.textContent = 'کپی کد';
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText);
        b.textContent = 'کپی شد ✓';
        setTimeout(() => (b.textContent = 'کپی کد'), 1400);
      } catch {}
    });
    wrap.appendChild(b);
  });

  // Global Search Modal
  const modal = document.getElementById('searchModal');
  const openSearch = document.getElementById('openSearch');
  const searchInput = document.getElementById('globalSearchInput');
  const searchResults = document.getElementById('globalSearchResults');
  const indexData = window.__NT_SEARCH__ || [];

  const renderSearch = (query) => {
    if (!searchResults) return;
    const q = query.trim().toLowerCase();
    const hits = q
      ? indexData.filter(item =>
          (item.title + ' ' + item.summary + ' ' + item.domain).toLowerCase().includes(q)
        )
      : indexData.slice(0, 8);
    searchResults.innerHTML = hits.length
      ? hits.map(h => `<li><a href="${h.url}"><strong>${h.title}</strong><small>${h.domain} — ${h.summary}</small></a></li>`).join('')
      : '<li style="padding:.8rem;color:var(--fg-muted)">موردی پیدا نشد.</li>';
  };

  if (openSearch && modal && searchInput) {
    openSearch.addEventListener('click', () => {
      modal.classList.add('open');
      renderSearch('');
      setTimeout(() => searchInput.focus(), 40);
    });
    modal.addEventListener('click', e => {
      if (e.target === modal) modal.classList.remove('open');
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') modal.classList.remove('open');
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        modal.classList.add('open');
        renderSearch('');
        setTimeout(() => searchInput.focus(), 40);
      }
    });
    searchInput.addEventListener('input', () => renderSearch(searchInput.value));
  }
})();
"""


HERO_SVG = """<svg viewBox="0 0 560 360" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="دیاگرام معماری شبکه‌ی شرکت NovaTech">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b032d"/>
      <stop offset="100%" stop-color="#1d1157"/>
    </linearGradient>
    <linearGradient id="goldGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fcbf17"/>
      <stop offset="100%" stop-color="#ffd966"/>
    </linearGradient>
  </defs>
  <rect width="560" height="360" rx="18" fill="url(#bgGrad)"/>
  <circle cx="480" cy="60" r="110" fill="#fcbf17" fill-opacity="0.09"/>
  <circle cx="70" cy="310" r="100" fill="#25b577" fill-opacity="0.10"/>

  <!-- Connection lines -->
  <line x1="280" y1="74" x2="280" y2="142" stroke="#fcbf17" stroke-width="2.5"/>
  <line x1="280" y1="74" x2="455" y2="142" stroke="#38bdf8" stroke-width="2" stroke-dasharray="6 5"/>
  <line x1="280" y1="74" x2="105" y2="142" stroke="#25b577" stroke-width="2"/>
  <line x1="280" y1="194" x2="110" y2="262" stroke="#a5b4fc" stroke-width="2"/>
  <line x1="280" y1="194" x2="280" y2="262" stroke="#a5b4fc" stroke-width="2"/>
  <line x1="280" y1="194" x2="450" y2="262" stroke="#a5b4fc" stroke-width="2"/>

  <!-- Top: Border Firewall / HQ-R1 -->
  <rect x="175" y="28" width="210" height="48" rx="12" fill="url(#goldGrad)"/>
  <text x="280" y="50" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="900" font-size="13" fill="#0b032d">HQ-R1 • Firewall + NAT</text>
  <text x="280" y="66" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10.5" fill="#0b032d">203.0.113.2/30 • OSPF</text>

  <!-- Middle Left: DMZ -->
  <rect x="28" y="142" width="154" height="52" rx="12" fill="#181048" stroke="#25b577" stroke-width="1.6"/>
  <text x="105" y="164" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="12" fill="#ffffff">DMZ • VLAN 50</text>
  <text x="105" y="182" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="#34d399">10.10.2.35 :443</text>

  <!-- Middle Center: Core L3 Switch -->
  <rect x="198" y="142" width="164" height="52" rx="12" fill="#24099a" stroke="#fcbf17" stroke-width="2"/>
  <text x="280" y="164" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="12.5" fill="#ffffff">HQ-Core (L3 Switch)</text>
  <text x="280" y="182" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="#fcbf17">LACP + RSTP + SVIs</text>

  <!-- Middle Right: Shiraz Branch VPN -->
  <rect x="378" y="142" width="154" height="52" rx="12" fill="#181048" stroke="#38bdf8" stroke-width="1.6"/>
  <text x="455" y="164" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="12" fill="#ffffff">شعبه‌ی شیراز (VPN)</text>
  <text x="455" y="182" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="#7dd3fc">10.20.0.0/27 IPsec</text>

  <!-- Bottom 3 Floors -->
  <rect x="28" y="262" width="158" height="62" rx="12" fill="#140d3a" stroke="#6366f1" stroke-width="1.4"/>
  <text x="107" y="286" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="11.5" fill="#ffffff">طبقه ۱ • SW-F1</text>
  <text x="107" y="307" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#c7d2fe">VLAN 30 Finance • 60 Guest</text>

  <rect x="201" y="262" width="158" height="62" rx="12" fill="#140d3a" stroke="#6366f1" stroke-width="1.4"/>
  <text x="280" y="286" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="11.5" fill="#ffffff">طبقه ۲ • SW-F2</text>
  <text x="280" y="307" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#c7d2fe">VLAN 20 Engineering /26</text>

  <rect x="374" y="262" width="158" height="62" rx="12" fill="#140d3a" stroke="#fcbf17" stroke-width="1.4"/>
  <text x="453" y="286" text-anchor="middle" font-family="Vazirmatn, sans-serif" font-weight="800" font-size="11.5" fill="#ffffff">طبقه ۳ • SW-F3</text>
  <text x="453" y="307" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="#fde68a">VLAN 10 IT • VLAN 40 Srv</text>
</svg>"""


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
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
    return max(3, math.ceil(words / 180))


def chapter_badge_num(slug: str) -> str:
    m = re.match(r"^(\d+)-", slug)
    return m.group(1) if m else "LAB"


def extract_faq_pairs(body: str) -> list[tuple[str, str]]:
    """Extract Q&A pairs from '## ❓ پرسش‌های متداول...' sections for FAQPage JSON-LD."""
    m = re.search(r"^##\s+.*پرسش‌های متداول[^\n]*\n([\s\S]*)$", body, re.M)
    if not m:
        return []
    sec = m.group(1)
    # Stop at next h2 or horizontal rule if any
    sec = re.split(r"\n(?:##\s+|---)\s*", sec)[0]
    pairs: list[tuple[str, str]] = []
    for qm in re.finditer(r"\*\*([^*]+؟)\*\*\s*\n([^\n]+(?:\n(?!\*\*)[^\n]+)*)", sec):
        q = qm.group(1).strip()
        a = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", qm.group(2).strip())
        a = re.sub(r"[`*]", "", a)
        a = re.sub(r"\s+", " ", a)
        if q and a:
            pairs.append((q, a))
    return pairs


def convert_markdown(body: str, src_path: Path, src_to_href: dict[Path, str]) -> str:
    # Ensure Markdown inside <details> blocks (e.g. exercise answers) is parsed to HTML
    body = re.sub(r"<details(\s*>)", r'<details markdown="1"\1', body)
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "attr_list", "md_in_html", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode}},
    )
    rendered = md.convert(body)

    def rewrite_md_href(m: re.Match[str]) -> str:
        target = m.group(1) + ".md"
        anchor = m.group(2) or ""
        resolved = (src_path.parent / target).resolve()
        if resolved in src_to_href:
            return f'href="{src_to_href[resolved]}{anchor}"'
        return m.group(0)

    rendered = re.sub(
        r'href="((?!https?:|mailto:)[^"#]+)\.md(#[^"]*)?"',
        rewrite_md_href,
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
        clean_path = f"/{url_prefix}/{p.stem}/"
        pages.append(
            {
                "src": p,
                "slug": p.stem,
                "num": chapter_badge_num(p.stem),
                "url_prefix": url_prefix,
                "out_rel": f"{url_prefix}/{p.stem}/index.html",
                "href": clean_path,
                "canonical": f"{SITE_URL}{clean_path}",
                "title": title,
                "domain": meta.get("domain", "CompTIA Network+"),
                "summary": meta.get("summary", SITE_TAGLINE),
                "notes_ref": meta.get("notes", ""),
                "minutes": reading_minutes(body),
                "body": body,
                "has_mermaid": "```mermaid" in body,
                "has_math": bool(re.search(r"(?<!\\)\$[^$\n]+\$", body)),
            }
        )
    return pages


def render_shell(
    title: str,
    meta_title: str,
    description: str,
    canonical_url: str,
    body_html: str,
    root_prefix: str,
    search_json: str,
    json_ld_objects: list[dict[str, Any]],
    active_nav: str = "",
    og_type: str = "website",
    keywords: str = "CompTIA Network+, N10-009, آموزش شبکه, سابنتینگ, VLSM, VLAN, OSPF, لینوکس, DevOps, naeim-tech",
    include_mermaid: bool = False,
    include_math: bool = False,
    noindex: bool = False,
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

    robots_val = "noindex, follow" if noindex else "index, follow, max-image-preview:large, max-snippet:-1"
    og_image = f"{SITE_URL}/assets/og-banner.png"
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in json_ld_objects
    )

    def nav_cls(key: str) -> str:
        return ' class="active"' if active_nav == key else ""

    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(meta_title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="keywords" content="{html.escape(keywords)}">
  <meta name="author" content="{AUTHOR_NAME}">
  <meta name="robots" content="{robots_val}">
  <meta name="theme-color" content="#0b032d">
  <link rel="canonical" href="{html.escape(canonical_url)}">
  <link rel="alternate" type="application/rss+xml" title="{SITE_NAME} RSS" href="{SITE_URL}/feed.xml">
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>

  <!-- Open Graph / Social SEO -->
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="fa_IR">
  <meta property="og:site_name" content="{SITE_NAME} ({SITE_NAME_EN})">
  <meta property="og:title" content="{html.escape(meta_title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{html.escape(canonical_url)}">
  <meta property="og:image" content="{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(meta_title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_image}">

  <link rel="stylesheet" href="/assets/style.css">
  {math_head}
  {ld_scripts}
</head>
<body>
  <header id="siteHeader" class="site-header">
    <div class="header-inner">
      <a class="brand" href="/" aria-label="{SITE_NAME}">
        <span class="brand-mark">NT</span>
        <span>
          {SITE_NAME}
          <span class="brand-sub">{SITE_DOMAIN}</span>
        </span>
      </a>
      <nav id="mainNav" class="main-nav" aria-label="منوی اصلی">
        <a{nav_cls('home')} href="/">خانه</a>
        <a{nav_cls('network-plus')} href="/courses/network-plus/00-roadmap-and-scenario/">دوره‌ی +Network</a>
        <a{nav_cls('labs')} href="/courses/labs/novatech-capstone-lab/">پروژه‌ی NovaTech</a>
        <a href="/#syllabus">فهرست مقالات</a>
        <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener">گیت‌هاب</a>
      </nav>
      <div class="header-actions">
        <button id="openSearch" class="icon-btn" type="button" title="جستجو (Ctrl+K)" aria-label="جستجو در سایت">🔍</button>
        <button id="themeToggle" class="icon-btn" type="button" title="تغییر تم" aria-label="تغییر تم">🌙</button>
        <a class="btn btn-dark header-cta" href="/courses/network-plus/00-roadmap-and-scenario/">شروع رایگان دوره</a>
        <button id="mobileToggle" class="icon-btn mobile-toggle" type="button" aria-label="باز کردن منو">☰</button>
      </div>
    </div>
  </header>

  <div class="ambient-wrap">
    {body_html}
  </div>

  <footer class="site-footer">
    <div class="footer-grid">
      <div class="footer-col">
        <a class="brand" href="/">
          <span class="brand-mark">NT</span>
          <span>{SITE_NAME}</span>
        </a>
        <p>
          آکادمی شخصی و وبلاگ فنی مسیر مهندسی شبکه، لینوکس و DevOps. تمام مقالات بر پایه‌ی جزوات واقعی،
          سرفصل‌های استاندارد جهانی (CompTIA Network+ N10-009) و یک سناریوی عملی یکپارچه نوشته شده‌اند تا یادگیری
          عمیق، کاربردی و رایگان در دسترس همه باشد.
        </p>
      </div>
      <div class="footer-col">
        <h4>دوره‌های آموزشی</h4>
        <ul>
          <li><a href="/courses/network-plus/00-roadmap-and-scenario/">دوره‌ی جامع CompTIA Network+</a></li>
          <li><a href="/courses/labs/novatech-capstone-lab/">لابراتوار یکپارچه‌ی NovaTech</a></li>
          <li><a href="/#courses">دوره‌ی لینوکس LPIC-1 (به‌زودی)</a></li>
          <li><a href="/#courses">دوره‌ی مهندسی DevOps (به‌زودی)</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>دسترسی سریع</h4>
        <ul>
          <li><a href="/courses/network-plus/04-ipv4-subnetting-and-vlsm/">آموزش سابنتینگ و VLSM</a></li>
          <li><a href="/courses/network-plus/06-switching-and-vlans/">سوییچینگ، VLAN و Trunking</a></li>
          <li><a href="/courses/network-plus/10-network-security-and-vpn/">امنیت شبکه، فایروال و VPN</a></li>
          <li><a href="/courses/network-plus/12-network-troubleshooting/">متدولوژی عیب‌یابی CompTIA</a></li>
          <li><a href="/sitemap.xml">نقشه‌ی سایت (Sitemap)</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© ۲۰۲۵–۲۰۲۶ {SITE_NAME} ({SITE_DOMAIN}) — منتشرشده با عشق برای جامعه‌ی مهندسی فارسی</span>
      <div class="social-pill">
        <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener">GitHub</a>
        <a href="/feed.xml">RSS</a>
        <a href="/sitemap.xml">Sitemap</a>
      </div>
    </div>
  </footer>

  <!-- Instant Global Search Modal -->
  <div id="searchModal" class="search-modal" role="dialog" aria-modal="true" aria-label="جستجو در مقالات">
    <div class="search-box">
      <input id="globalSearchInput" type="search" placeholder="جستجو در عنوان و مباحث (مثلاً VLSM، OSPF، VLAN، DNS…)" autocomplete="off">
      <ul id="globalSearchResults" class="search-results"></ul>
    </div>
  </div>

  <script>window.__NT_SEARCH__ = {search_json};</script>
  <script src="/assets/app.js"></script>
  {mermaid_tag}
  {math_script}
</body>
</html>
"""


def write_seo_files(urls: list[tuple[str, str, str]], pages: list[dict[str, Any]]) -> None:
    """Write sitemap.xml, robots.txt, and feed.xml (RSS 2.0) at repository root."""
    entries = []
    for loc, changefreq, priority in urls:
        entries.append(
            "  <url>\n"
            f"    <loc>{html.escape(loc)}</loc>\n"
            f"    <lastmod>{TODAY_ISO}</lastmod>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            "  </url>"
        )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    robots = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /scripts/\n\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")

    rss_items = []
    pub_date = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    for p in pages:
        rss_items.append(
            "    <item>\n"
            f"      <title>{html.escape(p['title'])}</title>\n"
            f"      <link>{html.escape(p['canonical'])}</link>\n"
            f"      <guid>{html.escape(p['canonical'])}</guid>\n"
            f"      <description>{html.escape(p['summary'])}</description>\n"
            f"      <pubDate>{pub_date}</pubDate>\n"
            "    </item>"
        )
    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        f"    <title>{html.escape(SITE_NAME)} ({SITE_DOMAIN})</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        f"    <description>{html.escape(SITE_TAGLINE)}</description>\n"
        "    <language>fa</language>\n"
        + "\n".join(rss_items)
        + "\n  </channel>\n</rss>\n"
    )
    (ROOT / "feed.xml").write_text(rss, encoding="utf-8")


def build_site() -> int:
    ASSETS_OUT.mkdir(parents=True, exist_ok=True)
    (ASSETS_OUT / "style.css").write_text(CSS_CONTENT, encoding="utf-8")
    (ASSETS_OUT / "app.js").write_text(JS_CONTENT, encoding="utf-8")
    ensure_og_banner_png(ASSETS_OUT / "og-banner.png")

    if COURSES_OUT.exists():
        shutil.rmtree(COURSES_OUT)
    COURSES_OUT.mkdir(parents=True, exist_ok=True)

    net_pages = collect_pages(DOCS / "01-network-plus", "courses/network-plus")
    lab_pages = collect_pages(LABS / "network-plus", "courses/labs")
    all_pages = net_pages + lab_pages
    src_to_href = {p["src"].resolve(): p["href"] for p in all_pages}

    total_minutes = sum(p["minutes"] for p in all_pages)
    sitemap_urls: list[tuple[str, str, str]] = [(f"{SITE_URL}/", "weekly", "1.0")]

    def search_payload() -> str:
        items = [
            {
                "title": p["title"],
                "summary": p["summary"],
                "domain": p["domain"],
                "url": p["href"],
            }
            for p in all_pages
        ]
        return json.dumps(items, ensure_ascii=False)

    built = 0

    # Render Course & Lab Articles as clean directory URLs (.../<slug>/index.html)
    for idx, page in enumerate(all_pages):
        is_lab = page in lab_pages
        out_path = ROOT / page["out_rel"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        root_prefix = "/"
        sitemap_urls.append((page["canonical"], "monthly", "0.9" if is_lab or idx == 0 else "0.85"))

        # Sidebar syllabus links
        syl_items = []
        for item in all_pages:
            cls = ' class="active"' if item is page else ""
            syl_items.append(
                f'<li><a{cls} href="{item["href"]}">{html.escape(item["title"])}</a></li>'
            )

        prev_link = (
            f'<a href="{all_pages[idx - 1]["href"]}">'
            f'<small>← فصل قبلی</small>{html.escape(all_pages[idx - 1]["title"])}</a>'
            if idx > 0
            else "<div></div>"
        )
        next_link = (
            f'<a class="next" href="{all_pages[idx + 1]["href"]}">'
            f'<small>فصل بعدی →</small>{html.escape(all_pages[idx + 1]["title"])}</a>'
            if idx + 1 < len(all_pages)
            else "<div></div>"
        )

        section_label = "لابراتوار یکپارچه" if is_lab else "دوره‌ی CompTIA Network+"
        section_url = (
            "/courses/labs/novatech-capstone-lab/"
            if is_lab
            else "/courses/network-plus/00-roadmap-and-scenario/"
        )
        notes_meta = f'<span>📓 {html.escape(page["notes_ref"])}</span>' if page["notes_ref"] else ""
        content_html = convert_markdown(page["body"], page["src"], src_to_href)

        body_html = f"""
  <div class="article-shell">
    <nav class="breadcrumbs" aria-label="مسیر صفحه">
      <a href="/">خانه</a>
      <span>/</span>
      <a href="{section_url}">{section_label}</a>
      <span>/</span>
      <span aria-current="page">{html.escape(page["title"])}</span>
    </nav>

    <header class="article-hero">
      <div class="article-hero-top">
        <span class="domain-chip">{html.escape(page["domain"])}</span>
        <span class="badge-free">رایگان • فارسی</span>
      </div>
      <h1>{html.escape(page["title"])}</h1>
      <p class="article-hero-summary">{html.escape(page["summary"])}</p>
      <div class="article-meta-bar">
        <span class="author-badge"><span class="author-avatar">ن</span> نویسنده: {AUTHOR_NAME}</span>
        <span>⏱ زمان مطالعه: {page["minutes"]} دقیقه</span>
        {notes_meta}
        <span>🗓 بروزرسانی: {TODAY_ISO}</span>
      </div>
    </header>

    <div class="article-grid">
      <main class="article-main">
        <article class="article">
          {content_html}
        </article>
        <nav class="pager" aria-label="ناوبری بین فصل‌ها">{prev_link}{next_link}</nav>
      </main>

      <aside class="article-aside" aria-label="فهرست و دسترسی سریع">
        <div class="side-card tinted">
          <h3>🏢 پروژه‌ی یکپارچه‌ی NovaTech</h3>
          <p style="margin:0 0 .85rem;font-size:.86rem;color:var(--fg-secondary);line-height:1.85">
            تمام مباحث این فصل بخشی از شبکه‌ی واقعی شرکت نوا تک است.
          </p>
          <a class="btn btn-dark" style="width:100%;font-size:.86rem;padding:.52rem" href="/courses/labs/novatech-capstone-lab/">مشاهده‌ی لابراتوار کامل ←</a>
        </div>

        <div class="side-card">
          <h3>📑 در این مقاله می‌خوانید</h3>
          <ul id="tocList" class="toc-list"></ul>
        </div>

        <div class="side-card">
          <h3>📚 سرفصل‌های دوره‌ی +Network</h3>
          <input id="sideSearch" class="side-search" type="search" placeholder="فیلتر فصل‌ها…" autocomplete="off">
          <ul id="syllabusList" class="syllabus-list">{"".join(syl_items)}</ul>
        </div>

        <div class="side-card">
          <div class="share-row">
            <button id="copyLinkBtn" type="button">🔗 کپی لینک</button>
            <button type="button" onclick="window.scrollTo({{top:0,behavior:'smooth'}})">⬆️ بالا</button>
          </div>
        </div>
      </aside>
    </div>
  </div>
"""

        # Structured Data (TechArticle + BreadcrumbList + optional FAQPage)
        json_ld: list[dict[str, Any]] = [
            {
                "@context": "https://schema.org",
                "@type": "TechArticle",
                "headline": page["title"],
                "description": page["summary"],
                "inLanguage": "fa",
                "datePublished": TODAY_ISO,
                "dateModified": TODAY_ISO,
                "timeRequired": f"PT{page['minutes']}M",
                "image": f"{SITE_URL}/assets/og-banner.png",
                "mainEntityOfPage": {"@type": "WebPage", "@id": page["canonical"]},
                "author": {"@type": "Person", "name": AUTHOR_NAME, "url": SITE_URL},
                "publisher": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
                "isPartOf": {
                    "@type": "Course",
                    "name": "دوره‌ی جامع CompTIA Network+ (N10-009)",
                    "url": f"{SITE_URL}/courses/network-plus/00-roadmap-and-scenario/",
                },
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "خانه", "item": f"{SITE_URL}/"},
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": section_label,
                        "item": f"{SITE_URL}{section_url}",
                    },
                    {"@type": "ListItem", "position": 3, "name": page["title"], "item": page["canonical"]},
                ],
            },
        ]
        faq_pairs = extract_faq_pairs(page["body"])
        if faq_pairs:
            json_ld.append(
                {
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a},
                        }
                        for q, a in faq_pairs
                    ],
                }
            )

        full_html = render_shell(
            title=page["title"],
            meta_title=f"{page['title']} | دوره‌ی CompTIA Network+ — {SITE_NAME}",
            description=page["summary"],
            canonical_url=page["canonical"],
            body_html=body_html,
            root_prefix=root_prefix,
            search_json=search_payload(),
            json_ld_objects=json_ld,
            active_nav="labs" if is_lab else "network-plus",
            og_type="article",
            include_mermaid=page["has_mermaid"],
            include_math=page["has_math"],
        )
        out_path.write_text(full_html, encoding="utf-8")
        built += 1

    # Render Homepage (index.html)
    course_cards = []
    for c in COURSES:
        is_active = c["status"] == "active" and bool(net_pages)
        badge = f'<span class="badge-free">{c["price_label"]}</span>' if is_active else f'<span class="badge-soon">{c["price_label"]}</span>'
        cta = (
            f'<a class="btn btn-dark course-cta" href="{net_pages[0]["href"]}">مشاهده و شروع دوره ←</a>'
            if is_active
            else '<span class="btn btn-outline course-cta" style="opacity:.6;cursor:default">در حال تدوین</span>'
        )
        meta_count = f"{len(net_pages)} فصل + لابراتوار" if is_active else "به‌زودی"
        course_cards.append(
            f'<article class="course-card" style="--card-accent:{c["accent"]}">'
            f'  <div class="course-banner"><div class="course-emblem">{c["icon"]}</div></div>'
            f'  <div class="course-body">'
            f'    <div class="course-title-row"><h3>{html.escape(c["title"])}</h3>{badge}</div>'
            f'    <p class="course-desc">{html.escape(c["desc"])}</p>'
            f'    <div class="course-meta-row">'
            f'      <span>📊 {c["level"]}</span>'
            f'      <span>📘 {meta_count}</span>'
            f'      <span>📝 {c["format"]}</span>'
            f'    </div>'
            f'    {cta}'
            f'  </div>'
            f'</article>'
        )

    lesson_cards = []
    for p in all_pages:
        lesson_cards.append(
            f'<a class="lesson-card" href="{p["href"]}" data-domain="{html.escape(p["domain"])}">'
            f'  <div class="lesson-num">{html.escape(p["num"])}</div>'
            f'  <div class="lesson-info">'
            f'    <span class="lesson-domain">{html.escape(p["domain"])}</span>'
            f'    <h3>{html.escape(p["title"])}</h3>'
            f'    <p>{html.escape(p["summary"])}</p>'
            f'    <div class="lesson-foot">'
            f'      <span>⏱ حدود {p["minutes"]} دقیقه</span>'
            f'      <span style="color:var(--link)">مطالعه‌ی فصل ←</span>'
            f'    </div>'
            f'  </div>'
            f'</a>'
        )

    first_href = net_pages[0]["href"] if net_pages else "#"
    lab_href = lab_pages[0]["href"] if lab_pages else first_href

    home_body = f"""
  <main class="container">
    <section class="hero-split">
      <div>
        <span class="hero-pill">✨ آکادمی شخصی مهندسی زیرساخت • {SITE_DOMAIN}</span>
        <h1 class="hero-title">یادگیری <mark>شبکه، لینوکس و DevOps</mark> از جزوه‌ی واقعی تا پروژه‌ی سازمانی</h1>
        <p class="hero-desc">
          به‌جای مقالات پراکنده و تئوری خشک، اینجا تمام جزوات دست‌نویس من بر پایه‌ی استاندارد جهانی
          <strong>CompTIA Network+ (N10-009)</strong> تکمیل شده و با مثال، تمرین و لابراتوار در قالب
          طراحی شبکه‌ی واقعی شرکت <strong>نوا تک (NovaTech)</strong> یکپارچه شده‌اند.
        </p>
        <div class="hero-cta">
          <a class="btn btn-primary" href="{first_href}">شروع رایگان دوره‌ی +Network</a>
          <a class="btn btn-outline" href="{lab_href}">🧪 مشاهده‌ی پروژه‌ی NovaTech</a>
        </div>
        <div class="hero-stats">
          <div class="stat-item">
            <div class="stat-icon">📘</div>
            <div><strong>{len(net_pages)} فصل منظم + لابراتوار</strong><span>پوشش ۱۰۰٪ دامنه‌های N10-009</span></div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">⏱</div>
            <div><strong>~{total_minutes} دقیقه مطالعه‌ی خالص</strong><span>همراه با مثال، کد و تمرین حل‌شده</span></div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">🎯</div>
            <div><strong>۱۰۰٪ رایگان و فارسی</strong><span>متن‌باز و به‌روزرسانی مستمر</span></div>
          </div>
        </div>
      </div>

      <div class="hero-visual">
        {HERO_SVG}
      </div>
    </section>

    <section id="courses">
      <div class="section-head">
        <div class="section-head-center"><h2>مسیر و دوره‌های آموزشی</h2></div>
        <a class="btn btn-outline" href="{first_href}">نقشه‌ی راه کامل ←</a>
      </div>
      <div class="course-grid">{"".join(course_cards)}</div>
    </section>

    <section id="capstone">
      <div class="section-head">
        <div class="section-head-center"><h2>سناریوی یکپارچه‌ی واقعی: شرکت نوا تک (NovaTech)</h2></div>
      </div>
      <div class="capstone-card">
        <div>
          <span class="domain-chip">🧪 پروژه‌ی محورِ تمام دوره‌ها</span>
          <h3>یک شبکه‌ی شرکتی ۳ طبقه + شعبه‌ی شیراز؛ ساخته شده فصل‌به‌فصل!</h3>
          <p>
            از فصل اول تا فصل دوازدهم، هر مفهومی که می‌خوانید مستقیم روی شبکه‌ی شرکت NovaTech پیاده‌سازی می‌شود:
            از سابنتینگ VLSM و کابل‌کشی MDF/IDF گرفته تا LACP، RSTP، Inter-VLAN، OSPF، NAT Overload،
            ایزوله‌سازی Guest با ACL، تونل Site-to-Site VPN و ۵ سناریوی عیب‌یابی واقعی در Packet Tracer.
          </p>
          <div class="chip-list">
            <span class="chip">VLSM &amp; IPv6</span>
            <span class="chip">VLAN 802.1Q</span>
            <span class="chip">LACP &amp; RSTP</span>
            <span class="chip">OSPF Area 0</span>
            <span class="chip">NAT / DMZ</span>
            <span class="chip">DHCP Relay</span>
            <span class="chip">ACL &amp; IPsec</span>
            <span class="chip">Syslog / SNMPv3</span>
          </div>
          <a class="btn btn-primary" href="{lab_href}">باز کردن لابراتوار و کانفیگ کامل Cisco IOS ←</a>
        </div>
        <div class="capstone-panel">
          <div><span class="k">HQ-Core#</span> show ip route ospf</div>
          <div><span class="g">O*E2</span> 0.0.0.0/0 via 172.16.0.1</div>
          <div><span class="g">O   </span> 10.10.2.32/28 [110/2] DMZ</div>
          <div style="margin-top:.6rem"><span class="k">SW-F1#</span> show interfaces trunk</div>
          <div>Po1  on  802.1q  trunking  <span class="g">99</span></div>
          <div>Allowed: 10,20,30,60,99</div>
          <div style="margin-top:.6rem"><span class="k">Status:</span> <span class="g">ALL 7 VLANS ONLINE ✓</span></div>
        </div>
      </div>
    </section>

    <section id="syllabus">
      <div class="section-head">
        <div class="section-head-center"><h2>سرفصل‌ها و مقالات دوره‌ی CompTIA Network+</h2></div>
      </div>
      <div class="filter-bar" role="tablist" aria-label="فیلتر بر اساس دامنه‌ی CompTIA">
        <button class="filter-btn active" type="button" data-filter="all">همه‌ی فصل‌ها ({len(all_pages)})</button>
        <button class="filter-btn" type="button" data-filter="Domain 1">Domain 1 • مفاهیم (23%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 2">Domain 2 • پیاده‌سازی (20%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 3">Domain 3 • عملیات (19%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 4">Domain 4 • امنیت (14%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 5">Domain 5 • عیب‌یابی (24%)</button>
        <button class="filter-btn" type="button" data-filter="Capstone">🧪 لابراتوار نهایی</button>
      </div>
      <div class="lesson-grid">{"".join(lesson_cards)}</div>
    </section>
  </main>
"""

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": f"{SITE_NAME} ({SITE_NAME_EN})",
            "url": f"{SITE_URL}/",
            "inLanguage": "fa",
            "description": SITE_TAGLINE,
        },
        {
            "@context": "https://schema.org",
            "@type": "Course",
            "name": "دوره‌ی جامع CompTIA Network+ (N10-009) به زبان فارسی",
            "description": "آموزش رایگان، منظم و پروژه‌محور شبکه‌های کامپیوتری مطابق با ۵ دامنه‌ی رسمی CompTIA Network+ N10-009 همراه با مثال، تمرین و لابراتوار یکپارچه‌ی شرکت NovaTech.",
            "inLanguage": "fa",
            "isAccessibleForFree": True,
            "provider": {"@type": "Organization", "name": SITE_NAME, "sameAs": SITE_URL},
            "hasCourseInstance": {
                "@type": "CourseInstance",
                "courseMode": "online",
                "courseWorkload": f"PT{max(1, total_minutes // 60)}H",
            },
        },
    ]

    (ROOT / "index.html").write_text(
        render_shell(
            title="خانه",
            meta_title=f"{SITE_NAME} | آموزش رایگان و پروژه‌محور شبکه (+Network)، لینوکس و DevOps",
            description=SITE_TAGLINE,
            canonical_url=f"{SITE_URL}/",
            body_html=home_body,
            root_prefix="/",
            search_json=search_payload(),
            json_ld_objects=home_ld,
            active_nav="home",
            og_type="website",
        ),
        encoding="utf-8",
    )
    built += 1

    # 404 Page
    not_found_body = """
  <main class="container" style="text-align:center;padding:6rem 1.5rem">
    <span class="hero-pill">خطای ۴۰۴</span>
    <h1 class="hero-title" style="margin-top:1rem">صفحه‌ای که دنبالش بودید پیدا نشد</h1>
    <p class="hero-desc" style="margin:0 auto 2rem">آدرس را بررسی کنید یا از کلید جستجو (Ctrl+K) برای یافتن فصل مورد نظر استفاده کنید.</p>
    <a class="btn btn-primary" href="/">بازگشت به صفحه‌ی اصلی</a>
  </main>
"""
    (ROOT / "404.html").write_text(
        render_shell(
            title="صفحه پیدا نشد",
            meta_title=f"صفحه پیدا نشد (404) | {SITE_NAME}",
            description="صفحه‌ی مورد نظر در نعیم تک پیدا نشد.",
            canonical_url=f"{SITE_URL}/404.html",
            body_html=not_found_body,
            root_prefix="/",
            search_json=search_payload(),
            json_ld_objects=[],
            noindex=True,
        ),
        encoding="utf-8",
    )
    built += 1

    write_seo_files(sitemap_urls, all_pages)
    print(f"Built {built} HTML page(s) + sitemap.xml ({len(sitemap_urls)} URLs) + feed.xml + robots.txt + og-banner.png")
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
