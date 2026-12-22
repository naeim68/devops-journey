---
title: فصل ۶: سوییچینگ، VLAN، Trunking (802.1Q)، STP و LACP
domain: Domain 2 • Network Implementation
summary: تفاوت هاب و سوییچ (MAC Table و حوزه‌های Collision/Broadcast)، مفهوم و پیاده‌سازی VLAN، پورت Access و Trunk، تگ‌زنی 802.1Q در برابر ISL، جلوگیری از حلقه با STP/RSTP و تجمیع لینک با LACP.
notes: جزوه‌ی جلسات ۵، ۷ و ۸ (فایل‌های 04، 05، 06 و 09)
---

# فصل ۶: سوییچینگ، VLAN، Trunking (802.1Q)، STP و LACP

## ۶.۱ هاب در برابر سوییچ و MAC Address Table

| ویژگی | **Hub** (منسوخ) | **Layer 2 Switch** |
|---|---|---|
| لایه‌ی OSI | لایه‌ی ۱ (Physical) | لایه‌ی ۲ (Data Link) |
| رفتار ارسال | هر فریم را روی همه‌ی پورت‌ها تکرار می‌کند | بر اساس **MAC Address Table** فقط به پورت مقصد می‌فرستد |
| حوزه‌ی برخورد (Collision Domain) | تمام پورت‌ها در **یک** حوزه‌ی برخورد | **هر پورت** یک حوزه‌ی برخورد جداگانه (Full-Duplex بدون برخورد) |
| حوزه‌ی Broadcast | همه در یک Broadcast Domain | پیش‌فرض همه‌ی پورت‌ها در یک Broadcast Domain (مگر **VLAN** ببندیم) |
| سیستم‌عامل و مدیریت | ندارد | مدل‌های Manageable دارای IOS/CLI، VLAN، SSH و SNMP هستند |

### سوییچ چطور یاد می‌گیرد؟ (MAC Learning)
1. وقتی کامپیوتر A فریمی به پورت `Fa0/1` می‌فرستد، سوییچ **Source MAC** را در جدول `MAC Table` کنار `Fa0/1` ثبت می‌کند.
2. سپس **Destination MAC** را در جدول جستجو می‌کند:
   - اگر پیدا شد ← فقط به همان پورت می‌فرستد (**Unicast Forwarding**).
   - اگر پیدا نشد (Unknown Unicast) یا مقصد Broadcast بود (`FF:FF:FF:FF:FF:FF`) ← به همه‌ی پورت‌های همان VLAN جز پورت ورودی می‌فرستد (**Flooding**).

---

## ۶.۲ مفهوم VLAN (Virtual LAN) و تفاوت Subnet با Segment

فرض کنید در ساختمان ۳ طبقه‌ی **NovaTech**، کارمندان تیم‌های **IT**، **Engineering** و **Finance** در هر سه طبقه پخش شده‌اند.
- **راه‌حل غیرمنطقی:** خریدن ۳ سوییچ جدا برای هر طبقه (مجموعاً ۹ سوییچ!) و کابل‌کشی تکراری.
- **راه‌حل استاندارد (VLAN):** روی همان سوییچ ۲۴ پورتی هر طبقه، پورت‌ها را به صورت **منطقی** به شبکه‌های جدا (VLAN 10، VLAN 20، VLAN 30) تقسیم می‌کنیم!

### مزایای کلیدی VLAN
1. **کوچک کردن Broadcast Domain:** ترافیک Broadcast تیم مهمان (Guest) به سیستم‌های مالی نمی‌رسد.
2. **امنیت و ایزولاسیون:** دو کامپیوتر کنار هم روی یک سوییچ، اگر در دو VLAN متفاوت باشند بدون روتر (و مجوز ACL/فایروال) اصلاً هم را نمی‌بینند.
3. **انعطاف‌پذیری فیزیکی:** کارمند اگر میزش را به طبقه‌ی دیگر ببرد، فقط VLAN پورتش عوض می‌شود.

> **تفاوت Subnet و Segment:** هر VLAN یک **Broadcast Domain** (لایه ۲) و معمولاً یک **Subnet** (لایه ۳) اختصاصی است؛ در حالی که **Segment** به بخشی از رسانه‌ی فیزیکی (مثلاً یک لینک یا یک حوزه‌ی برخورد) گفته می‌شود.

---

## ۶.۳ پورت Access در برابر پورت Trunk و تگ‌زنی IEEE 802.1Q

- **Access Port:** فقط متعلق به **یک VLAN** است (مثلاً پورت متصل به کامپیوتر کارمند یا پرینتر). فریم‌های عبوری روی این پورت بدون تگ (Untagged) هستند.
- **Trunk Port:** لینک بین دو سوییچ (یا سوییچ و روتر) که ترافیک **چندین VLAN** را هم‌زمان عبور می‌دهد. برای اینکه سوییچ مقابل بفهمد هر فریم متعلق به کدام VLAN است، یک برچسب (**Tag**) به فریم اضافه می‌شود.

```mermaid
flowchart LR
    PC1["PC-IT<br/>VLAN 10"] ---|"Access (Untagged)"| SW1["Switch الطبقه ۱"]
    PC2["PC-Eng<br/>VLAN 20"] ---|"Access (Untagged)"| SW1
    SW1 ===|"Trunk 802.1Q (Tagged: 10, 20)"| SW2["Core Switch"]
    SW2 ---|"Access"| SRV1["Server-IT<br/>VLAN 10"]
```

### مقایسه‌ی 802.1Q (dot1q) و ISL
- **ISL (Inter-Switch Link):** اختصاصی سیسکو، **منسوخ‌شده**؛ کل فریم را با هدر ۲۶ بایتی + CRC 4 بایتی (جمعاً ۳۰ بایت سربار) کپسوله می‌کرد.
- **IEEE 802.1Q (dot1q — استاندارد جهانی امروز):** یک تگ **۴ بایتی** داخل هدر اترنت (بین Source MAC و Type) درج می‌کند شامل:
  - `TPID` (16 بیت — مقدار `0x8100`)
  - `PCP / Priority` (3 بیت — اولویت QoS مثل صدای VoIP)
  - `DEI / CFI` (1 بیت)
  - `VID (VLAN ID)` (12 بیت — امکان تعریف تا $2^{12} = 4096$ شناسه؛ بازه‌ی مجاز `1–4094`)
- **Native VLAN:** در 802.1Q، ترافیک یک VLAN خاص (پیش‌فرض `VLAN 1`) بدون تگ از روی Trunk عبور می‌کند. **قاعده‌ی امنیتی:** در هر دو سر Trunk باید Native VLAN یکسان و به یک VLAN بلااستفاده تغییر داده شود (جلوگیری از حمله‌ی VLAN Hopping).

### پیکربندی عملی روی Cisco IOS (از جزوه و سناریوی NovaTech)

```ios
enable
configure terminal
hostname SW-F1

! 1. تعریف VLAN ها
vlan 10
 name IT_DevOps
vlan 20
 name Engineering
vlan 30
 name Finance_HR
vlan 99
 name Management
exit

! 2. اختصاص پورت‌های Access به دپارتمان‌ها
interface range fastEthernet 0/1 - 12
 switchport mode access
 switchport access vlan 30
 spanning-tree portfast
exit

! 3. پیکربندی پورت Trunk به سمت Core Switch (پورت گیگابیت gi0/1)
interface gigabitEthernet 0/1
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,60,99
 no shutdown
end
write memory
```

دستورات بررسی (تأیید و عیب‌یابی):
```ios
show vlan brief
show interfaces trunk
show mac address-table
```

> **دو اصلاح فنی از جزوه (بخش 09):**
> 1. در دستورات IOS نام اینترفیس گیگابیت `GigabitEthernet0/1` (یا مخفف `g0/1` با عدد صفر، نه حرف `o` در `go/1`) است.
> 2. در پروتکل DTP سیسکو، حالت `auto` در مقابل `auto` هرگز Trunk نمی‌سازد! بهترین روش حرفه‌ای، تنظیم صریح `switchport mode trunk` و غیرفعال‌سازی مذاکره‌ی خودکار (`switchport nonegotiate`) است.

---

## ۶.۴ جلوگیری از حلقه‌ی سوییچینگ با STP / RSTP (تکمیلی N10-009)

وقتی برای **افزونگی (Redundancy)** دو سوییچ را با دو کابل (یا سه سوییچ را مثلثی) به هم وصل می‌کنیم، یک **حلقه‌ی لایه‌ی ۲ (Switching Loop)** ایجاد می‌شود. چون فریم لایه‌ی ۲ فیلد `TTL` ندارد، یک فریم Broadcast تا ابد می‌چرخد و در چند ثانیه کل شبکه را نابود می‌کند (**Broadcast Storm**).

**راه‌حل: Spanning Tree Protocol (STP — IEEE 802.1D) و نسخه‌ی سریع آن RSTP (IEEE 802.1w):**
1. سوییچ‌ها پیام **BPDU** تبادل کرده و سوییچ با کمترین **Bridge ID** (ترکیب Priority + MAC) را به عنوان **Root Bridge** انتخاب می‌کنند.
2. کوتاه‌ترین مسیر به Root Bridge باز (**Forwarding**) می‌ماند و مسیرهای اضافی در حالت **Blocking / Discarding** قرار می‌گیرند.
3. اگر لینک اصلی قطع شود، RSTP ظرف چند ثانیه پورت مسدودشده را باز می‌کند!
- **PortFast:** روی پورت‌های Access (متصل به PC) فعال می‌شود تا بلافاصله Forwarding شوند (بدون ۳۰ ثانیه انتظار).
- **BPDU Guard:** اگر کسی اشتباهاً یک سوییچ به پورت Access وصل کرد، پورت را فوری خاموش (`err-disabled`) می‌کند.

---

## ۶.۵ تجمیع لینک‌ها: Link Aggregation / LACP (IEEE 802.3ad)

اگر بین `SW-F2` و `HQ-Core` دو کابل 1G بکشیم، STP یکی را مسدود می‌کند و فقط 1G پهنای باند داریم. با **Link Aggregation (EtherChannel / Port-Channel)** دو یا چند لینک فیزیکی را به **یک لینک منطقی واحد** (مثلاً 2G یا 20G) تبدیل می‌کنیم:
- هم **پهنای باند تجمیعی** می‌دهد، هم **تحمل خطا** (اگر یک کابل قطع شود، بقیه بدون قطعی ادامه می‌دهند) و هم STP آن را به عنوان یک لینک می‌بیند.
- پروتکل استاندارد و باز آن **LACP (802.3ad / 802.1AX)** است (حالت‌های `Active` و `Passive`).

---

## 🏢 پیاده‌سازی روی سناریوی شرکت NovaTech

در ساختمان ۳ طبقه‌ی **NovaTech**:
1. تمام سوییچ‌های طبقات (`SW-F1`، `SW-F2`، `SW-F3`) با **دو لینک فیبر 10G تجمیع‌شده با LACP (20 Gbps)** به `HQ-Core` متصل می‌شوند.
2. `HQ-Core` به عنوان **Root Bridge** در **RSTP** (با `priority 4096`) تنظیم می‌شود تا انتخاب مسیر بهینه باشد.
3. روی تمام پورت‌های میز کارمندان `PortFast` و `BPDU Guard` فعال است، و تمام VLANها (`10, 20, 30, 40, 50, 60, 99`) روی Trunkها مجاز و کنترل شده‌اند.

---

## 📝 تمرین‌های فصل ۶

**تمرین ۱:** دو کامپیوتر در `VLAN 20` روی دو سوییچ مختلف (`SW-F1` و `SW-F2`) نمی‌توانند هم را `ping` کنند، ولی کامپیوترهای `VLAN 10` روی همان دو سوییچ بدون مشکل ارتباط دارند. محتمل‌ترین علت چیست؟

**تمرین ۲:** چرا نباید روی یک پورت **Trunk** بین دو سوییچ، قابلیت `PortFast` را فعال کرد؟

**تمرین ۳:** بین دو سوییچ ۲ لینک فیبر 10G کشیده‌ایم و می‌خواهیم هر دو هم‌زمان فعال باشند و 20G پهنای باند بدهند. کدام فناوری را پیکربندی می‌کنیم؟

<details>
<summary>نمایش پاسخ تمرین‌ها</summary>

1. در تنظیمات پورت **Trunk** بین دو سوییچ (با دستور `switchport trunk allowed vlan ...`)، شناسه‌ی **VLAN 20** مجاز نشده (یا روی یکی از سوییچ‌ها اصلاً VLAN 20 تعریف نشده است). با `show interfaces trunk` و `show vlan brief` بلافاصله مشخص می‌شود.
2. چون `PortFast` مرحله‌ی گوش‌دادن به BPDU را رد می‌کند و بلافاصله پورت را Forwarding می‌گذارد که روی لینک بین سوییچ‌ها می‌تواند باعث **Switching Loop** موقت و Broadcast Storm شود.
3. **Link Aggregation (EtherChannel)** با پروتکل استاندارد **LACP (IEEE 802.3ad)**.

</details>
