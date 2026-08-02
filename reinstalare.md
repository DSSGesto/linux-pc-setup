# Reinstalare de la zero — inventar complet & checklist

> **Scop:** tot ce există în instalarea curentă, ca să poată fi refăcută fără să pierzi nimic. Audit complet al sistemului făcut la **2026-08-02** (pachete, flatpak/snap, docker, configuri, repo-uri git).
> **Cum se folosește:** §1 backup ÎNAINTE de wipe → §2 pui git-ul în ordine → după reinstalare urmezi §4 (ordinea), cu §3 ca hartă „ce era instalat și unde e documentat".

---

## 1. Backup OBLIGATORIU înainte de wipe

| Ce | De ce / cum |
|---|---|
| **`~/.ssh`** | `id_ed25519` = accesul la GitHub. **Fără ea nu poți clona înapoi repo-urile private.** (Alternativ: cheie nouă + o adaugi în GitHub → Settings → SSH keys) |
| **`~/.claude`** | memoria persistentă Claude Code (per proiect) + config. Binarul se reinstalează într-un minut; memoria NU se reface singură |
| **Volumele Docker cu baze de date** | `kiraluk-lms_sail-pgsql`, `kiralukcentralv2_sail-pgsql` (+ redis-urile dacă contează). Backup: `docker run --rm -v VOL:/data -v "$PWD":/b alpine tar czf /b/VOL.tgz /data` |
| Configuri care NU-s în repo | `~/.config/monitors.xml`, `~/.config/corectrl/` (profil OC/undervolt), `~/.config/mpv/` (mpv.conf + mpvSockets.lua pt SVP), `~/.config/docker-projects.json`; GNOME: `dconf dump / > dconf-backup.ini` (VRR, scaling 125%, shortcuts) |
| **`~/Games`** | prefixele Wine (Heroic/Lutris/ubisoft-connect) cu **save-uri locale** + fix-urile de DPI făcute per prefix (§9.5 din setup-gaming-pc.md) |
| `~/Projects/GOG Games/Caesar 3` | instalarea GOG (installerul se re-descarcă de pe GOG, dar save-urile sunt aici) |
| Date personale | `Documents`, `Pictures`, `Videos`, `Music`, `Downloads` |
| Opțional | `~/.ollama/models` (~15 GB — se re-pull ușor); `~/Bottles` + `~/.var/app/` (sandbox-urile Flatpak: configuri Heroic/Lutris/Bottles + loginuri); `~/openclaw-backup.tar.gz` |

## 2. Git — starea proiectelor din `~/Projects` (auditat 2026-08-02)

| Proiect | Remote | Stare | De făcut ÎNAINTE de wipe |
|---|---|---|---|
| LinuxPC | `DSSGesto/linux-pc-setup` | curat, sincron | ✅ nimic |
| LMS | `DSSGesto/Kiraluk-LMS` | curat, sincron | ✅ nimic |
| UrmeMici/urme-mici-Andreea-website | `DSSGesto/urme-mici-Andreea-website` | curat, sincron | ✅ nimic |
| Kiraluk Central V2 | `DSSGesto/kiraluk-central-v2` | curat; toate branch-urile push-uite (rezolvat 2026-08-02: `feat/audit-remediation`, `backup/…`, `feat/consultation-layout-switch`, `feat/recalls`; `claude/serene-mclean-bb846e` e deja în main — doar local, ștergibil) | ✅ nimic |
| Website Kiraluk | `DSSGesto/kiralukvet-web` | curat, sincron (rezolvat 2026-08-02, commit `7788f4a`: dockerizare + error pages; `.pnpm-store/` și `.claude/settings.local.json` puse în .gitignore) | ✅ nimic |
| Academia Kiraluk | `DSSGesto/academia-kiraluk` (privat) | curat, sincron (rezolvat 2026-08-02) | ✅ nimic |
| ~~project-Kiraluk~~ | `DSSGesto/proiect-laravel-gol` (privat) | verificat 2026-08-02: **starter kit Laravel 12/Livewire complet gol, zero cod propriu** (schelet abandonat, pre-Central V2); arhivat pe GitHub, **folderul local șters** | ✅ nu se mai reinstalează |
| laptop-ops-setup | `DSSGesto/laptop-ops-setup` (privat) | plan CachyOS pe ASUS G713IC; git init + push 2026-08-02 | ✅ nimic |
| Faceswap | fișierele proprii **nu-s în git** (`docker-compose.rocm.local.yml`, README, `gpu-check.sh`); `facefusion-docker/` e doar clone de upstream | setup FaceFusion 3.7.1 ROCm, UI pe :7880 | ⚠️ git init + repo (sau măcar arhivă la backup) |
| localhost-servers | nu e git, dar **`apps/` din LinuxPC conține exact aceleași fișiere** (verificat identice) | `.desktop`-urile rulează copiile de AICI | ✅ acoperit de repo; la refacere vezi nota din §3 |
| scripts | nu e git; `health-check.sh` identic cu `LinuxPC/scripts/` | copie live | ✅ acoperit de repo |
| GOG Games/augustus-Gesto | `DSSGesto/augustus-Gesto` | 0 commit-uri nepush-uite; cele „1019 fișiere modificate" = **doar zgomot CRLF→LF**, nu conținut | ✅ ignoră; la refacere clonezi curat |

- `gh` (GitHub CLI) e instalat dar **neautentificat** — push-urile merg pe SSH. La refacere: `gh auth login` dacă îl vrei funcțional.
- `~/Games/augustus-git` = clone curat de `keriew/augustus` (upstream) — se re-clonează, nimic de salvat în afară de wrapper (vezi §3).

## 3. Harta instalării — ce era instalat și unde e documentat

| Componentă | Sursă | Documentat în |
|---|---|---|
| Stack gaming: Mesa/Vulkan (+i386), Steam, MangoHud, gamescope, gamemode, CoreCtrl, flatpak | apt | setup-gaming-pc.md §1 |
| Heroic, Lutris, RetroArch, Vesktop (+ VulkanLayer.MangoHud//25.08) | flatpak --user | §2; Bottles → §9.7 |
| Julius + Augustus (Caesar 3) | flathub: `com.github.bvschaik.julius`, `com.github.keriew.augustus` | — (doar aici) |
| Augustus build propriu | clone `keriew/augustus` în `~/Games/augustus-git`; build: `cmake` + `libsdl2-dev libsdl2-mixer-dev libpng-dev`; wrapper `~/.local/bin/augustus-git` + `.desktop` cu `DRI_PRIME=pci-0000_03_00_0` | §6.5 |
| Boot/UEFI: boot order, GRUB menu 5s, **`amdgpu.ppfeaturemask=0xffffffff`** în `GRUB_CMDLINE_LINUX_DEFAULT` (necesar pt. CoreCtrl OC/undervolt/power cap) | efibootmgr + `/etc/default/grub` | §3; parametrul GPU: ghid-kernel.md (tabel GRUB) |
| BIOS 1.AA3: EXPO, PBO +200 | M-Flash | §4 |
| Monitor G7: firmware 1016.1, OSD, VRR GNOME, fps cap 235 | — | §5 |
| ntsync (modul + udev 0644), `gamemode.ini`, `MangoHud.conf` (+ propagare în Flatpak-uri), power cap 402 W | configuri | §6 |
| Kernel opțional (scx_lavd etc.) | ppa:arighi/sched-ext | ghid-kernel.md |
| VA-API, **SVP4** (`~/SVP4`, installer svp-team.com), mpv SVP ca player default, `RUSTICL_ENABLE=radeonsi` în `~/.config/environment.d/` | — | §12 |
| Virtual surround (filter-chain.service), Bluetooth re-pair dual-boot | PipeWire | §13 |
| **Docker CE + compose + buildx** | repo oficial (`/etc/apt/sources.list.d/docker.list`, ghid docs.docker.com/engine/install/ubuntu) + `sudo usermod -aG docker gesto` | — (doar aici) |
| Proiectele web (Kiraluk etc.) | clone din GitHub (§2) + volumele DB din backup (§1); fiecare are compose propriu | repo-urile lor |
| **FaceFusion ROCm** (imagine `facefusion/facefusion:3.7.1-rocm`, UI :7880) | `~/Projects/Faceswap` | ⚠️ doar memoria Claude — de gitat (§2) |
| Ollama user-space + modele | `~/.local/bin/ollama` | setup-ai-local.md |
| adb platform-tools | `~/.local/opt/platform-tools` | transfer-telefon-usb.md |
| **Claude Code CLI** | `curl -fsSL https://claude.ai/install.sh \| bash` → `~/.local/share/claude` + symlink `~/.local/bin/claude`; memoria din backup `~/.claude` | — (doar aici) |
| Claude Desktop | repo apt propriu (`claude-desktop.list`) | — |
| Node.js | repo NodeSource (`nodesource.sources`) | — |
| Unelte apt: git, gh, ffmpeg, mediainfo, clinfo, mesa-opencl-icd, lm-sensors, nvme-cli, smartmontools, efibootmgr, build-essential, cmake | apt | §1/§11/§12 (parțial) |
| **Snap-uri adăugate manual**: brave, code (VS Code), libreoffice, phpstorm, qbittorrent, vlc | snap | — (doar aici; firefox/snap-store = default Ubuntu) |
| Apps GTK proprii (docker-projects, localhost-servers) | canonic: `apps/` din acest repo; live: `~/Projects/localhost-servers/` + `.desktop`-uri în `~/.local/share/applications/` + `~/.config/docker-projects.json` | README |
| Scripturi | `scripts/` din repo (`health-check.sh`, `net-scan.sh`, `capture-badboot.sh`); copii live în `~/Projects/scripts/` respectiv `~/` | §11 + README |
| systemd user: `ollama.service`, `filter-chain.service` | `~/.config/systemd/user/` | setup-ai-local §3; setup-gaming-pc §13 |
| Autostart: CoreCtrl (`--minimize-systray`), SVPManager (cu RUSTICL), Vesktop (`--start-minimized`) | `~/.config/autostart/` | §6/§12; Vesktop doar aici |
| Grupuri user necesare | `video render gamemode docker` (+ sudo, plugdev…) | §1 + Docker mai sus |

## 4. Ordinea de reinstalare (checklist)

1. **Backup §1** făcut + **git curat §2** (nimic roșu în tabel).
2. Instalezi Ubuntu 26.04 → primul lucru: restaurezi **`~/.ssh`** → `git clone git@github.com:DSSGesto/linux-pc-setup.git ~/Projects/LinuxPC`.
3. **setup-gaming-pc.md** cap la cap: §1 apt → §2 flatpak → §3 boot/GRUB (inclusiv `ppfeaturemask`!) → §4 BIOS (doar verificare, setările supraviețuiesc wipe-ului de disc) → §5 monitor → §6 tuning (ntsync, configuri, restaurezi profilul CoreCtrl din backup).
4. **Docker**: repo oficial + grupul docker → clonezi proiectele (§2) → restaurezi volumele DB din backup.
5. **setup-ai-local.md** (Ollama) și **transfer-telefon-usb.md** (adb).
6. **§12 SVP** (installer + mpv default + autostart) și **§13 virtual surround**.
7. Snap-uri (§3 tabel) + Claude Code + Claude Desktop + `gh auth login`.
8. Restaurezi restul backup-ului (`~/.claude`, `~/Games`, dconf, monitors.xml, date personale).
9. **securitate-retea.md** (DNS, verificare LAN cu `net-scan.sh`) + checklist-ul final §10 din setup-gaming-pc.md + `health-check.sh`.
