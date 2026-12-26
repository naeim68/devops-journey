---
title: لابراتوار یکپارچه‌ی نهایی — پیاده‌سازی کامل شبکه‌ی شرکت NovaTech
domain: Capstone Lab • Packet Tracer & Linux
summary: پروژه‌ی عملی کامل از صفر تا صد در Cisco Packet Tracer و GNS3: چیدمان تجهیزات و کابل‌کشی، توپولوژی سه لایه و جدول IPAM/VLSM، کانفیگ کامل سوییچ‌های لایه ۲/۳ و روترهای Cisco IOS همراه با کالبدشکافی خط‌به‌خط مهندسی («چرا این دستور را زدیم و اگر حذف شود چه چیزی خراب می‌شود؟»)، پیکربندی شعبه شیراز و سرورهای اتاق سرور، نمونه خروجی‌های سالم دستورات show و ۵ چالش عیب‌یابی عملی.
notes: یکپارچه‌سازی تمام ۱۲ فصل دوره‌ی CompTIA Network+ (N10-009) در یک معماری واقعی سازمانی
---

# 🧪 لابراتوار یکپارچه‌ی نهایی: شبکه‌ی شرکت نوا تک (NovaTech Co.)

این پروژه‌ی جامع (Capstone Project) نقطه‌ی اوج تمام مفاهیمی است که در **۱۲ فصل دوره‌ی CompTIA Network+** آموخته‌اید: از انتخاب کابل و طراحی **VLSM** گرفته تا تفکیک لایه‌ی ۲ با **VLAN**، تجمیع لینک **LACP**، مسیریابی بین‌طبقات روی سوییچ لایه‌ی ۳ (**SVI**)، پروتکل مسیریابی پویا (**OSPF**)، ترجمه‌ی آدرس (**PAT و Port Forwarding**)، سرویس **DHCP Relay**، لیست‌های کنترل دسترسی (**Extended ACL**)، سخت‌سازی امنیتی (**Port Security / BPDU Guard / SSHv2**) و عیب‌یابی ساختاریافته.

هدف این راهنما فقط «کپی و پیست کردن دستورات» نیست؛ در پایان هر فاز، **فلسفه‌ی مهندسیِ تک‌تک دستورات** و **نمونه خروجی سالم دستورات `show`** را کالبدشکافی کرده‌ایم تا دقیقاً بدانید پشت هر خط کانفیگ چه اتفاقی در شبکه می‌افتد و اگر یک خط جا بیفتد کجای شبکه از کار می‌افتد!

---

## ۱. دیاگرام کامل شبکه‌ی NovaTech و نقشه‌ی کابل‌کشی در Packet Tracer

```mermaid
flowchart TB
    ISP(("🌐 اینترنت / ISP<br/>Public: 203.0.113.0/30"))
    ISP ---|"Gi0/0: 203.0.113.2/30"| HQ_R1["🔀 HQ-R1 (Edge Router + NAT + VPN)<br/>Gi0/1: 172.16.0.1/30<br/>Gi0/2: 10.10.2.33/28 (DMZ)"]
    ISP ---|"Gi0/0: 203.0.113.6/30"| BR_R1["🏢 BR-R1 (شعبه‌ی شیراز)<br/>Gi0/1: 10.20.0.1/27"]
    HQ_R1 -.->|"Site-to-Site IPsec VPN"| BR_R1

    HQ_R1 ---|"VLAN 50 (DMZ)"| WebSrv["🌍 Web Server<br/>10.10.2.35/28<br/>naeim-tech.ir"]
    HQ_R1 ---|"Transit: 172.16.0.0/30 (OSPF)"| HQ_Core["⚡ HQ-Core (L3 Switch 3560/3650)<br/>Gi0/24: 172.16.0.2/30<br/>SVIs: VLAN 10,20,30,40,60,99"]

    HQ_Core ===|"LACP Po1 (Gi0/1-2)"| SW_F1["SW-F1 (طبقه ۱ • 2960)<br/>Finance (VLAN 30) + Guest AP (VLAN 60)"]
    HQ_Core ===|"LACP Po2 (Gi0/3-4)"| SW_F2["SW-F2 (طبقه ۲ • 2960)<br/>Engineering (VLAN 20)"]
    HQ_Core ===|"LACP Po3 (Gi0/5-6)"| SW_F3["SW-F3 (طبقه ۳ • 2960)<br/>IT (VLAN 10) + Servers (VLAN 40)"]

    SW_F3 ---|"Access VLAN 40"| Srv1["🖥️ SRV-CORE-01<br/>10.10.1.40/27<br/>DNS + DHCP + NTP"]
    SW_F3 ---|"Access VLAN 40"| Srv2["📊 SRV-MON-01<br/>10.10.1.45/27<br/>Syslog + SNMPv3"]
```

### راهنمای سریع چیدمان تجهیزات روی بوم Cisco Packet Tracer (در ۵ دقیقه)

قبل از شروع تایپ دستورات، تجهیزات زیر را در **Cisco Packet Tracer** (یا **GNS3 / EVE-NG**) روی صفحه بچینید و دقیقاً به همان شماره پورت‌های جدول زیر کابل بکشید تا دستورات بدون کوچک‌ترین مغایرتی اجرا شوند:

- **روترها (`HQ-R1`، `BR-R1` و یک روتر نمادین `ISP`):** سه عدد روتر مدل **`Cisco 2911`** (چون به صورت پیش‌فرض ۳ پورت GigabitEthernet به نام‌های `Gi0/0`، `Gi0/1` و `Gi0/2` دارد!). روی روتر `ISP` فقط دو آدرس `203.0.113.1/30` (به سمت تهران) و `203.0.113.5/30` (به سمت شیراز) بدهید تا نقش اینترنت را بازی کند.
- **سوییچ لایه‌ی ۳ مرکزی (`HQ-Core`):** یک عدد سوییچ چندلایه مدل **`Cisco 3650-24PS`** (در Packet Tracer فراموش نکنید ماژول پاور `AC Power Supply` را داخل اسلات برق پشت `3650` بکشید تا روشن شود! یا از مدل آماده `3560-24PS` استفاده کنید).
- **سوییچ‌های دسترسی طبقات (`SW-F1`، `SW-F2` و `SW-F3`):** سه عدد سوییچ لایه‌ی ۲ مدل **`Cisco 2960-24TT`**.
- **کابل‌کشی دقیق بین تجهیزات:**
  - بین `HQ-Core (Gi0/1-2)` و `SW-F1 (Gi0/1-2)`: **دو رشته کابل** برای `Port-Channel 1`
  - بین `HQ-Core (Gi0/3-4)` و `SW-F2 (Gi0/1-2)`: **دو رشته کابل** برای `Port-Channel 2`
  - بین `HQ-Core (Gi0/5-6)` و `SW-F3 (Gi0/1-2)`: **دو رشته کابل** برای `Port-Channel 3`
  - بین `HQ-Core (Gi0/24)` و `HQ-R1 (Gi0/1)`: یک رشته کابل مستقیم برای لینک Transit مسیریابی
  - سرورها و کلاینت‌ها: سه `Server-PT` (برای `SRV-CORE-01`، `SRV-MON-01` روی `SW-F3` و `Web Server` متصل به سوییچ کوچک DMZ یا مستقیم به `HQ-R1 Gi0/2`) + چند `PC-PT` / `Laptop-PT` در هر طبقه برای تست زنده!

---

## ۲. جدول مرجع آدرس‌دهی و طراحی VLSM (IPAM)

تمام اعداد جدول زیر بر اساس نیاز واقعی تعداد کارمندان هر واحد با روش **VLSM** بدون هدررفت فضا طراحی شده‌اند (دامنه‌ی داخلی سازمان: `corp.novatech.ir`):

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

## ۳. کانفیگ گام‌به‌گام تجهیزات + کالبدشکافی مهندسی خط‌به‌خط

### گام ۱: پیکربندی Access Switch طبقات (نمونه‌ی کامل `SW-F1` و الگوی `SW-F2` / `SW-F3`)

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

> **تغییرات کوچک برای دو سوییچ دیگر (`SW-F2` و `SW-F3`):**
>
> - **روی `SW-F2` (طبقه‌ی ۲ — مهندسی):** نام `hostname SW-F2`، آدرس مدیریتی `10.10.2.19` روی `vlan 99`، پورت‌های `Fa0/1 - 20` در `switchport access vlan 20`، و `channel-group 2 mode active` (متناظر با `Po2` روی `HQ-Core`).
> - **روی `SW-F3` (طبقه‌ی ۳ — تیم IT و اتاق سرور):** نام `hostname SW-F3`، آدرس مدیریتی `10.10.2.20` روی `vlan 99`، پورت‌های `Fa0/1 - 10` در `vlan 10` (تیم IT)، پورت‌های `Fa0/11 - 16` در **`vlan 40`** (سرورهای `SRV-CORE-01` و `SRV-MON-01` با `portfast` اما بدون محدودیت ۲ مک‌آدرس تا اگر بعداً ماشین مجازی روی سرور بالا آمد مسدود نشود!)، ترافیک مجاز روی `channel-group 3` شامل `allowed vlan 10,40,99`.

#### 🔍 کالبدشکافی مهندسی گام ۱: چرا تک‌تک این دستورات را روی سوییچ لایه ۲ زدیم؟

- **`no ip domain-lookup`:** اگر این خط را نزنید، هر بار که در محیط CLI یک دستور را اشتباه تایپ کنید (مثلاً `shwo` به‌جای `show`)، سوییچ فکر می‌کند نام یک سرور را نوشته‌اید و ۳۰ ثانیه کل صفحه را قفل می‌کند تا به `255.255.255.255` درخواست DNS بفرستد!
- **`interface vlan 99` + `ip default-gateway 10.10.2.17`:** یک سوییچ لایه‌ی ۲ برای عبور دادن فریم‌های کارمندان اصلاً نیازی به IP ندارد؛ این IP صرفاً برای این است که خودِ شما از اتاق IT بتوانید به سوییچ SSH بزنید. اما **اگر `ip default-gateway 10.10.2.17` را فراموش کنید چه می‌شود؟** کارمندان در شبکه کار می‌کنند، اما وقتی شما از کامپیوتر خودتان در `VLAN 10` (`10.10.2.5`) به سوییچ (`10.10.2.18`) پینگ یا SSH می‌زنید، بسته به سوییچ می‌رسد ولی سوییچ راه برگشت به سابنت دیگر را بلد نیست و ارتباط مدیریتی‌تان قطع می‌ماند!
- **`spanning-tree portfast` + `spanning-tree bpduguard enable`:** پروتکل STP پیش‌فرض روی هر پورتی که روشن شود ۳۰ ثانیه صبر می‌کند (`Listening` + `Learning`) تا مطمئن شود حلقه‌ای در کار نیست؛ بدون `portfast` لپ‌تاپ در ۵ ثانیه اول بالا می‌آید، درخواست DHCP می‌فرستد و چون پورت سوییچ هنوز بسته است IP جعلی `169.254.x.x` می‌گیرد! اما چون با `portfast` آن ۳۰ ثانیه احتیاط را حذف کردیم، **حتماً `bpduguard`** را کنارش روشن می‌کنیم تا اگر کارمندی به اشتباه یک سوییچ کوچک به پریز دیوار زد و فریم `BPDU` آمد، پورت در کسری از ثانیه خاموش (`err-disabled`) شود و کل ساختمان دچار **Broadcast Storm** نگردد.
- **`switchport port-security` (`maximum 2`، `sticky`، `violation restrict`):** چرا سقف را `2` گذاشتیم نه `1`؟ چون در میزهای اداری مدرن، کابل دیوار ابتدا وارد **تلفن تحت شبکه (VoIP)** می‌شود و کامپیوتر به پشت تلفن وصل است (`2` مک‌آدرس!). دستور `sticky` مک‌آدرس اولین سیستم‌های کارمندان را خودکار یاد می‌گیرد و داخل کانفیگ می‌چسباند تا لازم نباشد ۲۰۰ مک‌آدرس ۱۶ رقمی را دستی تایپ کنید! حالت `restrict` هم اگر دستگاه سومی وصل شد، فریم‌های آن دستگاه سوم را دور می‌ریزد و لاگ امنیتی به `10.10.1.45` می‌فرستد، بدون اینکه تلفن و کامپیوتر اصلی کارمند قطع شود.
- **`vlan 999` (`BLACKHOLE_UNUSED`) + `shutdown` روی پورت‌های خالی:** اگر بازدیدکننده‌ای کابل شبکه‌اش را به یک پریز خالی در سالن انتظار بزند، پورت خاموش است؛ و حتی اگر ادمینی سهواً پورت را روشن کند، آن پورت در `VLAN 999` زندانی است که نه Gateway دارد و نه روی Trunk اجازه عبور دارد!
- **`channel-group 1 mode active` + `interface port-channel 1`:** کلمه‌ی کلیدی **`active`** پروتکل استاندارد بین‌المللی **LACP (`IEEE 802.3ad`)** را فعال می‌کند تا دو کابل ۱ گیگابیتی به یک شاهراه واحد `2 Gbps` تبدیل شوند و اگر موش یکی از کابل‌ها را جوید، ترافیک طبقه در صفر ثانیه روی کابل دوم بماند! دستور `switchport nonegotiate` مذاکره‌ی خودکار سیسکو (`DTP`) را می‌بندد و همراه با تغییر `native vlan 99`، حملات معروف **VLAN Hopping** را خنثی می‌کند.

#### ✅ چک‌لیست تأیید سلامت گام ۱ و نمونه خروجی‌های سالم

پس از کانفیگ هر دو سر لینک (بعد از اجرای گام ۲ روی `HQ-Core`)، با این دو دستور سلامت لایه‌ی ۲ را روی `SW-F1` چک کنید:

```text
SW-F1# show etherchannel summary
Flags:  D - down        P - bundled in port-channel (سالم و فعال!)
        S - Layer2      U - in use
Group  Port-channel  Protocol    Ports
------+-------------+-----------+-----------------------------------------------
1      Po1(SU)         LACP      Gi0/1(P)    Gi0/2(P)

SW-F1# show interfaces trunk
Port        Mode         Encapsulation  Status        Native vlan
Po1         on           802.1q         trunking      99

Port        Vlans allowed and active in management domain
Po1         10,20,30,60,99
```

*(تفسیر سریع: حروف **`(SU)`** کنار `Po1` یعنی یک لینک لایه‌ی ۲ یا `S` است و فعال یا `U = In Use` می‌باشد؛ و حرف **`(P)`** کنار هر دو پورت `Gi0/1` و `Gi0/2` یعنی هر دو کابل با موفقیت در باندل LACP ادغام شده‌اند!)*

---

### گام ۲: پیکربندی سوییچ مرکزی لایه‌ی ۳ (`HQ-Core`)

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

#### 🔍 کالبدشکافی مهندسی گام ۲: چرا تک‌تک این دستورات را روی سوییچ Core زدیم؟

- **`ip routing` (مهم‌ترین خط کل سوییچ لایه ۳!):** سوییچ‌های سری `3560 / 3650` وقتی از کارخانه بیرون می‌آیند، موتور مسیریابی لایه‌ی ۳ آن‌ها خاموش است! اگر تمام ۱۰۰ خط بعدی را بنویسید اما همین دو کلمه‌ی `ip routing` را جا بیندازید، هیچ‌کدام از VLANها نمی‌توانند با هم یا با اینترنت صحبت کنند!
- **`spanning-tree mode rapid-pvst` + `priority 4096`:** اولاً STP سنتی را به **Rapid-PVST (`802.1w`)** ارتقا می‌دهیم تا در صورت قطعی لینک، شبکه در زیر ۲ ثانیه جایگزین شود نه ۵۰ ثانیه! ثانیاً اولویت پیش‌فرض همه‌ی سوییچ‌ها `32768` است و در حالت تساوی، سوییچی که **مک‌آدرس قدیمی‌تر (کوچک‌تر)** دارد به عنوان رئیس شبکه (**Root Bridge**) انتخاب می‌شود! با دادن اولویت پایین `4096` به `HQ-Core` تضمین می‌کنیم هرگز یک سوییچ ۸ ساله که از انبار بیرون آورده شده، ناگهان Root شبکه نشود.
- **`interface vlan X` (`SVI`) + `ip helper-address 10.10.1.40`:** هر اینترفیس مجازی (`SVI`) نقش `Default Gateway` فوق‌سریع سخت‌افزاری برای همان طبقه را بازی می‌کند. دقت کنید چرا زیر `VLAN 10, 20, 30, 60` دستور `ip helper-address 10.10.1.40` نوشتیم ولی زیر **`VLAN 40` ننوشتیم**؟ چون خودِ سرور DHCP (`10.10.1.40`) داخل همان `VLAN 40` نشسته است و صدای Broadcast را مستقیم می‌شنود! در بقیه‌ی طبقات، سوییچ Core پیام Broadcast `DHCP Discover` کلاینت را می‌گیرد، آدرس IP خودش (مثلاً `10.10.0.1` برای طبقه ۲) را در فیلد **`GIADDR`** بسته می‌نویسد و آن را به شکل Unicast مستقیم تحویل سرور `10.10.1.40` می‌دهد؛ سرور هم از روی همان `GIADDR` می‌فهمد باید از استخر `10.10.0.x` به این لپ‌تاپ آدرس بدهد!
- **ظرافت ریاضی در لیست دسترسی `ISOLATE_GUEST`:** به خط اول دقت کنید: `deny ip 10.10.0.64 0.0.0.63 10.10.0.0 0.0.3.255`. ماسک معکوس (Wildcard) عدد `0.0.3.255` یک خلاصه‌سازی (**Route Summarization / `/22`**) درخشان است که یکجا تمام چهار رنج `10.10.0.x`، `10.10.1.x`، `10.10.2.x` و `10.10.3.x` دفتر مرکزی را می‌پوشاند! دو خط بعدی نیز دسترسی مهمان را به شعبه‌ی شیراز (`10.20.0.0/27`) و لینک روتر (`172.16.0.0/30`) می‌بندد و **فقط در خط آخر** با `permit ip 10.10.0.64 0.0.0.63 any` دروازه‌ی اینترنت را برای مهمان باز می‌گذارد. آن را در جهت **`in`** روی `interface vlan 60` بستیم تا بسته‌ی غیرمجاز مهمان در همان ورودی سوییچ شکار شود و بار اضافی روی پردازنده نگذارد.
- **`no switchport` روی `Gi0/24`:** این دستور پورت سوییچ را از دنیای لایه‌ی ۲ (VLAN و STP) جدا کرده و به یک پورت خالص روتر (**Routed Port**) تبدیل می‌کند تا با لینک نقطه‌به‌نقطه‌ی `/30` مستقیم به `HQ-R1` وصل شود.
- **`passive-interface default` در OSPF:** یک اصل امنیتی حیاتی! دستور `network 10.10.0.0 0.0.3.255 area 0` به OSPF می‌گوید همه‌ی شبکه‌های طبقات را به روتر مرزی معرفی کن؛ اما ما اصلاً نمی‌خواهیم سوییچ Core هر ۱۰ ثانیه داخل لپ‌تاپ کارمندان و وای‌فای مهمان بسته‌ی `OSPF Hello` بفرستد (چون اگر مهمانی یک نرم‌افزار روتر روی لپ‌تاپش اجرا کند، با سوییچ Core همسایه می‌شود و مسیرهای تقلبی تزریق می‌کند!). با `passive-interface default` دهان همه‌ی پورت‌ها بسته می‌شود و با `no passive-interface gigabitEthernet 0/24` همسایگی OSPF **منحصراً** به سمت روتر مرزی `HQ-R1` باز می‌گردد!

#### ✅ چک‌لیست تأیید سلامت گام ۲ و نمونه خروجی‌های سالم

توجه مهم در Packet Tracer: یک اینترفیس مجازی `interface vlan X` تنها زمانی وضعیت **`up / up`** می‌گیرد که حداقل یک پورت فعال (Access یا Trunk) حامل آن VLAN روی سوییچ روشن باشد! خروجی سالم روی `HQ-Core` به این شکل است:

```text
HQ-Core# show ip interface brief | include Vlan|GigabitEthernet0/24
GigabitEthernet0/24    172.16.0.2      YES manual up                    up
Vlan10                 10.10.2.1       YES manual up                    up
Vlan20                 10.10.0.1       YES manual up                    up
Vlan30                 10.10.1.1       YES manual up                    up
Vlan40                 10.10.1.33      YES manual up                    up
Vlan60                 10.10.0.65      YES manual up                    up
Vlan99                 10.10.2.17      YES manual up                    up

HQ-Core# show access-lists ISOLATE_GUEST
Extended IP access list ISOLATE_GUEST
    10 deny ip 10.10.0.64 0.0.0.63 10.10.0.0 0.0.3.255 (4 matches)
    20 deny ip 10.10.0.64 0.0.0.63 10.20.0.0 0.0.0.31
    30 deny ip 10.10.0.64 0.0.0.63 172.16.0.0 0.0.0.3
    40 permit ip 10.10.0.64 0.0.0.63 any (28 matches)
```

---

### گام ۳: پیکربندی روتر مرزی (`HQ-R1` — OSPF Default Route، PAT و DMZ Port Forwarding)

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

#### 🔍 کالبدشکافی مهندسی گام ۳: چرا تک‌تک این دستورات را روی روتر مرزی زدیم؟

- **`ip nat inside` و `ip nat outside`:** موتور ترجمه‌ی آدرس سیسکو فقط زمانی بسته را ترجمه می‌کند که بسته از یک اینترفیس برچسب‌خورده با `inside` وارد شده و از اینترفیس برچسب‌خورده با `outside` خارج شود (یا برعکس). جا انداختن یکی از این دو خط روی اینترفیس‌ها رایج‌ترین علت کار نکردن اینترنت در لابراتوارهاست!
- **`ip route 0.0.0.0 0.0.0.0 203.0.113.1` به همراه `default-information originate`:** روتر مرزی `HQ-R1` با مسیر پیش‌فرض استاتیک راه خروج به روتر مخابرات/ISP (`203.0.113.1`) را یاد می‌گیرد؛ اما سوییچ مرکزی `HQ-Core` هنوز از وجود این دروازه بی‌خبر است! دستور جادویی **`default-information originate`** داخل OSPF کاری می‌کند که تا زمانی که لینک اینترنت `HQ-R1` برقرار است، مسیر پیش‌فرض `0.0.0.0/0` به‌طور خودکار به تمام تجهیزات داخل OSPF تزریق شود!
- **معجزه‌ی یک کلمه در انتهای خط NAT (`overload`):** در دستور `ip nat inside source list NAT_LAN interface gigabitEthernet 0/0 overload`، اگر کلمه‌ی پایانی **`overload`** را ننویسید، روتر سعی می‌کند ترجمه‌ی یک‌به‌یک (Dynamic NAT بدون پورت) انجام دهد؛ یعنی اولین نفری که مرورگر را باز کند تک‌آدرس عمومی `203.0.113.2` را تصاحب می‌کند و کارمند دوم تا صدم پشت در می‌مانند! با افزودن `overload` (**PAT**)، صدها کارمند هم‌زمان با شماره‌پورت‌های مبدأ یکتا از همان یک IP عمومی به اینترنت می‌روند.
- **`ip nat inside source static tcp 10.10.2.35 443 203.0.113.2 443`:** این دستور همان **Port Forwarding (DNAT)** است؛ اگر کاربری از اینترنت آدرس سایت شرکت (`https://203.0.113.2` یا `https://naeim-tech.ir`) را باز کند، روتر فقط و فقط بسته‌های مقصد پورت `TCP 443` را به وب‌سرور ایزوله‌ی DMZ (`10.10.2.35:443`) هدایت می‌کند و پورت SSH سرور یا شبکه‌ی داخلی کارمندان کاملاً از دید اینترنت پنهان می‌ماند.

#### ✅ چک‌لیست تأیید سلامت گام ۳ و نمونه خروجی‌های سالم

```text
! ۱) بررسی همسایگی OSPF و دریافت مسیر پیش‌فرض اینترنت روی HQ-Core:
HQ-Core# show ip route ospf
     10.0.0.0/8 is variably subnetted, 8 subnets, 3 masks
O       10.10.2.32/28 [110/2] via 172.16.0.1, 00:12:44, GigabitEthernet0/24
O*E2 0.0.0.0/0 [110/1] via 172.16.0.1, 00:12:44, GigabitEthernet0/24

! ۲) بررسی جدول ترجمه NAT و Port Forwarding روی HQ-R1 پس از ترافیک تستی:
HQ-R1# show ip nat translations
Pro  Inside global         Inside local          Outside local         Outside global
tcp  203.0.113.2:443       10.10.2.35:443        ---                   ---
icmp 203.0.113.2:14        10.10.0.12:14         203.0.113.1:14        203.0.113.1:14
```

---

### گام ۴: تکمیل شعبه‌ی شیراز (`BR-R1`) و سرویس‌های سرورهای اتاق سرور در Packet Tracer

برای اینکه تمام اجزای دیاگرام بخش ۱ زنده و قابل تست باشند، روتر شعبه‌ی شیراز و سه سرور گرافیکی داخل Packet Tracer را نیز طبق این الگو تنظیم کنید:

#### الف) کانفیگ پایه روتر شعبه‌ی شیراز (`BR-R1` — رنج `10.20.0.0/27`)

```ios
enable
configure terminal
hostname BR-R1
no ip domain-lookup

! --- رزرو آدرس‌های استاتیک و ساخت DHCP محلی برای کارمندان شیراز ---
ip dhcp excluded-address 10.20.0.1 10.20.0.9
ip dhcp excluded-address 10.20.0.30
ip dhcp pool SHIRAZ_LAN
 network 10.20.0.0 255.255.255.224
 default-router 10.20.0.1
 dns-server 10.10.1.40
exit

interface gigabitEthernet 0/0
 description Shiraz_ISP_WAN
 ip address 203.0.113.6 255.255.255.252
 ip nat outside
 no shutdown

interface gigabitEthernet 0/1
 description Shiraz_Office_VLAN110
 ip address 10.20.0.1 255.255.255.224
 ip nat inside
 no shutdown
exit

ip route 0.0.0.0 0.0.0.0 203.0.113.5

! --- نکته طلایی مهندسی در NAT شعبه‌ها (NAT Exemption برای ترافیک VPN!) ---
! ترافیکی که از شیراز (10.20.0.0/27) به سمت دفتر تهران (10.10.0.0/22) می‌رود نباید NAT شود، بلکه باید وارد تونل IPsec VPN گردد!
ip access-list extended SHIRAZ_NAT_ACL
 deny   ip 10.20.0.0 0.0.0.31 10.10.0.0 0.0.3.255
 permit ip 10.20.0.0 0.0.0.31 any
exit
ip nat inside source list SHIRAZ_NAT_ACL interface gigabitEthernet 0/0 overload
end
write memory
```

> **چرا خط `deny ip 10.20.0.0 ... 10.10.0.0 ...` در ACL مربوط به NAT حیاتی است؟**
>
> در روترهای سیسکو، در مسیر خروج از داخل به خارج، پردازش **NAT قبل از رمزنگاری IPsec VPN** انجام می‌شود! اگر این خط استثنا (**NAT Exemption**) را ننویسید، بسته‌ای که کارمند شیراز (`10.20.0.10`) برای سرور تهران (`10.10.1.40`) می‌فرستد، ابتدا آدرس مبدأش به IP عمومی اینترنت شیراز (`203.0.113.6`) ترجمه می‌شود و در نتیجه دیگر با لیست ترافیک تونل VPN مطابقت پیدا نمی‌کند و تونل هرگز بالا نمی‌آید!

#### ب) تنظیم ۴ دقیقه‌ای سرورهای اتاق سرور (`VLAN 40` و `DMZ`) در تب `Services` نرم‌افزار Packet Tracer

1. **سرور زیرساخت `SRV-CORE-01` (متصل به پورت `VLAN 40` روی `SW-F3`):**
   - در تب `Desktop > IP Configuration`: آدرس استاتیک `10.10.1.40`، ماسک `255.255.255.224`، گیت‌وی `10.10.1.33` و DNS `10.10.1.40`.
   - در تب `Services > DHCP`: سرویس را `On` کنید و دقیقاً **۴ استخر (Pool)** زیر را بسازید (سرور از روی فیلد `GIADDR` بسته‌ی ارسالی از `ip helper-address` خودکار استخر درست را انتخاب می‌کند!):
     - استخر `POOL_IT`: گیت‌وی `10.10.2.1` · DNS `10.10.1.40` · شروع `10.10.2.5` · ماسک `255.255.255.240` · سقف `10` کاربر.
     - استخر `POOL_ENG`: گیت‌وی `10.10.0.1` · DNS `10.10.1.40` · شروع `10.10.0.10` · ماسک `255.255.255.192` · سقف `50` کاربر.
     - استخر `POOL_FIN`: گیت‌وی `10.10.1.1` · DNS `10.10.1.40` · شروع `10.10.1.10` · ماسک `255.255.255.224` · سقف `20` کاربر.
     - استخر `POOL_GUEST`: گیت‌وی `10.10.0.65` · DNS `203.0.113.1` *(ندادن DNS داخلی به مهمان!)* · شروع `10.10.0.70` · ماسک `255.255.255.192` · سقف `55` کاربر.
   - در تب `Services > DNS`: سرویس را `On` کنید و رکورد `A Record` با نام `naeim-tech.ir` به آدرس `10.10.2.35` (و رکورد `srv-core.corp.novatech.ir` به `10.10.1.40`) اضافه کنید. در تب `NTP` هم سرویس زمان را `On` نمایید.
2. **سرور مانیتورینگ `SRV-MON-01` (متصل به `VLAN 40`):** آدرس استاتیک `10.10.1.45/27`، گیت‌وی `10.10.1.33` و روشن کردن سرویس `Services > SYSLOG` برای دریافت لحظه‌ای هشدارهای سوییچ‌ها!
3. **وب‌سرور عمومی `Web Server` (متصل به `HQ-R1 Gi0/2` در ناحیه‌ی `DMZ`):** آدرس استاتیک `10.10.2.35`، ماسک `255.255.255.240`، گیت‌وی `10.10.2.33` و روشن بودن `HTTP` و `HTTPS` در تب `Services`.

---

## ۴. چک‌لیست تست و تأیید نهایی سرتاسری (End-to-End Verification)

پس از راه‌اندازی کامل لابراتوار، تک‌تک تست‌های زیر را مثل یک مهندس تحویل پروژه (**UAT**) تیک بزنید:

- [ ] **تست DHCP Relay بین‌طبقات:** لپ‌تاپ‌های طبقه‌ی ۲ (`VLAN 20`) و طبقه‌ی ۱ (`VLAN 30`) را روی حالت DHCP بگذارید؛ هر کدام باید در کمتر از ۳ ثانیه از سرور مرکزی `10.10.1.40` (که در `VLAN 40` است!) آدرس IP، Subnet Mask و Gateway مخصوص طبقه‌ی خودشان را بگیرند.
- [ ] **تست افزونگی LACP (آزمون قطع کابل زنده!):** در حالی که از طبقه‌ی ۱ به سرور `10.10.1.40` پینگ ممتد (`ping -t`) گرفته‌اید، یکی از دو کابل فیزیکی بین `SW-F1` و `HQ-Core` را در Packet Tracer حذف کنید؛ ارتباط باید بدون قطع شدن طولانی ادامه پیدا کند!
- [ ] **تست OSPF و اینترنت کارمندان:** روی `HQ-Core` مسیر `O*E2 0.0.0.0/0 via 172.16.0.1` دیده شود و کارمند طبقه‌ی ۲ بتواند آدرس اینترنتی `203.0.113.1` را پینگ کند.
- [ ] **تست قرنطینه‌ی امنیتی Guest Wi-Fi:** یک لپ‌تاپ متصل به `VLAN 60` (`10.10.0.70`) باید بتواند اینترنت (`203.0.113.1`) را پینگ کند، اما پینگ آن به سرور داخلی (`10.10.1.40`) و سیستم‌های مالی (`10.10.1.10`) باید با **`Destination host unreachable` (کد مدیریتی ACL)** رد شود!
- [ ] **تست Port Forwarding ناحیه‌ی DMZ:** یک PC تستی در سمت اینترنت (`ISP`) بگذارید و در مرورگرش آدرس `https://203.0.113.2` را باز کنید؛ صفحه‌ی وب سرور `10.10.2.35` باید از پشت NAT با موفقیت نمایش داده شود!
- [ ] **تست سخت‌سازی دسترسی مدیریتی:** از لپ‌تاپ ادمین در `VLAN 10` (`10.10.2.5`) دستور `telnet 10.10.2.18` بزنید (باید فورا `Connection refused` بدهد!) و سپس `ssh -l netadmin 10.10.2.18` بزنید تا با رمز امن وارد `SW-F1` شوید.

---

## ۵. چالش‌های عیب‌یابی عملی (شبیه‌سازی ۵ بحران واقعی روی NovaTech)

بهترین راه تسلط بر [فصل ۱۲ (متدولوژی عیب‌یابی شبکه)](../../docs/01-network-plus/12-network-troubleshooting.md) این است که خودتان شبکه سالم را عمداً خراب کنید و اثراتش را در عمل ببینید! این ۵ آزمایش را در Packet Tracer اجرا کنید:

1. **خرابی ۱ (قطع رله‌ی DHCP):** روی `HQ-Core` وارد `interface vlan 20` شوید و دستور `no ip helper-address 10.10.1.40` بزنید، سپس روی لپ‌تاپ مهندسی `ipconfig /renew` اجرا کنید. چه آدرسی می‌گیرد و چرا؟
2. **خرابی ۲ (حذف VLAN از Trunk):** روی `SW-F1` در `interface port-channel 1` شناسه‌ی `30` را از لیست `allowed vlan` حذف کنید. چرا وای‌فای مهمان همان طبقه سالم می‌ماند اما واحد مالی قطع می‌شود؟
3. **خرابی ۳ (حذف تزریق مسیر پیش‌فرض OSPF):** روی `HQ-R1` وارد `router ospf 1` شوید و `no default-information originate` بزنید. چرا کارمند مهندسی همچنان سرور داخلی در طبقه‌ی ۳ را می‌بیند اما اینترنت کل شرکت قطع می‌شود؟
4. **خرابی ۴ (جابه‌جایی ترتیب خطوط ACL):** در لیست دسترسی `ISOLATE_GUEST` روی `HQ-Core`، خط `permit ip 10.10.0.64 0.0.0.63 any` را به سطر اول منتقل کنید. چه فاجعه‌ی امنیتی رخ می‌دهد؟
5. **خرابی ۵ (تست Port Security):** یک هاب کوچک سر راه پورت `Fa0/1` سوییچ `SW-F1` (که `port-security maximum 2` دارد) بگذارید و **۳ کامپیوتر** به آن وصل کنید. خروجی `show port-security interface fa0/1` چه نشان می‌دهد و چرا پورت کلهم خاموش نمی‌شود؟

<details>
<summary>نمایش پاسخ و تحلیل ۵ چالش عیب‌یابی</summary>

1. لپ‌تاپ مهندسی آدرس **APIPA (`169.254.x.x`)** می‌گیرد؛ زیرا پیام `DHCP Discover` یک بسته‌ی Broadcast لایه‌ی ۲/۳ (`255.255.255.255`) است که ذاتاً از مرز روتر/SVI عبور نمی‌کند و بدون `ip helper-address` هرگز به گوش سرور DHCP در `VLAN 40` نمی‌رسد.
2. چون ترافیک برچسب‌خورده‌ی `VLAN 60` (مهمان) همچنان در فهرست `allowed vlan` روی `Port-Channel 1` حضور دارد و تا گیت‌وی خود روی `HQ-Core` می‌رود، اما فریم‌های تگ‌خورده با شناسه‌ی `30` روی لینک آپلینک فیلتر و Drop می‌شوند؛ دستور `show interfaces trunk` بلافاصله نبود عدد `30` را آشکار می‌کند.
3. سوییچ `HQ-Core` به تمام سابنت‌های داخلی (`VLAN 10, 20, 30, 40, 60, 99`) مستقیماً متصل (`Directly Connected`) است، بنابراین مسیریابی داخلی بین طبقات بدون نیاز به OSPF ادامه می‌یابد؛ اما مسیر پیش‌فرض `O*E2 0.0.0.0/0` از جدول مسیریابی `HQ-Core` پاک می‌شود و بسته‌های عازم اینترنت به دلیل نبود مسیر Drop می‌گردند.
4. پردازش ACL در سیسکو از بالا به پایین و به روش **اولین تطابق (First-Match)** است؛ وقتی خط `permit ... any` در سطر اول بنشیند، تمام بسته‌های مهمان در همان سطر اول تأیید می‌شوند، خطوط `deny` بعدی اصلاً خوانده نمی‌شوند و افراد ناشناس در وای‌فای مهمان به سرورهای مالی و دیتابیس‌های داخلی دسترسی کامل پیدا می‌کنند!
5. چون مد نقض امنیت را روی **`violation restrict`** تنظیم کردیم (نه حالت پیش‌فرض `shutdown`)! در نتیجه دو مک‌آدرس اول بدون قطعی به کارشان ادامه می‌دهند، تمام فریم‌های کامپیوتر سوم بی‌درنگ Drop می‌شوند، شمارنده‌ی `SecurityViolation Count` در خروجی `show port-security interface fa0/1` بالا می‌رود و پیام هشدار Syslog به سرور مانیتورینگ `10.10.1.45` ارسال می‌گردد.

</details>

---

## ❓ پرسش‌های متداول لابراتوار NovaTech

**چرا روی سوییچ لایه ۳ (`HQ-Core`) در Packet Tracer دستور `switchport mode trunk` خطای `Auto encapsulation` می‌دهد اما روی سوییچ `2960` خطا نمی‌دهد؟**
سوییچ‌های لایه‌ی ۲ سری `2960` فقط و فقط استاندارد جهانی **IEEE 802.1Q** را بلدند، پس نیازی به تعیین نوع کپسوله‌سازی ندارند. اما سوییچ‌های لایه‌ی ۳ سری `3560 / 3650` هم پروتکل قدیمی اختصاصی سیسکو (`ISL`) و هم `802.1Q` را در سیستم‌عامل خود دارند و حالت پیش‌فرضشان `Auto` است؛ بنابراین روی آن‌ها همیشه باید **ابتدا** دستور `switchport trunk encapsulation dot1q` و سپس `switchport mode trunk` را وارد کنید.

**تنظیمات Trunk را باید روی پورت‌های فیزیکی (`Gi0/1 - 2`) بزنیم یا روی اینترفیس مجازی `interface port-channel 1`؟**
همیشه ابتدا گروه `channel-group 1 mode active` را روی پورت‌های فیزیکی می‌سازید و سپس تمام تنظیمات Trunk (`mode trunk`، `native vlan`، `allowed vlan`) را روی **`interface port-channel 1`** اعمال می‌کنید؛ سیستم‌عامل Cisco IOS به‌طور خودکار تمام آن تنظیمات را به پورت‌های فیزیکی عضو گروه ارث‌بری می‌دهد تا بین دو کابل عدم تطابق رخ ندهد.

**چرا بعد از نوشتن `interface vlan 30` و زدن `no shutdown` روی سوییچ، هنوز وضعیت اینترفیس `up / down` مانده است؟**
یک اینترفیس مجازی `SVI` روی سوییچ تنها زمانی در لایه‌ی ۲ فعال (`line protocol is up`) می‌شود که اولاً خودِ `vlan 30` در دیتابیس لایه‌ی ۲ سوییچ ساخته شده باشد (با دستور سراسری `vlan 30`)، و ثانیاً حداقل **یک پورت فیزیکی روشن و متصل** (چه پورت Access در VLAN 30 و چه پورت Trunk مجاز برای VLAN 30 که وضعیت Spanning-Tree آن Forwarding است) روی آن سوییچ وجود داشته باشد!

**چرا در تنظیمات DHCP برای وای‌فای مهمان (`VLAN 60`) آدرس سرور DNS را `10.10.1.40` ندادیم و یک DNS عمومی اینترنتی دادیم؟**
زیرا ما با لیست دسترسی `ISOLATE_GUEST` دسترسی `VLAN 60` به کل شبکه‌ی داخلی `10.10.0.0/22` (که شامل سرور `10.10.1.40` هم می‌شود!) را به دلایل امنیتی مسدود کردیم. اگر DNS مهمان را `10.10.1.40` می‌گذاشتیم، مهمانان نمی‌توانستند هیچ نام دامنه‌ای را ترجمه کنند و علاوه بر آن، دلیلی ندارد یک مهمان خارجی بتواند نام سرورهای محرمانه‌ی داخلی شرکت را از DNS داخلی استعلام کند!

**چطور می‌توانم بخش سرورهای لینوکسی این لابراتوار را فراتر از Packet Tracer به صورت واقعی اجرا کنم؟**
بخش سوییچینگ و مسیریابی را در **Packet Tracer** یا **GNS3** پیاده کنید و سرویس‌های واقعی اتاق سرور `VLAN 40` (مانند مدیریت متمرکز هویت و دسترسی لینوکس با [راهنمای جامع FreeIPA](../../docs/blog/freeipa-complete-guide.md)، سرویس DNS با BIND، وب‌سرور Nginx و مانیتورینگ) را روی ماشین‌های مجازی **VirtualBox / KVM** یا کانتینرهای **Docker** بالا بیاورید.

---

## گام بعدی در مسیر `naeim-tech.ir`

حالا زیرساخت شبکه‌ی شرکت **NovaTech** با استانداردهای واقعی سازمانی کامل شده است! در گام بعدی مسیر آموزشی (**دوره‌ی ۲: Linux & LPIC-1**) درب اتاق سرور را باز می‌کنیم، مستقیم وارد کنسول لینوکس سرورهای `SRV-CORE-01`، `SRV-MON-01` و `Web Server DMZ` می‌شویم و سرویس‌های عملیاتی آن‌ها را در دنیای واقعی پیاده‌سازی می‌کنیم.
