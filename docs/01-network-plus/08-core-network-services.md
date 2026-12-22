---
title: فصل ۸: سرویس‌های حیاتی شبکه — DHCP، DNS، NTP و ARP
domain: Domain 2 • Network Implementation
summary: فرآیند DORA و تنظیم Scope/Relay در DHCP، معماری DNS و انواع رکوردها (A, AAAA, CNAME, MX, TXT, PTR, SRV) به همراه DNSSEC/DoH، همگام‌سازی زمان با NTP Stratum، و عملکرد ARP.
notes: جزوه‌ی جلسات ۳، ۴ و ۵ (فایل‌های 01، 02، 03 و 07)
---

# فصل ۸: سرویس‌های حیاتی شبکه — DHCP، DNS، NTP و ARP

بدون چهار سرویس زیر، حتی اگر همه‌ی کابل‌ها و روترها سالم باشند، کاربران احساس می‌کنند «شبکه قطع است»!

---

## ۸.۱ سرویس DHCP (اختصاص خودکار IP)

پروتکل **DHCP (UDP 67 سرور / UDP 68 کلاینت)** به‌جای تنظیم دستی تک‌تک سیستم‌ها، به‌صورت خودکار **IP، Subnet Mask، Default Gateway و DNS Server** را تحویل می‌دهد.

### فرآیند ۴ مرحله‌ای DORA
```mermaid
sequenceDiagram
    participant C as Client (0.0.0.0)
    participant S as DHCP Server (10.10.1.40)
    C->>S: 1. DHCP Discover (Broadcast)
    S->>C: 2. DHCP Offer (پیشنهاد IP + Lease Time)
    C->>S: 3. DHCP Request (Broadcast — پذیرش پیشنهاد)
    S->>C: 4. DHCP ACK (تأیید نهایی و ثبت Lease)
```

### مفاهیم کلیدی تنظیم DHCP (و نکات پیاده‌سازی)
- **Scope / Pool:** بازه‌ی آدرس‌های قابل توزیع (مثلاً `10.10.0.10 – 10.10.0.60`).
- **Exclusion Range:** آدرس‌هایی که سرورهای استاتیک (مثل Gateway و سرور لینوکس) دارند تا **تداخل IP (IP Conflict)** رخ ندهد! *(اصلاح جزوه‌ی 02: در تمرین کلاسی، IP استاتیک لینوکس `.20` نباید داخل استخر `.11–.20` می‌بود؛ همیشه IPهای استاتیک را خارج از Pool یا در Exclusion بگذارید.)*
- **Reservation:** اختصاص همیشگی یک IP ثابت به یک **MAC Address** مشخص (مناسب پرینتر شبکه).
- **Lease Time:** مدت اعتبار اجاره‌ی IP (مثلاً ۸ روز برای کارمندان، ۲ ساعت برای Guest Wi-Fi تا استخر پر نشود).
- **DHCP Relay Agent (`ip helper-address`):** چون `DHCP Discover` یک Broadcast است و از روتر عبور نمی‌کند، وقتی سرور DHCP در `VLAN 40` است و کلاینت در `VLAN 20`، روی اینترفیس `VLAN 20` در روتر/Core Switch دستور `ip helper-address 10.10.1.40` می‌زنیم تا درخواست را Unicast به سرور DHCP برساند!
- **APIPA Fallback:** اگر هیچ سرور DHCP جواب نداد، سیستم موقتاً یک IP از `169.254.x.x/16` می‌گیرد (بدون Gateway).

```powershell
# آزادسازی و دریافت مجدد IP از DHCP در ویندوز
ipconfig /release
ipconfig /renew
```

---

## ۸.۲ سرویس DNS و انواع رکوردها (Name Resolution)

تمام ارتباطات شبکه در نهایت با **IP** انجام می‌شود؛ **DNS (پورت 53)** نام‌های خوانا (مثل `naeim-tech.ir`) را به IP ترجمه می‌کند.

*(در جزوه به **WINS** و **NetBIOS** هم اشاره شده؛ توجه کنید WINS منسوخ شده و امروزه ترجمه‌ی نام عملاً با **DNS** و در شبکه‌ی محلی با mDNS/LLMNR انجام می‌شود.)*

### سلسله‌مراتب حل نام (DNS Resolution)
1. کش محلی سیستم‌عامل و فایل `hosts` (`/etc/hosts` یا `C:\Windows\System32\drivers\etc\hosts`).
2. **Recursive Resolver** (سرور DNS داخلی یا عمومی مثل `1.1.1.1` و `8.8.8.8`).
3. پرس‌وجوی سلسله‌مراتبی از **Root Servers (`.`)** ← **TLD (`.ir`, `.com`)** ← **Authoritative Name Server** دامنه.

### جدول رکوردهای حیاتی DNS (ضروری در N10-009 و DevOps)

| نوع رکورد | کاربرد | مثال برای دامنه‌ی `naeim-tech.ir` |
|---|---|---|
| **`A`** | نگاشت نام به **IPv4** | `naeim-tech.ir → 185.199.108.153` |
| **`AAAA`** | نگاشت نام به **IPv6** | `naeim-tech.ir → 2606:50c0:8000::153` |
| **`CNAME`** | نام مستعار (Alias) به یک دامنه‌ی دیگر | `www.naeim-tech.ir → naeim-tech.ir` |
| **`MX`** | تعیین سرور ایمیل ورودی (دارای Priority) | `10 mail.naeim-tech.ir` |
| **`TXT`** | متن دلخواه؛ کلیدی برای اثبات مالکیت و **امنیت ایمیل (SPF، DKIM، DMARC)** | `"v=spf1 include:_spf.google.com ~all"` |
| **`PTR`** | جستجوی معکوس (**Reverse DNS**: IP به نام) | `153.108.199.185.in-addr.arpa → web01` |
| **`NS`** | مشخص‌کننده‌ی سرورهای DNS معتبر دامنه | `ns1.cloudflare.com` |
| **`SOA`** | اطلاعات مدیریتی Zone (شماره سریال، Refresh، TTL) | متادیتای ابتدای هر Zone |
| **`SRV`** | مشخص کردن میزبان و پورت یک سرویس خاص (بسیار مهم در Active Directory و VoIP) | `_ldap._tcp.novatech.local → dc01:389` |

### امنیت DNS (تکمیلی N10-009)
- **DNSSEC:** امضای دیجیتال رکوردهای DNS برای جلوگیری از جعل پاسخ (**DNS Spoofing/Poisoning**).
- **DoH (DNS over HTTPS — پورت 443)** و **DoT (DNS over TLS — پورت 853):** رمزنگاری پرس‌وجوهای DNS بین کلاینت و Resolver تا در مسیر شنود نشوند.

### مثال عملی: عیب‌یابی DNS در لینوکس و ویندوز

```bash
# لینوکس: ابزار قدرتمند dig
dig naeim-tech.ir A +short
dig naeim-tech.ir MX +short
dig @8.8.8.8 naeim-tech.ir TXT
dig -x 8.8.8.8 +short    # Reverse DNS (PTR)
```

```powershell
# ویندوز: nslookup و PowerShell
nslookup -type=MX naeim-tech.ir 1.1.1.1
Resolve-DnsName naeim-tech.ir -Type A
```

---

## ۸.۳ همگام‌سازی زمان با NTP (Network Time Protocol)

شاید در نگاه اول ساعت سیستم کم‌اهمیت به نظر برسد، اما در شبکه‌ی واقعی **اختلاف چند دقیقه‌ای ساعت** باعث فاجعه می‌شود:
- احراز هویت **Kerberos / Active Directory** (اختلاف بیش از ۵ دقیقه) از کار می‌افتد!
- گواهی‌های **TLS/HTTPS** نامعتبر شناخته می‌شوند!
- تطبیق لاگ‌های امنیتی بین فایروال و سرورها (SIEM) غیرممکن می‌شود!

**NTP (UDP 123)** زمان را در ساختار لایه‌ای **Stratum** همگام می‌کند:
- **Stratum 0:** ساعت اتمی یا گیرنده‌ی GPS.
- **Stratum 1:** سرورهای مستقیم متصل به Stratum 0.
- **Stratum 2 / 3:** سرورهای اینترنتی (`pool.ntp.org`) و سرور NTP داخلی سازمان.
- *(در محیط‌های دقیق‌تر مالی/مخابراتی از **PTP — Precision Time Protocol** با دقت نانوثانیه استفاده می‌شود.)*

---

## ۸.۴ پروتکل ARP (Address Resolution Protocol)

در یک LAN، سیستم شما IP مقصد (یا IP گیت‌وی) را می‌داند، اما برای ساختن **Frame لایه‌ی ۲** به **MAC Address** نیاز دارد:
1. سیستم یک **ARP Request** به صورت Broadcast می‌فرستد: *«هر کس IP `10.10.0.1` را دارد، MAC خودش را به من بگوید!»*
2. صاحب آن IP با یک **ARP Reply** به صورت Unicast پاسخ می‌دهد و هر دو در **ARP Cache** ذخیره می‌کنند.

```bash
# مشاهده و پاک‌سازی جدول ARP
arp -a              # ویندوز و لینوکس
ip neigh show       # دستور مدرن لینوکس
arp -d *            # پاک‌سازی کش ARP در ویندوز (با دسترسی Admin)
```

---

## 🏢 پیاده‌سازی روی سناریوی شرکت NovaTech

در شبکه‌ی **NovaTech**:
1. سرورهای داخلی `10.10.1.40` (اصلی) و `10.10.1.41` (پشتیبان) در **`VLAN 40`** نقش **DNS + DHCP + NTP** را دارند.
2. روی سوییچ `HQ-Core` در تمام VLANهای کاربری (`10, 20, 30, 60`) دستور `ip helper-address 10.10.1.40` و `10.10.1.41` تنظیم می‌شود تا همه‌ی کارمندان خودکار IP بگیرند.
3. برای **Guest Wi-Fi (`VLAN 60`)**، Lease Time برابر **۲ ساعت** و DNS برابر `1.1.1.1` تنظیم می‌شود تا مهمان‌ها به DNS داخلی دسترسی نداشته باشند.
4. دامنه‌ی داخلی `corp.novatech.local` از دامنه‌ی عمومی `naeim-tech.ir` جداست (**Split-Horizon DNS**).

---

## 📝 تمرین‌های فصل ۸

**تمرین ۱:** کارمند جدیدی لپ‌تاپش را به شبکه‌ی `VLAN 20` وصل کرده و `ipconfig` آدرس `169.254.81.14` را نشان می‌دهد. دو علت بسیار محتمل چیست؟

**تمرین ۲:** ایمیل‌های ارسالی از دامنه‌ی یک شرکت مدام به پوشه‌ی Spam می‌روند و ایمیل‌های ورودی هم نمی‌رسند. کدام رکوردهای DNS را باید بررسی کنید؟

**تمرین ۳:** سرور DHCP در `VLAN 40` است و کلاینت‌ها در `VLAN 20` هستند. چرا بدون تنظیم اضافه روی روتر، کلاینت‌ها IP نمی‌گیرند و راه‌حل چیست؟

<details>
<summary>نمایش پاسخ تمرین‌ها</summary>

1. آدرس `169.254.x.x` یعنی **APIPA** و شکست فرآیند DHCP. علل محتمل: (الف) خاموش بودن سرویس DHCP یا پر شدن Scope، (ب) نبود `ip helper-address` روی روتر/SVI، یا (ج) وصل بودن پورت به VLAN اشتباه.
2. برای ایمیل‌های **ورودی**: رکورد **`MX`** (و رکورد `A` سرور ایمیل). برای جلوگیری از رفتن ایمیل‌های **خروجی** به Spam: رکوردهای **`TXT`** مربوط به **SPF، DKIM و DMARC** و رکورد **`PTR`** (Reverse DNS) آی‌پی سرور ایمیل.
3. چون `DHCP Discover` یک بسته‌ی **Broadcast** است و روتر Broadcast را از یک VLAN به VLAN دیگر عبور نمی‌دهد. راه‌حل: فعال‌سازی **DHCP Relay (`ip helper-address`)** روی رابط `VLAN 20` در روتر/L3 Switch.

</details>
