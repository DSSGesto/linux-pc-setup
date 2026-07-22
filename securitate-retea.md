# Securitate & expunere în rețea — note pentru PC-ul de dev

> Verificat 2026-07-16. Sistem: Ubuntu daily driver, în spatele routerului de casă (192.168.0.230), Docker cu proiecte Laravel Sail.

## Situația curentă (decizie conștientă)

- **Internet:** protejat de **NAT** (router). Nimeni de pe internet nu ajunge la mașină — cât timp NU există port forwarding.
- **LAN (rețeaua de casă):** Docker publică porturile containerelor pe **`0.0.0.0`** → accesibile de la **orice device din rețea**. Ales **intenționat** — testare cross-device (phone view: `http://192.168.0.230:3000` de pe telefon). Rețea de încredere, fără musafiri.
- ⚠️ **ufw NU filtrează porturile Docker** — Docker inserează reguli iptables (`DNAT 0.0.0.0/0 → 172.x`) în chain-ul `DOCKER`, evaluate ÎNAINTE de ufw. Deci un firewall clasic degeaba pe porturile astea. (Restrângerea reală = bind pe `127.0.0.1`, sau chain-ul `DOCKER-USER` — vezi mai jos.)

**Porturi expuse în LAN acum:** web (3000, 3100, 5173, 80, 8080, 5273) + **baze de date (5432, 5532 Postgres)** + **cache (6379, 6479 Redis)** + mailpit (1025, 8025). Cele sensibile = DB + Redis.

## Model de amenințare — ce contează cu adevărat

| Vector | Expus? | Notă |
|---|---|---|
| Atacator de pe **internet** | ❌ nu | NAT + fără port forwarding |
| **Device compromis în LAN** (laptop cu malware, IoT vulnerabil, app rea pe telefon) | ✅ **da** | acesta e riscul rezidual real cu LAN deschis |
| Rețea nesigură (bloc/coworking) | n/a | nu e cazul — rețea de casă |

## Ce faci ca „LAN deschis" să fie OK (defense in depth)

1. **⭐ Parole reale pe DB-urile de dev** — NU lăsa default (`postgres`/`password`, Redis fără auth). Chiar dacă un device ajunge la `192.168.0.230:5432`, nu intră. *Cea mai importantă măsură* dacă ții porturile deschise.
   - Laravel: `.env` → `DB_PASSWORD`, `REDIS_PASSWORD` setate (nu goale).
2. **Segregare IoT** — pune TV smart / becuri / prize inteligente pe **rețeaua guest/IoT** a routerului, izolată de LAN-ul principal. Un bec compromis nu mai ajunge la PC.
3. **Ține device-urile la zi** — telefoane, laptopuri (patching = 90% din apărare).

## Routerul — cât de sigur e NAT, de fapt?

NAT oprește inbound nesolicitat din internet, dar routerul e o suprafață de atac. Checklist:

- [ ] **Schimbă parola de admin** default a routerului (nu `admin/admin`).
- [ ] **Update firmware** — routerele au CVE-uri cunoscute; multe nu se updatează singure.
- [ ] **Dezactivează UPnP** — altfel apps/malware pot deschide **singure** port forwards → găuri prin NAT fără să știi. (Cel mai subestimat risc de router.)
- [ ] **Dezactivează WPS** (PIN-ul e brute-force-abil) și **remote/WAN management**.
- [ ] **WiFi:** WPA2/WPA3 cu parolă lungă.
- [ ] **Verifică setările DNS** ale routerului (routerele compromise redirecționează DNS-ul).
- [ ] **Router de la ISP:** poate avea management remote (TR-069) pe care nu-l controlezi — dacă ești paranoid, pui routerul ISP pe „bridge mode" + router propriu.

## Opțional (avansat): LAN deschis DOAR pentru device-urile TALE

Vrei să testezi de pe telefon dar să blochezi restul rețelei? Regulă în chain-ul `DOCKER-USER` (Docker îl respectă, spre deosebire de ufw):
```bash
# permite doar telefonul (ex. .50) + PC-ul, dropează restul LAN-ului catre porturile Docker
sudo iptables -I DOCKER-USER -s 192.168.0.50 -j RETURN          # telefonul tau — allow
sudo iptables -I DOCKER-USER -s 127.0.0.1    -j RETURN          # localhost — allow
sudo iptables -A DOCKER-USER -s 192.168.0.0/24 -j DROP          # restul LAN — block
# persistent: iptables-persistent (netfilter-persistent save)
```
⚠️ dacă telefonul ia alt IP prin DHCP, ajustezi (sau îi dai IP fix / DHCP reservation în router).

## Cum verifici singur ce e expus (self-audit legitim — pe propria rețea)

- **De pe telefon/alt device** (app „Network Scanner" / Fing) sau alt PC:
  ```bash
  nmap -sV 192.168.0.230        # vezi ce porturi/servicii sunt reachable din LAN
  ```
- Sau un container Kali cu nmap, rulat pe propria rețea. Asta e „pentesting" legitim: **pe tine însuți**.
- Pe mașină, ce ascultă pe toate interfețele (= potențial LAN):
  ```bash
  ss -tlnH | awk '$4 ~ /0\.0\.0\.0:|\[::\]:/{print $4}' | sort -u
  ```
  (sau app-ul `Servere Localhost` / `Proiecte Docker` din acest repo)

## Când vrei să închizi complet (fără testare cross-device)

Bind pe `127.0.0.1` în `docker-compose.yml` — doar PC-ul accesează, dispare din LAN:
```yaml
# Sail: în loc de  ports: - '${FORWARD_DB_PORT:-5432}:5432'
ports: - '127.0.0.1:${FORWARD_DB_PORT:-5432}:5432'
```
Le folosești în continuare normal prin `localhost:port`.

## IoT — de ce contează (poate un bec să fie periculos?) + cum îl izolezi

**Da, un bec „smart" e un mic computer** (CPU + WiFi + firmware + acces la rețea și la un cloud), iar cele ieftine (Tuya/Espressif) au firmware prost întreținut, chei hardcodate, trafic necriptat. Exemple reale: Philips Hue CVE-2020-6007 (bec folosit ca punct de intrare în rețea), becuri LIFX din care s-a extras parola WiFi, botnet-uri Mirai care înrolează IoT ieftin.

### Lanțul de atac concret (de ce izolarea contează)
| Pas | Ce se întâmplă |
|---|---|
| **0. Compromitere** | Nu becul tău anume — via **conexiunea lui de ieșire spre cloud** (cloud vendor spart / update rău / CVE în masă). Becul *inițiază* conexiunea → **ocolește NAT-ul**. Partea cea mai grea pentru atacator. |
| **1. Cap de pod** | Cod străin rulează pe bec — un device pe LAN-ul tău cu IP `192.168.0.x`. |
| **2. Recon** | De pe bec, scanează rețeaua (exact ce face `net-scan.sh`) + port scan → găsește PC-ul cu 5432/6379/3000 deschise. |
| **3. Ajunge la serviciu** | Se conectează la `PC:6379` — reușește, că Docker leagă pe `0.0.0.0` și nu-i firewall între device-urile LAN. |
| **4. Exploatare** | **Redis fără parolă → RCE** (tehnică clasică, automatizată) sau **Postgres cu parolă default → dump la toată baza**. |
| **5. Escaladare** | Fură date/secrete, execuție de cod pe PC, persistență, pivot. Exfiltrare prin conexiunea cloud a becului (camuflată). |

**Rezumat:** bec compromis → cod pe LAN → găsește DB-urile expuse → se conectează (fără firewall) → Redis-unauth-RCE / Postgres-parolă-slabă → **PC-ul tău**.

### Apărările (oricare rupe lanțul singură)
| Apărare | Oprește pasul |
|---|---|
| 🥇 **Izolare IoT** (Guest network) | 3 — becul nici nu ajunge la PC |
| 🥈 **Parole reale pe DB/Redis** | 4 — chiar dacă ajunge, nu intră |
| 🥉 **Bind pe `127.0.0.1`** | 3 — DB-urile nici nu-s pe LAN |

**Proporția onestă:** probabilitate moderată (Pasul 0 nu e trivial) × impact mare × cost-de-apărare zero → merită. Nu e paranoia, e igienă gratuită. Segmentarea nu e despre bec, e despre **ce poate atinge becul**.

### Cum segmentezi pe TP-Link Archer AX50 (nu are VLAN, dar Guest = izolare)
1. `http://tplinkwifi.net` (192.168.0.1) → **Advanced → Wireless → Guest Network**
2. Activează pe **2.4 GHz** (⚠️ majoritatea IoT-urilor, Tuya/Espressif, sunt doar 2.4 GHz) + nume ex. `Casa-IoT` + parolă tare
3. **DEBIFEAZĂ „Allow guests to access my local network"** ← pasul cheie (izolarea de LAN-ul principal)
4. (opțional) debifează „Allow guests to see each other" — dar lasă-l bifat dacă ai hub + senzori care-și vorbesc
5. Save → reconectează device-urile IoT la `Casa-IoT`

**Ce muți:** Tuya/Espressif (becuri/prize/senzori), Roborock (aspirator), Viessmann (centrala), BSH (electrocasnic), Xiaomi, Seongji (detector gaz) — controlate din cloud, izolarea nu le strică.
**Decizi tu:** TV-uri + Google/Chromecast — dacă dai cast/DLNA/mirroring local de pe telefon, izolarea le rupe; ori le lași pe principal (accepți riscul), ori caști ținând telefonul pe `Casa-IoT`.
⚠️ **Împerechere:** multe device-uri se împerechează doar cu telefonul pe aceeași rețea → pui temporar telefonul pe `Casa-IoT`, împerechezi, apoi îl muți înapoi.
**Limită onestă:** Guest network ≠ VLAN adevărat (pt VLAN-uri fine ai nevoie de router cu VLAN / OpenWrt), dar pentru o casă e 80/20-ul perfect.

## DNS public — fix pentru „net lent / serviciu care nu merge / rețea instabilă"

**Simptom clasic:** un device (TV, telefon, PC) zice „rețea instabilă" / „nu ajung la serviciul X" / erori de download, **dar restul internetului merge**. De 9/10 ori = **DNS-ul ISP-ului** (lent sau care rezolvă prost anumite CDN-uri). *(Exact cazul TV-ului Samsung QN90C — update-ul pica cu „CURL23"; fix = DNS 8.8.8.8 direct pe TV.)*

**Fix:** pune un DNS public — pe device sau, mai bine, **la nivel de router** (beneficiază tot):
- **`1.1.1.1`** (Cloudflare) — de obicei cel mai rapid + cel mai bun la confidențialitate (nu loghează pe disc)
- **`8.8.8.8`** (Google) — la fel de solid
- Ideal: **primar `1.1.1.1`, secundar `8.8.8.8`** (redundanță).
- Router TP-Link: Advanced → Network → Internet (sau DHCP Server) → DNS manual.

**Ce face / ce NU face (onest):**
- ✅ Căutarea domeniilor devine rapidă (~30ms) și **de încredere** → paginile încep să se încarce mai repede (o pagină = 20-50 lookup-uri DNS), fără agățări.
- ❌ **NU crește banda** — download/streaming merg la aceeași viteză (DNS = doar căutarea inițială, nu transferul).
- Test rapid: `for r in 1.1.1.1 8.8.8.8; do dig +stats @$r google.com | grep "Query time"; done`
- Bonus securitate: DNS-ul ISP-ului poate fi manipulat (hijacking/redirect); un resolver public reputabil reduce riscul ăsta.

## TL;DR pentru situația ta
Ești în spatele NAT (internet = safe). LAN-ul e deschis intenționat pt testare — **OK cât timp:** (1) pui parole reale pe DB-uri, (2) dezactivezi UPnP + schimbi parola de admin la router, (3) IoT-urile pe rețea izolată. Riscul rămas = un device deja compromis din propria rețea, mitigat de parolele DB.
