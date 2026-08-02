# Transfer rapid de fișiere Pixel 8 Pro ↔ PC prin USB (adb, nu MTP)

> **Telefon:** Google Pixel 8 Pro — port **USB 3.2 Gen 1** (plafon **5 Gbps**; cablul USB4/240W nu-l poate depăși, limita e a telefonului)
> **Soluția:** `adb pull`/`adb push` în loc de MTP (Nautilus). **Măsurat pe același cablu: MTP ~27–33 MB/s · adb pull ~188 MB/s · adb push ~218 MB/s** — de ~6–7× mai rapid.
> **Instalare:** platform-tools **37.0.1**, user-space în `~/.local/opt/platform-tools`, symlink `~/.local/bin/adb` — fără sudo; accesul la USB vine din ACL-ul `uaccess` (sesiune locală), nu din reguli udev proprii.

---

## Setup (o singură dată)

1. Pe telefon: **Developer options → USB debugging** activat.
2. Conectezi cablul, rulezi `adb devices` — pe telefon apare promptul de **autorizare a PC-ului** (bifează „Always allow"). Până accepți, device-ul apare `unauthorized`.
3. Modul USB al telefonului poate rămâne pe „Charging" — adb nu are nevoie de „File transfer" (acela e doar pentru MTP).

## Utilizare

```bash
adb devices                                # trebuie: <serial>  device
adb pull /sdcard/DCIM/Camera ~/Poze        # toate pozele/clipurile din cameră
adb pull /sdcard/Download ~/Descarcari     # folderul Download
adb push film.mkv /sdcard/Movies/          # PC → telefon
adb shell ls /sdcard                       # explorare rapidă a stocării
```

- `pull`/`push` iau fișiere sau foldere întregi, recursiv, cu progres per fișier.
- MTP (File transfer în Nautilus) rămâne OK pentru un fișier-două, prin clickuri; pentru foldere mari (backup cameră, filmări 4K) folosește adb.

## Capcane

- **După transferuri mari legătura se poate re-enumera scurt** — o comandă pică cu eroare de device, apoi legătura revine singură. Repeți comanda; `adb pull` reia fișierele lipsă (nu strică ce a copiat deja).
- Dacă `adb devices` arată `unauthorized` → n-ai acceptat promptul pe telefon (pasul 2).
- Update: descarci arhiva nouă de platform-tools peste `~/.local/opt/platform-tools` — symlink-ul din `~/.local/bin` rămâne valabil.
