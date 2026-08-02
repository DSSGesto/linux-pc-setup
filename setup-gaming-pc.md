# Runbook: Setup complet PC gaming — Ubuntu 26.04 (reproducere de la zero)

> **Hardware:** MSI MPG X870E Carbon WiFi · Ryzen 7 9800X3D · Radeon RX 7900 XTX (RDNA3) · 32 GB DDR5 G.Skill 6000 CL30 (F5-6000J3038F16G) · NVMe: 990 PRO 2TB (Linux) + 980 PRO 1TB (Windows) · Monitor: Samsung Odyssey G7 LC27G7xT 1440p 240Hz (DP) + TV pe HDMI
> **OS:** Ubuntu 26.04 LTS „resolute", kernel 7.0, GNOME 50 Wayland, Secure Boot ACTIV, dual-boot Windows
> **Construit:** 2026-07-01/02. Toate deciziile de tuning verificate cu cercetare multi-agent (vezi și `ghid-kernel.md`).

---

## ⚠️ Capcane știute pe acest sistem (citește ÎNTÂI la orice problemă)

1. **„Wallpaper fără bară/dock/cursor" la boot** = GNOME a pus ecranul PRINCIPAL pe TV-ul HDMI care pare pornit dar nu afișează. **NU e o problemă software!** Fix: scoate HDMI sau Settings → Displays → monitorul DP = *Primary Display*. (Ne-a costat o zi și o analiză întreagă — cauza era banală.)
2. **NU boota niciodată în recovery mode pentru probleme grafice** — recovery adaugă `nomodeset`, care dezactivează driverul amdgpu → totul cade pe llvmpipe (software rendering), fără gaming.
3. **PC-ul pornește direct în Windows?** Windows/firmware MSI resetează uneori boot order-ul după update-uri mari. Fix rapid: `sudo efibootmgr -o 0002,0000` (Ubuntu primul) sau persistent din BIOS (Del) → Boot Option #1 = „ubuntu".
4. **lutris.net inaccesibil** (Network is unreachable doar pentru el): rută ISP → prefixele Cloudflare 188.114.96–97.x în gaură neagră. Nu e vina Lutris/PC. Workaround: hotspot telefon 5 min, VPN/WARP, sau instalare manuală a launcherelor (vezi §9).
5. **`gamemoded -t` atârnă** pe acest sistem — nu-l folosi ca verificare; verifică în joc cu `cat /sys/bus/pci/devices/0000:03:00.0/power_dpm_force_performance_level` (trebuie `high` cât rulează jocul prin gamemoderun). ⚠️ Calea era scrisă cu `card1` — greșit din 24.07.2026, `card1` e acum iGPU-ul (capcana #11).
6. **Căști/dispozitiv Bluetooth nu se conectează** (dar apar „paired") — capcană clasică de **dual-boot**: dispozitivul reține o singură cheie pentru „PC-ul MSI"; dacă l-ai împerecheat în Windows, pe Linux `bluetoothctl info <mac>` arată **`Paired: no`** + jurnalul dă `Permission denied (13)` / `Connection reset by peer (104)`. Fix: re-împerecheare (vezi §13-Bluetooth). Se repetă la fiecare schimb de OS dacă nu sincronizezi link key-ul.
7. **Discord (Vesktop) „nu vede audio" / nu partajează sunetul** — clientul e **Vesktop** (Flatpak, cu screen-share + audio pe Wayland). Când se strică audio-ul: `flatpak kill dev.vencord.Vesktop` apoi relansează-l (rămâne în tray, de-aia pare că „nu se închide"). Vesktop e alegerea corectă pe Wayland — clientul oficial Discord n-are screen-share cu sunet.
8. **CPU plafonat la 4.7 GHz (fără boost)** — profilul GNOME **„Economisire energie"** (power-profiles-daemon 0.30) DEZACTIVEAZĂ boost-ul CPU pe desktop. Semnal înșelător: `lscpu`/`cpuinfo_max_freq` arată 4700 MHz și boost-ul global (`/sys/devices/system/cpu/cpufreq/boost`) e tot 1 — doar cel per-policy (`cpu*/cpufreq/boost`) e 0. **Verifică `powerprofilesctl get` ÎNAINTE să suspectezi BIOS/kernel**; fix: `powerprofilesctl set balanced`. (Descoperit 22.07.2026 — rula pe power-saver fără să știm, −10% single-core.)
9. **Erori `amdgpu ... core_link_write_dpcd` / `enabling link failed` în jurnal** = zgomot benign de la G7: monitorul intră în deep sleep pe DP la blank, iar la trezire nu răspunde la primele negocieri de link; se renegociază singur cu succes. NU diagnostica. Bonus: dacă rămâi cu **ecran negru dar sistemul pare viu** (cablu DP mișcat, monitor în update etc.) — Ctrl+Alt+F3, login, `systemctl reboot`; sau Alt+SysRq → R E I S U B. NU butonul.
10. **Joc nativ cu flicker negru / fps mic** = randează pe **iGPU-ul lui 9800X3D**, nu pe 7900 XTX. Sistemul are DOUĂ plăci amdgpu, iar Mesa alege singur — greșit. Verificare în 2 secunde: `grep drm-pdev /proc/$(pgrep -f nume-joc)/fdinfo/* | sort -u` → dacă apare `0000:7b:00.0` e iGPU-ul (corect: `0000:03:00.0`). Fix: `DRI_PRIME=pci-0000_03_00_0`. Vezi §6.5. (Descoperit 24.07.2026 pe Augustus — flicker la drag cu click-dreapta.)
11. **`/sys/class/drm/cardN` NU e stabil** — numerotarea se poate inversa între boot-uri/kernele. Pe 24.07.2026 `card0`=7900 XTX și `card1`=iGPU, adică **invers** față de cum era la scrierea inițială a acestui document. Folosește ÎNTOTDEAUNA calea prin adresă PCI: `/sys/bus/pci/devices/0000:03:00.0/`. Comenzile cu `cardN` hardcodat ori eșuează în tăcere, ori îți raportează iGPU-ul.

---

## 1. Stack-ul de bază (APT) — o singură comandă sudo

```bash
sudo dpkg --add-architecture i386
sudo add-apt-repository -y universe && sudo add-apt-repository -y multiverse
sudo apt update
# licența Steam fără prompt interactiv:
echo steam steam/question select "I AGREE" | sudo debconf-set-selections
sudo apt install -y \
  mesa-vulkan-drivers mesa-vulkan-drivers:i386 libgl1-mesa-dri:i386 \
  libvulkan1 libvulkan1:i386 vulkan-tools mesa-utils \
  steam-installer \
  mangohud mangohud:i386 gamescope gamemode corectrl flatpak
sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
```

**Grupuri (efect după reboot/re-login):**
```bash
sudo usermod -aG video,render,gamemode gesto
```

## 2. Launchere & aplicații (Flatpak --user, fără sudo)

```bash
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub \
  com.heroicgameslauncher.hgl \
  net.lutris.Lutris \
  org.libretro.RetroArch \
  dev.vencord.Vesktop
# ⚠️ MangoHud în sandbox = extensie VulkanLayer, cu BRANCH-ul fixat pe runtime-ul launcher-ului!
# Heroic rulează pe org.freedesktop.Platform//25.08 → trebuie exact branch 25.08:
flatpak install --user -y flathub org.freedesktop.Platform.VulkanLayer.MangoHud//25.08
```
- **Heroic** = Epic + GOG + Amazon. **Lutris** = restul (EA/Ubisoft/Rockstar, vezi §9). **Vesktop** = Discord cu screen-share + sunet pe Wayland (clientul oficial nu le are).
- ⚠️ **Capcană MangoHud în Flatpak:** dacă instalezi `...VulkanLayer.MangoHud` fără branch, poate lua alt branch → Heroic dă *„`mangohud` executable could not be found on $PATH ... runtime 25.08"*. Fixul: instalează branch-ul care se potrivește cu runtime-ul launcher-ului (verifică cu `flatpak info com.heroicgameslauncher.hgl | grep Runtime`), apoi **repornește complet Heroic** (`flatpak kill com.heroicgameslauncher.hgl` — stă și în tray). Verificare: `flatpak run --command=sh com.heroicgameslauncher.hgl -c 'ls /usr/lib/extensions/vulkan/MangoHud/bin/mangohud'`.

## 3. Boot & UEFI

```bash
# Ubuntu primul în boot order (0002=ubuntu/shim, 0000=Windows — verifică cu efibootmgr -v):
sudo efibootmgr -o 0002,0000
# Meniu GRUB vizibil 5s (dual-boot + plasă de siguranță kernel):
sudo sed -i -e 's/^GRUB_TIMEOUT_STYLE=.*/GRUB_TIMEOUT_STYLE=menu/' -e 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=5/' /etc/default/grub
sudo update-grub
```

## 4. BIOS (MSI, tasta Del) — setări aplicate

| Setare | Valoare | De ce |
|---|---|---|
| **EXPO Profile I** | ON (RAM la 6000 MT/s) | era deja activ; verifică cu `sudo dmidecode -t 17 \| grep Configured` |
| **PBO → Advanced → Boost Clock Override** | **+200 MHz** | 5.27 → 5.46 GHz max (verificat) |
| Curve Optimizer (opțional) | all-core −15…−25 | testează stabilitatea cu y-cruncher (build Linux); la crash-uri random suspectează CO întâi |
| ⚠️ „X3D Gaming Mode" | **NU activa** | dezactivează SMT |
| Secure Boot | ON (păstrat) | vezi ghid-kernel.md pentru implicații |

### Versiune BIOS: 1.AA3 (26.06.2026, AGESA PI-1.3.0.x) ✅ actualizat 22.07.2026
Venit de pe 1.A21 (dec 2024). De ce a meritat: fix microcod **RDSEED pe Zen 5** (dispare `RDSEED32 is broken` din dmesg), patch TPM **CVE-2025-2884**, memory training refăcut. Procedura: zip-ul de pe pagina MSI (MPG X870E CARBON WIFI → Support) → dezarhivat pe stick **FAT32** → BIOS (Del) → **M-Flash**. ⚠️ Flash-ul RESETEAZĂ TOT — reactivează după: **EXPO** + **PBO +200** (tabelul de mai sus). Verificare: `cat /sys/class/dmi/id/bios_version` și `sudo dmidecode -t 17 | grep Configured` (6000 MT/s).

## 5. Monitor & VRR (Samsung Odyssey G7 27" — LC27G75TQSUXEN)

### Firmware monitor: 1016.1 (ultimul lansat, feb 2023) ✅ instalat 22.07.2026
Venit de pe 1010.3. Aduce: **flicker VRR rezolvat nativ** (nu mai trebuie cârja „VRR Control"), mai puțin shimmer FRC în HDR, negociere DP mai robustă la trezirea din sleep (capcana #9). Update prin USB: `M-TG700CCAA-1016.1.zip` de pe pagina Samsung a modelului → fișierul `.bin` dezarhivat în **rădăcina** unui stick FAT32 (numele rămâne EXACT cum e, cu `[9222]`) → portul USB **SERVICE** al monitorului → Menu → Support → **Software Update**. Verificare: Support → Information = `M-TG700CCAA-1016.1`. Monitorul flash-uiește independent de PC (poate chiar rula); nu-l opri în timpul procesului.

### OSD — setări finale (pe firmware 1016.1)
| Setare | Valoare | De ce |
|---|---|---|
| **FreeSync Premium Pro** (Game) | **On** | VRR-ul propriu-zis (dacă lipsește: System → DisplayPort Ver = 1.4) |
| **VRR Control** (System) | **Off** | cârja anti-flicker din firmware-urile vechi: amortiza tranzițiile de refresh → **micro-stutter**, pacing-ul 1:1 sabotat. Inutilă pe 1016.1 |
| Response Time / Low Input Lag | gri (blocate) | **NORMAL cu FreeSync activ** — overdrive-ul calibrat pt. VRR și calea low-lag se aplică automat, permanent. Nu pierzi nimic, nu opri FreeSync pentru ele |
| Picture Mode | Custom | baza corectă; evită Dynamic/FPS/RTS (umflă contrast/gamma) |
| Gamma | Mode1 | măsurat corect pe seria G75T |
| Color Tone | Normal | opțional RGB 50/50/48 dacă albul pare rece (variază per exemplar) |
| Sharpness | 56 (default) | orice creștere = ringing la 1:1 pixel mapping |
| Local Dimming | Off în SDR | edge-lit cu zone puține → fluctuații de luminozitate; în HDR se activează singur |
| Black Equalizer | 13 (default) | urcă doar pt. competitive (spală imaginea) |
| Eye Saver / Eco Saving | Off | tentă galbenă / luminozitate „inteligentă" — nu pe un monitor reglat |

### GNOME & fps
1. Settings → Displays → **Variable Refresh Rate = On** (GNOME 50, nu mai e experimental). Verificat activ: mutter raportează `2560x1440@240` cu `refresh-rate-mode: variable`.
2. Monitorul DP = **Primary Display** (capcana #1!).
3. Cap fps **235** — DEFAULT în MangoHud din 23.07.2026 (`fps_limit=235,0`, comutare cu `Shift_L+F1`). Rămâi permanent în fereastra VRR; lipit de plafonul de 240, comportamentul redevine vsync-like.
4. Flicker de luminozitate în meniuri/loading screens = semnătura VA + VRR. Pe 1016.1 nu mai apare; dacă totuși revine într-un titlu anume, fallback: VRR Control → On doar acolo.

## 6. Tuning OS aplicat (tot reversibil)

### ntsync (sincronizare Proton, kernel 7.0 îl are ca modul)
```bash
sudo modprobe ntsync
echo 'KERNEL=="ntsync", MODE="0644"' | sudo tee /etc/udev/rules.d/70-ntsync.rules
echo ntsync | sudo tee /etc/modules-load.d/ntsync.conf
sudo udevadm control --reload-rules
# folosire: PROTON_USE_NTSYNC=1 în launch options, DOAR cu GE-Proton
```

### ~/.config/gamemode.ini
```ini
[general]
renice=10

[gpu]
apply_gpu_optimisations=accept-responsibility
gpu_device=1
amd_performance_level=high

[cpu]
park_cores=no
```
(funcționează doar dacă userul e în grupul `gamemode` — vezi §1)

### ~/.config/MangoHud/MangoHud.conf (conținut complet)
```ini
# MangoHud global — 9800X3D + RX 7900 XTX
# Toggle overlay: Shift_R + F12
legacy_layout=false
gpu_stats
gpu_temp
gpu_core_clock
gpu_mem_clock
gpu_power
gpu_load_change
gpu_load_value=60,90
gpu_load_color=39FF14,FFAA00,FF3838
gpu_name
vram
cpu_stats
cpu_temp
cpu_power
cpu_load_change
cpu_mhz
core_load
ram
fps
fps_metrics=avg,0.01,0.001
frametime=1
frame_timing=1
throttling_status
vulkan_driver
resolution
gamemode
vsync
show_fps_limit
media_player
position=top-left
font_size=20
background_alpha=0.35
round_corners=6
toggle_hud=Shift_R+F12
toggle_fps_limit=Shift_L+F1
# 235 = sub plafonul VRR de 240Hz (VRR functional din 23.07.2026 — firmware G7 1016.1); 0 = necapat; cicleaza cu Shift_L+F1
fps_limit=235,0
```

⚠️ Config-ul global NU e văzut de Flatpak-uri (sandbox cu `$XDG_CONFIG_HOME` propriu). După ORICE modificare, propagă-l:
```bash
for d in ~/.var/app/com.heroicgameslauncher.hgl/config/MangoHud \
         ~/.var/app/net.lutris.Lutris/config/MangoHud \
         ~/.var/app/com.usebottles.bottles/config/MangoHud; do
  mkdir -p "$d" && cp ~/.config/MangoHud/MangoHud.conf "$d/"
done
```

### GPU power cap 339→402 W (runtime — se pierde la reboot!)
```bash
echo 402000000 | sudo tee /sys/bus/pci/devices/0000:03:00.0/hwmon/hwmon*/power1_cap
```
⚠️ Comanda era scrisă cu `/sys/class/drm/card1/...` — pe 24.07.2026 `card1` e **iGPU-ul**, care nici măcar n-are `power1_cap`, deci comanda eșua în tăcere (capcana #11).

⚠️ **Verificat 24.07.2026: cap-ul era la 339 W (default), nu 402 W** — deși CoreCtrl rula (`corectrl --minimize-systray`, PID activ). Profilul CoreCtrl **nu aplică** power cap-ul. De verificat la fiecare boot până se lămurește; `power1_cap_max` confirmă că 402000000 e plafonul acceptat de placă.

**Persistență:** profil în CoreCtrl (cu pornire automată) — acolo faci și **undervolt −40 mV** (pas cu pas, −10 mV o dată, 30+ min test în joc; oprește-te la ultima valoare stabilă).

### Launch options Steam (per joc)
```
mangohud gamemoderun %command%
```
ARC Raiders: lasă **Proton Hotfix** (defaultul) — tranziția EAC→Denuvo AC din iunie 2026 e reparată doar acolo. Nimic altceva în launch options (fără gamescope, fără RADV_PERFTEST).

## 6.5 ⭐ IMPORTANT — Jocuri native care randează pe iGPU în loc de 7900 XTX

**Simptom:** flicker negru urât la mișcarea camerei / fps mult sub așteptări, într-un joc **nativ Linux** (OpenGL sau Vulkan). Jocurile prin Proton/Steam nu sunt afectate — Steam forțează deja placa corectă.

**Cauza:** 9800X3D are iGPU integrat (Granite Ridge), deci sistemul expune **două** plăci amdgpu. Monitorul e pe cea dedicată, dar Mesa alege singur device-ul de randare și nimerește iGPU-ul. Rezultatul: fiecare cadru e randat în RAM de sistem de către iGPU, apoi copiat peste PCIe către 7900 XTX ca să ajungă pe ecran. Când se schimbă tot ecranul deodată (panning pe hartă, rotire de cameră), copia se sufocă → cadre incomplete → **flicker negru**. VRR amplifică efectul, dar nu el e cauza.

| | adresă PCI | `/dev/dri/` | rol |
|---|---|---|---|
| **RX 7900 XTX** (Navi 31) | `0000:03:00.0` | `renderD128` | monitorul G7 e aici (`DP-2`) |
| iGPU Granite Ridge | `0000:7b:00.0` | `renderD129` | niciun ecran conectat |

### Diagnosticare — pe ce placă randează un proces
```bash
# sursa de adevar: kernelul insusi, nu ghicit
grep drm-pdev /proc/$(pgrep -f augustus)/fdinfo/* 2>/dev/null | sort -u
# 0000:03:00.0 = CORECT (dGPU)   |   0000:7b:00.0 = GRESIT (iGPU)

# confirmare ca lucreaza efectiv, nu doar a deschis nodul:
grep -E "drm-engine-gfx|drm-memory-gtt" /proc/$(pgrep -f augustus)/fdinfo/* | sort -u
# drm-engine-gfx care creste = chiar randeaza acolo
```
⚠️ **NU te lua după `gpu_busy_percent`** — placa dedicată apare ocupată oricum, fiindcă ea face compositing la 240 Hz plus copia de la iGPU. Arată „normal" chiar când jocul e pe placa greșită.

### Fix
```bash
DRI_PRIME=pci-0000_03_00_0 ./joc
```
Preferă forma cu **adresă PCI**, nu `DRI_PRIME=1`: indexul depinde de ordinea de enumerare și se poate inversa (vezi capcana #11). Verificare a selectorului:
```bash
DRI_PRIME=pci-0000_03_00_0 glxinfo -B | grep "OpenGL renderer"
# AMD Radeon RX 7900 XTX (radeonsi, navi31, ACO, ...)
```
Fără variabilă, `glxinfo -B` pe acest sistem cade pe **llvmpipe** — încă un semn că selecția automată e ruptă aici.

**Persistent, per joc:** pune variabila în `.desktop`-ul jocului (`Exec=env DRI_PRIME=pci-0000_03_00_0 ...`) sau într-un wrapper. **NU o pune global** în `/etc/environment` — ar forța dGPU-ul și pentru aplicații banale de desktop, ținând placa trează degeaba.

### Caz confirmat: Augustus (Caesar III open-source), 24.07.2026
Build din surse în `~/Games/augustus-git/build/`, GNOME 50 Wayland, SDL2 2.32.10. Flicker negru sever la drag cu **click-dreapta** pe hartă (nu middle-click — Augustus folosește click-dreapta pentru mutarea camerei, `ui_disable_map_drag=0`). `fdinfo` arăta `0000:7b:00.0` cu 248 s de `drm-engine-gfx` acumulate și 174 MB în GTT. Cu `DRI_PRIME=pci-0000_03_00_0` — rezolvat.

Agravant secundar în cazul ăsta: pornit direct din `build/`, deci **fără MangoHud**, deci fără `fps_limit=235` → frametime-uri haotice pe panou VA cu VRR (vezi §5). Pentru jocuri lansate din terminal, nu uita `mangohud` în față.

## 7. Ce NU facem (verificat placebo/dăunător pe acest sistem)

- `mitigations=off` — Zen 5 e „Not affected" la aproape tot; câștig nemăsurabil, risc real
- `RADV_PERFTEST=...` — defaults în Mesa 26; folclor din 2022
- SMT off / „X3D Gaming Mode" — placebo sau negativ pe single-CCD
- swappiness/zram tuning — swap folosit 0B cu 30 GB RAM
- gamescope ca wrapper pe GNOME 50 — adaugă latență; mutter are direct scanout
- PPA kisak-mesa — aceeași versiune ca distro acum
- Liquorix kernel — regresie pe Ryzen (ACPI CPUFreq în loc de amd_pstate)
- HDR la competitiv pe G7 — edge-lit VA, net negativ

## 8. Kernel — vezi documentul dedicat

**`~/Projects/LinuxPC/ghid-kernel.md`** — 4 niveluri (parametri GRUB, sched_ext/scx_lavd, XanMod+MOK, compilare proprie), cu fluxul complet Secure Boot. TL;DR: scx_lavd din `ppa:arighi/sched-ext` e singurul care merită; restul e 0–3%.

## 9. Launchere publisher (EA / Ubisoft / Rockstar) — prin Lutris

**Starea verificată (iulie 2026):**
- **Rockstar Launcher**: merge prin scriptul Lutris (instalează build vechi 1.0.36.344 care se auto-updatează; installerul oficial curent NU merge direct în Wine). Quirks: nu te loga în timpul instalării; un crash după primul login e normal — repornește; fără gamescope.
- **GTA V/RDR2 single-player**: merg foarte bine (ProtonDB Gold). **GTA Online: BLOCAT de BattlEye** (Rockstar refuză flag-ul de Linux din 2024; doar sesiuni invite-only printr-un workaround fragil). **Red Dead Online: MERGE** (fără anti-cheat kernel).
- **Ubisoft Connect / EA App**: instalabile prin scripturile Lutris; titlurile EA cu anti-cheat Javelin (FC, Battlefield nou) NU merg pe Linux; Apex a interzis Linux în 2024.
- ⚠️ Dacă lutris.net e inaccesibil (capcana #4): descarcă installerele oficiale ale launcherelor direct de la EA/Ubisoft/Rockstar și instalează-le în Lutris cu **+ → Install a Windows game from an executable** (Wine-ul e inclus în Flatpak).

## 9.5 ⭐ IMPORTANT — Launcher/joc Windows MINUSCUL pe scaling fracționar (Wine DPI)

**Simptom:** rulezi un joc/launcher Windows prin Proton (ex. REDprelauncher-ul de la Cyberpunk) și fereastra apare **foarte mică**, pentru că desktopul e la **125%** (sau alt scaling fracționar). **Cauza:** aplicația Windows nu știe de scaling — Wine e implicit la 96 DPI (100%), deci se randează 1:1. Jocul în sine NU e afectat (are propriile setări de rezoluție), doar ferestrele desenate de Wine.

**Fix: setezi DPI-ul Wine în prefixul jocului.** Valoarea = `scaling% × 0.96`, dar simplu:
| Scaling desktop | LogPixels (DPI) |
|---|---|
| 100% | 96 |
| **125%** | **120** |
| **133%** | **128** |
| 150% | 144 |
| 175% | 168 |
| 200% | 192 |

### Cum îl modifici MANUAL (pași)

**Prefix-ul jocului** (Heroic GOG): `~/Games/Heroic/Prefixes/<Nume Joc>/pfx`
**Wine-ul folosit** (GE-Proton): `~/.steam/debian-installation/compatibilitytools.d/GE-Proton11-1/files/bin/wine`
*(dacă ai altă versiune GE-Proton, schimbă numele; verifică în Heroic → game Settings → Wine version)*

**IMPORTANT: închide jocul complet întâi** (altfel wineserver suprascrie modificarea la ieșire). Verifică: `ps -eo comm | grep -iE "Cyberpunk|REDpre"` — trebuie gol.

**Metoda A — o singură comandă (recomandat, format garantat corect):**
```bash
PFX="$HOME/Games/Heroic/Prefixes/Cyberpunk 2077/pfx"
WINE="$HOME/.steam/debian-installation/compatibilitytools.d/GE-Proton11-1/files/bin/wine"
# 120 = 125%. Schimbă doar cifra pentru alt scaling (vezi tabelul).
WINEPREFIX="$PFX" "$WINE" reg add "HKCU\\Control Panel\\Desktop" /v LogPixels /t REG_DWORD /d 120 /f
# verificare:
WINEPREFIX="$PFX" "$WINE" reg query "HKCU\\Control Panel\\Desktop" /v LogPixels   # trebuie 0x78 (=120)
```

**Metoda B — prin interfața grafică winecfg** (dacă preferi click-uri):
```bash
WINEPREFIX="$HOME/Games/Heroic/Prefixes/Cyberpunk 2077/pfx" \
  "$HOME/.steam/debian-installation/compatibilitytools.d/GE-Proton11-1/files/bin/wine" winecfg
```
→ tab **Graphics** → slider-ul **"Screen resolution: X dots per inch"** → trage la **120** → Apply.

**Aplicare:** repornește jocul din Heroic — launcher-ul apare la dimensiune normală. Se face **per prefix** (fiecare joc cu launcher mic are nevoie de fix separat).

**Revert:** aceeași comandă cu `/d 96` (înapoi la 100%).

### Prefixe Lutris (umu/GE-Proton) — la fel, dar altă cale

Launcherele instalate prin **Lutris** (Ubisoft Connect, EA app, GOG Galaxy…) au prefixul în `~/Games/<nume>` (ex. `~/Games/ubisoft-connect`), iar Wine-ul e livrat de **umu/GE-Proton** (ex. GE-Proton11-3), nu de Heroic. Fix-ul e identic — Metoda A merge cu orice `wine` din prefix; sau editezi direct `~/Games/<nume>/user.reg`.

⚠️ **Când editezi `user.reg` de mână**, sunt **DOUĂ** chei `LogPixels` (winecfg le scrie pe ambele — pune-le identic):
- `[Control Panel\\Desktop]` → asta o citește Wine pentru DPI
- `[Software\\Wine\\Fonts]` → aceeași valoare, pentru consistență

**Fiecare launcher nou = prefix nou = pornește iar la 96 DPI** → repeți fix-ul (sau winecfg → Graphics → DPI). NU e o setare globală.

> Cazuri confirmate pe acest sistem: Cyberpunk (Heroic) → **120** @125% (2026-07-02); Ubisoft Connect (Lutris) → **128** @133% (2026-08-01). Dacă tot nu e perfect (elemente cu dimensiuni fixe în launcher), urcă o treaptă (ex. 144).

## 9.6 GOG (Heroic) — „not logged in" / recompense în joc (comet)

**Simptom:** un joc GOG cu integrare GOG Galaxy (ex. **Cyberpunk 2077 → My Rewards**) zice „nu ești logat în GOG", deși în Heroic ești logat.

**Cauza:** jocurile cu features Galaxy (achievements, cloud, rewards) se așteaptă la un serviciu Galaxy care rulează. Heroic îl emulează prin **comet** (bundled cu Heroic, ascultă pe **portul 9977**). Comet pornește **DOAR când Heroic lansează jocul prin butonul Play, în mod ONLINE** — dacă lansezi în „offline mode" sau printr-un shortcut/altfel, comet nu se atașează → „not logged in".

**Fix:**
1. Asigură-te că în Heroic ești logat la GOG (Settings → Accounts) și **NU** e bifat *„Launch in offline mode"* la joc.
2. Pornește jocul din **butonul Play** al Heroic (nu din shortcut/desktop).
3. Verifică că comet chiar rulează cât joci:
```bash
ss -tlnp | grep 9977        # comet ascultă = OK
tail -f ~/.var/app/com.heroicgameslauncher.hgl/.local/state/Heroic/logs/runners/comet.log
# în log trebuie: "Client identified" + "Uploaded achievements" = jocul e conectat la GOG
```
- Global setting relevant: `disableGOGPresence` trebuie `false` (în `~/.var/app/com.heroicgameslauncher.hgl/config/heroic/config.json`).
- comet sincronizează achievements + cloud saves; „My Rewards" din Cyberpunk apare logat doar cu comet activ.

## 9.7 Ubisoft Connect — prin Bottles (alternativă la Lutris)

Heroic NU suportă Ubisoft. Dacă Lutris/lutris.net e inaccesibil (vezi capcana #4), calea curată e **Bottles**:
```bash
flatpak install --user -y flathub com.usebottles.bottles
# installerul oficial (serverele Ubisoft SUNT accesibile chiar cand lutris.net nu e):
curl -L -o ~/Downloads/UbisoftConnectInstaller.exe \
  https://static3.cdn.ubi.com/orbit/launcher_installer/UbisoftConnectInstaller.exe
```
În Bottles: **+ bottle nou** (mediu *Gaming*) → în bottle **Run Executable** → alege `UbisoftConnectInstaller.exe` → instalează → login → jocuri. MangoHud/GameMode se bifează în setările bottle-ului. ⚠️ Titlurile Ubisoft cu anti-cheat online pot fi blocate pe Linux — verifică pe areweanticheatyet.com.

## 10. Checklist de verificare post-setup

```bash
vulkaninfo --summary | grep deviceName   # AMD Radeon RX 7900 XTX (RADV NAVI31) — NU llvmpipe!
cat /proc/cmdline                        # quiet splash — FĂRĂ recovery/nomodeset
efibootmgr | grep BootOrder              # 0002,0000 (Ubuntu primul)
id | grep -o -e video -e render -e gamemode   # toate trei
ls /dev/ntsync                           # există, mod 0644
awk '{printf "%.2f GHz\n", $1/1000000}' /sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq  # ~5.46 = PBO activ
sudo dmidecode -t 17 | grep Configured   # 6000 MT/s = EXPO activ
cat /sys/bus/pci/devices/0000:03:00.0/hwmon/hwmon*/power1_cap   # 402000000 după re-aplicare (24.07.2026: era 339000000!)
grep drm-pdev /proc/$(pgrep -f nume-joc)/fdinfo/* | sort -u     # 0000:03:00.0 = dGPU; 7b:00.0 = iGPU, vezi §6.5
```
În joc: MangoHud vizibil (`Shift_R+F12`), rândul `gamemode` prezent, 1%/0.1% lows afișate.

## 11. Mentenanță & diagnosticare (metodele folosite, reproductibile)

### Update-uri — ce înseamnă „drivere" pe acest sistem
```bash
sudo apt update && apt list --upgradable   # TOT stack-ul grafic (kernel/amdgpu/Mesa/Vulkan) vine pe aici
fwupdmgr refresh && fwupdmgr get-updates   # firmware: SSD-uri, periferice (LVFS)
```
- **NU există „driver AMD" separat de instalat** — amdgpu e în kernel, Mesa vine din repo. Nu instala amdgpu-pro.
- **BIOS-ul MSI nu e pe LVFS** — doar manual de pe site-ul MSI, prin M-Flash. Actualizează doar cu motiv concret.
- **Firmware NVMe**: driverul e `nvme` din kernel (nimic de instalat). Firmware-ul se vede cu `cat /sys/class/nvme/nvme*/firmware_rev`. Stare la 2026-07: 990 PRO = `8B2QJXD7` (ultimul), 980 PRO = `5B2QGXA7` (ultimul, include fix-ul bug-ului de degradare), 970 EVO Plus = `2B2QEXM7` (există 4B2QEXM7 dar e pe whitelist de serial — unitatea noastră nu e eligibilă; verificare definitivă doar din Samsung Magician în Windows). **Nu forța ISO-uri de firmware pe discuri care nu-s în whitelist.**

### Bilanț de sănătate hardware
```bash
sudo bash ~/Projects/scripts/health-check.sh
```
Scriptul (instalează singur smartmontools/nvme-cli/lm-sensors) raportează: uzura NVMe (percentage_used, media_errors), SMART pe SATA/HDD (sectoare realocate/pending), temperaturi CPU/GPU/VRAM, și **erori MCE din jurnal**. Interpretare:
- `percentage_used` sub ~80% = disc OK; `media_errors` trebuie 0; la HDD: `Reallocated`+`Pending` trebuie 0
- **VRAM GPU la ~74°C în idle e NORMAL** pe RDNA3 cu monitor la 240 Hz (mclk stă la maxim); îngrijorător doar >100-105°C sub load
- **După orice schimbare PBO/Curve Optimizer**: `journalctl -k | grep -i mce` — trebuie să apară DOAR „In-kernel MCE decoding enabled". Orice „Hardware Error"/MCE real = offset CO prea agresiv.
- Valori de referință sănătoase (2026-07): toate discurile PASSED, 0 erori peste tot, uzură 0-9%.

### „Internetul merge încet" — ordinea de diagnosticare (ne-a prins de 2 ori)
```bash
# 1. Cineva descarcă? (Steam/Heroic/gogdl saturează linia și umflă latența)
R1=$(cat /sys/class/net/enp10s0/statistics/rx_bytes); sleep 3; R2=$(cat /sys/class/net/enp10s0/statistics/rx_bytes); echo "$(( (R2-R1)/3/1024/1024 )) MB/s download activ"
ss -tnp state established | grep -oE 'users:\(\("[^"]+"' | sort | uniq -c | sort -rn | head   # cine anume
# 2. Linkul a negociat corect? (cablu prost = 100Mbps)
cat /sys/class/net/enp10s0/speed    # trebuie 1000+ (placa are 5GbE RTL8126; routerul actual e gigabit)
# 3. Latența de bază
ping -c3 192.168.0.1 && ping -c3 1.1.1.1   # gateway ~0.5ms idle; crescut = ceva descarcă (bufferbloat)
# 4. E doar UN site mort? (vezi capcana #4 — gaura neagră Cloudflare 188.114.96-97.x)
curl -4 -s -o /dev/null -w "%{http_code}\n" https://www.google.com   # daca Google merge si site-ul X nu → ruta ISP, nu PC-ul
```

## 12. Video Playback — decodare hardware (VA-API) + interpolare (SVP)

Trei lucruri diferite; nu le confunda:

### A. Decodare hardware VA-API — face TOTUL fluid (browser, playere), inclusiv 4K60
Fără VA-API, video-ul se decodează pe CPU → 4K60 se sacadează. Cu VA-API, GPU-ul (RX 7900 XTX) decodează → fluid peste tot: **Firefox/YouTube, VLC, mpv**. Asta a făcut YouTube-ul 4K60 „super fluid" (NU interpolare).
```bash
# instalat pentru asta:
sudo apt install -y mesa-va-drivers libva2 libva-drm2 libva-x11-2 libva-wayland2
# verificare (optional): sudo apt install vainfo && vainfo   # trebuie sa listeze "VAProfileH264...", "VAProfileHEVC...", "AV1"
# driverul AMD: /usr/lib/x86_64-linux-gnu/dri/radeonsi_drv_video.so
```
- **Firefox**: dacă vreun clip tot se sacadează, în `about:config` verifică `media.ffmpeg.vaapi.enabled = true` (de obicei deja on). În `about:support` caută secțiunea de decodare hardware.
- ⚠️ Notă: `libva-wayland2` lipsea și **bloca și mpv-ul SVP** (eroare `libva-wayland.so.2`) — deci VA-API e necesar și pentru SVP.

### B. SVP (SmoothVideo Project) — efect „TV" (motion interpolation) pe FIȘIERE LOCALE
Instalat în `~/SVP4/` (de pe svp-team.com, installer grafic Qt). **Aduce în pachet tot ce e greu**: mpv propriu + VapourSynth + svpflow + **RIFE** (interpolare AI) — pe Ubuntu 26.04 VapourSynth NU e în repo, deci bundle-ul SVP e salvarea.

**Dependințe de sistem (instalate):**
```bash
sudo apt install -y mediainfo mesa-opencl-icd clinfo   # mediainfo + OpenCL (rusticl) pt accelerare GPU
# rusticl expune GPU-ul DOAR cu variabila asta — facuta persistenta:
echo 'RUSTICL_ENABLE=radeonsi' > ~/.config/environment.d/90-rusticl.conf   # activ dupa relogin
clinfo -l   # trebuie sa apara "AMD Radeon RX 7900 XTX (radeonsi...)"
```

**Cum se folosește:**
1. Pornește **SVP Manager** (stă în system tray): `RUSTICL_ENABLE=radeonsi ~/SVP4/SVPManager &`
2. Redă fișierul prin **mpv-ul SVP**: `RUSTICL_ENABLE=radeonsi ~/SVP4/mpv/mpv "film.mkv"`
   - SVP Manager detectează automat mpv-ul (prin `/tmp/mpvsocket`) și **injectează interpolarea**.
3. Verificare că merge — în `~/.local/share/SVP4/logs/active.log` apare: `Playback: playing at 59.94 [23.976 *5/2]` = interpolare 24→60fps activă.
4. **Control** din iconița tray: profil (are un profil `/animation` auto-detectat, mai bland pe desene), target fps, „frames interpolation mode".

**„Dublu-click și gata" (configurat):**
- Autostart SVPManager: `~/.config/autostart/svp-manager4.desktop` (Exec cu `env RUSTICL_ENABLE=radeonsi`).
- mpv-ul SVP ca player video default: `~/.local/share/applications/svp-mpv.desktop` + `xdg-mime default svp-mpv.desktop video/mp4 video/x-matroska ...`.
- Rezultat: dublu-click pe orice video → mpv-ul SVP → interpolat (SVPManager rulează din autostart). Revert la VLC: `xdg-mime default vlc_vlc.desktop video/mp4 ...`.

**Plex / Jellyfin (interpolare pe conținut din server):**
- Interpolarea e **client-side** (rulează unde se redă, cu GPU/CPU-ul acelei mașini). NU poți face serverul Plex să interpoleze pentru toate device-urile (telefon/TV/Chromecast) — imposibil.
- **DAR** pe un desktop Linux, redai Plex printr-un client bazat pe mpv și SVP se cuplează la fel: **`plex-mpv-shim`** (client Plex prin mpv) sau **Plex HTPC** (clientul oficial „big screen", bazat pe mpv). Serverul doar servește fișierul; desktopul interpolează local. (Echivalent Jellyfin: `jellyfin-mpv-shim` / Jellyfin Media Player.)
- Alternativă „server-side" reală: pre-randezi fișierele la 60fps (RIFE/ffmpeg) și le pui în bibliotecă — orice client le redă fluide, dar ocupă mult spațiu + pierzi originalul + timp de procesare. Nepractic pt o bibliotecă mare.

**Capcane verificate:**
- ⚠️ **NU pune target 240fps (10×)** — arată artefactat. Ține pe **60fps** (2-2.5×) pentru filme.
- **Animație** (Rick and Morty etc.): SVP alege singur profilul `/animation`, dar tot pot apărea artefacte (warping) — e limita interpolării pe desene, judecă per conținut.
- Randează pe **CPU** implicit (merge pe 9800X3D); pentru GPU: SVP → Settings → GPU acceleration (folosește OpenCL/rusticl).
- SVP funcționează **DOAR prin mpv-ul lui** — nu e filtru global.

### C. YouTube / streaming — ce merge și ce NU
- **YouTube în browser (Firefox)**: SVP **NU** îl atinge (n-are cârlig în browser). E fluid din **240Hz + VRR + VA-API + clipuri native 60fps** (verifică fps real: click-dreapta pe video → „Stats for nerds" → `...@60`).
- **YouTube prin mpv-ul SVP**: `~/SVP4/mpv/mpv "https://youtube.com/watch?v=..."` — mpv-ul SVP are `yt-dlp` inclus, deci îl redă **interpolat**. SVP are și detecție din clipboard (copiezi link → se deschide).
- **Netflix/Disney+/Prime în browser**: interpolare **imposibilă** (DRM + browser). Rămâi pe redarea normală (oricum fluidă cu VA-API + 240Hz).

### Dezinstalare SVP (reversibil)
```bash
~/SVP4/svp4-maintenance          # dezinstalatorul grafic
# sau sterge ~/SVP4 si ~/.local/share/SVP4
```

## 13. Bluetooth — re-împerechere (capcană dual-boot)

**Simptom:** dispozitiv BT (căști WH-1000XM5 etc.) apare împerecheat dar nu se conectează. Verifici: `bluetoothctl info <mac>` → **`Paired: no`** deși `Trusted: yes`; `journalctl -b -u bluetooth` → `Permission denied (13)` / `Connection reset by peer (104)`.

**Cauza:** dual-boot. Dispozitivul reține o singură cheie pentru adresa BT a PC-ului; împerecherea în Windows suprascrie cheia → Linux nu mai are bond valid. (Tastatura BT merge pt că a fost împerecheată pe Linux.)

**Fix — re-împerechere:**
```bash
MAC=58:18:62:19:BF:30                  # WH-1000XM5 (schimbă pt alt device: bluetoothctl devices)
bluetoothctl remove $MAC               # șterge bond-ul stricat
# PUNE căștile în PAIRING MODE: oprite → ține power ~7s → vocea "Bluetooth pairing", led albastru rapid
bluetoothctl --timeout 90 scan on &    # discovery pornit
sleep 5
bluetoothctl pair $MAC && bluetoothctl trust $MAC && bluetoothctl connect $MAC
bluetoothctl info $MAC | grep -E "Paired|Connected"   # ambele trebuie "yes"
```

**Audio — sistemul e PipeWire, folosește `wpctl` (NU `pactl`, nu e instalat):**
```bash
wpctl status | sed -n '/Sinks:/,/Sources:/p'          # lista de ieșiri audio
wpctl inspect @DEFAULT_AUDIO_SINK@ | grep -E "node.description|bluez5.codec|bluez5.profile"
# WH-1000XM5 confirmat pe LDAC + a2dp-sink = calitate maximă. WirePlumber comută automat pe căști;
# dacă nu: GNOME Settings → Sound → Output → WH-1000XM5.
```

**Fix PERMANENT (avansat — merge pe ambele OS fără re-pair de fiecare dată):** sincronizezi link key-ul. Din Windows citești cheia din registru (`HKLM\SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Keys\<adapter>\<device>`) și o pui în `/var/lib/bluetooth/<adapter>/<device>/info` pe Linux (secțiunea `[LinkKey]`, câmpul `Key=`). Unelte care automatizează: `chntpw` sau scriptul `bt-dualboot` (pip). Necesită re-pair o singură dată în fiecare OS, apoi copiezi cheia.

### Virtual Surround HRTF (efect „spatial audio" pe căști, pt filme 5.1)
Nu există Dolby Atmos pe Linux, dar HRTF virtual surround dă efectul imersiv. **Serverul PipeWire livrează config-uri gata făcute** (nevoie de `libmysofa1`, deja prezent).
```bash
# activare (5.1 KEMAR — potrivit pt conținut DDP5.1):
mkdir -p ~/.config/pipewire/filter-chain.conf.d
cp /usr/share/pipewire/filter-chain/sink-virtual-surround-5.1-kemar.conf ~/.config/pipewire/filter-chain.conf.d/
systemctl --user enable --now filter-chain.service   # ⚠️ instanță SEPARATĂ de pipewire.service!
# apare sink-ul "Virtual Surround Sink" (effect_input.virtual-surround-5.1-kemar); îl setezi default:
wpctl set-default $(wpctl status | grep -i "Virtual Surround" | grep -oE '[0-9]+' | head -1)
```
- ⚠️ **Capcană:** config-ul merge în `filter-chain.conf.d/` (NU `pipewire.conf.d/`), iar instanța care-l încarcă e **`filter-chain.service`** — restartează ACEL serviciu, nu `pipewire`. NU rula `pipewire -c ...` manual (pornește un daemon rogue care bruiază tot).
- Redare 5.1: playerul trebuie să trimită 5.1 la sink (mpv: `--audio-channels=5.1`; sau default auto). Verifici cu `pw-link -i | grep effect_input.*playback` → 6 porturi.
- **Toggle:** pentru muzică stereo, comută înapoi pe căști direct (GNOME Settings → Sound → Output → WH-1000XM5); pt filme → Virtual Surround Sink. Variante și `7.1-hesuvi.conf` / `dolby-surround.conf` în `/usr/share/pipewire/filter-chain/`.
- Persistență: serviciul e `enable`-uit (sink-ul există la boot); dacă default-ul revine pe căști după reboot, re-selectezi „Virtual Surround Sink" în Settings → Sound.

## 14. Alte fișiere & referințe

- `~/Projects/LinuxPC/ghid-kernel.md` — ghidul de modificare kernel (verificat)
- `~/Projects/LinuxPC/setup-ai-local.md` — LLM-uri local cu Ollama pe 7900 XTX (user-space, fără sudo; ⚠️ VRAM partajat cu jocurile — `ollama stop` înainte de gaming)
- `~/Projects/scripts/health-check.sh` — bilanțul de sănătate hardware (§11)
- `~/.claude/projects/-home-gesto-Projects-LinuxPC/memory/` — memoria persistentă Claude Code (hardware, decizii, capcane) — se recitește automat în sesiuni noi
- Sudo în sesiuni Claude Code: fără TTY → helper zenity: `SUDO_ASKPASS=<script cu zenity --password>` + `sudo -A` (parola cerută grafic, o comandă mare per popup)
- ~~OpenClaw~~ — dezinstalat complet (2026-07-16): `npm uninstall -g openclaw` + șters `~/.openclaw`. Backup config la `~/openclaw-backup.tar.gz` dacă vrei vreodată să revii.
