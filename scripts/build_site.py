"""Static blog & course platform generator for naeim-tech.ir.

Brand identity derived directly from assets/logo.png:
  - Electric Violet (#8136e5) + Cyber Cyan (#02d2fb) + Deep Cosmic Navy (#130829)
  - Crisp white surfaces with subtle violet/cyan ambient glows + full Dark Mode
  - Unique 16:9 cover artwork per chapter & lab (hosted locally in /assets/covers/)
  - Full technical SEO: clean extensionless URLs, canonicals, per-page og:image,
    JSON-LD (WebSite, Course, TechArticle, BreadcrumbList, FAQPage), sitemap.xml,
    feed.xml (RSS 2.0), robots.txt.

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
from pathlib import Path
from typing import Any

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BLOG = DOCS / "blog"
LABS = ROOT / "labs"
ASSETS_OUT = ROOT / "assets"
COVERS_DIR = ASSETS_OUT / "covers"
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
        "level": "از صفر تا پیشرفته",
        "format": "مقاله‌ای + لابراتوار عملی",
        "price_label": "رایگان",
        "status": "active",
        "accent": "#8136e5",
        "icon": "NET+",
        "cover": "/assets/covers/00-roadmap-and-scenario.jpg",
        "desc": "یادگیری عمیق و اصولی شبکه از صفرِ مطلق بر پایه‌ی ۵ دامنه‌ی رسمی CompTIA N10-009؛ از مبنای ۲ و سابنتینگ تا VLAN، OSPF، IPv6، امنیت، مانیتورینگ و پروژه‌ی واقعی NovaTech.",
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
        "accent": "#02d2fb",
        "icon": "LNX",
        "cover": "",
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
        "accent": "#6c24cf",
        "icon": "OPS",
        "cover": "",
        "desc": "کانتینرسازی با Docker، خودکارسازی با Ansible و Terraform، پایپ‌لاین CI/CD و مانیتورینگ کامل زیرساخت NovaTech با Prometheus و Grafana.",
    },
]

CSS_CONTENT = r"""/* ==========================================================================
   Naeim Tech (naeim-tech.ir) — Modern Persian Academy & Technical Blog
   Brand Palette extracted from logo.png:
     - Electric Violet: #8136e5  |  Cyber Cyan: #02d2fb  |  Cosmic Ink: #130829
   ========================================================================== */
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --bg: #ffffff;
  --surface: #ffffff;
  --surface-soft: #f7f5fc;
  --surface-tint: #f3ecff;
  --surface-cyan: #e8fbff;
  --fg: #130829;
  --fg-secondary: rgba(19, 8, 41, 0.76);
  --fg-muted: #675e7d;
  --primary: #8136e5;
  --primary-hover: #6c24cf;
  --primary-active: #5718ad;
  --primary-border: #dac6fc;
  --cyan: #02d2fb;
  --cyan-deep: #0095b8;
  --cyan-border: #a6ecfc;
  --brand-gradient: linear-gradient(135deg, #8136e5 0%, #02d2fb 100%);
  --secondary: #130829;
  --secondary-hover: #24124d;
  --link: #6c24cf;
  --success: #16a36b;
  --badge-bg: #e8fbff;
  --badge-fg: #0082a3;
  --border: #eeeaf7;
  --border-strong: #dfd8ef;
  --code-bg: #160e2e;
  --code-fg: #e8e4f5;
  --inline-code-bg: #f3ecff;
  --inline-code-fg: #6c24cf;
  --shadow-card: 0 18px 42px rgba(19, 8, 41, 0.06);
  --shadow-hover: 0 24px 56px rgba(129, 54, 229, 0.14);
  --shadow-sm: 0 4px 16px rgba(19, 8, 41, 0.045);
  --radius-xl: 26px;
  --radius-lg: 20px;
  --radius-md: 14px;
  --radius-sm: 10px;
}

[data-theme="dark"] {
  --bg: #0b0618;
  --surface: #130b29;
  --surface-soft: #1b1138;
  --surface-tint: rgba(129, 54, 229, 0.18);
  --surface-cyan: rgba(2, 210, 251, 0.12);
  --fg: #f6f4fc;
  --fg-secondary: rgba(246, 244, 252, 0.8);
  --fg-muted: #a49bc0;
  --primary: #9b5cff;
  --primary-hover: #ad77ff;
  --primary-active: #8136e5;
  --primary-border: rgba(155, 92, 255, 0.35);
  --cyan-deep: #38e0ff;
  --cyan-border: rgba(2, 210, 251, 0.32);
  --secondary: #02d2fb;
  --secondary-hover: #38e0ff;
  --link: #38e0ff;
  --badge-bg: rgba(2, 210, 251, 0.15);
  --badge-fg: #5ce7ff;
  --border: rgba(255, 255, 255, 0.08);
  --border-strong: rgba(255, 255, 255, 0.15);
  --code-bg: #070312;
  --code-fg: #e8e4f5;
  --inline-code-bg: rgba(129, 54, 229, 0.24);
  --inline-code-fg: #5ce7ff;
  --shadow-card: 0 18px 42px rgba(0, 0, 0, 0.42);
  --shadow-hover: 0 24px 56px rgba(129, 54, 229, 0.28);
  --shadow-sm: 0 4px 16px rgba(0, 0, 0, 0.3);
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

/* Ambient Soft Glows matching logo Violet + Cyan */
.ambient-wrap {
  position: relative;
  overflow-x: clip;
}
.ambient-wrap::before,
.ambient-wrap::after {
  content: "";
  position: absolute;
  border-radius: 50%;
  filter: blur(120px);
  pointer-events: none;
  z-index: 0;
}
.ambient-wrap::before {
  width: 540px;
  height: 540px;
  top: -140px;
  right: -130px;
  background: rgba(129, 54, 229, 0.16);
}
.ambient-wrap::after {
  width: 480px;
  height: 480px;
  top: 120px;
  left: -140px;
  background: rgba(2, 210, 251, 0.15);
}
[data-theme="dark"] .ambient-wrap::before { background: rgba(129, 54, 229, 0.2); }
[data-theme="dark"] .ambient-wrap::after { background: rgba(2, 210, 251, 0.13); }

/* ================= Sticky Glass Header (Prominent Logo + Top Gradient Strip) ================= */
.site-header {
  position: sticky;
  top: 0;
  z-index: 90;
  height: 90px;
  display: flex;
  align-items: center;
  background: color-mix(in srgb, var(--bg) 72%, transparent);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-top: 3px solid transparent;
  border-image: var(--brand-gradient) 1 0 0 0;
  border-bottom: 1.5px solid var(--border);
  transition: background .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.site-header.is-sticky {
  background: color-mix(in srgb, var(--bg) 90%, transparent);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom-color: var(--primary-border);
  box-shadow: 0 10px 30px rgba(129, 54, 229, 0.08);
}
.read-progress {
  position: fixed;
  top: 90px;
  right: 0;
  height: 3px;
  width: 0;
  background: var(--brand-gradient);
  z-index: 95;
  transition: width 80ms linear;
}
.header-inner {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.25rem;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: .85rem;
  text-decoration: none;
  color: var(--fg);
  font-weight: 900;
  font-size: 1.32rem;
  letter-spacing: -0.015em;
  transition: transform .18s ease;
}
.brand:hover { transform: translateY(-1px); }
.brand-logo-wrap {
  display: grid;
  place-items: center;
  padding: 5px 7px;
  border-radius: 16px;
  background: linear-gradient(145deg, rgba(129, 54, 229, 0.09), rgba(2, 210, 251, 0.1));
  border: 1px solid var(--primary-border);
  box-shadow: 0 6px 18px rgba(129, 54, 229, 0.14);
}
.brand-logo-img {
  height: 58px;
  width: auto;
  object-fit: contain;
  display: block;
  filter: drop-shadow(0 4px 10px rgba(129, 54, 229, 0.25));
}
.footer-logo-img {
  height: 68px;
  width: auto;
  object-fit: contain;
  display: block;
  filter: drop-shadow(0 6px 14px rgba(129, 54, 229, 0.28));
}
.brand-sub {
  display: block;
  font-size: .78rem;
  font-weight: 700;
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  line-height: 1.2;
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
  font-weight: 700;
  font-size: .95rem;
  padding: .5rem .95rem;
  border-radius: 12px;
  transition: color .15s, background .15s, transform .15s;
}
.main-nav a:hover, .main-nav a.active {
  color: var(--primary);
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
  padding: .64rem 1.38rem;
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
  background: var(--brand-gradient);
  color: #ffffff;
  box-shadow: 0 10px 24px rgba(129, 54, 229, 0.28);
}
.btn-primary:hover {
  filter: brightness(1.06);
  transform: translateY(-1px);
  box-shadow: 0 14px 28px rgba(129, 54, 229, 0.36);
}
.btn-dark {
  background: #130829;
  color: #ffffff;
}
.btn-dark:hover {
  background: #8136e5;
  transform: translateY(-1px);
}
[data-theme="dark"] .btn-dark {
  background: var(--primary);
  color: #ffffff;
}
[data-theme="dark"] .btn-dark:hover { background: var(--primary-hover); }

.btn-outline {
  background: var(--surface);
  color: var(--fg);
  border-color: var(--border-strong);
}
.btn-outline:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--surface-tint);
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
  position: relative;
  display: grid;
  grid-template-columns: 1.08fr 0.92fr;
  gap: 2.6rem;
  align-items: center;
  padding: 2.4rem 0 3.6rem;
  background-image: radial-gradient(rgba(129, 54, 229, 0.13) 1px, transparent 1px);
  background-size: 24px 24px;
  border-radius: 32px;
}
[data-theme="dark"] .hero-split {
  background-image: radial-gradient(rgba(2, 210, 251, 0.14) 1px, transparent 1px);
}
.hero-pill {
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  padding: .32rem .95rem;
  border-radius: 999px;
  font-size: .84rem;
  font-weight: 700;
  margin-bottom: 1.1rem;
}
.hero-title {
  margin: 0 0 1.1rem;
  font-size: clamp(1.9rem, 3.6vw, 2.68rem);
  font-weight: 900;
  line-height: 1.55;
  letter-spacing: -0.02em;
}
.hero-title mark {
  background: linear-gradient(120deg, #8136e5 0%, #02d2fb 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  padding: 0;
}
.hero-desc {
  margin: 0 0 1.7rem;
  font-size: 1.03rem;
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
  gap: 1.4rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border);
}
.stat-item {
  display: flex;
  align-items: center;
  gap: .6rem;
}
.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  display: grid;
  place-items: center;
  font-size: 1.05rem;
}
.stat-item strong { display: block; font-size: .95rem; line-height: 1.3; }
.stat-item span { font-size: .8rem; color: var(--fg-muted); }

.hero-visual {
  position: relative;
  background: linear-gradient(145deg, #1b0b3d, #0f0724);
  border: 2px solid transparent;
  background-clip: padding-box;
  border-radius: 28px;
  padding: .75rem;
  box-shadow: 0 28px 65px rgba(129, 54, 229, 0.28), 0 0 0 1.5px rgba(2, 210, 251, 0.35);
  overflow: hidden;
  transition: transform .25s ease, box-shadow .25s ease;
}
.hero-visual:hover {
  transform: translateY(-4px);
  box-shadow: 0 34px 74px rgba(129, 54, 229, 0.36), 0 0 0 2px rgba(2, 210, 251, 0.55);
}
.hero-floating-tag {
  position: absolute;
  top: 1.35rem;
  right: 1.35rem;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  background: rgba(19, 8, 41, 0.82);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(2, 210, 251, 0.45);
  color: #ffffff;
  padding: .3rem .8rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 700;
}
.hero-floating-tag img {
  width: 18px !important;
  height: 22px !important;
  aspect-ratio: auto !important;
  border-radius: 0 !important;
  object-fit: contain !important;
}
.hero-visual img {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  display: block;
  border-radius: 20px;
}
.hero-caption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: .75rem;
  padding: .75rem .85rem .35rem;
  color: #e8e4f5;
  font-size: .82rem;
}
.hero-caption span.dot {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  color: #02d2fb;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
}

/* ================= Section Headings ================= */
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
  width: 36px;
  height: 5px;
  border-radius: 999px;
  background: var(--brand-gradient);
  flex-shrink: 0;
}
.section-head h2 {
  margin: 0;
  font-size: clamp(1.35rem, 2.3vw, 1.75rem);
  font-weight: 900;
  line-height: 1.5;
}

/* ================= Course Cards (3-col Elevated Cards) ================= */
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
  height: 195px;
  background:
    radial-gradient(circle at 20% 25%, rgba(2, 210, 251, 0.22), transparent 55%),
    radial-gradient(circle at 80% 75%, rgba(129, 54, 229, 0.38), transparent 58%),
    linear-gradient(135deg, #130829 0%, #241052 100%);
  display: grid;
  place-items: center;
  overflow: hidden;
}
.course-banner img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform .35s ease;
}
.course-card:hover .course-banner img { transform: scale(1.05); }
.course-banner::before {
  content: "";
  position: absolute;
  width: 230px;
  height: 230px;
  border-radius: 50%;
  border: 1.5px dashed rgba(2, 210, 251, 0.3);
  pointer-events: none;
}
.course-banner::after {
  content: "";
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255,255,255,0.12) 1px, transparent 1px);
  background-size: 18px 18px;
  opacity: .35;
  pointer-events: none;
}
.course-emblem {
  position: relative;
  z-index: 1;
  width: 80px;
  height: 80px;
  border-radius: 22px;
  background: rgba(19, 8, 41, 0.88);
  border: 2px solid var(--card-accent, #8136e5);
  box-shadow: 0 0 32px rgba(2, 210, 251, 0.24), 0 12px 26px rgba(0, 0, 0, 0.45);
  display: grid;
  place-items: center;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 800;
  font-size: 1.2rem;
  color: #02d2fb;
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
  background: var(--badge-bg);
  color: var(--badge-fg);
  border: 1px solid var(--cyan-border);
  padding: .18rem .72rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 700;
}
.badge-soon {
  flex-shrink: 0;
  background: var(--surface-soft);
  color: var(--fg-muted);
  border: 1px solid var(--border-strong);
  padding: .18rem .72rem;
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

/* ================= Featured Capstone Card ================= */
.capstone-card {
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: 1.15fr 0.85fr;
  gap: 2rem;
  align-items: center;
  background: var(--surface);
  border: 1.5px solid var(--primary-border);
  border-radius: var(--radius-xl);
  padding: 2.2rem 2.3rem;
  box-shadow: var(--shadow-card);
  margin-top: 1rem;
}
.capstone-card::before {
  content: "";
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  height: 4px;
  background: var(--brand-gradient);
}
.capstone-card h3 {
  margin: .5rem 0 .7rem;
  font-size: 1.42rem;
  font-weight: 900;
  line-height: 1.55;
}
.capstone-card p {
  margin: 0 0 1.2rem;
  color: var(--fg-secondary);
  font-size: .95rem;
}
.chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: .45rem;
  margin-bottom: 1.4rem;
}
.chip {
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  padding: .22rem .75rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', 'Vazirmatn', sans-serif;
}
.capstone-panel {
  background: #130829;
  color: #f6f4fc;
  border-radius: 20px;
  padding: 1.35rem;
  font-family: 'JetBrains Mono', monospace;
  direction: ltr;
  text-align: left;
  font-size: .82rem;
  line-height: 1.75;
  border: 2px solid rgba(2, 210, 251, 0.35);
}
.capstone-panel .k { color: #02d2fb; font-weight: 700; }
.capstone-panel .g { color: #a78bfa; font-weight: 700; }

/* ================= Domain Filter Pills & Lesson Cards with Covers ================= */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: .55rem;
  margin-bottom: 1.6rem;
}
.filter-btn {
  padding: .44rem 1.05rem;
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
.filter-btn:hover { border-color: var(--primary); color: var(--primary); }
.filter-btn.active {
  background: var(--brand-gradient);
  border-color: transparent;
  color: #ffffff;
}

.lesson-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.35rem;
}
.lesson-card {
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-lg);
  overflow: hidden;
  text-decoration: none;
  color: inherit;
  box-shadow: var(--shadow-sm);
  transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.lesson-card:hover {
  transform: translateY(-4px);
  border-color: var(--primary);
  box-shadow: var(--shadow-hover);
}
.lesson-thumb {
  position: relative;
  aspect-ratio: 16 / 9;
  background: #130829;
  overflow: hidden;
}
.lesson-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform .35s ease;
}
.lesson-card:hover .lesson-thumb img { transform: scale(1.04); }
.lesson-num-badge {
  position: absolute;
  top: .75rem;
  right: .75rem;
  background: rgba(19, 8, 41, 0.82);
  backdrop-filter: blur(8px);
  color: #02d2fb;
  border: 1px solid rgba(2, 210, 251, 0.45);
  padding: .16rem .62rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 800;
  font-family: 'JetBrains Mono', 'Vazirmatn', sans-serif;
}
.lesson-info {
  padding: 1.15rem 1.25rem 1.25rem;
  display: flex;
  flex-direction: column;
  flex: 1;
}
.lesson-domain {
  display: inline-block;
  font-size: .75rem;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: .3rem;
}
.lesson-info h3 {
  margin: 0 0 .4rem;
  font-size: .98rem;
  font-weight: 800;
  line-height: 1.65;
}
.lesson-info p {
  margin: 0 0 .85rem;
  font-size: .85rem;
  color: var(--fg-muted);
  line-height: 1.85;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.lesson-foot {
  margin-top: auto;
  padding-top: .65rem;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: .8rem;
  color: var(--fg-muted);
  font-weight: 600;
}

/* ================= Article / Course Detail Layout ================= */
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
.breadcrumbs a:hover { color: var(--primary); }
.breadcrumbs span[aria-current="page"] { color: var(--fg); font-weight: 700; }

/* Split Article Hero with Cover Image */
.article-hero {
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 2rem;
  align-items: center;
  background: var(--surface);
  border: 1.5px solid var(--primary-border);
  border-radius: var(--radius-xl);
  padding: 2rem 2.2rem;
  box-shadow: var(--shadow-card);
  margin-bottom: 2rem;
}
.article-hero::before {
  content: "";
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  height: 4px;
  background: var(--brand-gradient);
}
.article-hero-cover {
  border-radius: 18px;
  overflow: hidden;
  border: 2px solid var(--primary-border);
  background: #130829;
  box-shadow: 0 14px 34px rgba(129, 54, 229, 0.16);
}
.article-hero-cover img {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  display: block;
}
.article-hero-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .65rem;
  margin-bottom: .85rem;
}
.domain-chip {
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  padding: .22rem .82rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 700;
}
.article-hero h1 {
  margin: 0 0 .8rem;
  font-size: clamp(1.45rem, 2.5vw, 2rem);
  font-weight: 900;
  line-height: 1.55;
}
.article-hero-summary {
  margin: 0 0 1.2rem;
  color: var(--fg-secondary);
  font-size: .96rem;
}
.article-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .85rem 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
  font-size: .84rem;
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
  background: var(--brand-gradient);
  color: #ffffff;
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
.article > h1:first-child { display: none; }
.article h2 {
  margin: 2.6rem 0 1rem;
  padding-bottom: .5rem;
  border-bottom: 2px solid var(--border);
  font-size: 1.46rem;
  font-weight: 900;
  line-height: 1.55;
  scroll-margin-top: 96px;
}
.article h3 {
  margin: 1.8rem 0 .7rem;
  font-size: 1.15rem;
  font-weight: 800;
  color: var(--primary);
  scroll-margin-top: 96px;
}
.article p { margin: 0 0 1.45rem; }
.article ul, .article ol { padding-right: 1.5rem; margin: 0 0 1.45rem; }
.article li { margin: .45rem 0; }
.article a { color: var(--link); text-decoration: underline; text-underline-offset: 4px; font-weight: 600; }
.article a:hover { color: var(--cyan-deep); }
.article hr { border: 0; border-top: 1.5px solid var(--border); margin: 2.2rem 0; }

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
  border: 1px solid rgba(129, 54, 229, 0.25);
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
.copy-btn:hover { background: var(--cyan); color: #130829; border-color: var(--cyan); }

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
.article th { background: var(--surface-tint); font-weight: 800; color: var(--fg); }
.article tr:last-child td { border-bottom: 0; }
.article tr:nth-child(even) td { background: color-mix(in srgb, var(--surface-soft) 55%, transparent); }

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
  color: var(--primary);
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

/* ================= Sticky Left Sidebar ================= */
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
  background: linear-gradient(145deg, var(--surface-tint), var(--surface-cyan));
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
  color: var(--primary);
  font-weight: 700;
  border-right-color: var(--cyan);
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
  color: var(--primary);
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
.share-row button:hover { border-color: var(--primary); background: var(--surface-tint); color: var(--primary); }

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
  background: rgba(19, 8, 41, 0.58);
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
  border: 1.5px solid var(--primary-border);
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

/* ================= Footer with Violet-Cyan Signature Bar ================= */
.site-footer {
  position: relative;
  background: linear-gradient(180deg, rgba(243,236,255,0.22), rgba(243,236,255,0.68) 55%, rgba(232,251,255,0.3));
  border-top: 1px solid var(--border-strong);
  padding: 4rem 1.5rem 2.2rem;
}
.site-footer::after {
  content: "";
  display: block;
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 8px;
  background: var(--brand-gradient);
}
[data-theme="dark"] .site-footer {
  background: linear-gradient(180deg, rgba(27,17,56,0.35), rgba(27,17,56,0.85) 55%, rgba(19,11,41,0.7));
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
.footer-col a:hover { color: var(--primary); }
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
  gap: .4rem;
  background: #130829;
  padding: .35rem .7rem;
  border-radius: 999px;
  border: 1px solid rgba(129, 54, 229, 0.4);
}
.social-pill a {
  color: #ffffff;
  text-decoration: none;
  font-size: .8rem;
  font-weight: 700;
  padding: .2rem .6rem;
  border-radius: 999px;
}
.social-pill a:hover { background: var(--brand-gradient); color: #ffffff; }

/* ================= Responsive ================= */
@media (max-width: 1080px) {
  .hero-split, .capstone-card, .article-grid, .article-hero { grid-template-columns: 1fr; }
  .course-grid, .lesson-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .article-aside { position: static; }
  .footer-grid { grid-template-columns: 1fr 1fr; }
}
@media (max-width: 720px) {
  .site-header { height: 78px; }
  .read-progress { top: 78px; }
  .brand-logo-img { height: 48px; }
  .brand { font-size: 1.12rem; gap: .6rem; }
  .main-nav {
    display: none;
    position: absolute;
    top: 78px;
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
  .article-main, .article-hero { padding: 1.35rem 1.15rem; }
}
"""

JS_CONTENT = r"""(() => {
  const root = document.documentElement;
  const saved = localStorage.getItem('nt-theme');
  if (saved) root.setAttribute('data-theme', saved);

  // Sticky glass header + Reading Progress Bar
  const header = document.getElementById('siteHeader');
  const progress = document.getElementById('readProgress');
  const onScrollHeader = () => {
    if (header) header.classList.toggle('is-sticky', window.scrollY > 12);
    if (progress) {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      progress.style.width = h > 0 ? Math.min(100, (window.scrollY / h) * 100) + '%' : '0%';
    }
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

  // Auto-generate Live Table of Contents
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
    return f"فصل {m.group(1)}" if m else "لابراتوار"


def extract_faq_pairs(body: str) -> list[tuple[str, str]]:
    m = re.search(r"^##\s+.*پرسش‌های متداول[^\n]*\n([\s\S]*)$", body, re.M)
    if not m:
        return []
    sec = re.split(r"\n(?:##\s+|---)\s*", m.group(1))[0]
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


def find_cover_path(slug: str) -> str:
    for ext in ("jpg", "jpeg", "png", "webp"):
        if (COVERS_DIR / f"{slug}.{ext}").exists():
            return f"/assets/covers/{slug}.{ext}"
    return "/assets/covers/novatech-capstone-lab.jpg"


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
                "cover": find_cover_path(p.stem),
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
    search_json: str,
    json_ld_objects: list[dict[str, Any]],
    og_image_path: str = "/assets/covers/novatech-capstone-lab.jpg",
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
    og_image = f"{SITE_URL}{og_image_path}"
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
  <meta name="theme-color" content="#8136e5">
  <link rel="canonical" href="{html.escape(canonical_url)}">
  <link rel="alternate" type="application/rss+xml" title="{SITE_NAME} RSS" href="{SITE_URL}/feed.xml">
  <link rel="icon" type="image/png" href="/assets/favicon.png">
  <link rel="apple-touch-icon" href="/assets/logo.png">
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
        <span class="brand-logo-wrap">
          <img class="brand-logo-img" src="/assets/logo.png" alt="لوگوی {SITE_NAME}" width="48" height="58">
        </span>
        <span>
          {SITE_NAME}
          <span class="brand-sub">{SITE_DOMAIN}</span>
        </span>
      </a>
      <nav id="mainNav" class="main-nav" aria-label="منوی اصلی">
        <a{nav_cls('home')} href="/">خانه</a>
        <a{nav_cls('network-plus')} href="/courses/network-plus/00-roadmap-and-scenario/">دوره‌ی +Network</a>
        <a{nav_cls('labs')} href="/courses/labs/novatech-capstone-lab/">پروژه‌ی NovaTech</a>
        <a{nav_cls('blog')} href="/#blog">مقالات تخصصی</a>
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
  <div id="readProgress" class="read-progress" aria-hidden="true"></div>

  <div class="ambient-wrap">
    {body_html}
  </div>

  <footer class="site-footer">
    <div class="footer-grid">
      <div class="footer-col">
        <a class="brand" href="/">
          <span class="brand-logo-wrap">
            <img class="footer-logo-img" src="/assets/logo.png" alt="لوگوی {SITE_NAME}" width="56" height="68">
          </span>
          <span>
            {SITE_NAME}
            <span class="brand-sub">{SITE_DOMAIN}</span>
          </span>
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
          <li><a href="/blog/freeipa-complete-guide/">راهنمای جامع FreeIPA در لینوکس</a></li>
          <li><a href="/courses/network-plus/04-ipv4-subnetting-and-vlsm/">آموزش سابنتینگ و VLSM</a></li>
          <li><a href="/courses/network-plus/06-switching-and-vlans/">سوییچینگ، VLAN و Trunking</a></li>
          <li><a href="/courses/network-plus/10-network-security-and-vpn/">امنیت شبکه، فایروال و VPN</a></li>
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

    if COURSES_OUT.exists():
        shutil.rmtree(COURSES_OUT)
    COURSES_OUT.mkdir(parents=True, exist_ok=True)
    blog_out = ROOT / "blog"
    if blog_out.exists():
        shutil.rmtree(blog_out)

    net_pages = collect_pages(DOCS / "01-network-plus", "courses/network-plus")
    lab_pages = collect_pages(LABS / "network-plus", "courses/labs")
    blog_pages = collect_pages(BLOG, "blog")
    for bp in blog_pages:
        bp["num"] = "ویژه"
    all_course_pages = net_pages + lab_pages
    all_pages = all_course_pages + blog_pages
    src_to_href = {p["src"].resolve(): p["href"] for p in all_pages}

    total_minutes = sum(p["minutes"] for p in all_course_pages)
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

    for idx, page in enumerate(all_pages):
        is_lab = page in lab_pages
        is_blog = page in blog_pages
        out_path = ROOT / page["out_rel"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        sitemap_urls.append((page["canonical"], "monthly", "0.9" if (is_lab or is_blog or idx == 0) else "0.85"))

        sidebar_source = blog_pages if is_blog else all_course_pages
        syl_items = []
        for item in sidebar_source:
            cls = ' class="active"' if item is page else ""
            syl_items.append(
                f'<li><a{cls} href="{item["href"]}">{html.escape(item["title"])}</a></li>'
            )

        if is_blog:
            b_idx = blog_pages.index(page)
            prev_link = (
                f'<a href="{blog_pages[b_idx - 1]["href"]}">'
                f'<small>← مقاله‌ی قبلی</small>{html.escape(blog_pages[b_idx - 1]["title"])}</a>'
                if b_idx > 0
                else '<a href="/"><small>← بازگشت</small>صفحه‌ی اصلی نعیم تک</a>'
            )
            next_link = (
                f'<a class="next" href="{blog_pages[b_idx + 1]["href"]}">'
                f'<small>مقاله‌ی بعدی →</small>{html.escape(blog_pages[b_idx + 1]["title"])}</a>'
                if b_idx + 1 < len(blog_pages)
                else '<a class="next" href="/courses/network-plus/00-roadmap-and-scenario/"><small>دوره‌ی کامل →</small>شروع دوره‌ی CompTIA Network+</a>'
            )
        else:
            prev_link = (
                f'<a href="{all_course_pages[idx - 1]["href"]}">'
                f'<small>← فصل قبلی</small>{html.escape(all_course_pages[idx - 1]["title"])}</a>'
                if idx > 0
                else "<div></div>"
            )
            next_link = (
                f'<a class="next" href="{all_course_pages[idx + 1]["href"]}">'
                f'<small>فصل بعدی →</small>{html.escape(all_course_pages[idx + 1]["title"])}</a>'
                if idx + 1 < len(all_course_pages)
                else "<div></div>"
            )

        if is_blog:
            section_label = "مقالات تخصصی"
            section_url = "/#blog"
            sidebar_list_title = "✨ مقالات تخصصی"
            active_nav_key = "blog"
        elif is_lab:
            section_label = "لابراتوار یکپارچه"
            section_url = "/courses/labs/novatech-capstone-lab/"
            sidebar_list_title = "📚 سرفصل‌های دوره‌ی +Network"
            active_nav_key = "labs"
        else:
            section_label = "دوره‌ی CompTIA Network+"
            section_url = "/courses/network-plus/00-roadmap-and-scenario/"
            sidebar_list_title = "📚 سرفصل‌های دوره‌ی +Network"
            active_nav_key = "network-plus"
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
      <div>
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
          <span>🗓 {TODAY_ISO}</span>
        </div>
      </div>
      <div class="article-hero-cover">
        <img src="{page["cover"]}" alt="تصویر کاور {html.escape(page["title"])}" loading="eager">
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
          <h3>{sidebar_list_title}</h3>
          <input id="sideSearch" class="side-search" type="search" placeholder="فیلتر…" autocomplete="off">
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
                "image": f"{SITE_URL}{page['cover']}",
                "mainEntityOfPage": {"@type": "WebPage", "@id": page["canonical"]},
                "author": {"@type": "Person", "name": AUTHOR_NAME, "url": SITE_URL},
                "publisher": {
                    "@type": "Organization",
                    "name": SITE_NAME,
                    "url": SITE_URL,
                    "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/logo.png"},
                },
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
            meta_title=f"{page['title']} | {SITE_NAME}" if is_blog else f"{page['title']} | دوره‌ی CompTIA Network+ — {SITE_NAME}",
            description=page["summary"],
            canonical_url=page["canonical"],
            body_html=body_html,
            search_json=search_payload(),
            json_ld_objects=json_ld,
            og_image_path=page["cover"],
            active_nav=active_nav_key,
            og_type="article",
            include_mermaid=page["has_mermaid"],
            include_math=page["has_math"],
        )
        out_path.write_text(full_html, encoding="utf-8")
        built += 1

    # Homepage
    course_cards = []
    for c in COURSES:
        is_active = c["status"] == "active" and bool(net_pages)
        badge = f'<span class="badge-free">{c["price_label"]}</span>' if is_active else f'<span class="badge-soon">{c["price_label"]}</span>'
        cta = (
            f'<a class="btn btn-dark course-cta" href="{net_pages[0]["href"]}">مشاهده و شروع دوره ←</a>'
            if is_active
            else '<span class="btn btn-outline course-cta" style="opacity:.65;cursor:default">در حال تدوین</span>'
        )
        meta_count = f"{len(net_pages)} فصل + لابراتوار" if is_active else "به‌زودی"
        banner_inner = (
            f'<img src="{c["cover"]}" alt="{html.escape(c["title"])}" loading="lazy">'
            if c.get("cover")
            else f'<div class="course-emblem">{c["icon"]}</div>'
        )
        course_cards.append(
            f'<article class="course-card" style="--card-accent:{c["accent"]}">'
            f'  <div class="course-banner">{banner_inner}</div>'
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
    for p in all_course_pages:
        lesson_cards.append(
            f'<a class="lesson-card" href="{p["href"]}" data-domain="{html.escape(p["domain"])}">'
            f'  <div class="lesson-thumb">'
            f'    <img src="{p["cover"]}" alt="تصویر {html.escape(p["title"])}" loading="lazy">'
            f'    <span class="lesson-num-badge">{html.escape(p["num"])}</span>'
            f'  </div>'
            f'  <div class="lesson-info">'
            f'    <span class="lesson-domain">{html.escape(p["domain"])}</span>'
            f'    <h3>{html.escape(p["title"])}</h3>'
            f'    <p>{html.escape(p["summary"])}</p>'
            f'    <div class="lesson-foot">'
            f'      <span>⏱ حدود {p["minutes"]} دقیقه</span>'
            f'      <span style="color:var(--primary)">مطالعه‌ی فصل ←</span>'
            f'    </div>'
            f'  </div>'
            f'</a>'
        )

    blog_cards = []
    for p in blog_pages:
        blog_cards.append(
            f'<a class="lesson-card" href="{p["href"]}">'
            f'  <div class="lesson-thumb">'
            f'    <img src="{p["cover"]}" alt="تصویر {html.escape(p["title"])}" loading="lazy">'
            f'    <span class="lesson-num-badge">✨ مقاله‌ی ویژه</span>'
            f'  </div>'
            f'  <div class="lesson-info">'
            f'    <span class="lesson-domain">{html.escape(p["domain"])}</span>'
            f'    <h3>{html.escape(p["title"])}</h3>'
            f'    <p>{html.escape(p["summary"])}</p>'
            f'    <div class="lesson-foot">'
            f'      <span>⏱ حدود {p["minutes"]} دقیقه</span>'
            f'      <span style="color:var(--primary)">مطالعه‌ی مقاله ←</span>'
            f'    </div>'
            f'  </div>'
            f'</a>'
        )

    blog_section_html = ""
    if blog_cards:
        blog_section_html = f"""
    <section id="blog">
      <div class="section-head">
        <div class="section-head-center"><h2>مقالات تخصصی و یادداشت‌های ویژه</h2></div>
      </div>
      <div class="lesson-grid">{"".join(blog_cards)}</div>
    </section>
"""

    first_href = net_pages[0]["href"] if net_pages else "/"
    lab_href = lab_pages[0]["href"] if lab_pages else first_href

    home_body = f"""
  <main class="container">
    <section class="hero-split">
      <div>
        <span class="hero-pill">🛡️ آکادمی شخصی مهندسی زیرساخت • {SITE_DOMAIN}</span>
        <h1 class="hero-title">یادگیری <mark>شبکه، لینوکس و DevOps</mark> از صفرِ مطلق تا پروژه‌ی سازمانی</h1>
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
            <div><strong>{len(net_pages)} فصل کامل + لابراتوار</strong><span>پوشش ۱۰۰٪ دامنه‌های N10-009</span></div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">⏱</div>
            <div><strong>~{total_minutes} دقیقه آموزش جامع</strong><span>همراه با تمرین، Wireshark و Packet Tracer</span></div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">🎯</div>
            <div><strong>۱۰۰٪ رایگان و فارسی</strong><span>متن‌باز و به‌روزرسانی مستمر</span></div>
          </div>
        </div>
      </div>

      <div class="hero-visual">
        <span class="hero-floating-tag">
          <img src="/assets/logo.png" alt="">
          <span>CompTIA Network+ N10-009</span>
        </span>
        <img src="/assets/covers/novatech-capstone-lab.jpg" alt="معماری شبکه‌ی سازمانی شرکت NovaTech در نعیم تک" loading="eager">
        <div class="hero-caption">
          <span>سناریوی یکپارچه‌ی کل دوره: <strong>شرکت NovaTech (تهران + شیراز)</strong></span>
          <span class="dot">● 7 VLANs · OSPF · VPN</span>
        </div>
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
          <h3>یک شبکه‌ی شرکتی ۳ طبقه + شعبه‌ی شیراز؛ ساخته‌شده فصل‌به‌فصل!</h3>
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
        <button class="filter-btn active" type="button" data-filter="all">همه‌ی فصل‌ها ({len(all_course_pages)})</button>
        <button class="filter-btn" type="button" data-filter="Domain 1">Domain 1 • مفاهیم (23%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 2">Domain 2 • پیاده‌سازی (20%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 3">Domain 3 • عملیات (19%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 4">Domain 4 • امنیت (14%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 5">Domain 5 • عیب‌یابی (24%)</button>
        <button class="filter-btn" type="button" data-filter="Capstone">🧪 لابراتوار نهایی</button>
      </div>
      <div class="lesson-grid">{"".join(lesson_cards)}</div>
    </section>
    {blog_section_html}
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
            "@type": "Organization",
            "name": SITE_NAME,
            "url": SITE_URL,
            "logo": f"{SITE_URL}/assets/logo.png",
        },
        {
            "@context": "https://schema.org",
            "@type": "Course",
            "name": "دوره‌ی جامع CompTIA Network+ (N10-009) به زبان فارسی",
            "description": "آموزش رایگان، منظم و پروژه‌محور شبکه‌های کامپیوتری از صفر تا پیشرفته مطابق با ۵ دامنه‌ی رسمی CompTIA Network+ N10-009 همراه با مثال، تمرین و لابراتوار یکپارچه‌ی شرکت NovaTech.",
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
            search_json=search_payload(),
            json_ld_objects=home_ld,
            og_image_path="/assets/covers/novatech-capstone-lab.jpg",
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
            search_json=search_payload(),
            json_ld_objects=[],
            noindex=True,
        ),
        encoding="utf-8",
    )
    built += 1

    write_seo_files(sitemap_urls, all_pages)
    print(f"Built {built} HTML page(s) + sitemap.xml ({len(sitemap_urls)} URLs) + feed.xml + robots.txt")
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
