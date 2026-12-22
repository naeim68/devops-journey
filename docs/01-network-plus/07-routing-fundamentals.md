---
title: فصل ۷: مسیریابی (Routing)، پروتکل‌های پویا و Inter-VLAN Routing
domain: Domain 2 • Network Implementation
summary: نحوه‌ی کار Routing Table، Longest Prefix Match، مسیرهای Static و Default، پروتکل‌های مسیریابی پویا (RIP، OSPF، EIGRP، BGP)، معیار Administrative Distance و Metric، Inter-VLAN Routing و پیاده‌سازی در Cisco IOS و لینوکس/ویندوز.
notes: جزوه‌ی جلسات ۶، ۷ و ۸ (فایل‌های 04، 05، 06 و 08)
---

# فصل ۷: مسیریابی (Routing)، پروتکل‌های پویا و Inter-VLAN Routing

هر وقت دو دستگاه در دو سابنت (یا دو VLAN) متفاوت بخواهند با هم صحبت کنند، نیاز به **مسیریابی در لایه‌ی ۳ (Routing)** دارند.

---

## ۷.۱ جدول مسیریابی (Routing Table) و قانون انتخاب بهترین مسیر

**Router** برای هر بسته‌ی ورودی، **Destination IP** آن را در جدول مسیریابی خودش (`show ip route` در Cisco، `ip route` در لینوکس، `route print` در ویندوز) جستجو می‌کند.

### سه قانون طلایی انتخاب مسیر (به ترتیب اولویت!)
1. **طولانی‌ترین تطابق پیشوند (Longest Prefix Match):** مهم‌ترین قانون مسیریابی! هر چه پیشوند دقیق‌تر (بزرگ‌تر) باشد برنده است — حتی اگر Metric بالاتری داشته باشد!
   - ترتیب اولویت: **Host Route (`/32`)** ← **Network Route (مثلاً `/28` بر `/24` برتری دارد)** ← **Default Route (`0.0.0.0/0`)**.
2. **فاصله‌ی اداری (Administrative Distance — AD):** وقتی دو پروتکل مختلف مسیر یکسان (با پیشوند برابر) معرفی کنند، پروتکل قابل‌اعتمادتر (AD کمتر) انتخاب می‌شود:
   - Connected: `0` | Static: `1` | eBGP: `20` | EIGRP: `90` | OSPF: `110` | RIP: `120`.
3. **متریک (Metric):** وقتی **یک پروتکل واحد** دو مسیر متفاوت به یک مقصد با پیشوند برابر دارد، مسیر با کمترین Metric انتخاب می‌شود.

> **اصلاح یک نکته‌ی جزوه (فایل 08، ص ۱۳):** در جدول نمونه‌ی جزوه تصور شده بود اگر Default Route متریک `1` داشته باشد و مسیر شبکه‌ی `/24` متریک `2`، ممکن است متریک مقایسه شود؛ در واقع **ابتدا Longest Prefix Match** بررسی می‌شود، پس `/24` همیشه بر `0.0.0.0/0` پیروز است!

---

## ۷.۲ مسیریابی ایستا (Static) در برابر پویا (Dynamic)

| نوع | توضیح | مزایا و معایب |
|---|---|---|
| **Static Route** | ادمین مسیر را دستی وارد می‌کند | مصرف CPU/پهنای باند صفر و قابل‌پیش‌بینی؛ مناسب شبکه‌های کوچک و Default Route — اما در شبکه‌ی بزرگ با قطعی لینک خودش تغییر نمی‌کند |
| **Default Route (`0.0.0.0/0`)** | مسیر پیش‌فرض («اگر در جدول نبود، بفرست اینجا») | هر شبکه‌ای برای رسیدن به اینترنت به آن نیاز دارد |
| **Dynamic Routing** | روترها خودکار شبکه‌ها را به هم اعلام (**Advertise**) می‌کنند | مقیاس‌پذیر و خودکار در برابر قطعی لینک؛ نیازمند تنظیم دقیق امنیتی |

### مقایسه‌ی پروتکل‌های مسیریابی پویا (N10-009)

| پروتکل | نوع الگوریتم | دسته‌بندی | معیار (Metric) | AD | کاربرد واقعی |
|---|---|---|---:|---:|---|
| **RIPv2** | Distance-Vector | IGP | **Hop Count** (حداکثر ۱۵ گام) | 120 | قدیمی/آموزشی؛ در شبکه‌های مدرن استفاده نمی‌شود |
| **OSPF** | **Link-State** (الگوریتم Dijkstra) | IGP | **Cost** (بر اساس پهنای باند لینک) | 110 | **استاندارد باز و محبوب‌ترین پروتکل داخلی شرکت‌ها** (سازگار با همه‌ی برندها) |
| **EIGRP** | Advanced Distance-Vector (Hybrid) | IGP | ترکیبی از **Bandwidth و Delay** (پیش‌فرض `K1=1, K3=1`) | 90 | عمدتاً در شبکه‌های یکدست سیسکو |
| **BGP** | **Path-Vector** | **EGP** | AS-Path و سیاست‌های مسیر | 20 (eBGP) | **ستون فقرات اینترنت** و اتصال بین سازمان‌های بزرگ و ISPها |

> **توضیح دقیق فرمول EIGRP (تکمیل جزوه):** در فرمول واقعی، متریک پیش‌فرض برابر $256 \times \left(\frac{10^7}{\text{Min Bandwidth (kbps)}} + \frac{\sum \text{Delay}}{10}\right)$ است؛ پارامترهای Load و Reliability فقط در صورت تغییر ضرایب `K` وارد محاسبه می‌شوند.

---

## ۷.۳ مسیریابی بین VLANها (Inter-VLAN Routing)

چون هر VLAN یک سابنت جداست، برای ارتباط بین `VLAN 10` و `VLAN 20` دو روش استاندارد داریم:
1. **Router-on-a-Stick:** یک روتر با یک کابل Trunk به سوییچ وصل می‌شود و روی اینترفیس روتر **Sub-interface** تعریف می‌کنیم (`gi0/0.10` با `encapsulation dot1Q 10`). مناسب دفاتر کوچک (مثل شعبه‌ی شیراز).
2. **Layer 3 Switch با SVI (Switched Virtual Interface):** سوییچ Core خودش قابلیت مسیریابی سخت‌افزاری با سرعت سیمی دارد و برای هر VLAN یک `interface vlan 10` می‌سازیم. **مناسب دفتر مرکزی NovaTech!**

---

## ۷.۴ پیاده‌سازی عملی (Cisco IOS، لینوکس و ویندوز سرور)

### الف) پیکربندی Core L3 Switch (SVI) و Static/OSPF روی Cisco IOS

```ios
enable
configure terminal
hostname HQ-Core
ip routing

! ساخت Gateway برای هر VLAN (SVI)
interface vlan 10
 description IT_DevOps_GW
 ip address 10.10.2.1 255.255.255.240
 no shutdown
interface vlan 20
 description Engineering_GW
 ip address 10.10.0.1 255.255.255.192
 no shutdown
interface vlan 30
 description Finance_GW
 ip address 10.10.1.1 255.255.255.224
 no shutdown
exit

! پورت لایه ۳ به سمت روتر مرزی (Transit Network: 172.16.0.0/30)
interface gigabitEthernet 0/24
 no switchport
 ip address 172.16.0.2 255.255.255.252
 no shutdown
exit

! Default Route به سمت فایروال/روتر مرزی
ip route 0.0.0.0 0.0.0.0 172.16.0.1

! یا استفاده از OSPF بین HQ-Core و HQ-R1:
router ospf 1
 router-id 1.1.1.1
 passive-interface default
 no passive-interface gigabitEthernet 0/24
 network 10.10.0.0 0.0.3.255 area 0
 network 172.16.0.0 0.0.0.3 area 0
end
```

*(اگر در تمرین Packet Tracer جزوه از RIPv2 استفاده می‌کنید: دستورات `router rip` ← `version 2` ← `no auto-summary` ← `network 192.168.100.0` و `network 10.0.0.0` را در دو سطر جدا وارد کنید؛ و برای حذف مسیر دستی، شکل کامل `no ip route <net> <mask> <next-hop>` لازم است.)*

### ب) تبدیل یک سرور لینوکس یا ویندوز به روتر (مثال جزوه‌ی 06)
- **در لینوکس (بسیار کاربردی در DevOps و کلود):**
  ```bash
  # فعال‌سازی IP Forwarding بین دو کارت شبکه:
  sudo sysctl -w net.ipv4.ip_forward=1
  # مشاهده‌ی جدول مسیریابی و افزودن Static Route:
  ip route show
  sudo ip route add 10.20.0.0/27 via 172.16.0.1
  ```
- **در ویندوز سرور (RRAS — Routing and Remote Access):** سرور با دو کارت شبکه (مثلاً `192.168.33.1/24` و `192.168.44.1/24`) ← نصب نقش Remote Access ← اجرای `rrasmgmt.msc` و فعال‌سازی LAN Routing.

---

## 🏢 پیاده‌سازی روی سناریوی شرکت NovaTech

```mermaid
flowchart LR
    VLANs["VLAN 10..60<br/>(10.10.0.0/22)"] --- Core["HQ-Core (L3 Switch)<br/>SVI Gateways<br/>172.16.0.2/30"]
    Core ---|"OSPF Area 0"| Edge["HQ-R1 / Firewall<br/>172.16.0.1/30"]
    Edge ---|"Default Route 0.0.0.0/0"| ISP(("اینترنت"))
    Edge -.->|"Static/OSPF روی تونل VPN"| BR["BR-R1 (شیراز)<br/>10.20.0.0/27"]
```

- **ترافیک داخلی بین VLANها:** مستقیماً روی `HQ-Core` با سرعت سخت‌افزاری (SVI) مسیریابی می‌شود.
- **ترافیک خروجی اینترنت:** از طریق `Default Route` به `HQ-R1` می‌رود و آنجا NAT می‌شود.
- **ارتباط با شعبه‌ی شیراز (`10.20.0.0/27`):** از طریق Static Route (یا OSPF روی تونل VPN) هدایت می‌شود.

---

## 📝 تمرین‌های فصل ۷

**تمرین ۱:** جدول مسیریابی روتری سه ورودی زیر را دارد. بسته‌ای با مقصد **`10.10.1.25`** از کدام مسیر ارسال می‌شود؟
- `0.0.0.0/0` via `172.16.0.1` (Metric 1)
- `10.10.0.0/16` via `172.16.0.5` (Metric 5)
- `10.10.1.0/27` via `172.16.0.9` (Metric 20)

**تمرین ۲:** چرا در شبکه‌ی یک شرکت مدرن که هم سوییچ سیسکو دارد و هم فایروال لینوکسی/فورتی‌گیت، **OSPF** نسبت به EIGRP و RIP انتخاب بهتری است؟

**تمرین ۳:** در تست `ping` روی Packet Tracer، مقدار `TTL` پاسخ برابر `127` است. سیستم مقصد احتمالاً چه سیستم‌عاملی دارد و از چند روتر عبور کرده است؟

<details>
<summary>نمایش پاسخ تمرین‌ها</summary>

1. از مسیر سوم (`10.10.1.0/27` via `172.16.0.9`)! چون طبق قانون **Longest Prefix Match**، پیشوند `/27` از `/16` و `/0` دقیق‌تر است (متریک اینجا نقشی ندارد).
2. زیرا **OSPF** یک استاندارد باز (RFC 2328) و چندبرندی است، بر اساس پهنای باند واقعی (Cost) تصمیم می‌گیرد، همگرایی بسیار سریعی دارد و محدودیت ۱۵ گام RIP را ندارد.
3. سیستم‌عامل ویندوز پیش‌فرض `TTL = 128` دارد (لینوکس `64`، سیسکو `255`). مقدار `127` یعنی سیستم مقصد احتمالاً **Windows** است و بسته از **۱ روتر** عبور کرده است.

</details>
