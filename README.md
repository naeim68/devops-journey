# 🚀 DevOps & Infrastructure Engineering Journey (`naeim-tech.ir`)

وبلاگ و مرجع آموزشی فارسی مسیر مهندسی **شبکه، لینوکس و DevOps** — ساخته‌شده بر پایه‌ی جزوات دست‌نویس، تکمیل‌شده با استانداردهای رسمی جهانی و یکپارچه‌شده در قالب یک سناریوی واقعی (**شرکت نوا تک — NovaTech Co.**).

🌐 **مشاهده‌ی وبلاگ آنلاین:** [https://naeim-tech.ir](https://naeim-tech.ir)

---

## 📚 دوره‌های موجود

### ۱. دوره‌ی جامع CompTIA Network+ (N10-009) — ✅ تکمیل‌شده
۱۲ فصل آموزشی منظم + ۱ لابراتوار یکپارچه‌ی نهایی با پوشش کامل ۵ دامنه‌ی رسمی CompTIA N10-009:

- [۰. معرفی دوره، تطبیق N10-009 و سناریوی NovaTech](docs/01-network-plus/00-roadmap-and-scenario.md)
- [۱. مبانی شبکه، معماری‌ها، توپولوژی‌ها و مدل‌های مدیریتی](docs/01-network-plus/01-network-fundamentals.md)
- [۲. مدل‌های OSI و TCP/IP، پروتکل‌ها و پورت‌های کلیدی](docs/01-network-plus/02-osi-tcpip-and-ports.md)
- [۳. لایه‌ی فیزیکی، کابل‌کشی مسی، فیبر نوری، اترنت و اتاق سرور](docs/01-network-plus/03-physical-media-and-cabling.md)
- [۴. آدرس‌دهی IPv4، سابنتینگ، CIDR، VLSM و NAT](docs/01-network-plus/04-ipv4-subnetting-and-vlsm.md)
- [۵. آدرس‌دهی و معماری IPv6 از صفر تا عمل](docs/01-network-plus/05-ipv6-addressing.md)
- [۶. سوییچینگ، VLAN، Trunking (802.1Q)، STP و LACP](docs/01-network-plus/06-switching-and-vlans.md)
- [۷. مسیریابی (Routing)، پروتکل‌های پویا و Inter-VLAN](docs/01-network-plus/07-routing-fundamentals.md)
- [۸. سرویس‌های حیاتی شبکه: DHCP، DNS، NTP و ARP](docs/01-network-plus/08-core-network-services.md)
- [۹. شبکه‌های بی‌سیم (Wi-Fi)، کلود، SDN و Zero Trust](docs/01-network-plus/09-wireless-and-modern-networks.md)
- [۱۰. امنیت شبکه، رمزنگاری، PKI/TLS، فایروال، VPN و سخت‌سازی](docs/01-network-plus/10-network-security-and-vpn.md)
- [۱۱. عملیات شبکه، دسترس‌پذیری بالا (HA)، مستندسازی و مانیتورینگ](docs/01-network-plus/11-network-operations-and-monitoring.md)
- [۱۲. متدولوژی عیب‌یابی CompTIA، ابزارها و دفترچه‌ی رفع خطا](docs/01-network-plus/12-network-troubleshooting.md)
- [🧪 لابراتوار یکپارچه‌ی نهایی: پیاده‌سازی کامل شبکه‌ی NovaTech](labs/network-plus/novatech-capstone-lab.md)

### ۲. مقالات تخصصی مستقل (Identity & Infrastructure)
- [🔐 راهنمای جامع FreeIPA از صفر تا پروداکشن: مدیریت متمرکز هویت، دسترسی و DNS در لینوکس](docs/blog/freeipa-complete-guide.md)

### ۳. دوره‌ی لینوکس (LPIC-1 & Admin) — 🔜 به‌زودی
### ۴. دوره‌ی DevOps (Docker, Ansible, CI/CD, Monitoring) — 🔜 به‌زودی

---

## ⚡ معماری فنی و بهینه‌سازی سرعت (100% Self-Hosted)

- **صفر وابستگی به CDN خارجی:** تمام کتابخانه‌ها در `assets/vendor/` داخل همین مخزن میزبانی شده‌اند (Bootstrap 5.3.3 RTL، Font Awesome 6.5.2 Free، فونت‌های محلی **IRANSans 5** در ۶ وزن WOFF2/TTF به‌همراه نسخه‌ی FaNum و JetBrains Mono، KaTeX و پیش‌رندر برداری دیاگرام‌های Mermaid).
- **تصاویر WebP ریسپانسیو و `CLS = 0`:** نسخه‌های ۶۰۰ پیکسلی (`assets/covers/thumbs/*.webp`) و ۱۲۰۰ پیکسلی (`assets/covers/*.webp`) با `srcset`، ابعاد صریح و `fetchpriority="high"` برای بهینه‌سازی Core Web Vitals و Google PageSpeed Insights.

## 🛠️ ساخت و پیش‌نمایش محلی وبلاگ

سایت به‌صورت ایستا (Static HTML/CSS/JS با پشتیبانی کامل RTL، حالت تاریک/روشن و دیاگرام‌های Mermaid) از روی فایل‌های Markdown پوشه‌ی `docs/` و `labs/` ساخته می‌شود:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts/build_site.py --serve
```

سپس در مرورگر باز کنید: `http://127.0.0.1:8000`
