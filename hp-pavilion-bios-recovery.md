# HP Pavilion Gaming 15-ec2015nq — BIOS corupt / recovery loop

> Cercetat 2026-07-27. Laptop **care nu e al meu**, adus pentru diagnostic.
> Simptom: `System BIOS Recovery has occurred` la **fiecare** pornire → ecran negru, nu ajunge în Windows.
> Sursele au fost verificate adversarial — secțiunea [Mituri demontate](#mituri-demontate) conține lucruri care circulă pe net și sunt **greșite**.

---

## TL;DR — planul în 6 pași

| # | Pas | Unde |
|---|---|---|
| 0 | **Cheia BitLocker de la proprietar** | acasă, urgent |
| 1 | Construiește Stick A (recovery BIOS) pe un PC cu Windows | acasă |
| 2 | `Esc` → `F10` la pornire: SSD detectat? boot order? Secure Boot? | pe teren |
| 3 | `F2` → Storage SMART + Long DST, Memory Extensive | pe teren |
| 4 | Inspectează ESP-ul de pe Linux live (read-only) | pe teren |
| 5 | Flash F.31 → **repornește de 3× și vezi dacă versiunea ține** | pe teren |
| 6 | Nu ține → chip SPI defect → service | — |

**Mesajul apare pe ecran ⇒ firmware-ul pornește și inițializează video ⇒ BIOS-ul NU e mort.**
Un chip SPI complet nefuncțional nu ajunge să afișeze nimic.

---

## Identificarea mașinii

| Câmp | Valoare |
|---|---|
| Model | HP Pavilion Gaming Laptop **15-ec2015nq** |
| ProdID | `4Q6C8EA#AKE` (sufixul de țară e obligatoriu la HP Cloud Recovery) |
| RMN | `TPN-Q229` |
| Serie | HP Pavilion 15.6" Gaming Laptop PC **15-ec2000** |
| HP OID | `2100188522` |
| CPU | AMD Ryzen 5000 (**Cezanne**) |
| Placă | Quanta **G3HJ** / `DAG3HJMBAF0` (și `DAG3HIMB8C0` Rev C) |
| **SysId BIOS** | **`0x88DD` / `0x88DE` / `0x88DF`** |
| Alimentare | 19.5 Vdc / 10.3 A |
| WiFi | Realtek RTL8852AE |

### ⚠️ Trei generații diferite, NU interschimbabile

| Serie | Nume cod | Placă | SysId |
|---|---|---|---|
| 15-ec0000 | Picasso (Ryzen 3000) | `DA0G3HMB8D0` | — |
| 15-ec1000 | Renoir | `DAG3HDMB8D0` | `0x87B0` |
| **15-ec2000** | **Cezanne** | `DAG3HJMBAF0` | **`0x88DD/DE/DF`** |

**Același șasiu fizic, platforme BIOS complet diferite.** Un flash peste graniță = brick.

---

## BIOS — ultima versiune

| Câmp | Valoare |
|---|---|
| **Versiune** | **F.31 Rev.A** |
| **SoftPaq** | **SP167291** |
| Lansat | 2025-12-11 (CVA zice 12-19 — HP se contrazice cu o săptămână) |
| URL | `https://ftp.hp.com/pub/softpaq/sp167001-167500/sp167291.exe` |
| Mărime | 12.622.408 bytes |
| **MD5** | `F675C9B425E05A5EF9202F071047E73C` |
| **SHA-256** | `9F638E56CA8BE836271C56361A6F430ED2E7F3CEEDDC97D81936BC9BF8CC6CDA` |
| Vendor | AMI |
| Înlocuiește | SP158531 (F.30) |
| Changelog | „Provides improved system stability." |

### E sigur ultimul? Da — verificat exhaustiv

S-au enumerat **toate** CVA-urile de pe `ftp.hp.com` de la `sp167292` la `sp175000`:
- 7.709 candidați, **2.783 CVA existente** (restul de 4.926 confirmate 404 la retry)
- Cel mai mare SoftPaq existent azi: `sp173976`
- 965 din categoria BIOS
- **Zero** listează `0x88DD`, `0x88DE` sau `0x88DF`

Fișierul e neschimbat de la publicare (ETag-ul Akamai conține exact MD5-ul din CVA — nu există Rev.B tăcut).

### Istoric versiuni

| Versiune | SoftPaq | Data | Notă |
|---|---|---|---|
| F.01 | — | — | release inițial |
| F.10 | — | — | suport GPU NVIDIA GN20 |
| F.15 | SP135881 | 2022-03 | suport Windows 11 |
| F.21 | SP139410 | 2022-03-30 | „prevents key loss" |
| F.22 – F.28 | — | — | „enhanced security" |
| F.29 | SP155880 | 2024-11-27 | |
| F.30 | SP158531 | 2025-05-12 | |
| **F.31** | **SP167291** | **2025-12-11** | ← curent |

### ⚠️ Rollback blocat permanent

CVA-ul zice verbatim:

> Due to the security updates installed by this BIOS update, previous BIOS versions cannot be reinstalled after this BIOS Update is run.

**Dar nu e nou la F.31** — aceeași frază apare identic în CVA-urile F.30 și F.29. Mașina e deja blocată la orice versiune rulează acum. F.31 doar ridică pragul.

---

## Ce înseamnă mesajul

`System BIOS Recovery has occurred` = firmware-ul a detectat BIOS corupt, a restaurat o copie de rezervă, **și a reușit**. E un raport post-factum, nu o eroare activă.

**Cauze uzuale:** pană de curent în timpul unui update, update întrerupt, alimentare instabilă, virus, chip SPI care cedează.

### Ipoteze pentru „la fiecare boot"

**A — imagine stricată în partiția EFI** *(reparabil, gratis)*
Un `.bin`/`.sig` corupt sau de altă platformă rămas pe ESP.

⚠️ **Nuanță importantă, contrar a ce se scrie pe net:** verificatorii **nu** au găsit dovezi că o imagine din `New\` e re-încercată automat la fiecare boot. Aplicarea cere un trigger explicit. Deci ipoteza A e **un diagnostic ieftin, nu explicația probabilă.**

**B — chip SPI flash care cedează** *(service)*
Scrierea în regiunea principală nu persistă → restaurare din backup la fiecare boot.

**C — recovery resetează CMOS și strică boot-ul** *(cel mai probabil în cazul de față)*
Recuperarea BIOS **rescrie boot block-ul și poate reseta CMOS/Secure Boot**. Rezultat: boot order gol → ecran negru. Rapoarte reale: *„The boot block of the internal hard disk will be restored to factory state — so grub will be gone!"* și *„running the recovery seemed to have reset my CMOS... SecureBoot was on"*.

### 🔑 Testul decisiv

Flash F.31 → repornește de 3× → verifică versiunea de fiecare dată.

| Rezultat | Verdict |
|---|---|
| Rămâne F.31, mesajul dispare | ✅ rezolvat |
| Rămâne F.31, mesajul persistă | recovery declanșat de altceva → reset CMOS + Secure Boot defaults |
| **Revine la versiunea veche** | ❌ **chip SPI defect → service** |

---

## De descărcat înainte

| Ce | URL |
|---|---|
| **BIOS F.31** | `ftp.hp.com/pub/softpaq/sp167001-167500/sp167291.exe` |
| **HP Diagnostics UEFI** 10.8.5.0 (sp171653, 2026-03-13) | `ftp.hp.com/pub/softpaq/sp171501-172000/sp171653.exe` |
| **HP 4-in-1 Diag Key** 6.8.0.0 (sp168965, 2026-01-13) | `ftp.hp.com/pub/softpaq/sp168501-169000/sp168965.exe` |
| SystemRescue 13.01 | system-rescue.org |
| memtest86+ 8.10 | memtest.org (vine `.zip`, dezarhivează) |
| Windows 11 ISO | microsoft.com/software-download/windows11 |
| Ventoy 1.1.17 | ventoy.net |
| Rufus 4.15 | rufus.ie |

```bash
md5sum sp167291.exe    # F675C9B425E05A5EF9202F071047E73C
```

> `support.hp.com` e JS-heavy și dă timeout constant la fetch automat. **`ftp.hp.com` servește aceleași SoftPaq-uri ca HTTP simplu și e de încredere.**

---

## Sticks — minimum 3 fizice

⚠️ **Sticks-urile HP NU pot împărți stick-ul Ventoy.** Firmware-ul HP caută un volum FAT32 cu structuri de directoare fixe; partiția exFAT + VTOYEFI a Ventoy rupe și recovery-ul, și diagnosticul.

### Stick A — recovery BIOS (FAT32, USB-A, ≤32 GB)

Pe un **PC cu Windows**:

1. `certutil -hashfile sp167291.exe MD5` → compară cu MD5-ul de mai sus
2. Rulează `sp167291.exe` → se despachetează în `C:\SWSETUP\SP167291\`
3. Dacă wizard-ul nu apare, pornește manual **`C:\SWSETUP\SP167291\HpBiosUpdRec64.exe`**
4. Alege **„Create Recovery USB flash drive"** (NU „Update")

Copiază `C:\SWSETUP\SP167291\` întreg pe discul extern — conține `CrisisFolder` (cu `HpBiosUpdate.efi`, `HpBiosUpdate32.efi`, `HpBiosMgmt.efi`, `CryptRSA.efi` + semnăturile `.s12/.s14/.s23`) și `DEVFW`, necesare la o construcție manuală.

### ❌ De pe Linux — de ce nu merge

Toate scurtăturile care circulă au fost demontate:

- **`7z x`** scoate doar un blob `.fd` monolitic. HP-ul îl **generează** în `.bin`/`.sig`/`.s12` la runtime — nu sunt stocate în arhivă.
- **`$WINEPREFIX/drive_c/windows/temp/7z*.tmp/`** — vine dintr-un singur blog (dvdkon, iul. 2024, HP Envy x360 13-ay1222nc, sp152697), **al cărui autor l-a retractat**: *„Updating my BIOS to some newer version a year later, I could no longer extract the files this way."*
- **Exe-ul interior nu rulează sub Wine** — rapoarte consistente mai 2025 → mai 2026. Outer-ul da, inner-ul nu.
- **`innoextract` e unealta greșită** — SoftPaq-urile HP nu sunt Inno Setup, ci wrappere IExpress/7z-SFX.

**Fallback:** VM Windows (VirtualBox + Extension Pack, sau virt-manager/QEMU) cu USB passthrough. Confirmat funcțional mai 2026 pe Tiny10.

### Stick B — diagnostic (8 GB+)

Rulezi `sp171653.exe`, țintești stick-ul. **Îl redenumește singur `HP_TOOLS`** — asta e cerință HP documentată pentru *diagnostic* (nu pentru recovery, vezi [Mituri](#mituri-demontate)).

### Stick C — Ventoy

SystemRescue 13.01 + memtest86+ 8.10 + Windows 11 ISO.

⚠️ Ventoy 1.1.14+ a trecut pe lanțul UEFI CA 2023 (CA 2011 a expirat din iunie 2026). Pe un HP din 2021 care n-a primit update de `db` → prompt MOK sau refuz. **Soluție: dezactivezi Secure Boot** — dar întâi ia cheia BitLocker.

---

## 🔴 BitLocker — pasul 0

Windows-ul e inaccesibil, deci `manage-bde` nu mai e o opțiune. **Singura cale: contul Microsoft al proprietarului.**

→ **account.microsoft.com/devices/recoverykey** (sau `aka.ms/myrecoverykey`)
Notează **Key ID + cele 48 de cifre**.

Dacă a folosit cont local, cheia poate să nu existe nicăieri → datele sunt pierdute în clipa în care atingi firmware-ul. **Verifică asta înainte de orice.**

### De ce contează

Orice recovery BIOS, reset CMOS, sau dezactivare Secure Boot schimbă măsurătorile TPM → prompt BitLocker.

**Nuanță:** un flash BIOS schimbă mereu PCR 0, dar cu Secure Boot activ BitLocker se leagă de **PCR 7 + 11**, tocmai ca update-urile de firmware să nu declanșeze recovery. Promptul devine probabil doar dacă (a) profilul nu e cel implicit, sau (b) BIOS-ul modifică variabilele Secure Boot (`db`/`dbx`/`KEK`/`PK`) — ceea ce mișcă PCR 7.

Pe scurt: nu e garantat că se declanșează, dar e destul de probabil cât să nu pleci fără cheie.

### Dacă Windows-ul devine accesibil

`Get-BitLockerVolume` / `Suspend-BitLocker` **nu există pe Windows 11 Home** (modulul PowerShell BitLocker e exclus). `manage-bde.exe` **există**:

```cmd
manage-bde -status C:
manage-bde -protectors -get C:
manage-bde -protectors -disable C: -RebootCount 3
```

### Citire de pe Linux

**`cryptsetup` nativ, nu `dislocker`** (ultimul tag v0.7.3, doar commit-uri de documentație, 102 issue-uri deschise):

```bash
cryptsetup bitlkDump /dev/nvme0n1p3          # vezi protectorii
cryptsetup bitlkOpen --test-passphrase /dev/nvme0n1p3
cryptsetup bitlkOpen /dev/nvme0n1p3 win      # cele 48 de cifre
mount -o ro /dev/mapper/win /mnt/win
```

⚠️ `cryptsetup` **nu poate folosi protectori TPM** — doar parolă, recovery password de 48 cifre, `.BEK` startup key, sau volume key. De-aia cheia e obligatorie.

---

## Procedura pe teren

### 1. Primele 10 minute (totul read-only)

Încărcătorul **original** conectat. Pornești și apeși repetat `Esc`.

| Tastă | Ce face |
|---|---|
| `Esc` | Startup Menu |
| `F10` | BIOS Setup |
| `F9` | Boot device options |
| `F2` | HP PC Hardware Diagnostics |
| `F11` | Recovery |

**În `F10` verifici, în ordine:**
- E detectat SSD-ul NVMe?
- Boot order — e gol? A dispărut Windows Boot Manager?
- Secure Boot — on/off? „Reset to Setup Mode"?
- Versiunea BIOS raportată — notează

### 2. Tabel de decizie

| Ce găsești | Înseamnă | Ce faci |
|---|---|---|
| F10 OK, SSD detectat, boot order gol | recovery a resetat CMOS (ipoteza C) | repari boot order → probabil pornește |
| F10 OK, **SSD nedetectat** | NVMe mort/deconectat | nu e BIOS — deschizi și reașezi SSD-ul |
| F10 OK, totul arată bine | bootloader Windows stricat | Win 11 ISO → Startup Repair |
| **Nu intru nicăieri** | firmware pornește dar nu ia input | Win+B cu Stick A |

### 3. Diagnostic hardware (`F2`)

Storage: SMART Check → Short DST → Long DST. Memory: Fast → Extensive.
**Notează Failure ID-ul de 24 de cifre** dacă pică ceva.

Un NVMe muribund poate corupe zona de staging din ESP.

> ⚠️ HP Diagnostics **nu are test de integritate firmware**. Testul „System Board" e funcțional, nu un hash. Nu construi vizita în jurul lui.

### 4. Inspecție ESP (read-only)

Întâi dezactivează Fast Startup și fă shutdown complet — altfel kernel-ul hibernat poate suprascrie modificările la resume.

**Din Windows (Administrator):**
```cmd
mountvol S: /S
dir /a /s S:\EFI\HP S:\EFI\Hewlett-Packard
mountvol S: /D
```
⚠️ `mountvol S: /S` **persistă peste reboot** (`HKLM\SYSTEM\MountedDevices`). `/D` nu e opțional.

**Din Linux** — găsește ESP-ul după GUID, nu ghici `nvme0n1p1` (HP pune des WinRE prima):
```bash
lsblk -o NAME,SIZE,FSTYPE,PARTTYPE,PARTLABEL,PARTUUID
# PARTTYPE == c12a7328-f81f-11d2-ba4b-00a0c93ec93b
sudo mkdir -p /mnt/esp
sudo mount -o ro PARTUUID=<al-tău> /mnt/esp
ls -laR /mnt/esp/EFI
```

**Dacă găsești ceva în `New\`: copiază pe stick, NU șterge.** Numele fișierului spune ce versiune se împingea și dacă e imagine de altă platformă.

### 5. Comenzi read-only utile (Linux live)

```bash
sudo dmidecode -t 0 -t 1 -t 2    # versiune BIOS, ROM size, placă
fwupdmgr get-devices             # ESRT "System Firmware"
efibootmgr -v
mokutil --sb-state
```

Versiunea BIOS care **se schimbă între boot-uri** = dovadă directă pentru ipoteza B.

### 6. Backup

Din Linux live, pe disc extern. Două faze `ddrescue`:
```bash
ddrescue -n /dev/nvme0n1 /mnt/ext/disk.img /mnt/ext/map    # faza 1, rapidă
ddrescue -d -r3 /dev/nvme0n1 /mnt/ext/disk.img /mnt/ext/map # faza 2
```
Mapfile-ul face rularea reluabilă. **Fără cheia BitLocker, imaginea e ciphertext inutil** — ia cheia întâi.

### 7. Recovery BIOS (doar dacă F10 nu răspunde)

Laptop oprit, **încărcător conectat**, Stick A într-un port **USB-A** (preferă USB 2.0; niciodată USB-C, niciodată hub).

1. Ține `Win`+`B`
2. Apasă power 2–3 secunde
3. Eliberează power, **continuă să ții `Win`+`B`** încă ~3 secunde

Variantă: `Win`+`V` pe unele modele.

⚠️ **Stick-ul de recovery NU e bootabil** — nu apare în lista F9. Mulți cred că e stricat. Fallback: `F9` → **„Boot From EFI File"** → `Hewlett-Packard\BIOSUpdate\HpBiosUpdate.efi` (varianta 64-bit, nu `*32.efi`).

### 8. Reset CMOS — fără demontare

**Nu există baterie CMOS pe șasiul ăsta.** Bateria principală ține ceasul (confirmat: MSG-ul HP nu listează nicio baterie RTC în catalogul de piese).

Metoda documentată HP: oprit, AC conectat, ține **`Win`+`V`** apăsând power 2–3 s, eliberezi power, continui `Win`+`V` până apare ecranul CMOS Reset. Doar de pe tastatura internă.

---

## Kit fizic

**Doar dacă deschizi laptopul:**

- Șurubelniță **Phillips P1 magnetizată** (PH0 rezervă)
- Pene de plastic nemarcante + spudger de nylon
- Covoraș/tăvițe pentru șuruburi
- Brățară ESD, pensetă curbă

### Capacul de jos — 7 șuruburi, 2 tipuri

| Poziție | Șuruburi |
|---|---|
| Muchia din față/palmrest | **3× Phillips M2.0 × 5.0** |
| Muchia balamalei | **4× Phillips M2.5 × 12.0** |

Niciunul captiv, niciunul ascuns sub picioarele de cauciuc, fără adeziv. Clipsuri pe laterale.

Procedura HP: scoți cele 7 șuruburi, apoi *„insert a non-marking, non-conductive tool into the seam at the bottom of the computer and pull the tool along the seam"*.

> Nu există MSG public specific pentru 15-ec2000. Cel mai apropiat: MSG-ul Pavilion Gaming 15 pentru 15-ec0xxx/15z-ec000 (HP doc `c06446633`).

### Bateria internă

3 celule, 52.5 Wh, **PG03XL** (HP spare `L48495-005`). 4× Phillips M2.0×4.5 în top cover + conector pe placă.

Rămâne conectată după ce scoți capacul. **Deconectarea ei e primul pas al oricărei operații interne** — scoți conectorul cu spudger de nylon, apoi ții power 30–60 s ca să descarci rail-urile.

---

## 🚨 Reflashare SPI — citește înainte să cumperi ceva

| | |
|---|---|
| Chip | **GigaDevice GD25LQ128** (`GD25LQ128CSIG`/`DSIG`) sau **Winbond W25Q128JW** |
| Capacitate | 16 MB (128 Mbit) |
| **Tensiune** | **1.8 V** (1.65–2.0 V) |
| Capsulă | SOIC-8 sau **WSON8 8×6** (fără picioare) |
| EC | ITE **IT8987E** |

### De ce nu e un DIY de seară

- **Un CH341A standard scoate 3.3 V.** Pe un chip de 1.8 V: îl distruge sau îți dă un dump corupt pe care apoi îl scrii înapoi.
- **Dacă e WSON8, nicio clemă SOIC nu-l prinde** — nu are picioare. Și nu există GD25LQ128 în 150-mil: GigaDevice îl face doar VSOP8 208mil, SOP8 208mil, WSON8 6×5, WSON8 8×6. O clemă „150 mil" e SKU greșit oricum.
- **EC-ul IT8987E partajează bus-ul SPI.** In-circuit cere EC-ul ținut în reset sau placa complet depornită, altfel citirile/scrierile sunt corupte tăcut.
- **Singura reparație documentată pe un 15-ec2** (un 15-ec2523nd, Badcaps) s-a făcut prin **dezlipirea chip-ului**.
- **Imaginile HP sunt serializate.** Cu un dump străin pierzi serial/UUID/MAC/DMI. Caz real: după flash cu imagine străină, slotul DIMM2 a rămas nefuncțional.
- **SoftPaq-ul conține binare BIOS ȘI EC separate** (`088DD.bin` + `EC.088DD.bin`). Un write complet le cere pe ambele corecte.

**Recomandare: nu pune asta în geantă.** Dacă ajungi la ipoteza B, du-l la cineva cu stație de lipit și programator cu suport nativ 1.8 V (CH347, XGecu T48/T56, RT809H).

---

## Ce să NU faci

- ❌ **`flashrom -p internal`** — README-ul flashrom avertizează că pe laptopuri EC-ul partajează flash-ul: erase = brick garantat, iar chiar și un read poate supăra EC-ul (ventilator oprit, backlight mort, poweroff brusc). AMD Cezanne aplică oricum `AmdSpiRomProtect` + SMM lock.
- ❌ **Să ștergi `\EFI\HP\BIOS\Current\`** — e singura sursă locală de recuperare a unei mașini care deja se auto-repară. Mută, nu șterge, și doar din `New\`.
- ❌ **Imagini de pe vinafix / dr-bios / pkbiosfix / laboneinside** — nesemnate, serial-stripped, region-modified. Utile doar ca referință de nume de fișier.
- ❌ **BIOS de la 15-ec0000/ec1000** (`0x87B0`) — altă platformă, brick.
- ❌ **CH341A pe 3.3 V** pe chip de 1.8 V.
- ❌ **HP BIOS Configuration Utility (BCU)** — cere namespace-ul WMI `root\HP\InstrumentedBIOS`, prezent doar pe linia business. Pe Pavilion dă eroare.
- ❌ **HP Cloud Recovery** ca soluție la asta — e strict OS-image, **nu flashează firmware** și **șterge discul**.
- ❌ **WinPE-uri third-party** (SergeiStrelec etc.) — provenit neclar, risc de securitate.
- ❌ **Redenumirea `.sig` în `.s12`** — sunt scheme de semnătură diferite, nu sinonime.

---

## Mituri demontate

Lucruri care circulă pe net și **nu rezistă la verificare**:

| Mit | Realitate |
|---|---|
| „Șterge `\EFI\HP\BIOS\New\` și se rezolvă bucla" | `New\` = staging pentru un update în așteptare. **`Current\` e sursa recuperării.** Nicio dovadă că o imagine din `New\` e re-încercată automat la fiecare boot — aplicarea cere trigger explicit. |
| „Stick-ul de recovery trebuie etichetat `HP_TOOLS`" | Cerință documentată pentru **HP PC Hardware Diagnostics UEFI** (sp153817), nu pentru Win+B BIOS recovery. Confuzie între două produse. |
| „`7z x` îți dă `.bin`/`.sig`" | Îți dă un `.fd` monolitic. Split-ul îl face installer-ul la runtime. |
| „Trucul cu `wine` + `temp/7z*.tmp/`" | Sursă unică (blog 2024), **retractată de autor** un an mai târziu. |
| „`\EFI\HP\DEVFW\firmware.bin` e mecanism nou (2023+)" | Documentat din 2018–2022 pe EliteBook 1030 G3, ProBook 440 G6, EliteBook 845 G8. Distincția e **linia de produs**, nu anul. |
| „Măsoară pin 4–pin 8; sub 1 kΩ = nu merge in-circuit" | Nu există prag validat nicăieri (nici flashrom, nici Libreboot). Rail-urile sănătoase citesc zeci-sute de ohmi — testul ar condamna orice placă. |
| „F.31 e necesar pentru certificatele Secure Boot 2023" | HP publică liste de „minimum BIOS version" doar pentru linia comercială. CVA-ul F.31 nu menționează Secure Boot deloc. |
| „Dezastrul HP din aprilie 2026 cu BitLocker afectează și modelul ăsta" | A lovit EliteBook/ProBook/ZBook G9-G10 (HPSBHF03999). **HP n-a publicat niciun BIOS pentru `0x88DD/DE/DF` în tot 2026** — mașina n-avea cum să-l primească. |
| „HP staging-ul creează o intrare `Boot####` în NVRAM" | Zero dovezi primare. Staging-ul e file-based; firmware-ul scanează căi fixe la POST. |
| „`Get-BitLockerVolume` merge peste tot" | Modulul PowerShell BitLocker **nu e în Windows 11 Home**. `manage-bde.exe` da. |

---

## Necunoscute (nerezolvate remote)

- Dacă `sp167291.exe` oferă **specific** opțiunea „Create Recovery USB flash drive" — CVA-ul tace, `support.hp.com` a dat timeout la toate încercările, `h30434` returnează 403. Wizard-ul e confirmat pe alte Pavilion-uri consumer, nu pe acest SoftPaq.
- Numele exact al imaginii din SP167291. `088DD.bin` + `.sig`/`.s12` e **inferat** din BID-ul plăcii (confirmat `088DD` pentru `DAG3HJMBAF0`), nu observat direct.
- Dacă `HpBiosUpdate.efi` & co. sunt chiar în SP167291 sau trebuie luate din SoftPaq-ul de diagnostic. (Cel mai probabil în `CrisisFolder`.)
- MBR vs GPT pentru stick — ambele raportate funcționale, nicio sursă nu tranșează.
- Poziția fizică și designatorul chip-ului SPI pe `DAG3HJMBAF0`. Fără boardview/schematic accesibil (vinafix dă 403). Necunoscut și dacă e sub ecran EMI.
- Dacă firmware-ul EC stă în același chip de 16 MB sau pe unul separat.
- Dacă backup-ul „golden" al BIOS-ului e în același chip SPI — relevant direct pentru ipoteza B.
- Dacă discul e într-adevăr criptat BitLocker.

---

## Surse

**HP oficial**
- [SoftPaq sp167291 — BIOS F.31 Rev.A](https://ftp.hp.com/pub/softpaq/sp167001-167500/sp167291.html) · [CVA](https://ftp.hp.com/pub/softpaq/sp167001-167500/sp167291.cva)
- [HP Notebook PCs — Recovering the BIOS](https://support.hp.com/us-en/document/ish_3932413-2337994-16)
- [HP Notebook PCs — System BIOS Recovery has occurred](https://support.hp.com/us-en/document/ish_3913411-2337966-16)
- [HP Notebook PCs — Updating the BIOS](https://support.hp.com/us-en/document/ish_3894564-1633733-16)
- [EFI Preboot Guidelines & Win8 UEFI Secure Boot (c03654081)](https://h20628.www2.hp.com/km-ext/kmcsdirect/emr_na-c03654081-1.pdf) — sursa primară pentru `\EFI\HP\BIOS\[New|Current|Previous]`
- [HPSBHF03999 — BitLocker recovery loop, aprilie 2026](https://support.hp.com/us-en/document/ish_13058404-13058429-16)
- [HP PC Hardware Diagnostics](https://www.hp.com/go/techcenter/pcdiags)

**Tehnic**
- [flashrom — In-System Programming](https://flashrom.org/dev_guide/in_system.html)
- [iFixit — HP Pavilion 15, flashed BIOS image verification failed bootloop](https://www.ifixit.com/Answers/View/734338/HP+Pavilion+15+--+Verification+of+flashed+BIOS+image+failed+bootloop)
- [Microsoft — BitLocker recovery overview](https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/recovery-overview)
- [GNU ddrescue manual](https://www.gnu.org/software/ddrescue/manual/ddrescue_manual.html)
- [cryptsetup BITLK](https://gitlab.com/cryptsetup/cryptsetup)
