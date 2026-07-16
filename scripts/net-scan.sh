#!/usr/bin/env bash
# net-scan.sh — inventar rapid al retelei locale: IP, MAC, producator, hostname.
# Zero dependinte grele: bash + ip + ping + python3 (+ curl o singura data pt baza OUI).
# Producatorul e cautat corect intr-o baza OUI (nmap daca exista, altfel se descarca IEEE si se cache-uieste).
#
# UPGRADE PATH (cand vrei mai mult — Kali le are pe toate, sau `sudo apt install nmap arp-scan`):
#   sudo arp-scan -l            # cel mai rapid inventar cu producator
#   nmap -sn 192.168.0.0/24     # host discovery + vendor
#   sudo nmap -O -sV 192.168.0.100   # detectie OS + servicii pe un device anume
# Scriptul asta e varianta fara instalari, bun pt o privire rapida.
set -u

IFACE=$(ip route 2>/dev/null | awk '/^default/{print $5; exit}')
MYIP=$(ip -4 addr show "$IFACE" 2>/dev/null | awk '/inet /{print $2}' | cut -d/ -f1 | head -1)
BASE=$(echo "$MYIP" | cut -d. -f1-3)
[ -z "$BASE" ] && { echo "Nu detectez subnet-ul (esti conectat la retea?)"; exit 1; }
echo "Interfata: $IFACE | IP: $MYIP | subnet: ${BASE}.0/24"
echo "Scanez ${BASE}.1-254 (ping sweep paralel)..."
for i in $(seq 1 254); do ping -c1 -W1 "${BASE}.$i" >/dev/null 2>&1 & done; wait
sleep 1

OUI_DB=""
[ -f /usr/share/nmap/nmap-mac-prefixes ] && OUI_DB=/usr/share/nmap/nmap-mac-prefixes
CACHE="$HOME/.cache/oui.csv"
if [ -z "$OUI_DB" ] && [ ! -s "$CACHE" ]; then
  echo "Descarc baza de producatori IEEE (o singura data, ~5MB, se cache-uieste)..."
  mkdir -p "$HOME/.cache"
  curl -fsSL -o "$CACHE" https://standards-oui.ieee.org/oui/oui.csv 2>/dev/null || echo "  (download esuat — producatorii vor fi '?')"
fi

OUI_DB="$OUI_DB" CACHE="$CACHE" MYIP="$MYIP" python3 <<'PYEOF'
import os, re, socket, subprocess
socket.setdefaulttimeout(0.8)
nmapdb, cache, myip = os.environ.get("OUI_DB",""), os.environ.get("CACHE",""), os.environ.get("MYIP","")

oui = {}
try:
    if nmapdb and os.path.exists(nmapdb):
        for line in open(nmapdb, errors='ignore'):
            m = re.match(r'([0-9A-Fa-f]{6})\s+(.+)', line)
            if m: oui[m.group(1).upper()] = m.group(2).strip()
    elif cache and os.path.exists(cache):
        for line in open(cache, errors='ignore'):
            p = line.split(',')
            if len(p) >= 3 and re.fullmatch(r'[0-9A-Fa-f]{6}', p[1].strip()):
                oui[p[1].strip().upper()] = p[2].strip().strip('"')
except Exception:
    pass

IOT = ('tuya','espressif','shenzhen','sonoff','xiaomi','tp-link','tp link','amazon','google',
       'nest','ring','sonos','philips','signify','roku','ewelink','yeelight','tvision')
try:
    neigh = subprocess.check_output(['ip','neigh'], text=True)
except Exception as e:
    print("Nu pot rula 'ip neigh':", e); raise SystemExit(1)

rows = []
for line in neigh.splitlines():
    parts = line.split()
    if not parts: continue
    ip = parts[0]
    if ':' in ip: continue                       # sar peste IPv6
    mm = re.search(r'([0-9a-f]{2}:){5}[0-9a-f]{2}', line)
    if not mm or ip == myip or 'FAILED' in line: continue
    mac = mm.group(0)
    vendor = oui.get(mac.replace(':', '')[:6].upper(), '?')
    if int(mac[1], 16) & 0x2:                     # bit "locally administered" = MAC randomizat
        vendor = '(MAC aleator — telefon/privacy)'
    try: host = socket.gethostbyaddr(ip)[0]
    except Exception: host = ''
    tag = '  <IoT?>' if any(k in vendor.lower() for k in IOT) else ''
    rows.append((ip, mac, vendor[:31], host[:22], tag))

rows.sort(key=lambda r: int(r[0].split('.')[-1]))
print(f"\n{'IP':16}{'MAC':19}{'Producator':32}{'Hostname':22}")
print('-' * 91)
for ip, mac, ven, host, tag in rows:
    print(f"{ip:16}{mac:19}{ven:32}{host:22}{tag}")
iot = sum(1 for r in rows if r[4])
print(f"\nTotal: {len(rows)} device-uri active.  <IoT?> = {iot} candidat(i) pt reteaua Guest/izolata.")
print("Nota: firmware-ul/update-ul NU se poate citi remote — verifica pe fiecare device (Samsung: aplicatia SmartThings).")
PYEOF
