# Ghid: cum umblăm la kernel (Ubuntu 26.04, sistemul lui Gesto)

> Mașina: MSI X870E · Ryzen 7 9800X3D (PBO +200 → 5.46 GHz) · RX 7900 XTX · Ubuntu 26.04 „resolute" · kernel `7.0.0-27-generic` · **Secure Boot: ACTIV** (lockdown: integrity)
> Verificat cu cercetare multi-agent + fact-check pe surse 2025–2026. Ultima actualizare: 2026-07-02

---

## Nivel 0 — Ce are DEJA kernelul nostru (verificat pe mașină)

Majoritatea patch-urilor clasice „de gaming" sunt acum mainline:

| Feature | Stare | Ce face |
|---|---|---|
| `CONFIG_NTSYNC=m` | **activ** (`/dev/ntsync`, persistent) | sincronizare Windows-style pentru Proton (`PROTON_USE_NTSYNC=1` cu GE-Proton) |
| `CONFIG_SCHED_CLASS_EXT=y` | suportat, neatașat | schedulere CPU custom la runtime (Nivel 2 ⭐) |
| `CONFIG_HZ_1000=y` | activ | timer tick 1000 Hz |
| `CONFIG_PREEMPT_DYNAMIC=y` | activ | preempție reglabilă (`preempt=full` din cmdline pentru latență minimă — același default ca XanMod) |
| `amd_pstate=active` + prefcore | activ | driver P-state modern AMD |
| fsync/futex2 | mainline demult | motivul istoric al kernel-urilor custom, dispărut |

**Concluzie verificată (Phoronix 2026):** kernel-urile de gaming vs generic = 0–3% și uneori **negativ**. Stock-ul tunat corect captează aproape tot câștigul.

---

## Nivel 1 — Parametri de boot (GRUB) · risc minim, fără recompilare

### Persistent
```bash
sudo nano /etc/default/grub     # GRUB_CMDLINE_LINUX_DEFAULT="quiet splash <parametri>"
sudo update-grub && sudo reboot
cat /proc/cmdline               # verificare
```

### ⭐ Trucul de aur: test one-shot FĂRĂ persistență
La meniul GRUB (vizibil 5s la noi) apeși **`e`** pe intrarea Ubuntu, adaugi parametrul la finalul liniei `linux ...`, **Ctrl+X** ca să bootezi. Valabil **doar pentru acest boot** — dacă merge prost, reboot și ai sistemul curat.

### Parametri relevanți pentru acest sistem
| Parametru | Efect | Verdict |
|---|---|---|
| `preempt=full` | preempție maximă (latență) | de testat one-shot; câștig mic dar real la latență |
| `split_lock_detect=off` | fără trap-uri bus_lock (Steam le face) | marginal — opțional |
| `transparent_hugepage=always` | THP agresiv (default CachyOS) | doar dacă testul runtime iese pozitiv |
| `amdgpu.ppfeaturemask=0xffffffff` | deblochează OC GPU | **deja aplicat** ✓ |
| `mitigations=off` | fără mitigări CPU | **NU** — placebo verificat pe Zen 5, risc real |
| `nomodeset` | omoară driverul GPU | **NICIODATĂ** (vezi povestea recovery/llvmpipe) |

---

## Nivel 2 — Runtime: sysctl, sysfs, module, sched_ext · risc ~zero

### sysctl / sysfs / module (pe scurt)
```bash
sudo sysctl vm.swappiness=10                          # runtime; persistent în /etc/sysctl.d/
echo 402000000 | sudo tee /sys/bus/pci/devices/0000:03:00.0/hwmon/hwmon*/power1_cap   # sysfs (reset la reboot)
# NU folosi /sys/class/drm/cardN — numerotarea se inverseaza intre boot-uri; din 24.07.2026 card1 = iGPU
sudo modprobe ntsync                                  # module; persistent în /etc/modules-load.d/
```

### ⭐⭐ sched_ext — schimbi scheduler-ul CPU din mers (fără reboot, fără semnare)

Cea mai valoroasă formă de „umblat la kernel" pe acest sistem. Schedulere ca programe eBPF, încărcate în kernelul **stock semnat** — **zero fricțiune cu Secure Boot** (verificat: lockdown integrity nu blochează bpf pentru root).

**Instalare (verificat iulie 2026):** pachetul NU e în arhiva Ubuntu, iar GitHub releases sunt doar sursă. Calea reală e PPA-ul lui Andrea Righi (Canonical):
```bash
sudo add-apt-repository -y ppa:arighi/sched-ext
sudo apt update && sudo apt install -y scx     # scx 1.1.1: 16 schedulere în /usr/sbin
```

**Test manual (reversibil instant):**
```bash
sudo scx_lavd --performance    # scheduler-ul lui Valve/SteamOS (Igalia), orientat pe gaming
# ... joci, compari 1% lows în MangoHud ...
# Ctrl+C → revii INSTANT la EEVDF. Watchdog-ul ejectează automat un scheduler blocat.
```

**Verificare că e activ:**
```bash
cat /sys/kernel/sched_ext/state    # "enabled" = scx activ; "disabled" = EEVDF standard
cat /sys/kernel/sched_ext/root/ops # numele (ex. lavd) — există doar cât e atașat
```

**Persistent (serviciu systemd) — ⚠️ atenție la capcana verificată:**
`/etc/default/scx` vine din pachet cu `SCX_SCHEDULER=scx_cosmos` **și** `SCX_FLAGS='-m performance -s 20000'` — flag-uri valabile DOAR pentru cosmos. Dacă schimbi doar scheduler-ul pe lavd, serviciul **intră în crash-loop**. Corect, ambele:
```bash
sudo sed -i -e "s/^SCX_SCHEDULER=.*/SCX_SCHEDULER=scx_lavd/" \
            -e "s/^SCX_FLAGS=.*/SCX_FLAGS='--performance'/" /etc/default/scx
sudo systemctl enable --now scx.service
# oprire/revert: sudo systemctl stop scx.service (înapoi pe EEVDF instant)
```

**Sau doar în timpul jocului, prin gamemode** (în `~/.config/gamemode.ini`):
```ini
[custom]
start=systemctl start scx.service
end=systemctl stop scx.service
```

**Așteptări oneste (verificate):** ~0% FPS mediu pe sistem idle GPU-bound; câștig real la **frame-time consistency și 1% lows sub load de fundal** (Discord/OBS/compilare shadere). O măsurătoare 2026: varianță frametime 2.9 ms (lavd) vs 4.2 ms (baseline). ⚠️ Regresii posibile în titluri slab-threaded (StarCraft 2/Diablo 3 ~−20%, issue upstream #296) — **A/B per joc**, nu global orbește.

---

## Nivel 3 — Kernel alternativ precompilat (XanMod / Liquorix) · verificat 2026

### Realitatea Secure Boot (valabilă pentru toate)
**Niciunul nu e semnat.** Cu SB activ primești „bad shim signature" la boot. Soluții: îți faci **MOK propriu de kernel** (o dată) + **semnezi fiecare update** de kernel (vezi Nivel 4 pentru flux, automatizabil cu hook `/etc/kernel/postinst.d/`), sau dezactivezi Secure Boot (nu recomand). 

⚠️ **Capcană critică verificată:** MOK-ul DKMS existent al Ubuntu (`/var/lib/shim-signed/mok/MOK.priv`) **NU poate semna kernel-uri** — certificatul are OID „module-signing-only" (1.3.6.1.4.1.2312.16.1.2) pe care shim îl refuză pentru imagini de kernel. Trebuie un al doilea MOK simplu.

### XanMod (dacă totuși vrei să încerci)
```bash
wget -qO - https://dl.xanmod.org/archive.key | sudo gpg --dearmor -vo /etc/apt/keyrings/xanmod-archive-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/xanmod-archive-keyring.gpg] http://deb.xanmod.org $(lsb_release -sc) main" | sudo tee /etc/apt/sources.list.d/xanmod-release.list
sudo apt update && sudo apt install linux-xanmod-x64v3   # MAIN 7.0.14 | edge: 7.1.2 | lts: 6.18.37
```
- **x64v3** e maximul — nu există pachet v4 (verificat; upstream zice că v4 nu aduce nimic la kernel), deși 9800X3D e v4-capabil.
- Kernel-uri compilate cu Clang: pentru DKMS instalează `dkms libelf-dev clang lld llvm`.
- Revert: bootezi generic din GRUB → `sudo apt purge 'linux-*xanmod*' && sudo update-grub`.

### Liquorix — ⚠️ NU pentru mașina asta
```bash
# sudo add-apt-repository ppa:damentz/liquorix   # există pentru resolute, DAR:
```
**Verificat:** Liquorix folosește **ACPI CPUFreq în loc de amd_pstate** pe Ryzen — regresie reală de management al frecvenței pe 9800X3D. Phoronix (ian 2026): flat-to-slower vs stock. **Recomandare: evită pe acest sistem.**

### Mainline PPA (kernel.ubuntu.com) — inutil aici
Nesemnate, fără patch-urile Ubuntu, fără câștig de gaming 7.0→7.1. Skip.

**Câștig onest Nivel 3: 0–3%, uneori negativ, plus întreținerea semnării la fiecare update.**

---

## Nivel 4 — Compilarea propriului kernel · verificat 2026

Merită **doar ca învățare** — nu pentru FPS. Două căi:

### Calea A — „ca Ubuntu" (păstrezi config/flavour Canonical)
```bash
# activezi deb-src în /etc/apt/sources.list.d/ubuntu.sources (Types: deb deb-src)
sudo apt update && sudo apt build-dep -y linux linux-image-unsigned-$(uname -r)
sudo apt install -y fakeroot llvm libncurses-dev dwarves
apt source linux-image-unsigned-$(uname -r)
cd linux-7.0.0*/ && chmod a+x debian/scripts/* debian/scripts/misc/*
fakeroot debian/rules clean
# editezi debian.master/changelog: ABI → 999 (ex. 7.0.0-999.27)
fakeroot debian/rules editconfigs      # aici „umbli la kernel"
fakeroot debian/rules binary           # ~1.5–3h (config complet Ubuntu)
sudo dpkg -i ../linux-{headers,image-unsigned,modules}-*999*.deb
```
⚠️ **Capcana ABI 999:** build-ul tău sortează PESTE toate update-urile viitoare Canonical — GRUB va boota implicit kernelul tău îmbătrânit. Ține minte să-l rebuild-uiești sau să-l scoți.

### Calea B — kernel.org + patch-uri (BORE etc.), build mic și rapid
```bash
sudo apt install -y build-essential bc kmod cpio flex bison libncurses-dev libelf-dev libssl-dev dwarves fakeroot rsync git sbsigntool mokutil
# ⚠️ verificat: seria 7.0.y e EOL (final 7.0.14, 26 iun 2026) → pentru întreținere continuă mergi pe 7.1.y:
git clone --depth 1 -b v7.1.2 https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git && cd linux
cp /boot/config-$(uname -r) .config && make olddefconfig
scripts/config --disable SYSTEM_TRUSTED_KEYS --disable SYSTEM_REVOCATION_KEYS   # OBLIGATORIU (certurile Canonical lipsesc)
scripts/config --set-str LOCALVERSION "-gaming"
# opțional, build mic: conectează TOATE perifericele întâi, apoi:
yes '' | make localmodconfig            # ~7000 module → ~150-300; build de 5-10x mai rapid
scripts/config --enable X86_NATIVE_CPU  # -march=native, checkbox oficial din 6.16 (nu mai editezi Makefile-uri)
make menuconfig                         # verifică: amdgpu, NTSYNC, SCHED_CLASS_EXT rămân pornite
                                        # NU dezactiva: MODULE_SIG*, SECONDARY_TRUSTED_KEYRING, INTEGRITY_MACHINE_KEYRING
make -j$(nproc) bindeb-pkg              # pe 9800X3D: ~10-20 min (trimuit); defconfig pur: ~80s
sudo dpkg -i ../linux-image-*-gaming*.deb ../linux-headers-*-gaming*.deb
```
Note verificate: `-O3` = respins de Linus, geomean mai slab ca `-O2` — nu-l forța. Patch BORE: `patches/stable/linux-7.0-bore/` din firelzrd/bore-scheduler (dar Phoronix a găsit kernelul default ușor mai bun în multe cazuri — **scx_lavd fără rebuild e alternativa rațională**). Modulele build-ului tău se semnează singure cu o cheie efemeră (`make mrproper` o șterge — instalează mereu image+modules din același build); modulele DKMS merg în continuare prin MOK-ul DKMS Ubuntu dacă păstrezi keyring-urile de mai sus.

### Semnarea pentru Secure Boot (fluxul complet, verificat)
```bash
# 1) O SINGURĂ DATĂ: creezi MOK-ul de kernel (separat de cel DKMS!)
sudo mkdir -p /var/lib/shim-signed/mok && cd /var/lib/shim-signed/mok
sudo openssl req -new -x509 -newkey rsa:2048 -nodes -days 36500 \
  -subj "/CN=Gesto Kernel MOK/" -addext "extendedKeyUsage=codeSigning" \
  -keyout MOK-kernel.priv -out MOK-kernel.pem
sudo openssl x509 -in MOK-kernel.pem -outform DER -out MOK-kernel.der
sudo mokutil --import MOK-kernel.der       # setezi o parolă one-time
sudo reboot
#    → apare ecranul albastru MokManager ÎNAINTE de GRUB:
#      Enroll MOK → View key (verifici CN) → Continue → Yes → parola → reboot

# 2) LA FIECARE kernel nou/update: semnezi imaginea
sudo sbsign --key /var/lib/shim-signed/mok/MOK-kernel.priv \
            --cert /var/lib/shim-signed/mok/MOK-kernel.pem \
            --output /boot/vmlinuz-<versiune> /boot/vmlinuz-<versiune>
sudo sbverify --list /boot/vmlinuz-<versiune>    # trebuie să-ți arate CN-ul
sudo update-grub
# automatizare: hook în /etc/kernel/postinst.d/ — șablon: github.com/berglh/ubuntu-sb-kernel-signing
#   (verificat funcțional, dar neactualizat din oct 2023 — citește-l înainte)
```

### Costul real al kernelului propriu
**Tu devii echipa de securitate:** fiecare CVE/stable release = pull, rebuild (~15–30 min atenție), semnare, reboot — pentru totdeauna, fără Livepatch. Canonical îți dă toate astea gratis pe `linux-generic` până în **2031**. Pentru 0–3%... construiește unul ca să înveți, nu pentru Proton.

---

## Plasa de siguranță (orice nivel)

1. **Nu șterge NICIODATĂ kernelul generic funcțional** — rămâne în GRUB → Advanced options (avem și `7.0.0-14-generic` de rezervă).
2. Meniul GRUB e vizibil 5s — alegi alt kernel oricând.
3. Test one-shot cu `e` în GRUB înainte de persistență.
4. Boot prost → Advanced options → kernelul anterior; jurnalul e persistent (`journalctl -b -1`).
5. Root-ul e ext4 (fără ZFS) — deci kernel-urile alternative nu au probleme de module ZFS la noi.

## Verdictul pentru acest sistem

| Nivel | Efort | Câștig | Merită? |
|---|---|---|---|
| 1 — parametri GRUB | minute | mic dar real (`preempt=full`) | ✅ da |
| 2 — **scx_lavd** | minute | 1% lows sub load, reversibil instant, zero SB | ✅✅ **cel mai bun raport** |
| 3 — XanMod | ore (MOK) + întreținere | 0–3%, uneori negativ | ⚠️ doar din curiozitate |
| 3 — Liquorix | — | regresie amd_pstate pe Ryzen | ❌ nu pe mașina asta |
| 4 — kernel propriu | zile + întreținere perpetuă | ~0 pentru gaming | 🎓 doar ca să înveți |
