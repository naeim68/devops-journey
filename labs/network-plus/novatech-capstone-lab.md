---
title: لابراتوار یکپارچه‌ی نهایی — پیاده‌سازی کامل شبکه‌ی شرکت NovaTech
domain: Capstone Lab • Packet Tracer & Linux
summary: پروژه‌ی عملی کامل از صفر تا صد: توپولوژی فیزیکی و منطقی، جدول VLSM و IPv6، کانفیگ کامل سوییچ‌های لایه ۲/۳ و روترهای Cisco IOS (VLAN، Trunk، OSPF، NAT، DHCP Relay، ACL، Hardening) و ۵ سناریوی عیب‌یابی واقعی.
notes: یکپارچه‌سازی تمام ۱۲ فصل دوره‌ی CompTIA Network+ (N10-009)
---

# 🧪 لابراتوار یکپارچه‌ی نهایی: شبکه‌ی شرکت نوا تک (NovaTech Co.)

این پروژه تمام مباحثی را که در **۱۲ فصل دوره‌ی Network+** یاد گرفتید (از کابل‌کشی و VLSM تا VLAN، Trunking، Inter-VLAN، OSPF، NAT، DHCP Relay، ACL و عیب‌یابی) در یک سناریوی واقعی به هم گره می‌زند. می‌توانید کل این لابراتوار را مستقیم در **Cisco Packet Tracer** یا **GNS3 / EVE-NG** پیاده‌سازی کنید.

---

## ۱. دیاگرام کامل شبکه‌ی NovaTech

```mermaid
flowchart TB
    ISP(("🌐 اینترنت / ISP<br/>Public: 203.0.113.0/30"))
    ISP ---|"Gi0/0: 203.0.113.2/30"| HQ_R1["🔀 HQ-R1 (Edge Router + NAT + VPN)<br/>Gi0/1: 172.16.0.1/30<br/>Gi0/2: 10.10.2.33/28 (DMZ)"]
    ISP ---|"203.0.113.6/30"| BR_R1["🏢 BR-R1 (شعبه‌ی شیراز)<br/>Gi0/1: 10.20.0.1/27"]
    HQ_R1 -.->|"Site-to-Site IPsec VPN"| BR_R1

    HQ_R1 ---|"VLAN 50 (DMZ)"| WebSrv["🌍 Web Server<br/>10.10.2.35/28<br/>naeim-tech.ir"]
    HQ_R1 ---|"Transit: 172.16.0.0/30 (OSPF)"| HQ_Core["⚡ HQ-Core (L3 Switch 3560/3650)<br/>Gi0/24: 172.16.0.2/30<br/>SVIs: VLAN 10,20,30,40,60,99"]

    HQ_Core ===|"LACP Trunk (802.1Q)"| SW_F1["SW-F1 (طبقه ۱ • 2960)<br/>Finance (VLAN 30) + Guest AP (VLAN 60)"]
    HQ_Core ===|"LACP Trunk (802.1Q)"| SW_F2["SW-F2 (طبقه ۲ • 2960)<br/>Engineering (VLAN 20)"]
    HQ_Core ===|"LACP Trunk (802.1Q)"| SW_F3["SW-F3 (طبقه ۳ • 2960)<br/>IT (VLAN 10) + Servers (VLAN 40)"]

    SW_F3 ---|"Access VLAN 40"| Srv1["🖥️ SRV-CORE-01<br/>10.10.1.40/27<br/>DNS + DHCP + NTP"]
    SW_F3 ---|"Access VLAN 40"| Srv2["📊 SRV-MON-01<br/>10.10.1.45/27<br/>Syslog + SNMPv3"]
```

---

## ۲. جدول مرجع آدرس‌دهی (IPAM)

| دستگاه / شبکه | VLAN | شبکه‌ی IPv4 | IP تجهیزات / Gateway | رنج DHCP | شبکه‌ی IPv6 |
|---|---:|---|---|---|---|
| **IT & DevOps** | 10 | `10.10.2.0/28` | GW: `10.10.2.1` | `.5 – .14` | `fd00:1010:10::/64` |
| **Engineering** | 20 | `10.10.0.0/26` | GW: `10.10.0.1` | `.10 – .60` | `fd00:1010:20::/64` |
| **Finance & HR** | 30 | `10.10.1.0/27` | GW: `10.10.1.1` | `.10 – .29` | `fd00:1010:30::/64` |
| **Internal Servers** | 40 | `10.10.1.32/27` | GW: `.33` · DNS/DHCP: `.40` · Mon: `.45` | استاتیک | `fd00:1010:40::/64` |
| **DMZ** | 50 | `10.10.2.32/28` | GW: `.33` · Web: `.35` | استاتیک | `fd00:1010:50::/64` |
| **Guest Wi-Fi** | 60 | `10.10.0.64/26` | GW: `10.10.0.65` | `.70 – .125` | `fd00:1010:60::/64` |
| **Management** | 99 | `10.10.2.16/28` | Core: `.17` · F1: `.18` · F2: `.19` · F3: `.20` | استاتیک | `fd00:1010:99::/64` |
| **Transit (R1 ↔ Core)** | — | `172.16.0.0/30` | HQ-R1: `.1` · HQ-Core: `.2` | — | `fd00:1010:ff00::/126` |
| **شعبه‌ی شیراز** | 110 | `10.20.0.0/27` | BR-R1: `10.20.0.1` | `.10 – .29` | `fd00:1020:10::/64` |

---

## ۳. کانفیگ کامل تجهیزات (قابل اجرا در Packet Tracer)

### گام ۱: پیکربندی Access Switch (نمونه‌ی `SW-F1` — برای `SW-F2` و `SW-F3` با همین الگو)

```ios
enable
configure terminal
hostname SW-F1
no ip domain-lookup

! --- ساخت VLAN ها ---
vlan 10
 name IT_DevOps
vlan 20
 name Engineering
vlan 30
 name Finance_HR
vlan 60
 name Guest_WiFi
vlan 99
 name Management
vlan 999
 name BLACKHOLE_UNUSED
exit

! --- IP مدیریتی سوییچ روی VLAN 99 ---
interface vlan 99
 ip address 10.10.2.18 255.255.255.240
 no shutdown
exit
ip default-gateway 10.10.2.17

! --- پورت‌های کارمندان مالی (Access + PortFast + BPDU Guard + Port Security) ---
interface range fastEthernet 0/1 - 12
 description Finance_Users
 switchport mode access
 switchport access vlan 30
 spanning-tree portfast
 spanning-tree bpduguard enable
 switchport port-security
 switchport port-security maximum 2
 switchport port-security mac-address sticky
 switchport port-security violation restrict
 no shutdown
exit

! --- پورت اکسس‌پوینت مهمان (VLAN 60) ---
interface fastEthernet 0/20
 description Guest_AP
 switchport mode access
 switchport access vlan 60
 spanning-tree portfast
 no shutdown
exit

! --- خاموش کردن پورت‌های بلااستفاده (سخت‌سازی لایه ۲) ---
interface range fastEthernet 0/13 - 19, fastEthernet 0/21 - 24
 switchport mode access
 switchport access vlan 999
 shutdown
exit

! --- تجمیع لینک (LACP) و Trunk 802.1Q به سمت HQ-Core ---
interface range gigabitEthernet 0/1 - 2
 channel-group 1 mode active
 no shutdown
exit
interface port-channel 1
 switchport mode trunk
 switchport nonegotiate
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,60,99
exit

! --- امنیت دسترسی SSH و ارسال Syslog ---
ip domain-name corp.novatech.ir
username netadmin privilege 15 secret NovaTech@2026!
crypto key generate rsa modulus 2048
ip ssh version 2
line vty 0 4
 login local
 transport input ssh
exit
logging host 10.10.1.45
logging trap warnings
end
write memory
```

---

### گام ۲: پیکربندی Core L3 Switch (`HQ-Core`)

```ios
enable
configure terminal
hostname HQ-Core
ip routing
ipv6 unicast-routing

! --- ریشه‌ی Spanning Tree (RSTP) ---
spanning-tree mode rapid-pvst
spanning-tree vlan 10,20,30,40,60,99 priority 4096

! --- تعریف VLAN ها ---
vlan 10
 name IT_DevOps
vlan 20
 name Engineering
vlan 30
 name Finance_HR
vlan 40
 name Internal_Servers
vlan 60
 name Guest_WiFi
vlan 99
 name Management
exit

! --- ساخت SVIها (Gateways + DHCP Relay به سمت 10.10.1.40) ---
interface vlan 10
 ip address 10.10.2.1 255.255.255.240
 ipv6 address fd00:1010:10::1/64
 ip helper-address 10.10.1.40
 no shutdown

interface vlan 20
 ip address 10.10.0.1 255.255.255.192
 ipv6 address fd00:1010:20::1/64
 ip helper-address 10.10.1.40
 no shutdown

interface vlan 30
 ip address 10.10.1.1 255.255.255.224
 ipv6 address fd00:1010:30::1/64
 ip helper-address 10.10.1.40
 no shutdown

interface vlan 40
 ip address 10.10.1.33 255.255.255.224
 ipv6 address fd00:1010:40::1/64
 no shutdown

interface vlan 60
 ip address 10.10.0.65 255.255.255.192
 ip helper-address 10.10.1.40
 ip access-group ISOLATE_GUEST in
 no shutdown

interface vlan 99
 ip address 10.10.2.17 255.255.255.240
 no shutdown
exit

! --- ACL ایزوله‌سازی کامل Guest Wi-Fi از تمام شبکه‌های داخلی ---
ip access-list extended ISOLATE_GUEST
 deny   ip 10.10.0.64 0.0.0.63 10.10.0.0 0.0.3.255
 deny   ip 10.10.0.64 0.0.0.63 10.20.0.0 0.0.0.31
 deny   ip 10.10.0.64 0.0.0.63 172.16.0.0 0.0.0.3
 permit ip 10.10.0.64 0.0.0.63 any
exit

! --- تجمیع لینک (LACP) و Trunk 802.1Q به سمت سوییچ طبقات (نمونه برای SW-F1 روی Gi0/1-2) ---
! نکته مهم در سوییچ لایه ۳ سیسکو (3560/3650): قبل از switchport mode trunk حتماً encapsulation dot1q بزنید!
interface range gigabitEthernet 0/1 - 2
 switchport trunk encapsulation dot1q
 channel-group 1 mode active
 no shutdown
exit
interface port-channel 1
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport nonegotiate
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,60,99
exit
! (برای SW-F2 روی Gi0/3-4 با channel-group 2 و برای SW-F3 روی Gi0/5-6 با channel-group 3 تکرار شود)

! --- پورت روت‌شده به سمت روتر مرزی HQ-R1 ---
interface gigabitEthernet 0/24
 no switchport
 ip address 172.16.0.2 255.255.255.252
 no shutdown
exit

! --- مسیریابی پویا با OSPF ---
router ospf 1
 router-id 1.1.1.2
 passive-interface default
 no passive-interface gigabitEthernet 0/24
 network 10.10.0.0 0.0.3.255 area 0
 network 172.16.0.0 0.0.0.3 area 0
end
write memory
```

---

### گام ۳: پیکربندی روتر مرزی (`HQ-R1` — NAT Overload، DMZ، OSPF و Default Route)

```ios
enable
configure terminal
hostname HQ-R1

! --- اینترفیس اینترنت (WAN) ---
interface gigabitEthernet 0/0
 description ISP_Uplink
 ip address 203.0.113.2 255.255.255.252
 ip nat outside
 no shutdown

! --- اینترفیس به سمت HQ-Core ---
interface gigabitEthernet 0/1
 description To_HQ_Core
 ip address 172.16.0.1 255.255.255.252
 ip nat inside
 no shutdown

! --- اینترفیس ناحیه‌ی DMZ (VLAN 50) ---
interface gigabitEthernet 0/2
 description DMZ_Web_Servers
 ip address 10.10.2.33 255.255.255.240
 ip nat inside
 no shutdown
exit

! --- Default Route به اینترنت و تزریق آن به OSPF ---
ip route 0.0.0.0 0.0.0.0 203.0.113.1
router ospf 1
 router-id 1.1.1.1
 default-information originate
 network 172.16.0.0 0.0.0.3 area 0
 network 10.10.2.32 0.0.0.15 area 0
exit

! --- PAT (NAT Overload) برای خروج کارمندان به اینترنت ---
ip access-list standard NAT_LAN
 permit 10.10.0.0 0.0.3.255
exit
ip nat inside source list NAT_LAN interface gigabitEthernet 0/0 overload

! --- Port Forwarding برای وب‌سرور عمومی DMZ روی پورت 443 ---
ip nat inside source static tcp 10.10.2.35 443 203.0.113.2 443
end
write memory
```

---

## ۴. چک‌لیست تست و تأیید نهایی (Verification)

پس از راه‌اندازی لابراتوار، تک‌تک تست‌های زیر را انجام دهید تا از صحت کل معماری مطمئن شوید:

- [ ] **تست DHCP Relay:** لپ‌تاپ در `VLAN 20` و `VLAN 30` خودکار از سرور `10.10.1.40` آدرس IP، Gateway و DNS صحیح می‌گیرد.
- [ ] **تست LACP و Trunk:** دستور `show etherchannel summary` روی `SW-F1` وضعیت `(SU)` و `show interfaces trunk` همه‌ی VLANهای مجاز را نشان می‌دهد.
- [ ] **تست OSPF:** دستور `show ip route` روی `HQ-Core` مسیر `O*E2 0.0.0.0/0 via 172.16.0.1` را نشان می‌دهد.
- [ ] **تست ایزوله‌ی Guest:** دستگاه متصل به `VLAN 60` می‌تواند به اینترنت (`203.0.113.1`) پینگ بگیرد، اما پینگ آن به `10.10.1.40` (سرور داخلی) و `10.10.1.10` (مالی) **مسدود (Blocked)** می‌شود.
- [ ] **تست NAT و DMZ:** با `show ip nat translations` روی `HQ-R1` ترجمه‌ی PAT کارمندان و نگاشت پورت `443` وب‌سرور DMZ دیده می‌شود.
- [ ] **تست امنیت SSH:** اتصال Telnet به `10.10.2.18` رد می‌شود، اما `ssh -l netadmin 10.10.2.18` با موفقیت وصل می‌شود.

---

## ۵. چالش‌های عیب‌یابی (شبیه‌سازی خرابی روی NovaTech)

بعد از اینکه همه‌چیز سبز شد، عمداً این ۵ خرابی را ایجاد کنید و بدون نگاه کردن به پاسخ، با متدولوژی فصل ۱۲ پیدایشان کنید:

1. **خرابی ۱:** روی `HQ-Core` در `interface vlan 20` دستور `no ip helper-address 10.10.1.40` بزنید. چه اتفاقی برای کلاینت جدید می‌افتد؟
2. **خرابی ۲:** روی `SW-F1` در `port-channel 1` شناسه‌ی `30` را از `allowed vlan` حذف کنید. علائم را روی سیستم‌های مالی مشاهده کنید.
3. **خرابی ۳:** روی `HQ-R1` دستور `no default-information originate` را در OSPF بزنید. چرا ارتباط بین VLANها سالم می‌ماند اما اینترنت قطع می‌شود؟
4. **خرابی ۴:** سطر `permit` و `deny` را در `ISOLATE_GUEST` جابه‌جا کنید. چه ریسک امنیتی ایجاد می‌شود؟
5. **خرابی ۵:** یک دستگاه سوم را به پورت `Fa0/1` (که `port-security maximum 2` دارد) وصل کنید و خروجی `show port-security interface fa0/1` را بررسی کنید.

<details>
<summary>نمایش پاسخ و تحلیل ۵ چالش عیب‌یابی</summary>

1. چون `DHCP Discover` یک پیام Broadcast است، بدون `ip helper-address` از `VLAN 20` به سرور DHCP در `VLAN 40` نمی‌رسد و کلاینت جدید آدرس **APIPA (`169.254.x.x`)** می‌گیرد.
2. ارتباط سیستم‌های مالی (`VLAN 30`) در طبقه‌ی ۱ با گیت‌وی (`10.10.1.1` روی `HQ-Core`) و اینترنت کاملاً قطع می‌شود، در حالی که وای‌فای مهمان (`VLAN 60`) روی همان سوییچ سالم است! با `show interfaces trunk` بلافاصله نبود `30` دیده می‌شود.
3. سوییچ `HQ-Core` همچنان تمام سابنت‌های مستقیم خودش (`VLAN 10..60`) را در جدول مسیریابی دارد پس ارتباط داخلی برقرار است؛ اما مسیر پیش‌فرض `0.0.0.0/0` از جدول OSPF حذف می‌شود و بسته‌های اینترنتی Drop می‌شوند.
4. چون ACL با اولین تطابق (**First Match**) متوقف می‌شود، قرار گرفتن `permit ip 10.10.0.64 0.0.0.63 any` در سطر اول باعث می‌شود مهمان‌ها به تمام سرورهای داخلی و سیستم‌های مالی دسترسی کامل پیدا کنند!
5. در حالت `violation restrict`، فریم‌های دستگاه سوم Drop می‌شوند، شمارنده‌ی `SecurityViolation` در `show port-security interface fa0/1` بالا می‌رود و پیام هشدار Syslog/SNMP ارسال می‌شود، اما خود پورت برای دو دستگاه مجاز اول روشن می‌ماند (برخلاف حالت پیش‌فرض `shutdown` که کل پورت را `err-disabled` می‌کند).

</details>

---

## ❓ پرسش‌های متداول لابراتوار NovaTech

**چرا روی سوییچ لایه ۳ در Packet Tracer دستور `switchport mode trunk` خطای Auto encapsulation می‌دهد؟**
سوییچ‌های لایه‌ی ۳ سیسکو (مثل مدل‌های `3560` و `3650`) در سیستم‌عامل خود هم ISL قدیمی و هم 802.1Q را می‌شناسند و حالت پیش‌فرضشان `Auto` است؛ بنابراین قبل از `switchport mode trunk` باید صریحاً دستور `switchport trunk encapsulation dot1q` را وارد کنید.

**چطور می‌توانم بخش سرورهای لینوکسی این لابراتوار را واقعی اجرا کنم؟**
بخش سوییچینگ و مسیریابی را در **Cisco Packet Tracer** و سرورهای `VLAN 40` (مثل مدیریت هویت با [FreeIPA](../../docs/blog/freeipa-complete-guide.md)، DNS و مانیتورینگ) را در ماشین‌های مجازی VirtualBox / KVM یا کانتینرهای Docker اجرا کنید.

---

## گام بعدی در مسیر `naeim-tech.ir`

حالا زیرساخت شبکه‌ی شرکت **NovaTech** کامل شده است! در دوره‌ی بعدی (**دوره‌ی ۲: Linux & LPIC-1**) وارد خود سرورهای `SRV-CORE-01`، `SRV-MON-01` و `Web Server DMZ` می‌شویم و سرویس‌های لینوکسی آن‌ها را واقعی پیاده‌سازی می‌کنیم.
