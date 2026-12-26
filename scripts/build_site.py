"""Static blog & course platform generator for naeim-tech.ir.

100% Self-Hosted (Zero external CDNs) + Google PageSpeed Insights Optimized:
  - Local IRANSans 5 (6 weights in .woff2 + .ttf + FaNum) & JetBrains Mono (font-display: swap, preloaded)
  - Local Bootstrap 5.3.3 RTL responsive grid & utilities
  - Local Font Awesome 6.5.2 Free icons (all UI icons vector crisp)
  - Local KaTeX (non-blocking print->all CSS + deferred JS) & lazy-loaded local Mermaid
  - Responsive WebP images (600x338 thumbs + 1200x675 hero, explicit width/height -> CLS = 0)
  - Brand Palette extracted from logo.png (#8136e5 Electric Violet + #02d2fb Cyber Cyan)
  - Full Technical SEO (clean URLs, canonicals, JPG og:image, JSON-LD Course/TechArticle/
    BreadcrumbList/FAQPage, sitemap.xml, feed.xml, robots.txt)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import http.server
import json
import math
import re
import shutil
import socketserver
import subprocess
import threading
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
DIAGRAMS_DIR = ASSETS_OUT / "diagrams"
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
        "fa_icon": "fa-solid fa-network-wired",
        "cover_slug": "00-roadmap-and-scenario",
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
        "fa_icon": "fa-brands fa-linux",
        "cover_slug": "",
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
        "fa_icon": "fa-solid fa-infinity",
        "cover_slug": "",
        "desc": "کانتینرسازی با Docker، خودکارسازی با Ansible و Terraform، پایپ‌لاین CI/CD و مانیتورینگ کامل زیرساخت NovaTech با Prometheus و Grafana.",
    },
]

CSS_CONTENT = r"""/* ==========================================================================
   Naeim Tech (naeim-tech.ir) — 100% Local Fonts + Bootstrap 5.3 RTL Theme
   Brand Palette extracted from logo.png:
     - Electric Violet: #8136e5  |  Cyber Cyan: #02d2fb  |  Cosmic Ink: #130829
   ========================================================================== */

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-UltraLight.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-UltraLight.ttf') format('truetype');
  font-weight: 200;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Light.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-Light.ttf') format('truetype');
  font-weight: 300;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Regular.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-Regular.ttf') format('truetype');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Medium.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-Medium.ttf') format('truetype');
  font-weight: 500;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Bold.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-Bold.ttf') format('truetype');
  font-weight: 600 700;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Black.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSans-Black.ttf') format('truetype');
  font-weight: 800 900;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSansFaNum';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSansFaNum-Regular.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSansFaNum-Regular.ttf') format('truetype');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'IRANSansFaNum';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSansFaNum-Bold.woff2') format('woff2'),
       url('/assets/vendor/fonts/iransans/ttf/IRANSansFaNum-Bold.ttf') format('truetype');
  font-weight: 700;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'Vazirmatn';
  src: url('/assets/vendor/fonts/Vazirmatn-Variable.woff2') format('woff2');
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'JetBrains Mono';
  src: url('/assets/vendor/fonts/JetBrainsMono-Regular.woff2') format('woff2');
  font-weight: 400 500;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: 'JetBrains Mono';
  src: url('/assets/vendor/fonts/JetBrainsMono-Bold.woff2') format('woff2');
  font-weight: 600 800;
  font-style: normal;
  font-display: swap;
}

:root {
  --bg: #ffffff;
  --surface: #ffffff;
  --surface-soft: #f7f5fc;
  --surface-tint: #f3ecff;
  --surface-cyan: #e8fbff;
  --fg: #130829;
  --fg-secondary: rgba(19, 8, 41, 0.78);
  --fg-muted: #594f70; /* WCAG AA >= 4.6:1 contrast on white & soft surfaces */
  --primary: #7226d9;  /* High-contrast accessible Electric Violet */
  --primary-bright: #8136e5;
  --primary-hover: #5e1ab8;
  --primary-border: #d8c2fc;
  --cyan: #02d2fb;
  --cyan-deep: #006f8a; /* WCAG AA >= 5.3:1 contrast on light backgrounds */
  --cyan-border: #9be8fb;
  --brand-gradient: linear-gradient(135deg, #8136e5 0%, #02d2fb 100%);
  --secondary: #130829;
  --link: #681ec9;
  --badge-bg: #e6f9fe;
  --badge-fg: #006882;
  --border: #ece7f6;
  --border-strong: #ddd5ee;
  --code-bg: #150d2b;
  --code-fg: #ece8f8;
  --inline-code-bg: #f3ecff;
  --inline-code-fg: #5e1ab8;
  --shadow-card: 0 18px 42px rgba(19, 8, 41, 0.06);
  --shadow-hover: 0 24px 56px rgba(129, 54, 229, 0.15);
  --shadow-sm: 0 4px 16px rgba(19, 8, 41, 0.045);
  --radius-xl: 26px;
  --radius-lg: 20px;
  --radius-md: 14px;
  --bs-body-font-family: 'IRANSans', 'Vazirmatn', Tahoma, 'Segoe UI', sans-serif;
  --bs-body-bg: var(--bg);
  --bs-body-color: var(--fg);
}

[data-theme="dark"] {
  --bg: #0b0618;
  --surface: #130b29;
  --surface-soft: #1b1138;
  --surface-tint: rgba(129, 54, 229, 0.2);
  --surface-cyan: rgba(2, 210, 251, 0.12);
  --fg: #f6f4fc;
  --fg-secondary: rgba(246, 244, 252, 0.84);
  --fg-muted: #b5add0;
  --primary: #b180ff;
  --primary-bright: #9b5cff;
  --primary-hover: #c49eff;
  --primary-border: rgba(155, 92, 255, 0.36);
  --cyan-deep: #4de4ff;
  --cyan-border: rgba(2, 210, 251, 0.34);
  --secondary: #02d2fb;
  --link: #5ce7ff;
  --badge-bg: rgba(2, 210, 251, 0.15);
  --badge-fg: #6eeaff;
  --border: rgba(255, 255, 255, 0.09);
  --border-strong: rgba(255, 255, 255, 0.16);
  --code-bg: #070312;
  --code-fg: #ece8f8;
  --inline-code-bg: rgba(129, 54, 229, 0.26);
  --inline-code-fg: #70ebff;
  --shadow-card: 0 18px 42px rgba(0, 0, 0, 0.44);
  --shadow-hover: 0 24px 56px rgba(129, 54, 229, 0.3);
  --shadow-sm: 0 4px 16px rgba(0, 0, 0, 0.3);
}

html { scroll-behavior: smooth; }
body {
  font-family: 'IRANSans', 'Vazirmatn', Tahoma, 'Segoe UI', sans-serif;
  background: var(--bg);
  color: var(--fg);
  line-height: 2;
  font-size: 16px;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}

.fa-num {
  font-family: 'IRANSansFaNum', 'IRANSans', Tahoma, sans-serif;
}

/* Reserve icon box before async Font Awesome CSS swaps in (Zero CLS) */
i[class*="fa-"] {
  display: inline-block;
  min-width: 1em;
  text-align: center;
  font-style: normal;
}

.skip-link {
  position: absolute;
  top: -100px;
  right: 1rem;
  background: var(--primary);
  color: #fff;
  padding: .5rem 1rem;
  border-radius: 10px;
  z-index: 999;
  text-decoration: none;
  font-weight: 700;
}
.skip-link:focus { top: .75rem; }

/* Ambient Soft Glows matching logo Violet + Cyan */
.ambient-wrap { position: relative; overflow-x: clip; }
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
  width: 540px; height: 540px;
  top: -140px; right: -130px;
  background: rgba(129, 54, 229, 0.15);
}
.ambient-wrap::after {
  width: 480px; height: 480px;
  top: 120px; left: -140px;
  background: rgba(2, 210, 251, 0.14);
}
[data-theme="dark"] .ambient-wrap::before { background: rgba(129, 54, 229, 0.2); }
[data-theme="dark"] .ambient-wrap::after { background: rgba(2, 210, 251, 0.13); }

/* ================= Sticky Glass Header ================= */
.site-header {
  position: sticky;
  top: 0;
  z-index: 90;
  min-height: 88px;
  display: flex;
  align-items: center;
  background: color-mix(in srgb, var(--bg) 78%, transparent);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-top: 3px solid transparent;
  border-image: var(--brand-gradient) 1 0 0 0;
  border-bottom: 1.5px solid var(--border);
  transition: background .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.site-header.is-sticky {
  background: color-mix(in srgb, var(--bg) 92%, transparent);
  border-bottom-color: var(--primary-border);
  box-shadow: 0 10px 30px rgba(129, 54, 229, 0.08);
}
.read-progress {
  position: fixed;
  top: 88px;
  right: 0;
  height: 3px;
  width: 0;
  background: var(--brand-gradient);
  z-index: 95;
  transition: width 80ms linear;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: .85rem;
  text-decoration: none;
  color: var(--fg);
  font-weight: 900;
  font-size: 1.3rem;
  letter-spacing: -0.015em;
  transition: transform .18s ease;
}
.brand:hover { color: var(--fg); transform: translateY(-1px); }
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
  height: 56px;
  width: 46px;
  object-fit: contain;
  display: block;
  filter: drop-shadow(0 4px 10px rgba(129, 54, 229, 0.25));
}
.footer-logo-img {
  height: 68px;
  width: 56px;
  object-fit: contain;
  display: block;
  filter: drop-shadow(0 6px 14px rgba(129, 54, 229, 0.28));
}
.brand-sub {
  display: block;
  font-size: .77rem;
  font-weight: 700;
  color: var(--primary);
  line-height: 1.2;
  font-family: 'JetBrains Mono', monospace;
}

.main-nav {
  display: flex;
  align-items: center;
  gap: .3rem;
}
.main-nav a {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  text-decoration: none;
  color: var(--fg);
  font-weight: 700;
  font-size: .93rem;
  padding: .48rem .9rem;
  border-radius: 12px;
  transition: color .15s, background .15s;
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
  display: inline-grid;
  place-items: center;
  cursor: pointer;
  font-size: 1rem;
  transition: border-color .15s, background .15s, color .15s, transform .15s;
}
.icon-btn:hover {
  border-color: var(--primary);
  background: var(--surface-tint);
  color: var(--primary);
  transform: translateY(-1px);
}
.btn-nt {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: .5rem;
  padding: .62rem 1.32rem;
  border-radius: 12px;
  font-family: inherit;
  font-weight: 700;
  font-size: .92rem;
  text-decoration: none;
  cursor: pointer;
  border: 1.5px solid transparent;
  transition: background .15s, border-color .15s, transform .15s, box-shadow .15s, color .15s;
}
.btn-nt-primary {
  background: linear-gradient(135deg, #6c22d9 0%, #007799 100%);
  color: #ffffff;
  box-shadow: 0 10px 24px rgba(129, 54, 229, 0.28);
}
.btn-nt-primary:hover {
  color: #ffffff;
  filter: brightness(1.06);
  transform: translateY(-1px);
}
.btn-nt-dark {
  background: #130829;
  color: #ffffff;
}
.btn-nt-dark:hover {
  background: #7226d9;
  color: #ffffff;
  transform: translateY(-1px);
}
[data-theme="dark"] .btn-nt-dark {
  background: #8136e5;
  color: #ffffff;
}
[data-theme="dark"] .btn-nt-dark:hover { background: #9b5cff; }

.btn-nt-outline {
  background: var(--surface);
  color: var(--fg);
  border-color: var(--border-strong);
}
.btn-nt-outline:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--surface-tint);
}

/* ================= Hero & Sections ================= */
.main-container {
  position: relative;
  z-index: 1;
  padding-top: 1.75rem;
  padding-bottom: 4.5rem;
}
.hero-box {
  padding: 2rem 0 3rem;
  background-image: radial-gradient(rgba(129, 54, 229, 0.12) 1px, transparent 1px);
  background-size: 24px 24px;
  border-radius: 30px;
}
[data-theme="dark"] .hero-box {
  background-image: radial-gradient(rgba(2, 210, 251, 0.13) 1px, transparent 1px);
}
.hero-pill {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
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
  font-size: clamp(1.85rem, 3.5vw, 2.62rem);
  font-weight: 900;
  line-height: 1.55;
  letter-spacing: -0.02em;
}
.hero-title mark {
  background: linear-gradient(120deg, #8136e5 0%, #0095b8 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  padding: 0;
}
[data-theme="dark"] .hero-title mark {
  background: linear-gradient(120deg, #b589ff 0%, #02d2fb 100%);
  -webkit-background-clip: text;
  background-clip: text;
}
.hero-desc {
  margin: 0 0 1.7rem;
  font-size: 1.02rem;
  color: var(--fg-secondary);
  line-height: 2.1;
}
.stat-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  display: grid;
  place-items: center;
  font-size: 1.05rem;
  flex-shrink: 0;
}
.stat-item strong { display: block; font-size: .94rem; line-height: 1.35; }
.stat-item span { font-size: .8rem; color: var(--fg-muted); }

.hero-visual {
  position: relative;
  background: linear-gradient(145deg, #1b0b3d, #0f0724);
  border-radius: 26px;
  padding: .75rem;
  box-shadow: 0 26px 62px rgba(129, 54, 229, 0.26), 0 0 0 1.5px rgba(2, 210, 251, 0.36);
  overflow: hidden;
}
.hero-visual img.hero-cover-img {
  width: 100%;
  height: auto;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  display: block;
  border-radius: 18px;
}
.hero-floating-tag {
  position: absolute;
  top: 1.3rem;
  right: 1.3rem;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  background: rgba(19, 8, 41, 0.86);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(2, 210, 251, 0.45);
  color: #ffffff;
  padding: .28rem .8rem;
  border-radius: 999px;
  font-size: .78rem;
  font-weight: 700;
}
.hero-caption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .5rem;
  padding: .7rem .75rem .3rem;
  color: #ece8f8;
  font-size: .81rem;
}
.hero-caption .dot {
  color: #4de4ff;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin: 3.4rem 0 1.6rem;
  flex-wrap: wrap;
}
.section-head-center {
  display: flex;
  align-items: center;
  gap: .8rem;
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
  font-size: clamp(1.32rem, 2.2vw, 1.72rem);
  font-weight: 900;
  line-height: 1.5;
}

/* ================= Course Cards ================= */
.course-card {
  height: 100%;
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
  border-color: var(--primary-bright);
}
.course-banner {
  position: relative;
  height: 190px;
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
.course-emblem {
  position: relative;
  z-index: 1;
  width: 80px;
  height: 80px;
  border-radius: 22px;
  background: rgba(19, 8, 41, 0.9);
  border: 2px solid var(--card-accent, #8136e5);
  box-shadow: 0 0 32px rgba(2, 210, 251, 0.24), 0 12px 26px rgba(0, 0, 0, 0.45);
  display: grid;
  place-items: center;
  font-size: 2rem;
  color: #02d2fb;
}
.course-body {
  position: relative;
  margin-top: -20px;
  background: var(--surface);
  border-radius: 22px 22px 0 0;
  padding: 1.35rem 1.4rem 1.45rem;
  display: flex;
  flex-direction: column;
  flex: 1;
  gap: .75rem;
}
.course-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: .6rem;
}
.course-title-row h3 {
  margin: 0;
  font-size: 1.06rem;
  font-weight: 800;
  line-height: 1.65;
}
.badge-free {
  flex-shrink: 0;
  background: var(--badge-bg);
  color: var(--badge-fg);
  border: 1px solid var(--cyan-border);
  padding: .16rem .7rem;
  border-radius: 999px;
  font-size: .77rem;
  font-weight: 700;
}
.badge-soon {
  flex-shrink: 0;
  background: var(--surface-soft);
  color: var(--fg-muted);
  border: 1px solid var(--border-strong);
  padding: .16rem .7rem;
  border-radius: 999px;
  font-size: .77rem;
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
  gap: .65rem 1rem;
  font-size: .81rem;
  color: var(--fg-muted);
  padding: .65rem 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  margin-top: auto;
}
.course-meta-row i { color: var(--primary); margin-left: .28rem; }

/* ================= Featured Capstone Card ================= */
.capstone-card {
  position: relative;
  overflow: hidden;
  background: var(--surface);
  border: 1.5px solid var(--primary-border);
  border-radius: var(--radius-xl);
  padding: 2.1rem 2.2rem;
  box-shadow: var(--shadow-card);
}
.capstone-card::before {
  content: "";
  position: absolute;
  top: 0; right: 0; left: 0;
  height: 4px;
  background: var(--brand-gradient);
}
.capstone-card h3 {
  margin: .6rem 0 .7rem;
  font-size: 1.38rem;
  font-weight: 900;
  line-height: 1.55;
}
.chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: .45rem;
  margin-bottom: 1.35rem;
}
.chip {
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  padding: .2rem .75rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 700;
  font-family: 'JetBrains Mono', 'IRANSans', 'Vazirmatn', sans-serif;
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
.capstone-panel .k { color: #4de4ff; font-weight: 700; }
.capstone-panel .g { color: #c4b5fd; font-weight: 700; }

/* ================= Filter Pills & Lesson Cards ================= */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: .5rem;
  margin-bottom: 1.5rem;
}
.filter-btn {
  padding: .44rem 1.02rem;
  border-radius: 999px;
  border: 1.5px solid var(--border-strong);
  background: var(--surface);
  color: var(--fg-secondary);
  font-family: inherit;
  font-size: .85rem;
  font-weight: 700;
  cursor: pointer;
  transition: all .15s ease;
}
.filter-btn:hover { border-color: var(--primary); color: var(--primary); }
.filter-btn.active {
  background: #681ec9;
  border-color: #681ec9;
  color: #ffffff;
}
[data-theme="dark"] .filter-btn.active {
  background: #8136e5;
  border-color: #8136e5;
}

.lesson-card {
  height: 100%;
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
  color: inherit;
  transform: translateY(-4px);
  border-color: var(--primary-bright);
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
  background: rgba(19, 8, 41, 0.86);
  backdrop-filter: blur(8px);
  color: #4de4ff;
  border: 1px solid rgba(2, 210, 251, 0.45);
  padding: .16rem .65rem;
  border-radius: 999px;
  font-size: .77rem;
  font-weight: 800;
}
.lesson-info {
  padding: 1.15rem 1.25rem 1.25rem;
  display: flex;
  flex-direction: column;
  flex: 1;
}
.lesson-domain {
  display: inline-block;
  font-size: .76rem;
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
.breadcrumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .45rem;
  font-size: .85rem;
  color: var(--fg-muted);
  margin-bottom: 1.35rem;
}
.breadcrumbs a { color: var(--fg-muted); text-decoration: none; font-weight: 600; }
.breadcrumbs a:hover { color: var(--primary); }
.breadcrumbs span[aria-current="page"] { color: var(--fg); font-weight: 700; }

.article-hero {
  position: relative;
  overflow: hidden;
  background: var(--surface);
  border: 1.5px solid var(--primary-border);
  border-radius: var(--radius-xl);
  padding: 1.9rem 2.1rem;
  box-shadow: var(--shadow-card);
  margin-bottom: 2rem;
}
.article-hero::before {
  content: "";
  position: absolute;
  top: 0; right: 0; left: 0;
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
  height: auto;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  display: block;
}
.domain-chip {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  background: var(--surface-tint);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  padding: .22rem .82rem;
  border-radius: 999px;
  font-size: .8rem;
  font-weight: 700;
}
.article-hero h1 {
  margin: .75rem 0 .8rem;
  font-size: clamp(1.42rem, 2.5vw, 1.96rem);
  font-weight: 900;
  line-height: 1.55;
}
.article-hero-summary {
  margin: 0 0 1.15rem;
  color: var(--fg-secondary);
  font-size: .95rem;
}
.article-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .8rem 1.25rem;
  padding-top: .95rem;
  border-top: 1px solid var(--border);
  font-size: .84rem;
  color: var(--fg-muted);
  font-weight: 500;
}
.article-meta-bar i { color: var(--primary); margin-left: .3rem; }
.author-badge {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  color: var(--fg);
  font-weight: 700;
}
.author-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: linear-gradient(135deg, #6c22d9 0%, #007799 100%);
  color: #ffffff;
  display: grid;
  place-items: center;
  font-size: .76rem;
  font-weight: 800;
}

.article-main {
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xl);
  padding: 2.2rem 2.4rem;
  box-shadow: var(--shadow-sm);
  min-width: 0;
}
.article {
  max-width: 760px;
  margin: 0 auto;
  font-size: 1.01rem;
  line-height: 2.22;
}
.article > h1:first-child { display: none; }
.article h2 {
  margin: 2.5rem 0 1rem;
  padding-bottom: .5rem;
  border-bottom: 2px solid var(--border);
  font-size: 1.44rem;
  font-weight: 900;
  line-height: 1.55;
  scroll-margin-top: 102px;
}
.article h3 {
  margin: 1.75rem 0 .7rem;
  font-size: 1.14rem;
  font-weight: 800;
  color: var(--primary);
  scroll-margin-top: 102px;
}
.article p { margin: 0 0 1.4rem; }
.article ul, .article ol { padding-right: 1.5rem; margin: 0 0 1.4rem; }
.article li { margin: .42rem 0; }
.article a { color: var(--link); text-decoration: underline; text-underline-offset: 4px; font-weight: 600; }
.article a:hover { color: var(--cyan-deep); }
.article hr { border: 0; border-top: 1.5px solid var(--border); margin: 2.2rem 0; opacity: 1; }

.article code {
  font-family: 'JetBrains Mono', Consolas, monospace;
  direction: ltr;
  unicode-bidi: isolate;
  font-size: .86em;
  background: var(--inline-code-bg);
  color: var(--inline-code-fg);
  padding: .14rem .42rem;
  border-radius: 7px;
  font-weight: 500;
}
.code-wrap { position: relative; margin: 1.45rem 0; }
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
  border: 1px solid rgba(129, 54, 229, 0.28);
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
  background: rgba(255, 255, 255, .11);
  color: #f1f5f9;
  border: 1px solid rgba(255, 255, 255, .22);
  border-radius: 8px;
  padding: .22rem .65rem;
  font-size: .75rem;
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
}
.copy-btn:hover { background: var(--cyan); color: #130829; border-color: var(--cyan); }

.mermaid {
  direction: ltr;
  text-align: center;
  line-height: 1.35;
  background: var(--surface-soft);
  border: 1.5px solid var(--border-strong);
  border-radius: 16px;
  padding: 1.2rem;
  margin: 1.55rem 0;
  overflow-x: auto;
}
.mermaid svg {
  height: auto;
  max-width: 100%;
  display: inline-block;
}
.mermaid foreignObject,
.mermaid foreignObject div {
  overflow: visible !important;
  line-height: 1.35 !important;
}
[data-theme="dark"] .mermaid-static {
  background: #f5f2fc;
  border-color: var(--primary-border);
}

.table-wrap { overflow-x: auto; margin: 1.45rem 0; border-radius: 14px; border: 1px solid var(--border-strong); }
.article table { border-collapse: collapse; width: 100%; font-size: .92rem; line-height: 1.8; margin: 0; }
.article th, .article td { border-bottom: 1px solid var(--border); padding: .68rem .92rem; text-align: right; }
.article th { background: var(--surface-tint); font-weight: 800; color: var(--fg); }
.article tr:last-child td { border-bottom: 0; }
.article tr:nth-child(even) td { background: color-mix(in srgb, var(--surface-soft) 55%, transparent); }

.article blockquote {
  margin: 1.55rem 0;
  padding: 1rem 1.3rem;
  border-right: 4px solid var(--primary-bright);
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
}
.article details[open] { border-color: var(--primary-bright); background: var(--surface); box-shadow: var(--shadow-sm); }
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

/* ================= Sticky Sidebar ================= */
.article-aside {
  position: sticky;
  top: 102px;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}
.side-card {
  background: var(--surface);
  border: 1.5px solid var(--border-strong);
  border-radius: var(--radius-lg);
  padding: 1.18rem 1.22rem;
  box-shadow: var(--shadow-sm);
}
.side-card.tinted {
  background: linear-gradient(145deg, var(--surface-tint), var(--surface-cyan));
  border-color: var(--primary-border);
}
.side-card h2.side-heading {
  margin: 0 0 .82rem;
  font-size: .95rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  gap: .5rem;
}
.side-card h2.side-heading i { color: var(--primary); }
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
  font-size: .84rem;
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
.share-row { display: flex; gap: .5rem; }
.share-row button {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: .4rem;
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
.pager a:hover { border-color: var(--primary); background: var(--surface-tint); color: var(--primary); }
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
  border: 2px solid var(--primary-bright);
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

/* ================= Footer ================= */
.site-footer {
  position: relative;
  background: linear-gradient(180deg, rgba(243,236,255,0.22), rgba(243,236,255,0.68) 55%, rgba(232,251,255,0.3));
  border-top: 1px solid var(--border-strong);
  padding: 4rem 0 2.2rem;
}
.site-footer::after {
  content: "";
  display: block;
  position: absolute;
  bottom: 0; left: 0; right: 0;
  height: 8px;
  background: var(--brand-gradient);
}
[data-theme="dark"] .site-footer {
  background: linear-gradient(180deg, rgba(27,17,56,0.35), rgba(27,17,56,0.85) 55%, rgba(19,11,41,0.7));
}
.footer-col h3.footer-heading { margin: 0 0 .9rem; font-size: 1rem; font-weight: 800; }
.footer-col p { margin: .75rem 0 0; font-size: .9rem; color: var(--fg-secondary); line-height: 2; max-width: 480px; }
.footer-col ul { list-style: none; margin: 0; padding: 0; }
.footer-col li { margin: .45rem 0; }
.footer-col a { color: var(--fg-secondary); text-decoration: none; font-size: .9rem; font-weight: 500; }
.footer-col a:hover { color: var(--primary); }
.footer-bottom {
  margin-top: 2.2rem;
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
  display: inline-flex;
  align-items: center;
  gap: .35rem;
  color: #ffffff;
  text-decoration: none;
  font-size: .8rem;
  font-weight: 700;
  padding: .22rem .65rem;
  border-radius: 999px;
}
.social-pill a:hover { background: var(--brand-gradient); color: #ffffff; }

/* Mobile menu & responsive tweaks */
@media (max-width: 991.98px) {
  .article-aside { position: static; margin-top: 1.5rem; }
  .main-nav {
    display: none;
    position: absolute;
    top: 88px;
    right: 0; left: 0;
    background: var(--surface);
    border-bottom: 2px solid var(--border-strong);
    padding: 1rem 1.5rem;
    flex-direction: column;
    align-items: stretch;
    box-shadow: var(--shadow-card);
  }
  .main-nav.open { display: flex; }
}
@media (max-width: 767.98px) {
  .site-header { min-height: 78px; }
  .read-progress, .main-nav { top: 78px; }
  .brand-logo-img { height: 48px; width: 40px; }
  .brand { font-size: 1.14rem; gap: .6rem; }
  .article-main, .article-hero, .capstone-card { padding: 1.35rem 1.15rem; }
  .pager { grid-template-columns: 1fr; }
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

  // Theme toggle (Font Awesome sun / moon)
  const themeBtn = document.getElementById('themeToggle');
  const syncThemeIcon = () => {
    if (!themeBtn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    themeBtn.innerHTML = isDark
      ? '<i class="fa-solid fa-sun" aria-hidden="true"></i>'
      : '<i class="fa-solid fa-moon" aria-hidden="true"></i>';
    themeBtn.setAttribute('aria-label', isDark ? 'تغییر به حالت روشن' : 'تغییر به حالت تیره');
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
  const lessonCols = document.querySelectorAll('.lesson-col[data-domain]');
  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.dataset.filter;
      lessonCols.forEach(col => {
        const show = target === 'all' || (col.dataset.domain || '').includes(target);
        col.style.display = show ? '' : 'none';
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
      }, { rootMargin: '-95px 0px -70% 0px' });
      headings.forEach(h => obs.observe(h));
    }
  }

  // Copy page link button
  const copyLinkBtn = document.getElementById('copyLinkBtn');
  if (copyLinkBtn) {
    copyLinkBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        copyLinkBtn.innerHTML = '<i class="fa-solid fa-check" aria-hidden="true"></i> کپی شد';
        setTimeout(() => {
          copyLinkBtn.innerHTML = '<i class="fa-solid fa-link" aria-hidden="true"></i> کپی لینک';
        }, 1600);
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

  // Convert fenced ```mermaid into <div class="mermaid"> and lazy-load local Mermaid JS
  const mermaidCodes = document.querySelectorAll('.article pre > code.language-mermaid');
  if (mermaidCodes.length > 0) {
    const divs = [];
    mermaidCodes.forEach(code => {
      const pre = code.parentElement;
      const div = document.createElement('div');
      div.className = 'mermaid';
      div.textContent = code.textContent;
      pre.replaceWith(div);
      divs.push(div);
    });
    let mermaidLoaded = false;
    const loadMermaid = () => {
      if (mermaidLoaded) return;
      mermaidLoaded = true;
      const s = document.createElement('script');
      s.src = '/assets/vendor/mermaid/mermaid.min.js';
      s.defer = true;
      s.onload = () => {
        if (window.mermaid) {
          const dark = root.getAttribute('data-theme') === 'dark';
          window.mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'default' });
          window.mermaid.run({ nodes: divs });
        }
      };
      document.body.appendChild(s);
    };
    const mObs = new IntersectionObserver(entries => {
      if (entries.some(e => e.isIntersecting)) {
        mObs.disconnect();
        loadMermaid();
      }
    }, { rootMargin: '300px' });
    divs.forEach(d => mObs.observe(d));
  }

  // Add copy buttons to code blocks
  document.querySelectorAll('.article pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const b = document.createElement('button');
    b.className = 'copy-btn';
    b.type = 'button';
    b.innerHTML = '<i class="fa-regular fa-copy" aria-hidden="true"></i> کپی کد';
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText);
        b.innerHTML = '<i class="fa-solid fa-check" aria-hidden="true"></i> کپی شد';
        setTimeout(() => {
          b.innerHTML = '<i class="fa-regular fa-copy" aria-hidden="true"></i> کپی کد';
        }, 1400);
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


def mermaid_hash(code: str) -> str:
    norm = "\n".join(line.rstrip() for line in code.strip().splitlines())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:12]


def ensure_mermaid_svgs(pages: list[dict[str, Any]]) -> None:
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)
    active_hashes: set[str] = set()
    needed: dict[str, str] = {}
    for p in pages:
        for m in re.finditer(r"```mermaid\r?\n([\s\S]*?)```", p["body"]):
            code = m.group(1).strip()
            h = mermaid_hash(code)
            active_hashes.add(h)
            svg_file = DIAGRAMS_DIR / f"{h}.svg"
            if not svg_file.exists() or "viewBox=" not in svg_file.read_text(encoding="utf-8"):
                needed[h] = code
    for old_svg in DIAGRAMS_DIR.glob("*.svg"):
        if old_svg.stem not in active_hashes:
            old_svg.unlink()
    if not needed:
        return

    browser_bin = None
    for candidate in (
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ):
        if candidate.exists():
            browser_bin = str(candidate)
            break
    if not browser_bin:
        print(f"[WARN] No headless Chrome/Edge found to pre-render {len(needed)} Mermaid diagram(s); using client fallback.")
        return

    payload_json = json.dumps(needed, ensure_ascii=False)
    batch_page = f"""<!doctype html>
<html lang="fa" dir="ltr">
<head>
<meta charset="utf-8">
<style>
@font-face {{
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Regular.woff2') format('woff2');
  font-weight: 400;
}}
@font-face {{
  font-family: 'IRANSans';
  src: url('/assets/vendor/fonts/iransans/woff2/IRANSans-Bold.woff2') format('woff2');
  font-weight: 600 700;
}}
body {{ font-family: 'IRANSans', Tahoma, sans-serif; line-height: 1.55; margin: 0; padding: 20px; }}
</style>
</head>
<body>
<div id="out"></div>
<script src="/assets/vendor/mermaid/mermaid.min.js"></script>
<script>
window.mermaid.initialize({{
  startOnLoad: false,
  theme: 'base',
  themeVariables: {{
    fontFamily: "'IRANSans', 'JetBrains Mono', Tahoma, sans-serif",
    primaryColor: '#f3ecff',
    primaryTextColor: '#130829',
    primaryBorderColor: '#8136e5',
    lineColor: '#6c24cf',
    secondaryColor: '#e8fbff',
    tertiaryColor: '#faf8ff'
  }}
}});
(async () => {{
  await (document.fonts ? document.fonts.ready : Promise.resolve());
  const items = {payload_json};
  const out = document.getElementById('out');
  for (const [h, code] of Object.entries(items)) {{
    try {{
      const {{ svg }} = await window.mermaid.render('m_' + h, code);
      const wrap = document.createElement('div');
      wrap.className = 'm-done';
      wrap.setAttribute('data-hash', h);
      wrap.innerHTML = svg;
      out.appendChild(wrap);
    }} catch (err) {{
      const eDiv = document.createElement('div');
      eDiv.className = 'm-err';
      eDiv.setAttribute('data-hash', h);
      eDiv.textContent = String(err && err.message ? err.message : err);
      out.appendChild(eDiv);
    }}
  }}
  document.body.setAttribute('data-done', '1');
}})();
</script>
</body>
</html>"""

    tmp_html = DIAGRAMS_DIR / "_render_batch.html"
    tmp_html.write_text(batch_page, encoding="utf-8")

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a: Any, **kw: Any) -> None:
            super().__init__(*a, directory=str(ROOT), **kw)

        def log_message(self, *a: Any) -> None:
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        cmd = [
            browser_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--window-size=1400,2000",
            "--virtual-time-budget=25000",
            "--dump-dom",
            f"http://127.0.0.1:{port}/assets/diagrams/_render_batch.html",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        dom = res.stdout
        saved = 0
        for m in re.finditer(r'<div class="m-done" data-hash="([0-9a-f]+)">\s*(<svg\b[\s\S]*?</svg>)\s*</div>', dom):
            h, svg = m.group(1), m.group(2)
            if "viewBox=" in svg:
                (DIAGRAMS_DIR / f"{h}.svg").write_text(svg, encoding="utf-8")
                saved += 1
        for em in re.finditer(r'<div class="m-err" data-hash="([0-9a-f]+)">([\s\S]*?)</div>', dom):
            print(f"[MERMAID SYNTAX ERROR] hash={em.group(1)}: {html.unescape(em.group(2))[:300]}")
        print(f"Pre-rendered {saved}/{len(needed)} Mermaid diagram(s) to static SVG (0 KB client JS needed).")
    finally:
        httpd.shutdown()
        httpd.server_close()
        if tmp_html.exists():
            tmp_html.unlink()


def convert_markdown(body: str, src_path: Path, src_to_href: dict[Path, str]) -> str:
    body = re.sub(r"<details(\s*>)", r'<details markdown="1"\1', body)
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "attr_list", "md_in_html", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode}},
    )
    rendered = md.convert(body)

    def inline_cached_mermaid(m: re.Match[str]) -> str:
        raw_code = html.unescape(m.group(1)).strip()
        h = mermaid_hash(raw_code)
        svg_path = DIAGRAMS_DIR / f"{h}.svg"
        if svg_path.exists():
            svg = svg_path.read_text(encoding="utf-8").strip()
            return f'<div class="mermaid mermaid-static" data-processed="true">{svg}</div>'
        return m.group(0)

    rendered = re.sub(
        r'<pre><code class="language-mermaid">([\s\S]*?)</code></pre>',
        inline_cached_mermaid,
        rendered,
    )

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


def find_cover_paths(slug: str) -> dict[str, str]:
    base = slug if (COVERS_DIR / f"{slug}.jpg").exists() else "novatech-capstone-lab"
    webp = f"/assets/covers/{base}.webp" if (COVERS_DIR / f"{base}.webp").exists() else f"/assets/covers/{base}.jpg"
    thumb = (
        f"/assets/covers/thumbs/{base}.webp"
        if (COVERS_DIR / "thumbs" / f"{base}.webp").exists()
        else webp
    )
    return {
        "jpg": f"/assets/covers/{base}.jpg",
        "webp": webp,
        "thumb": thumb,
    }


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
        covers = find_cover_paths(p.stem)
        pages.append(
            {
                "src": p,
                "slug": p.stem,
                "num": chapter_badge_num(p.stem),
                "url_prefix": url_prefix,
                "out_rel": f"{url_prefix}/{p.stem}/index.html",
                "href": clean_path,
                "canonical": f"{SITE_URL}{clean_path}",
                "cover_jpg": covers["jpg"],
                "cover_webp": covers["webp"],
                "cover_thumb": covers["thumb"],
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
    lcp_preload_webp: str = "",
    lcp_preload_srcset: str = "",
    lcp_preload_sizes: str = "",
    active_nav: str = "",
    og_type: str = "website",
    keywords: str = "CompTIA Network+, N10-009, FreeIPA, آموزش شبکه, سابنتینگ, VLSM, VLAN, OSPF, لینوکس, DevOps, naeim-tech",
    include_math: bool = False,
    noindex: bool = False,
) -> str:
    # Non-render-blocking local KaTeX only on pages containing formulas
    math_head = ""
    math_script = ""
    if include_math:
        math_head = (
            '<link rel="stylesheet" href="/assets/vendor/katex/katex.min.css" media="print" onload="this.media=\'all\'">\n'
            '  <noscript><link rel="stylesheet" href="/assets/vendor/katex/katex.min.css"></noscript>'
        )
        math_script = (
            '<script defer src="/assets/vendor/katex/katex.min.js"></script>\n'
            '  <script defer src="/assets/vendor/katex/auto-render.min.js" '
            """onload="renderMathInElement(document.querySelector('.article'),{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],ignoredTags:['script','noscript','style','textarea','pre','code']});"></script>"""
        )

    if lcp_preload_webp and lcp_preload_srcset and lcp_preload_sizes:
        lcp_link = (
            f'<link rel="preload" as="image" href="{html.escape(lcp_preload_webp)}" '
            f'imagesrcset="{html.escape(lcp_preload_srcset)}" '
            f'imagesizes="{html.escape(lcp_preload_sizes)}" type="image/webp" fetchpriority="high">'
        )
    elif lcp_preload_webp:
        lcp_link = f'<link rel="preload" as="image" href="{html.escape(lcp_preload_webp)}" type="image/webp" fetchpriority="high">'
    else:
        lcp_link = ""

    robots_val = "noindex, follow" if noindex else "index, follow, max-image-preview:large, max-snippet:-1"
    og_image = f"{SITE_URL}{og_image_path}"
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in json_ld_objects
    )
    logo_src = "/assets/logo.webp" if (ASSETS_OUT / "logo.webp").exists() else "/assets/logo.png"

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

  <!-- Preload critical local IRANSans Persian fonts & LCP hero image (Zero external CDN) -->
  <link rel="preload" href="/assets/vendor/fonts/iransans/woff2/IRANSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="/assets/vendor/fonts/iransans/woff2/IRANSans-Bold.woff2" as="font" type="font/woff2" crossorigin>
  {lcp_link}

  <!-- Open Graph / Social SEO -->
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="fa_IR">
  <meta property="og:site_name" content="{SITE_NAME} ({SITE_NAME_EN})">
  <meta property="og:title" content="{html.escape(meta_title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{html.escape(canonical_url)}">
  <meta property="og:image" content="{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="675">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(meta_title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{og_image}">

  <!-- Local Bootstrap 5.3 RTL + Local Font Awesome 6 (non-blocking) + Theme CSS -->
  <link rel="stylesheet" href="/assets/vendor/bootstrap/bootstrap.rtl.min.css">
  <link rel="stylesheet" href="/assets/vendor/fontawesome/css/all.min.css" media="print" onload="this.media='all'">
  <noscript><link rel="stylesheet" href="/assets/vendor/fontawesome/css/all.min.css"></noscript>
  <link rel="stylesheet" href="/assets/style.css">
  {math_head}
  {ld_scripts}
</head>
<body>
  <a class="skip-link" href="#mainContent">پرش به محتوای اصلی</a>

  <header id="siteHeader" class="site-header">
    <div class="container-xxl d-flex align-items-center justify-content-between gap-3 px-3 px-md-4">
      <a class="brand" href="/" aria-label="{SITE_NAME} — صفحه‌ی اصلی">
        <span class="brand-logo-wrap">
          <img class="brand-logo-img" src="{logo_src}" alt="لوگوی {SITE_NAME}" width="46" height="56" decoding="async">
        </span>
        <span>
          {SITE_NAME}
          <span class="brand-sub">{SITE_DOMAIN}</span>
        </span>
      </a>
      <nav id="mainNav" class="main-nav" aria-label="منوی اصلی">
        <a{nav_cls('home')} href="/"><i class="fa-solid fa-house" aria-hidden="true"></i> خانه</a>
        <a{nav_cls('network-plus')} href="/courses/network-plus/00-roadmap-and-scenario/"><i class="fa-solid fa-network-wired" aria-hidden="true"></i> دوره‌ی +Network</a>
        <a{nav_cls('labs')} href="/courses/labs/novatech-capstone-lab/"><i class="fa-solid fa-flask" aria-hidden="true"></i> پروژه‌ی NovaTech</a>
        <a{nav_cls('blog')} href="/#blog"><i class="fa-solid fa-feather-pointed" aria-hidden="true"></i> مقالات تخصصی</a>
        <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener"><i class="fa-brands fa-github" aria-hidden="true"></i> گیت‌هاب</a>
      </nav>
      <div class="header-actions">
        <button id="openSearch" class="icon-btn" type="button" title="جستجو (Ctrl+K)" aria-label="جستجو در سایت">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
        </button>
        <button id="themeToggle" class="icon-btn" type="button" title="تغییر تم" aria-label="تغییر به حالت تیره">
          <i class="fa-solid fa-moon" aria-hidden="true"></i>
        </button>
        <a class="btn-nt btn-nt-dark d-none d-md-inline-flex" href="/courses/network-plus/00-roadmap-and-scenario/">
          <i class="fa-solid fa-rocket" aria-hidden="true"></i> شروع رایگان دوره
        </a>
        <button id="mobileToggle" class="icon-btn d-lg-none" type="button" aria-label="باز کردن منوی موبایل">
          <i class="fa-solid fa-bars" aria-hidden="true"></i>
        </button>
      </div>
    </div>
  </header>
  <div id="readProgress" class="read-progress" aria-hidden="true"></div>

  <div id="mainContent" class="ambient-wrap">
    {body_html}
  </div>

  <footer class="site-footer">
    <div class="container-xxl px-3 px-md-4">
      <div class="row g-4">
        <div class="col-12 col-lg-6 footer-col">
          <a class="brand" href="/">
            <span class="brand-logo-wrap">
              <img class="footer-logo-img" src="{logo_src}" alt="لوگوی {SITE_NAME}" width="56" height="68" loading="lazy" decoding="async">
            </span>
            <span>
              {SITE_NAME}
              <span class="brand-sub">{SITE_DOMAIN}</span>
            </span>
          </a>
          <p>
            آکادمی شخصی و وبلاگ فنی مسیر مهندسی شبکه، لینوکس و DevOps. تمام مقالات بر پایه‌ی جزوات واقعی،
            سرفصل‌های استاندارد جهانی (CompTIA Network+ N10-009 و مستندات رسمی لینوکس/FreeIPA) و یک سناریوی عملی یکپارچه
            نوشته شده‌اند تا یادگیری عمیق، کاربردی و رایگان در دسترس همه باشد.
          </p>
        </div>
        <div class="col-6 col-lg-3 footer-col">
          <h3 class="footer-heading">دوره‌های آموزشی</h3>
          <ul>
            <li><a href="/courses/network-plus/00-roadmap-and-scenario/">دوره‌ی جامع CompTIA Network+</a></li>
            <li><a href="/courses/labs/novatech-capstone-lab/">لابراتوار یکپارچه‌ی NovaTech</a></li>
            <li><a href="/#courses">دوره‌ی لینوکس LPIC-1 (به‌زودی)</a></li>
            <li><a href="/#courses">دوره‌ی مهندسی DevOps (به‌زودی)</a></li>
          </ul>
        </div>
        <div class="col-6 col-lg-3 footer-col">
          <h3 class="footer-heading">دسترسی سریع</h3>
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
        <span>© ۲۰۲۵–۲۰۲۶ {SITE_NAME} ({SITE_DOMAIN}) — منتشرشده با افتخار برای جامعه‌ی مهندسی فارسی</span>
        <div class="social-pill">
          <a href="https://github.com/naeim68/devops-journey" target="_blank" rel="noopener"><i class="fa-brands fa-github" aria-hidden="true"></i> GitHub</a>
          <a href="/feed.xml"><i class="fa-solid fa-rss" aria-hidden="true"></i> RSS</a>
          <a href="/sitemap.xml"><i class="fa-solid fa-sitemap" aria-hidden="true"></i> Sitemap</a>
        </div>
      </div>
    </div>
  </footer>

  <!-- Instant Global Search Modal -->
  <div id="searchModal" class="search-modal" role="dialog" aria-modal="true" aria-label="جستجو در مقالات">
    <div class="search-box">
      <label for="globalSearchInput" class="visually-hidden">جستجو در مقالات</label>
      <input id="globalSearchInput" type="search" placeholder="جستجو در عنوان و مباحث (مثلاً FreeIPA، VLSM، OSPF، VLAN، DNS…)" autocomplete="off">
      <ul id="globalSearchResults" class="search-results"></ul>
    </div>
  </div>

  <script>window.__NT_SEARCH__ = {search_json};</script>
  <script defer src="/assets/vendor/bootstrap/bootstrap.bundle.min.js"></script>
  <script defer src="/assets/app.js"></script>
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
    ensure_mermaid_svgs(all_pages)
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
                f'<small><i class="fa-solid fa-arrow-right" aria-hidden="true"></i> مقاله‌ی قبلی</small>{html.escape(blog_pages[b_idx - 1]["title"])}</a>'
                if b_idx > 0
                else '<a href="/"><small><i class="fa-solid fa-arrow-right" aria-hidden="true"></i> بازگشت</small>صفحه‌ی اصلی نعیم تک</a>'
            )
            next_link = (
                f'<a class="next" href="{blog_pages[b_idx + 1]["href"]}">'
                f'<small>مقاله‌ی بعدی <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></small>{html.escape(blog_pages[b_idx + 1]["title"])}</a>'
                if b_idx + 1 < len(blog_pages)
                else '<a class="next" href="/courses/network-plus/00-roadmap-and-scenario/"><small>دوره‌ی کامل <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></small>شروع دوره‌ی CompTIA Network+</a>'
            )
        else:
            prev_link = (
                f'<a href="{all_course_pages[idx - 1]["href"]}">'
                f'<small><i class="fa-solid fa-arrow-right" aria-hidden="true"></i> فصل قبلی</small>{html.escape(all_course_pages[idx - 1]["title"])}</a>'
                if idx > 0
                else "<div></div>"
            )
            next_link = (
                f'<a class="next" href="{all_course_pages[idx + 1]["href"]}">'
                f'<small>فصل بعدی <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></small>{html.escape(all_course_pages[idx + 1]["title"])}</a>'
                if idx + 1 < len(all_course_pages)
                else "<div></div>"
            )

        if is_blog:
            section_label = "مقالات تخصصی"
            section_url = "/#blog"
            sidebar_list_title = '<i class="fa-solid fa-feather-pointed" aria-hidden="true"></i> مقالات تخصصی'
            active_nav_key = "blog"
        elif is_lab:
            section_label = "لابراتوار یکپارچه"
            section_url = "/courses/labs/novatech-capstone-lab/"
            sidebar_list_title = '<i class="fa-solid fa-book-open" aria-hidden="true"></i> سرفصل‌های دوره‌ی +Network'
            active_nav_key = "labs"
        else:
            section_label = "دوره‌ی CompTIA Network+"
            section_url = "/courses/network-plus/00-roadmap-and-scenario/"
            sidebar_list_title = '<i class="fa-solid fa-book-open" aria-hidden="true"></i> سرفصل‌های دوره‌ی +Network'
            active_nav_key = "network-plus"

        notes_meta = (
            f'<span><i class="fa-solid fa-file-lines" aria-hidden="true"></i> {html.escape(page["notes_ref"])}</span>'
            if page["notes_ref"]
            else ""
        )
        content_html = convert_markdown(page["body"], page["src"], src_to_href)

        if is_blog:
            aside_html = f"""
          <div class="side-card">
            <h2 class="side-heading"><i class="fa-solid fa-list-ul" aria-hidden="true"></i> در این مقاله می‌خوانید</h2>
            <ul id="tocList" class="toc-list"></ul>
          </div>

          <div class="side-card">
            <h2 class="side-heading">{sidebar_list_title}</h2>
            <label for="sideSearch" class="visually-hidden">فیلتر فهرست</label>
            <input id="sideSearch" class="side-search" type="search" placeholder="فیلتر سریع…" autocomplete="off">
            <ul id="syllabusList" class="syllabus-list">{"".join(syl_items)}</ul>
          </div>

          <div class="side-card tinted">
            <h2 class="side-heading"><i class="fa-solid fa-graduation-cap" aria-hidden="true"></i> مطالعه‌ی تکمیلی (اختیاری)</h2>
            <p style="margin:0 0 .85rem;font-size:.85rem;color:var(--fg-secondary);line-height:1.85">
              این مقاله کاملاً مستقل و بدون پیش‌نیاز است. اگر دوست دارید مفاهیم پایه مثل DNS، پورت‌ها، فایروال و VLAN را هم از صفر یاد بگیرید، دوره‌ی رایگان +Network را ببینید.
            </p>
            <a class="btn-nt btn-nt-dark w-100" style="font-size:.85rem;padding:.5rem" href="/courses/network-plus/00-roadmap-and-scenario/">
              مشاهده‌ی دوره‌ی رایگان +Network <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
            </a>
          </div>

          <div class="side-card">
            <div class="share-row">
              <button id="copyLinkBtn" type="button"><i class="fa-solid fa-link" aria-hidden="true"></i> کپی لینک</button>
              <button type="button" onclick="window.scrollTo({{top:0,behavior:'smooth'}})"><i class="fa-solid fa-arrow-up" aria-hidden="true"></i> بالا</button>
            </div>
          </div>"""
        else:
            aside_html = f"""
          <div class="side-card tinted">
            <h2 class="side-heading"><i class="fa-solid fa-diagram-project" aria-hidden="true"></i> پروژه‌ی یکپارچه‌ی NovaTech</h2>
            <p style="margin:0 0 .85rem;font-size:.86rem;color:var(--fg-secondary);line-height:1.85">
              تمام مباحث این بخش روی شبکه‌ی واقعی شرکت نوا تک پیاده‌سازی می‌شود.
            </p>
            <a class="btn-nt btn-nt-dark w-100" style="font-size:.86rem;padding:.52rem" href="/courses/labs/novatech-capstone-lab/">
              مشاهده‌ی لابراتوار کامل <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
            </a>
          </div>

          <div class="side-card">
            <h2 class="side-heading"><i class="fa-solid fa-list-ul" aria-hidden="true"></i> در این مقاله می‌خوانید</h2>
            <ul id="tocList" class="toc-list"></ul>
          </div>

          <div class="side-card">
            <h2 class="side-heading">{sidebar_list_title}</h2>
            <label for="sideSearch" class="visually-hidden">فیلتر فهرست</label>
            <input id="sideSearch" class="side-search" type="search" placeholder="فیلتر سریع…" autocomplete="off">
            <ul id="syllabusList" class="syllabus-list">{"".join(syl_items)}</ul>
          </div>

          <div class="side-card">
            <div class="share-row">
              <button id="copyLinkBtn" type="button"><i class="fa-solid fa-link" aria-hidden="true"></i> کپی لینک</button>
              <button type="button" onclick="window.scrollTo({{top:0,behavior:'smooth'}})"><i class="fa-solid fa-arrow-up" aria-hidden="true"></i> بالا</button>
            </div>
          </div>"""

        body_html = f"""
  <div class="container-xxl main-container px-3 px-md-4">
    <nav class="breadcrumbs" aria-label="مسیر صفحه">
      <a href="/"><i class="fa-solid fa-house" aria-hidden="true"></i> خانه</a>
      <span>/</span>
      <a href="{section_url}">{section_label}</a>
      <span>/</span>
      <span aria-current="page">{html.escape(page["title"])}</span>
    </nav>

    <header class="article-hero">
      <div class="row g-4 align-items-center">
        <div class="col-12 col-lg-7">
          <div class="d-flex flex-wrap align-items-center gap-2">
            <span class="domain-chip"><i class="fa-solid fa-layer-group" aria-hidden="true"></i> {html.escape(page["domain"])}</span>
            <span class="badge-free">رایگان • فارسی</span>
          </div>
          <h1>{html.escape(page["title"])}</h1>
          <p class="article-hero-summary">{html.escape(page["summary"])}</p>
          <div class="article-meta-bar">
            <span class="author-badge"><span class="author-avatar">ن</span> نویسنده: {AUTHOR_NAME}</span>
            <span><i class="fa-regular fa-clock" aria-hidden="true"></i> زمان مطالعه: {page["minutes"]} دقیقه</span>
            {notes_meta}
            <span><i class="fa-regular fa-calendar" aria-hidden="true"></i> {TODAY_ISO}</span>
          </div>
        </div>
        <div class="col-12 col-lg-5">
          <div class="article-hero-cover">
            <img src="{page["cover_webp"]}" srcset="{page["cover_thumb"]} 600w, {page["cover_webp"]} 1200w" sizes="(max-width: 991px) 94vw, 480px" alt="تصویر کاور {html.escape(page["title"])}" width="1200" height="675" fetchpriority="high" decoding="async">
          </div>
        </div>
      </div>
    </header>

    <div class="row g-4 align-items-start">
      <div class="col-12 col-lg-8">
        <main class="article-main">
          <article class="article">
            {content_html}
          </article>
          <nav class="pager" aria-label="ناوبری بین فصل‌ها">{prev_link}{next_link}</nav>
        </main>
      </div>

      <div class="col-12 col-lg-4">
        <aside class="article-aside" aria-label="فهرست و دسترسی سریع">{aside_html}
        </aside>
      </div>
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
                "image": f"{SITE_URL}{page['cover_jpg']}",
                "mainEntityOfPage": {"@type": "WebPage", "@id": page["canonical"]},
                "author": {"@type": "Person", "name": AUTHOR_NAME, "url": SITE_URL},
                "publisher": {
                    "@type": "Organization",
                    "name": SITE_NAME,
                    "url": SITE_URL,
                    "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/logo.png"},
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
                        "item": f"{SITE_URL}/" if is_blog else f"{SITE_URL}{section_url}",
                    },
                    {"@type": "ListItem", "position": 3, "name": page["title"], "item": page["canonical"]},
                ],
            },
        ]
        if not is_blog:
            json_ld[0]["isPartOf"] = {
                "@type": "Course",
                "name": "دوره‌ی جامع CompTIA Network+ (N10-009)",
                "url": f"{SITE_URL}/courses/network-plus/00-roadmap-and-scenario/",
            }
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
            og_image_path=page["cover_jpg"],
            lcp_preload_webp=page["cover_webp"],
            lcp_preload_srcset=f'{page["cover_thumb"]} 600w, {page["cover_webp"]} 1200w',
            lcp_preload_sizes="(max-width: 991px) 94vw, 480px",
            active_nav=active_nav_key,
            og_type="article",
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
            f'<a class="btn-nt btn-nt-dark w-100 mt-1" href="{net_pages[0]["href"]}">مشاهده و شروع دوره <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></a>'
            if is_active
            else '<span class="btn-nt btn-nt-outline w-100 mt-1" style="opacity:.65;cursor:default"><i class="fa-regular fa-hourglass-half" aria-hidden="true"></i> در حال تدوین</span>'
        )
        meta_count = f"{len(net_pages)} فصل + لابراتوار" if is_active else "به‌زودی"
        if c["cover_slug"]:
            cp = find_cover_paths(c["cover_slug"])
            banner_inner = (
                f'<img src="{cp["thumb"]}" srcset="{cp["thumb"]} 600w, {cp["webp"]} 1200w" '
                f'sizes="(max-width: 767px) 92vw, 390px" alt="{html.escape(c["title"])}" '
                f'width="600" height="338" loading="lazy" decoding="async">'
            )
        else:
            banner_inner = f'<div class="course-emblem"><i class="{c["fa_icon"]}" aria-hidden="true"></i></div>'

        course_cards.append(
            f'<div class="col-12 col-md-6 col-lg-4">'
            f'  <article class="course-card" style="--card-accent:{c["accent"]}">'
            f'    <div class="course-banner">{banner_inner}</div>'
            f'    <div class="course-body">'
            f'      <div class="course-title-row"><h3>{html.escape(c["title"])}</h3>{badge}</div>'
            f'      <p class="course-desc">{html.escape(c["desc"])}</p>'
            f'      <div class="course-meta-row">'
            f'        <span><i class="fa-solid fa-signal" aria-hidden="true"></i>{c["level"]}</span>'
            f'        <span><i class="fa-solid fa-book-open" aria-hidden="true"></i>{meta_count}</span>'
            f'        <span><i class="fa-solid fa-laptop-code" aria-hidden="true"></i>{c["format"]}</span>'
            f'      </div>'
            f'      {cta}'
            f'    </div>'
            f'  </article>'
            f'</div>'
        )

    lesson_cards = []
    for p in all_course_pages:
        lesson_cards.append(
            f'<div class="col-12 col-md-6 col-lg-4 lesson-col" data-domain="{html.escape(p["domain"])}">'
            f'  <a class="lesson-card" href="{p["href"]}">'
            f'    <div class="lesson-thumb">'
            f'      <img src="{p["cover_thumb"]}" srcset="{p["cover_thumb"]} 600w, {p["cover_webp"]} 1200w" '
            f'           sizes="(max-width: 767px) 92vw, (max-width: 991px) 46vw, 380px" '
            f'           alt="تصویر {html.escape(p["title"])}" width="600" height="338" loading="lazy" decoding="async">'
            f'      <span class="lesson-num-badge">{html.escape(p["num"])}</span>'
            f'    </div>'
            f'    <div class="lesson-info">'
            f'      <span class="lesson-domain">{html.escape(p["domain"])}</span>'
            f'      <h3>{html.escape(p["title"])}</h3>'
            f'      <p>{html.escape(p["summary"])}</p>'
            f'      <div class="lesson-foot">'
            f'        <span><i class="fa-regular fa-clock" aria-hidden="true"></i> حدود {p["minutes"]} دقیقه</span>'
            f'        <span style="color:var(--primary)">مطالعه‌ی فصل <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></span>'
            f'      </div>'
            f'    </div>'
            f'  </a>'
            f'</div>'
        )

    blog_cards = []
    for p in blog_pages:
        blog_cards.append(
            f'<div class="col-12 col-md-6 col-lg-4">'
            f'  <a class="lesson-card" href="{p["href"]}">'
            f'    <div class="lesson-thumb">'
            f'      <img src="{p["cover_thumb"]}" srcset="{p["cover_thumb"]} 600w, {p["cover_webp"]} 1200w" '
            f'           sizes="(max-width: 767px) 92vw, 380px" '
            f'           alt="تصویر {html.escape(p["title"])}" width="600" height="338" loading="lazy" decoding="async">'
            f'      <span class="lesson-num-badge"><i class="fa-solid fa-star" aria-hidden="true"></i> مقاله‌ی ویژه</span>'
            f'    </div>'
            f'    <div class="lesson-info">'
            f'      <span class="lesson-domain">{html.escape(p["domain"])}</span>'
            f'      <h3>{html.escape(p["title"])}</h3>'
            f'      <p>{html.escape(p["summary"])}</p>'
            f'      <div class="lesson-foot">'
            f'        <span><i class="fa-regular fa-clock" aria-hidden="true"></i> حدود {p["minutes"]} دقیقه</span>'
            f'        <span style="color:var(--primary)">مطالعه‌ی مقاله <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></span>'
            f'      </div>'
            f'    </div>'
            f'  </a>'
            f'</div>'
        )

    blog_section_html = ""
    if blog_cards:
        blog_section_html = f"""
    <section id="blog">
      <div class="section-head">
        <div class="section-head-center"><h2>مقالات تخصصی و یادداشت‌های ویژه</h2></div>
      </div>
      <div class="row g-4">{"".join(blog_cards)}</div>
    </section>
"""

    first_href = net_pages[0]["href"] if net_pages else "/"
    lab_href = lab_pages[0]["href"] if lab_pages else first_href
    hero_covers = find_cover_paths("novatech-capstone-lab")
    logo_src = "/assets/logo.webp" if (ASSETS_OUT / "logo.webp").exists() else "/assets/logo.png"

    home_body = f"""
  <main class="container-xxl main-container px-3 px-md-4">
    <section class="hero-box">
      <div class="row g-4 g-lg-5 align-items-center">
        <div class="col-12 col-lg-7">
          <span class="hero-pill"><i class="fa-solid fa-shield-halved" aria-hidden="true"></i> آکادمی شخصی مهندسی زیرساخت • {SITE_DOMAIN}</span>
          <h1 class="hero-title">یادگیری <mark>شبکه، لینوکس و DevOps</mark> از صفرِ مطلق تا پروژه‌ی سازمانی</h1>
          <p class="hero-desc">
            به‌جای مقالات پراکنده و تئوری خشک، اینجا تمام جزوات دست‌نویس من بر پایه‌ی استاندارد جهانی
            <strong>CompTIA Network+ (N10-009)</strong> و مستندات رسمی لینوکس تکمیل شده و با مثال، تمرین و لابراتوار در قالب
            طراحی شبکه‌ی واقعی شرکت <strong>نوا تک (NovaTech)</strong> یکپارچه شده‌اند.
          </p>
          <div class="d-flex flex-wrap gap-3 mb-4">
            <a class="btn-nt btn-nt-primary" href="{first_href}"><i class="fa-solid fa-play" aria-hidden="true"></i> شروع رایگان دوره‌ی +Network</a>
            <a class="btn-nt btn-nt-outline" href="{lab_href}"><i class="fa-solid fa-flask" aria-hidden="true"></i> مشاهده‌ی پروژه‌ی NovaTech</a>
          </div>
          <div class="d-flex flex-wrap gap-4 pt-3" style="border-top:1px solid var(--border)">
            <div class="d-flex align-items-center gap-2 stat-item">
              <div class="stat-icon"><i class="fa-solid fa-book-open" aria-hidden="true"></i></div>
              <div><strong>{len(net_pages)} فصل کامل + لابراتوار</strong><span>پوشش ۱۰۰٪ دامنه‌های N10-009</span></div>
            </div>
            <div class="d-flex align-items-center gap-2 stat-item">
              <div class="stat-icon"><i class="fa-solid fa-clock" aria-hidden="true"></i></div>
              <div><strong>~{total_minutes} دقیقه آموزش جامع</strong><span>همراه با تمرین، Wireshark و Packet Tracer</span></div>
            </div>
            <div class="d-flex align-items-center gap-2 stat-item">
              <div class="stat-icon"><i class="fa-solid fa-award" aria-hidden="true"></i></div>
              <div><strong>۱۰۰٪ رایگان و فارسی</strong><span>متن‌باز و میزبانی کاملاً لوکال</span></div>
            </div>
          </div>
        </div>

        <div class="col-12 col-lg-5">
          <div class="hero-visual">
            <span class="hero-floating-tag">
              <img src="{logo_src}" alt="" width="18" height="22" decoding="async">
              <span>CompTIA Network+ N10-009</span>
            </span>
            <img class="hero-cover-img" src="{hero_covers["webp"]}" srcset="{hero_covers["thumb"]} 600w, {hero_covers["webp"]} 1200w" sizes="(max-width: 991px) 94vw, 520px" alt="معماری شبکه‌ی سازمانی شرکت NovaTech در نعیم تک" width="1200" height="675" fetchpriority="high" decoding="async">
            <div class="hero-caption">
              <span>سناریوی یکپارچه‌ی کل دوره: <strong>شرکت NovaTech (تهران + شیراز)</strong></span>
              <span class="dot"><i class="fa-solid fa-circle-check" aria-hidden="true"></i> 7 VLANs · OSPF · VPN</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="courses">
      <div class="section-head">
        <div class="section-head-center"><h2>مسیر و دوره‌های آموزشی</h2></div>
        <a class="btn-nt btn-nt-outline" href="{first_href}">نقشه‌ی راه کامل <i class="fa-solid fa-arrow-left" aria-hidden="true"></i></a>
      </div>
      <div class="row g-4">{"".join(course_cards)}</div>
    </section>

    {blog_section_html}

    <section id="capstone">
      <div class="section-head">
        <div class="section-head-center"><h2>سناریوی یکپارچه‌ی واقعی: شرکت نوا تک (NovaTech)</h2></div>
      </div>
      <div class="capstone-card">
        <div class="row g-4 align-items-center">
          <div class="col-12 col-lg-7">
            <span class="domain-chip"><i class="fa-solid fa-flask" aria-hidden="true"></i> پروژه‌ی محورِ تمام دوره‌ها</span>
            <h3>یک شبکه‌ی شرکتی ۳ طبقه + شعبه‌ی شیراز؛ ساخته‌شده فصل‌به‌فصل!</h3>
            <p class="mb-3" style="color:var(--fg-secondary);font-size:.95rem">
              از فصل اول تا فصل دوازدهم، هر مفهومی که می‌خوانید مستقیم روی شبکه‌ی شرکت NovaTech پیاده‌سازی می‌شود:
              از سابنتینگ VLSM و کابل‌کشی MDF/IDF گرفته تا LACP، RSTP، Inter-VLAN، OSPF، NAT Overload،
              ایزوله‌سازی Guest با ACL، تونل Site-to-Site VPN، سرور هویت FreeIPA و ۵ سناریوی عیب‌یابی واقعی.
            </p>
            <div class="chip-list">
              <span class="chip">VLSM &amp; IPv6</span>
              <span class="chip">VLAN 802.1Q</span>
              <span class="chip">LACP &amp; RSTP</span>
              <span class="chip">OSPF Area 0</span>
              <span class="chip">NAT / DMZ</span>
              <span class="chip">DHCP Relay</span>
              <span class="chip">ACL &amp; IPsec</span>
              <span class="chip">FreeIPA &amp; Syslog</span>
            </div>
            <a class="btn-nt btn-nt-primary" href="{lab_href}">
              <i class="fa-solid fa-terminal" aria-hidden="true"></i> باز کردن لابراتوار و کانفیگ کامل Cisco IOS
            </a>
          </div>
          <div class="col-12 col-lg-5">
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
        </div>
      </div>
    </section>

    <section id="syllabus">
      <div class="section-head">
        <div class="section-head-center"><h2>سرفصل‌ها و مقالات دوره‌ی CompTIA Network+</h2></div>
      </div>
      <div class="filter-bar" aria-label="فیلتر بر اساس دامنه‌ی CompTIA">
        <button class="filter-btn active" type="button" data-filter="all">همه‌ی فصل‌ها ({len(all_course_pages)})</button>
        <button class="filter-btn" type="button" data-filter="Domain 1">Domain 1 • مفاهیم (23%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 2">Domain 2 • پیاده‌سازی (20%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 3">Domain 3 • عملیات (19%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 4">Domain 4 • امنیت (14%)</button>
        <button class="filter-btn" type="button" data-filter="Domain 5">Domain 5 • عیب‌یابی (24%)</button>
        <button class="filter-btn" type="button" data-filter="Capstone">لابراتوار نهایی</button>
      </div>
      <div class="row g-4">{"".join(lesson_cards)}</div>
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
            og_image_path=hero_covers["jpg"],
            lcp_preload_webp=hero_covers["webp"],
            lcp_preload_srcset=f'{hero_covers["thumb"]} 600w, {hero_covers["webp"]} 1200w',
            lcp_preload_sizes="(max-width: 991px) 94vw, 520px",
            active_nav="home",
            og_type="website",
        ),
        encoding="utf-8",
    )
    built += 1

    not_found_body = """
  <main class="container-xxl main-container text-center py-5 px-3">
    <span class="hero-pill"><i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i> خطای ۴۰۴</span>
    <h1 class="hero-title mt-3">صفحه‌ای که دنبالش بودید پیدا نشد</h1>
    <p class="hero-desc mx-auto mb-4" style="max-width:540px">آدرس را بررسی کنید یا از کلید جستجو (Ctrl+K) برای یافتن فصل مورد نظر استفاده کنید.</p>
    <a class="btn-nt btn-nt-primary" href="/"><i class="fa-solid fa-house" aria-hidden="true"></i> بازگشت به صفحه‌ی اصلی</a>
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
    print(f"Built {built} HTML page(s) + sitemap.xml ({len(sitemap_urls)} URLs) + feed.xml + robots.txt (100% Local Assets)")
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
