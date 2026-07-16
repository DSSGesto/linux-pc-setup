# Runbook: AI local (LLM) — Ollama pe RX 7900 XTX (user-space, fără sudo)

> **Hardware relevant:** Radeon RX 7900 XTX **24 GB VRAM** (RDNA3, ROCm `gfx1100` — suportat nativ, fără override-uri) · Ryzen 7 9800X3D · 32 GB DDR5
> **OS:** Ubuntu 26.04 LTS, kernel 7.0 (driverul `amdgpu` din kernel expune `/dev/kfd` — NU trebuie instalat stack-ul ROCm din apt)
> **Soluția aleasă:** **Ollama v0.31.2, instalat user-space în `~/.local`** — fără sudo, își aduce singur bibliotecile ROCm. Instalat & verificat 2026-07-10: modelele rulează **100% GPU**.
> Vezi și: `setup-gaming-pc.md` (grupurile video/render — §1; VRAM partajat cu jocurile), `ghid-kernel.md`.

---

## ⚠️ Capcane știute (citește ÎNTÂI la orice problemă)

1. **URL-urile clasice de download dau 404**: `ollama.com/download/ollama-linux-amd64.tgz` nu mai există. Arhivele s-au mutat pe **GitHub Releases, format `.tar.zst`** (`ollama-linux-amd64.tar.zst` + `-rocm.tar.zst`). Vezi §2.
2. **Contextul mănâncă VRAM serios** — măsurat pe acest sistem: llama3.2:3b are 2 GB pe disc, dar ocupă **6 GB VRAM** la contextul default. Ollama setează automat context 32768 pe baza VRAM-ului („vram-based default context"). La modele mari + context mare, poți depăși 24 GB → offload parțial pe CPU → viteză prăbușită. Fix: `OLLAMA_CONTEXT_LENGTH` sau `/set parameter num_ctx 8192` în sesiune.
3. **Verificarea corectă a GPU-ului e `ollama ps`** — coloana PROCESSOR trebuie să arate **`100% GPU`**. Dacă apare orice procent de CPU, modelul + contextul nu încap în VRAM (vezi #2). Nu există `rocm-smi` pe sistem și nici nu e nevoie de el.
4. **Prima cerere după idle e lentă** = modelul se încarcă de pe NVMe în VRAM (secunde bune la 12 GB). Modelul rămâne încărcat **5 minute** după ultima cerere (`OLLAMA_KEEP_ALIVE`), apoi se descarcă singur.
5. **Gaming + LLM simultan = concurență pe VRAM.** Un model de 20B ține 12 GB din 24. Înainte de un joc greu: `ollama stop gpt-oss:20b` (sau așteaptă 5 min). Invers: dacă un model nu mai încape „deși încăpea", verifică ce alt program ține VRAM.
6. **Autostart-ul NU e activ din instalare.** Unit-ul systemd de user există (`~/.config/systemd/user/ollama.service`), dar activarea a rămas pas manual — o singură comandă, vezi §3. Până atunci serverul trebuie pornit de mână.
7. **NU instala ROCm din apt pentru Ollama** — arhiva `-rocm.tar.zst` conține tot ce trebuie (`~/.local/lib/ollama/rocm_v7_2`). Condițiile reale sunt doar: `/dev/kfd` prezent + userul în grupul `render` (ambele deja OK, setate la setup-ul de gaming §1). `HSA_OVERRIDE_GFX_VERSION` NU e necesar — gfx1100 e suportat oficial.
8. **API-ul ascultă doar pe `127.0.0.1:11434`** — așa trebuie să rămână. Nu seta `OLLAMA_HOST=0.0.0.0` fără un reverse-proxy cu autentificare: API-ul nu are niciun fel de auth.

---

## 1. Ce e instalat & unde (starea curentă)

| Ce | Unde | Dimensiune |
|---|---|---|
| Binar ollama v0.31.2 | `~/.local/bin/ollama` | 37 MB |
| Biblioteci runtime (ROCm, Vulkan, CUDA — folosit: ROCm) | `~/.local/lib/ollama/` | 4.5 GB |
| **Modele descărcate** | `~/.ollama/models/` | ~15 GB |
| Unit systemd (user) | `~/.config/systemd/user/ollama.service` | — |
| Log server (când e pornit manual) | `journalctl --user -u ollama` sau stdout | — |

Modele instalate acum:

| Model | Disc | VRAM ocupat (măsurat) | Rol |
|---|---|---|---|
| `gpt-oss:20b` | 13 GB | 12 GB, 100% GPU | daily driver — cod, chat, raționament |
| `llama3.2:3b` | 2 GB | 6 GB @ ctx 32k, 100% GPU | test / răspunsuri instant |

Verificat la instalare: răspuns 3B în **1.7 s**; 20B a generat cod Python cu explicații în **~12 s** (inclusiv încărcarea în VRAM).

## 2. Instalare de la zero (reproducere, 100% fără sudo)

```bash
# 1) ultima versiune de pe GitHub (URL-urile ollama.com/download/*.tgz sunt MOARTE — capcana #1)
VER=$(curl -s https://api.github.com/repos/ollama/ollama/releases/latest | grep -oP '"tag_name": "\K[^"]+')
cd /tmp
curl -L -o ollama.tar.zst      https://github.com/ollama/ollama/releases/download/$VER/ollama-linux-amd64.tar.zst
curl -L -o ollama-rocm.tar.zst https://github.com/ollama/ollama/releases/download/$VER/ollama-linux-amd64-rocm.tar.zst

# 2) extragere în ~/.local (bin/ollama + lib/ollama; zstd e deja în Ubuntu 26.04)
mkdir -p ~/.local
tar --zstd -xf ollama.tar.zst      -C ~/.local
tar --zstd -xf ollama-rocm.tar.zst -C ~/.local
rm ollama.tar.zst ollama-rocm.tar.zst

# 3) verificare (ollama e pe PATH — ~/.local/bin e inclus default în Ubuntu)
ollama --version
```

- Alternativa oficială (`curl -fsSL https://ollama.com/install.sh | sh`) instalează system-wide și **cere sudo** (fără TTY în Claude Code → trucul `SUDO_ASKPASS`, vezi `setup-gaming-pc.md` §14). Varianta user-space e echivalentă funcțional și mai ușor de curățat.
- Layout-ul contează: binarul își caută bibliotecile în `../lib/ollama` relativ la el — deci `bin/` și `lib/` trebuie să stea împreună (cum le lasă arhivele în `~/.local`).

## 3. Pornire: manual & autostart (systemd user)

**Manual (sesiunea curentă):**
```bash
ollama serve   # ține terminalul; API pe http://127.0.0.1:11434
```

**Autostart la login — unit-ul există deja**, conținut de referință:

```ini
# ~/.config/systemd/user/ollama.service
[Unit]
Description=Ollama Service (user)
After=network-online.target

[Service]
ExecStart=%h/.local/bin/ollama serve
Restart=on-failure
RestartSec=3
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=default.target
```

Activare (pasul manual rămas — capcana #6):
```bash
systemctl --user daemon-reload && systemctl --user enable --now ollama
systemctl --user status ollama          # trebuie: active (running)
journalctl --user -u ollama -f          # log live
```
- Serviciul de **user** pornește la login, nu la boot. Pentru boot fără login: `loginctl enable-linger gesto` (opțional, nu e cazul pe un desktop).

**Verificarea de sănătate** (server + GPU):
```bash
curl -s http://127.0.0.1:11434/api/version
journalctl --user -u ollama | grep "inference compute"
# trebuie: library=ROCm compute=gfx1100 description="AMD Radeon RX 7900 XTX" total="24.0 GiB"
```

## 4. Utilizare zilnică

```bash
ollama run gpt-oss:20b                  # chat interactiv (ieșire: /bye sau Ctrl+D)
ollama run gpt-oss:20b "prompt direct"  # one-shot, scrie răspunsul și iese
ollama pull qwen3:32b                   # descarcă model nou (vezi §5)
ollama list                             # modelele de pe disc
ollama ps                               # ce e încărcat ACUM în VRAM + % GPU (capcana #3)
ollama stop gpt-oss:20b                 # descarcă din VRAM imediat (înainte de gaming!)
ollama rm llama3.2:3b                   # șterge de pe disc
```

În sesiunea interactivă: `/set parameter num_ctx 8192` (context mai mic = VRAM mai puțin), `/show info`, `/clear`.

**API — două dialecte pe același port:**
```bash
# nativ Ollama:
curl http://127.0.0.1:11434/api/generate -d '{"model":"gpt-oss:20b","prompt":"Salut!","stream":false}'

# compatibil OpenAI (pentru editoare/aplicații/SDK-uri — base URL: http://127.0.0.1:11434/v1, api_key: orice):
curl http://127.0.0.1:11434/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "gpt-oss:20b",
  "messages": [{"role":"user","content":"Salut!"}]
}'
```
Orice tool cu suport „OpenAI-compatible endpoint" (VS Code/Continue, JetBrains AI, aider, etc.) merge cu base URL-ul de mai sus.

## 5. Modele — ce încape în 24 GB VRAM

Regula practică: **fișierul de pe disc + contextul trebuie să încapă în ~23 GB**. Tag-urile default de pe [ollama.com/library](https://ollama.com/library) sunt Q4 (cuantizare bună calitate/dimensiune). Orientativ pentru placa asta:

| Model | Disc ≈ | Note |
|---|---|---|
| `gpt-oss:20b` ✅ instalat | 13 GB | daily driver excelent; rămâne loc de context generos |
| `qwen3:32b` | 20 GB | cel mai capabil care încape integral; la limită — micșorează contextul dacă `ollama ps` nu mai zice 100% GPU |
| `gemma3:27b` | 17 GB | multimodal (**vede imagini**: `ollama run gemma3:27b "descrie" ./poza.png`) |
| `deepseek-r1:32b` | 20 GB | raționament tip „thinking" |
| `qwen2.5-coder:14b` | 9 GB | dedicat cod, rapid |
| `llama3.2:3b` ✅ instalat | 2 GB | instant, pentru task-uri banale |
| ~~`llama3.3:70b`~~ | 40 GB+ | **NU încape** — offload parțial pe CPU/RAM → câțiva tokeni/s. Nu merită pe 24 GB. |

## 6. Config utilă (variabile de mediu în serviciu)

Se adaugă ca linii `Environment=...` în unit (apoi `systemctl --user daemon-reload && systemctl --user restart ollama`):

| Variabilă | Ce face | Când |
|---|---|---|
| `OLLAMA_CONTEXT_LENGTH=16384` | context default global (altfel: 32768 auto pe 24 GB) | modele mari la limita VRAM |
| `OLLAMA_KEEP_ALIVE=30m` | cât stă modelul în VRAM după ultima cerere (default 5m; `-1` = permanent) | folosire intensă / eliberare rapidă |
| `OLLAMA_FLASH_ATTENTION=1` + `OLLAMA_KV_CACHE_TYPE=q8_0` | comprimă memoria de context (~50% mai puțin VRAM pe KV cache) | context mare pe modele mari |
| `OLLAMA_MAX_LOADED_MODELS=2` | câte modele pot sta simultan în VRAM | ex. 3B + 14B în paralel |
| `OLLAMA_MODELS=/alt/drum` | mută stocarea modelelor (default `~/.ollama/models`) | dacă `/home` se umple |

## 7. Checklist verificare post-setup

```bash
ollama --version                                    # v0.31.2+
systemctl --user is-active ollama                   # active (după §3)
journalctl --user -u ollama | grep gfx1100          # GPU detectat pe ROCm
ollama run llama3.2:3b "test" && ollama ps          # răspunde + PROCESSOR = 100% GPU
cat /sys/class/drm/card*/device/mem_info_vram_used 2>/dev/null | head -1   # VRAM folosit (bytes), fără rocm-smi
```

## 8. Update & dezinstalare

**Update** = exact pașii din §2 (arhivele se extrag peste cele vechi), apoi:
```bash
systemctl --user restart ollama && ollama --version
```
Modelele NU se pierd la update (stau separat în `~/.ollama`).

**Dezinstalare completă (reversul exact, tot fără sudo):**
```bash
systemctl --user disable --now ollama 2>/dev/null
rm -f  ~/.config/systemd/user/ollama.service && systemctl --user daemon-reload
rm -f  ~/.local/bin/ollama
rm -rf ~/.local/lib/ollama        # 4.5 GB
rm -rf ~/.ollama                  # modelele — partea mare (15 GB+)
```

## 9. Pași următori (opțional, neinstalate)

- **Open WebUI** — interfață web gen ChatGPT peste Ollama; userul e deja în grupul `docker`:
  ```bash
  docker run -d --name open-webui --restart always -p 3000:8080 \
    --add-host=host.docker.internal:host-gateway \
    -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
    -v open-webui:/app/backend/data ghcr.io/open-webui/open-webui:main
  # apoi http://localhost:3000 (primul cont creat = admin)
  ```
- **llama.cpp** (`llama-server`, backend Vulkan sau ROCm) — control fin (GGUF-uri arbitrare de pe HuggingFace, parametri expliciți); Ollama îl folosește sub capotă oricum.
- **LM Studio** — GUI desktop cu backend Vulkan, dacă vrei totul clickabil.

## 10. Referințe

- Releases (arhivele `.tar.zst`): <https://github.com/ollama/ollama/releases>
- Catalogul de modele: <https://ollama.com/library>
- Docs API: <https://github.com/ollama/ollama/blob/main/docs/api.md>
- Istoricul instalării + capcanele descoperite: memoria Claude Code (`~/.claude/projects/-home-gesto-Projects-LinuxPC/memory/local-ai-ollama-setup.md`)
