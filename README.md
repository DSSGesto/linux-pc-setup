# Linux PC — setup, tuning & unelte

Documentație și unelte pentru PC-ul meu de gaming + dev pe **Ubuntu** (Ryzen 7 9800X3D + Radeon RX 7900 XTX). **Linux e acum daily driver-ul** — dual-boot Windows păstrat DOAR pentru gaming multiplayer cu anti-cheat kernel (care nu merge pe Linux). Note verificate, reproductibile — ca să pot reconstrui sistemul de la zero fără să reînvăț tot.

## 📄 Ghiduri

| Fișier | Ce acoperă |
|---|---|
| [reinstalare.md](reinstalare.md) | **De AICI începi la refacerea sistemului** — inventar complet auditat (pachete, flatpak/snap, docker, configuri), backup obligatoriu înainte de wipe, starea git a tuturor proiectelor, ordinea de reinstalare. |
| [setup-gaming-pc.md](setup-gaming-pc.md) | **Runbook principal** — instalare completă (Steam/Proton, Mesa/Vulkan, launchere), tuning (PBO, undervolt GPU, VRR, MangoHud), boot/UEFI, video playback (SVP, VA-API, virtual surround), Bluetooth, capcane știute + lista „NU face" (placebo verificat). |
| [ghid-kernel.md](ghid-kernel.md) | **Modificarea kernelului** — 4 niveluri (parametri GRUB, sched_ext/scx_lavd, XanMod/Liquorix, compilare proprie) cu fluxul Secure Boot (MOK/sbsign). |
| [setup-ai-local.md](setup-ai-local.md) | Setup AI local. |
| [securitate-retea.md](securitate-retea.md) | **Securitate defensivă** — expunere în LAN (Docker pe 0.0.0.0 ocolește ufw), hardening router (NAT/UPnP), device-uri compromise, self-audit. |
| [transfer-telefon-usb.md](transfer-telefon-usb.md) | Transfer rapid Pixel 8 Pro ↔ PC prin USB — adb (~188–218 MB/s) în loc de MTP (~30 MB/s), platform-tools user-space. |

## 🛠 Unelte

| Fișier | Ce face |
|---|---|
| [scripts/health-check.sh](scripts/health-check.sh) | Bilanț de sănătate hardware (SMART pe NVMe/SSD/HDD, temperaturi CPU/GPU/VRAM, erori MCE). `sudo bash scripts/health-check.sh` |
| [scripts/net-scan.sh](scripts/net-scan.sh) | Inventar rețea locală (IP/MAC/producător/hostname, flag IoT) cu bază OUI IEEE. Fără dependințe grele; upgrade path = nmap/arp-scan (Kali). `bash scripts/net-scan.sh` |
| [scripts/capture-badboot.sh](scripts/capture-badboot.sh) | Capturează jurnalele unui boot GNOME stricat (wallpaper fără bară/dock — capcana #1 din setup-gaming-pc.md). Rulabil din TTY chiar în boot-ul stricat; copie live în `~/`. |
| [apps/docker-projects.py](apps/docker-projects.py) | App GTK4 — proiectele Docker Compose grupate, cu `localhost:port` clickabil, start/stop/restart, deschide folder/terminal/editor. |
| [apps/localhost-servers.py](apps/localhost-servers.py) | App GTK4 — toate porturile care ascultă pe mașină (bazat pe `ss`). |

Dependințe unelte GTK: `python3-gi gir1.2-gtk-4.0 gir1.2-adw-1`.

## ⚠️ Înainte de a face repo-ul PUBLIC
Repo-ul e **privat**. Dacă îl faci public, curăță întâi datele specifice mașinii:
- adresa **MAC Bluetooth** din `setup-gaming-pc.md` (secțiunea §13) — înlocuiește cu un placeholder
- verifică `ghid-kernel.md` / `setup-ai-local.md` de eventuale căi/identificatori personali
- (hostname-ul și numele de proiecte nu apar în docs — verificat)
