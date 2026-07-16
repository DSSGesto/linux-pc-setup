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
