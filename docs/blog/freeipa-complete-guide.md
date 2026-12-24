---
title: راهنمای جامع FreeIPA از صفر تا صد: مدیریت هویت، احراز هویت و دسترسی متمرکز در لینوکس
domain: مقالات تخصصی • Linux & IAM
summary: آموزش کامل FreeIPA بر پایه‌ی مستندات رسمی (FreeIPA / Red Hat IdM) برای مبتدی‌ها: معماری ۶ جز اصلی (LDAP، Kerberos، Dogtag CA، DNS، SSSD)، پورت‌های فایروال، نصب سرور و کلاینت روی شبکه‌ی NovaTech، HBAC، Sudo متمرکز، کلید SSH و 2FA، Replica و Active Directory Trust.
notes: بر پایه‌ی مستندات رسمی freeipa.org + سناریوی عملی سرورهای NovaTech
---

# راهنمای جامع FreeIPA از صفر تا صد: مدیریت هویت و دسترسی متمرکز در لینوکس

## ۱. FreeIPA چیست و دقیقاً چه مشکلی را حل می‌کند؟ (توضیح از صفرِ صفر)

تصور کنید شرکت **نوا تک (NovaTech)** رشد کرده و حالا **۴۰ سرور لینوکسی** (وب‌سرور، دیتابیس، مانیتورینگ، داکر، گیت‌لب و…) و **۳۰ مهندس و توسعه‌دهنده** دارد. بدون سیستم مدیریت هویت متمرکز:

- هر وقت کارمند جدیدی استخدام شود، باید روی ۴۰ سرور جداگانه `useradd` و کلید SSH و دسترسی `sudo` بسازید!
- هر وقت کارمندی از شرکت برود، اگر فقط از روی **یک سرور** یادتان برود اکانتش را پاک کنید، یک حفره‌ی امنیتی خطرناک جا می‌ماند!
- صدور گواهی TLS برای سرویس‌های داخلی و مدیریت رمزها تبدیل به کابوس می‌شود.

در دنیای ویندوز این مشکل را **Active Directory (AD)** حل می‌کند. در دنیای لینوکس و یونیکس، پاسخ استاندارد، رایگان و متن‌باز دقیقاً **FreeIPA** است (که نسخه‌ی تجاری Red Hat آن با نام **Red Hat Identity Management — IdM** شناخته می‌شود).

> **نام IPA از کجا آمده است؟**
>
> - **I = Identity (هویت):** مدیریت مرکزی کاربران، گروه‌ها، سرورها (Hosts) و سرویس‌ها.
> - **P = Policy (سیاست‌ها):** کنترل دقیق اینکه *چه کسی*، *به کدام سرور* (**HBAC**) و با *چه دستوراتی* (**Sudo**) دسترسی داشته باشد + سیاست رمز و 2FA.
> - **A = Audit (حسابرسی و امنیت):** ثبت رخدادها، احراز هویت بلیط‌محور (**Kerberos SSO**) و گواهی‌های دیجیتال (**PKI/CA**).

---

## ۲. معماری رسمی FreeIPA: شش چرخ‌دنده‌ی قدرتمند در یک بسته!

FreeIPA چرخ را از نو اختراع نکرده است؛ بلکه **۶ پروژه‌ی متن‌باز و اثبات‌شده‌ی لینوکسی** را طوری یکپارچه کرده که با یک دستور نصب و از یک **Web UI** و **CLI واحد (`ipa`)** مدیریت می‌شوند:

```mermaid
flowchart TB
    subgraph FreeIPA["🛡️ سرور مرکزی FreeIPA (ipa01.corp.novatech.ir)"]
        LDAP["389 Directory Server<br/>(LDAP: کاربران، گروه‌ها، قوانین)"]
        KRB["MIT Kerberos (KDC)<br/>(احراز هویت و SSO با Ticket)"]
        CA["Dogtag PKI (CA)<br/>(صدور و تمدید خودکار گواهی TLS)"]
        DNS["BIND Integrated DNS<br/>(رکوردهای A، PTR و SRV)"]
        AD["Samba / Winbind<br/>(پل اتصال Trust با Active Directory)"]
    end

    Client1["🐧 سرور وب (SSSD + certmonger)"] <-->|"Kerberos / LDAPS"| FreeIPA
    Client2["🐧 سرور دیتابیس (SSSD)"] <-->|"HBAC + Sudo + SSH Keys"| FreeIPA
    Admin["👨‍💻 مهندس DevOps"] -->|"Web UI (HTTPS) / ipa CLI"| FreeIPA
```

| جزء رسمی معماری | نقش دقیق به زبان ساده |
|---|---|
| **389 Directory Server (LDAP)** | پایگاه‌داده‌ی مرکزی هویت‌ها: تمام کاربران، گروه‌ها، Hostها، قوانین HBAC، قوانین Sudo و کلیدهای عمومی SSH اینجا ذخیره می‌شوند |
| **MIT Kerberos (KDC)** | مغز احراز هویت و **Single Sign-On (SSO)**: به‌جای فرستادن رمز عبور روی شبکه، یک **بلیط رمزنگاری‌شده (Ticket / TGT)** صادر می‌کند تا بدون زدن مجدد رمز وارد سرورها شوید |
| **Dogtag Certificate System (CA)** | مرجع صدور گواهی داخلی (**Certificate Authority**): برای همه‌ی سرورها، وب‌سایت‌های داخلی و سرویس‌ها گواهی X.509 صادر می‌کند و با **`certmonger`** قبل از انقضا **خودکار تمدیدشان** می‌کند! |
| **BIND + bind-dyndb-ldap (DNS)** | سرور DNS یکپارچه (اختیاری ولی بسیار پیشنهادی): خودکار رکوردهای `A`، `AAAA`، `PTR` و به‌ویژه رکوردهای حیاتی **`SRV`** (مثل `_kerberos._tcp` و `_ldap._tcp`) را مدیریت می‌کند |
| **SSSD (روی کلاینت‌ها)** | سرویس سبک و هوشمند روی تک‌تک سرورهای لینوکسی عضو دامنه: اطلاعات هویت، کلید SSH، قوانین HBAC و Sudo را از FreeIPA می‌گیرد و **کش می‌کند** (حتی اگر سرور FreeIPA لحظه‌ای قطع شود، کاربران قبلی همچنان می‌توانند لاگین کنند!) |
| **Samba / Winbind** | زیرساخت برقراری **Cross-Realm Trust** با Active Directory ویندوز |

---

## ۳. پیش‌نیازهای حیاتی و جدول پورت‌های فایروال (ارتباط مستقیم با Network+!)

قبل از اجرای نصب، **۳ پیش‌نیاز شبکه‌ای** را که در دوره‌ی [Network+](../01-network-plus/08-core-network-services.md) یاد گرفتید باید ۱۰۰٪ رعایت کنید:

1. **نام کامل دامنه‌ای (FQDN) و IP ثابت:** مثلاً `ipa01.corp.novatech.ir` با IP ثابت `10.10.1.42/27`. (از پسوند `.local` برای FreeIPA پرهیز کنید تا با mDNS تداخل نکند!)
2. **همگام‌سازی دقیق ساعت (NTP / Chrony):** پروتکل **Kerberos** روی اختلاف زمان به شدت حساس است؛ اگر ساعت سرور و کلاینت بیش از **۵ دقیقه** اختلاف داشته باشد، احراز هویت کاملاً شکست می‌خورد!
3. **باز بودن پورت‌های رسمی در فایروال (`firewalld`):**

| پورت | پروتکل | سرویس |
|---:|---|---|
| **53** | TCP / UDP | DNS (در صورت استفاده از DNS داخلی FreeIPA) |
| **80 / 443** | TCP | HTTP / HTTPS (پنل وب Web UI و API مدیریت `ipa`) |
| **88** | TCP / UDP | **Kerberos** (صدور بلیط احراز هویت KDC) |
| **123** | UDP | **NTP** (همگام‌سازی زمان) |
| **389 / 636** | TCP | **LDAP / LDAPS** (دسترسی به دایرکتوری) |
| **464** | TCP / UDP | تغییر رمز عبور Kerberos (`kpasswd`) |
| *(اختیاری)* **135، 445، 1024–1300** | TCP | فقط در صورت نیاز به **Active Directory Trust** |

```bash
# باز کردن یکجای تمام پورت‌های رسمی FreeIPA 4.x (وب، LDAP/S، Kerberos، kpasswd) + DNS و NTP:
sudo firewall-cmd --permanent --add-service={freeipa-4,dns,ntp}
sudo firewall-cmd --reload
```

---

## ۴. نصب گام‌به‌گام سرور FreeIPA و عضو کردن کلاینت (سناریوی NovaTech)

بهترین سیستم‌عامل برای سرور FreeIPA خانواده‌ی Enterprise Linux است (**Rocky Linux 9**، **AlmaLinux 9**، **RHEL 9** یا **Fedora**)؛ برای کلاینت‌ها علاوه بر این‌ها **Ubuntu / Debian** هم پشتیبانی رسمی و عالی دارد.

### گام ۱: آماده‌سازی و نصب سرور اول (`ipa01.corp.novatech.ir`)
```bash
# 1. تنظیم FQDN و بررسی /etc/hosts
sudo hostnamectl set-hostname ipa01.corp.novatech.ir
echo "10.10.1.42 ipa01.corp.novatech.ir ipa01" | sudo tee -a /etc/hosts

# 2. نصب بسته‌های رسمی سرور + DNS یکپارچه
sudo dnf install -y freeipa-server freeipa-server-dns

# 3. اجرای نصب تعاملی (یا غیرتعاملی)
sudo ipa-server-install \
  --setup-dns \
  --hostname=ipa01.corp.novatech.ir \
  --domain=corp.novatech.ir \
  --realm=CORP.NOVATECH.IR \
  --forwarder=1.1.1.1 \
  --auto-reverse
```
*(نکته‌ی کلیدی: نام **Realm** در Kerberos به صورت قراردادی همیشه با **حروف بزرگ** نوشته می‌شود: `CORP.NOVATECH.IR`.)*

پس از اتمام نصب، با دستور زیر بلیط Kerberos مدیر (`admin`) را می‌گیرید و پنل وب را روی `https://ipa01.corp.novatech.ir` باز می‌کنید:
```bash
kinit admin       # دریافت بلیط احراز هویت (TGT)
klist             # مشاهده‌ی بلیط فعال و زمان انقضای آن
```

### گام ۲: عضو کردن یک سرور لینوکسی (Enrollment) در ۱ دقیقه!
فرض کنید می‌خواهیم وب‌سرور DMZ (`web01.corp.novatech.ir`) یا سرورهای لینوکسی را عضو دامنه کنیم:

```bash
# روی Rocky/RHEL: sudo dnf install -y freeipa-client
# روی Ubuntu/Debian: sudo apt update && sudo apt install -y freeipa-client

sudo ipa-client-install \
  --mkhomedir \
  --enable-dns-updates
```

- کلید **`--mkhomedir`** بسیار مهم است: به محض اینکه یک کاربر دامنه‌ای برای اولین بار با SSH وارد سرور شود، پوشه‌ی `/home/username` به‌صورت خودکار برایش ساخته می‌شود!
- به لطف رکوردهای `SRV` در DNS، کلاینت خودش سرور `ipa01` و Realm را کشف می‌کند!

---

## ۵. مدیریت روزمره‌ی هویت‌ها، کلید SSH و ورود دو مرحله‌ای (2FA)

```bash
# 1. ساخت کاربر جدید با درخواست تعیین رمز اولیه
ipa user-add ali --first=Ali --last=Rezaei --email=ali@naeim-tech.ir --password

# 2. ثبت کلید عمومی SSH کاربر در دایرکتوری مرکزی (بدون نیاز به کپی دستی authorized_keys روی ۴۰ سرور!)
ipa user-mod ali --sshpubkey="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... ali@laptop"

# 3. ساخت گروه کاربری و گروه سرور (Hostgroup)
ipa group-add devops-team --desc="تیم DevOps و زیرساخت NovaTech"
ipa group-add-member devops-team --users=ali

ipa hostgroup-add web-servers --desc="سرورهای وب DMZ"
ipa hostgroup-add-member web-servers --hosts=web01.corp.novatech.ir

# 4. غیرفعال کردن فوری کاربر هنگام خروج از شرکت (در ۱ ثانیه دسترسی از کل ۴۰ سرور قطع می‌شود!)
ipa user-disable ali
```

### فعال‌سازی ورود دو مرحله‌ای (OTP / 2FA)
FreeIPA به‌صورت بومی از **TOTP** (اپلیکیشن‌هایی مثل Google Authenticator، FreeOTP و Authy) پشتیبانی می‌کند:
```bash
# اجباری کردن رمز + توکن OTP برای کاربر حساس
ipa user-mod ali --user-auth-type=otp
# تولید توکن (یا از پنل وب با اسکن QR Code توسط خود کاربر)
ipa otptoken-add --type=totp --owner=ali --desc="Ali Phone"
```

---

## ۶. کنترل دسترسی حرفه‌ای: HBAC و Sudo متمرکز

### الف) HBAC (Host-Based Access Control) — «چه کسی حق ورود به کدام سرور را دارد؟»
به‌طور پیش‌فرض، FreeIPA یک قانون به نام `allow_all` دارد که به همه‌ی کاربران اجازه‌ی ورود به همه‌ی سرورها را می‌دهد. در محیط واقعی **اصل حداقل دسترسی (Least Privilege)** را اجرا می‌کنیم:

```bash
# 1. ساخت قانون جدید: فقط گروه devops-team با sshd اجازه‌ی ورود به web-servers را دارند
ipa hbacrule-add allow_devops_ssh_web --desc="دسترسی SSH تیم DevOps به وب‌سرورها"
ipa hbacrule-add-user allow_devops_ssh_web --groups=devops-team
ipa hbacrule-add-host allow_devops_ssh_web --hostgroups=web-servers
ipa hbacrule-add-service allow_devops_ssh_web --hbacservices=sshd

# 2. قبل از خاموش کردن allow_all، حتماً یک قانون برای دسترسی ادمین‌ها بسازید و شبیه‌سازی (Test) کنید!
ipa hbactest --user=ali --host=web01.corp.novatech.ir --service=sshd
# خروجی: Access granted: True  ✓

# 3. حالا با خیال راحت قانون پیش‌فرض همه‌باز را غیرفعال کنید:
ipa hbacrule-disable allow_all
```
> **نکته‌ی حیاتی جلوگیری از قفل شدن (Lockout):** قبل از `ipa hbacrule-disable allow_all` همیشه قانون دسترسی ادمین‌ها را بسازید و با **`ipa hbactest`** تست کنید تا دسترسی خودتان قطع نشود!

### ب) Sudo متمرکز — «بعد از ورود، اجازه‌ی چه دستوراتی با root دارد؟»
دیگر هرگز نیازی به ویرایش دستی `/etc/sudoers` روی ۴۰ سرور ندارید!
```bash
# 1. تعریف دستور مجاز و گروه دستورات
ipa sudocmd-add /usr/bin/systemctl
ipa sudocmdgroup-add service-ops
ipa sudocmdgroup-add-member service-ops --sudocmds=/usr/bin/systemctl

# 2. تعریف قانون Sudo برای گروه devops-team روی وب‌سرورها
ipa sudorule-add devops_restart_web --desc="اجازه‌ی ریستارت سرویس‌ها روی وب‌سرور"
ipa sudorule-add-user devops_restart_web --groups=devops-team
ipa sudorule-add-host devops_restart_web --hostgroups=web-servers
ipa sudorule-add-allow-command devops_restart_web --sudocmdgroups=service-ops
```

---

## ۷. گواهی خودکار TLS (Dogtag CA)، افزونگی (Replica) و Active Directory Trust

### ۱) تمدید خودکار گواهی‌های TLS داخلی با `certmonger`
روی هر سرور عضو FreeIPA می‌توانید با یک دستور، گواهی معتبر داخلی برای Nginx/Apache بگیرید و `certmonger` قبل از انقضا آن را خودکار تمدید می‌کند:
```bash
sudo ipa-getcert request \
  -k /etc/pki/tls/private/web01.key \
  -f /etc/pki/tls/certs/web01.crt \
  -K HTTP/web01.corp.novatech.ir \
  -D web01.corp.novatech.ir \
  -C "systemctl reload nginx"
```

### ۲) دسترس‌پذیری بالا: Multi-Master Replica (حذف Single Point of Failure)
در شبکه‌ی واقعی **هرگز فقط یک سرور FreeIPA نداشته باشید**! FreeIPA از معماری **Multi-Master** پشتیبانی می‌کند؛ یعنی هر دو سرور `ipa01` و `ipa02` هم‌زمان خواندن و نوشتن انجام می‌دهند و تغییرات را لحظه‌ای همگام می‌کنند:
```bash
# گام اول روی سرور دوم (ipa02.corp.novatech.ir): نصب بسته‌ها و عضو کردن به عنوان کلاینت
sudo dnf install -y freeipa-server freeipa-server-dns
sudo ipa-client-install --mkhomedir

# گام دوم: ارتقای سرور دوم به Multi-Master Replica (شامل CA و DNS)
sudo ipa-replica-install --setup-ca --setup-dns --forwarder=1.1.1.1
```

### ۳) اتصال به دنیای ویندوز: Active Directory Trust
اگر شرکت علاوه بر سرورهای لینوکسی، **Windows Active Directory** هم دارد (مثلاً برای کامپیوترهای مالی و اداری)، نیاز نیست کاربران را دوبار بسازید! با **Cross-Realm Trust**:

- کاربران ویندوزی همان نام کاربری/رمز AD خودشان را دارند.
- سرورهای لینوکسی عضو FreeIPA هستند و قوانین HBAC و Sudo روی آن‌ها اعمال می‌شود!
```bash
# روی سرور FreeIPA:
sudo ipa-adtrust-install --netbios-name=NOVATECH
ipa trust-add --type=ad ad.novatech.ir --admin=Administrator --password
```

---

## 🏢 جایگاه FreeIPA در معماری شرکت NovaTech

در **`VLAN 40` (اتاق سرور داخلی NovaTech)**:

- `ipa01.corp.novatech.ir` (`10.10.1.42`) و `ipa02.corp.novatech.ir` (`10.10.1.43`) به‌صورت **Multi-Master Replica** مدیریت هویت، کلیدهای SSH، DNS داخلی، قوانین HBAC/Sudo و گواهی‌های TLS تمام سرورهای لینوکسی شرکت را بر عهده دارند.
- این زیرساخت دقیقاً پل ورود ما به **دوره‌ی ۲ (لینوکس LPIC-1)** و **دوره‌ی ۳ (DevOps)** خواهد بود!

---

## 📝 تمرین‌های عملی FreeIPA

**تمرین ۱:** نام `FreeIPA` مخفف چیست و کدام جزء داخلی آن مسئول صدور بلیط احراز هویت (SSO) و کدام جزء مسئول کش کردن اطلاعات روی کلاینت لینوکسی است؟

**تمرین ۲:** یک سرور جدید اوبونتو را عضو FreeIPA کرده‌اید اما `kinit` خطای `Clock skew too great` می‌دهد. علت دقیق چیست و کدام پورت/سرویس شبکه مشکل دارد؟

**تمرین ۳:** ادمین یک شرکت قانون پیش‌فرض `allow_all` را در HBAC غیرفعال کرده بدون اینکه قانون جایگزینی برای خودش بسازد! چه اتفاقی می‌افتد و قبل از این کار از چه دستوری باید استفاده می‌کرد؟

**تمرین ۴:** می‌خواهید اگر سرور `ipa01` در اتاق سرور سوخت، ورود کاربران به سرورهای لینوکسی و صدور گواهی‌ها هیچ‌گونه قطعی نداشته باشد. چه معماری‌ای پیاده‌سازی می‌کنید؟

**تمرین ۵:** چرا در FreeIPA بهتر است کلید عمومی SSH توسعه‌دهندگان را با `ipa user-mod --sshpubkey` ثبت کنیم تا اینکه دستی داخل فایل `~/.ssh/authorized_keys` هر سرور کپی کنیم؟

**تمرین ۶:** شرکت ۵۰ سیستم ویندوزی (متصل به Active Directory) و ۳۰ سرور لینوکسی دارد و نمی‌خواهد برای هر کارمند دو اکانت جدا بسازد. کدام قابلیت رسمی FreeIPA این دو دنیا را به هم وصل می‌کند؟

<details>
<summary>نمایش پاسخ تمرین‌ها</summary>

1. **IPA** مخفف **Identity, Policy, Audit** است. جزء مسئول احراز هویت و بلیط SSO، **MIT Kerberos (KDC)** است و سرویس سمت کلاینت که اطلاعات را می‌گیرد و کش می‌کند **SSSD** نام دارد.
2. ساعت کلاینت و سرور FreeIPA بیش از **۵ دقیقه** اختلاف دارد! باید سرویس **NTP / Chrony (`UDP 123`)** روی هر دو سیستم فعال و همگام شود.
3. تمام کاربران (حتی خود ادمین‌ها روی SSH) قفل شده و اجازه‌ی ورود نخواهند داشت! قبل از غیرفعال کردن `allow_all` باید قوانین لازم را ساخت و با دستور شبیه‌ساز **`ipa hbactest`** از برقرار بودن دسترسی مطمئن شد.
4. راه‌اندازی حداقل یک سرور دوم به‌صورت **Multi-Master Replica** با دستور `ipa-replica-install --setup-ca --setup-dns` (تا هم دایرکتوری، هم Kerberos، هم CA و هم DNS افزونگی داشته باشند).
5. چون با ثبت متمرکز در LDAP، کلید SSH کاربر روی تمام ۴۰ سرور خودکار اعمال می‌شود و به محض خروج کارمند از شرکت و اجرای یک دستور `ipa user-disable`، کلیدش در همان لحظه روی همه‌ی سرورها بی‌اعتبار می‌گردد.
6. قابلیت **Active Directory Trust** (`ipa-adtrust-install` و `ipa trust-add --type=ad ...`) مبتنی بر Samba/Winbind و Kerberos Cross-Realm Trust.

</details>

---

## ❓ پرسش‌های متداول FreeIPA

**تفاوت FreeIPA با Active Directory چیست؟**
Active Directory محصول تجاری مایکروسافت و محور شبکه‌های ویندوزی (با Group Policy برای ویندوز) است؛ **FreeIPA** معادل رایگان و متن‌باز آن برای دنیای لینوکس/یونیکس است که مدیریت متمرکز SSH، Sudo، HBAC، SELinux و گواهی‌های TLS را بومی پشتیبانی می‌کند و می‌تواند با AD نیز Trust برقرار کند.

**آیا می‌توانم FreeIPA را روی یک ماشین مجازی کوچک (VirtualBox / KVM) یا کانتینر برای تمرین نصب کنم؟**
بله! یک ماشین مجازی **Rocky Linux 9** با حداقل **۲ گیگابایت رم** (پیشنهاد ۴ گیگابایت) برای سرور FreeIPA و یک ماشین مجازی سبک (۱ گیگابایت رم) برای کلاینت کافی است. همچنین ایمیج رسمی کانتینری `quay.io/freeipa/freeipa-server:rocky-9` برای تست سریع با Podman/Docker منتشر شده است.

**اگر سرور FreeIPA موقتاً خاموش شود، کاربران لینوکس دیگر نمی‌توانند لاگین کنند؟**
خیر؛ سرویس **SSSD** روی کلاینت‌ها اطلاعات احراز هویت را امن کش (Cache) می‌کند، بنابراین کاربرانی که قبلاً روی آن سرور وارد شده‌اند همچنان می‌توانند به صورت Offline لاگین کنند تا سرور برگردد.
