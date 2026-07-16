#!/usr/bin/env python3
"""Servere Localhost — mic tool GTK4/libadwaita care arata ce asculta pe masina.
Sursa: `ss -tlnpH` / `ss -ulnpH`. Deschide serverele web in browser. Auto-refresh."""
import gi, re, os, pwd, subprocess
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio, Pango

APP_ID = "ro.gesto.LocalhostServers"

# porturi tipice de web -> le marcam ca "deschide in browser" cu prioritate
WEB_PORTS = {80, 443, 3000, 3001, 4200, 5000, 5001, 5173, 5174, 8000, 8008,
             8080, 8081, 8443, 8888, 9000, 9090, 9200, 3939, 19001, 631}
# porturi clar NON-web -> nu aratam butonul de browser
NONWEB_PORTS = {22, 25, 53, 3306, 5432, 6379, 11211, 27017, 27060, 123, 5353}

PROC_RE = re.compile(r'\("([^"]+)",pid=(\d+)')


def split_addr_port(s):
    """Desparte 'addr:port' gestionand IPv6 [::1]:80 si sufixe %iface."""
    if s.rsplit(":", 1)[-1].isdigit():
        addr, port = s.rsplit(":", 1)
    else:
        return s, ""
    addr = addr.strip("[]")
    return addr, port


def proc_info(pid):
    """user + comanda completa din /proc/<pid>."""
    user, cmd = "", ""
    try:
        user = pwd.getpwuid(os.stat(f"/proc/{pid}").st_uid).pw_name
    except Exception:
        pass
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            cmd = f.read().replace(b"\0", b" ").decode(errors="replace").strip()
    except Exception:
        pass
    return user, cmd


def collect(admin=False):
    """Returneaza lista de servere care asculta."""
    rows, seen = [], set()
    for proto, flag in (("tcp", "-tlnpH"), ("udp", "-ulnpH")):
        cmd = (["pkexec"] if admin else []) + ["ss", flag]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
        except Exception:
            continue
        for line in out.splitlines():
            p = line.split()
            if len(p) < 4:
                continue
            # tcp: State RecvQ SendQ Local Peer Proc ; udp la fel (State=UNCONN)
            local = p[3]
            addr, port = split_addr_port(local)
            if not port:
                continue
            procpart = " ".join(p[5:]) if len(p) > 5 else line
            m = PROC_RE.search(procpart)
            name = m.group(1) if m else ""
            pid = m.group(2) if m else ""
            user, fullcmd = proc_info(pid) if pid else ("", "")
            key = (proto, addr, port, pid)
            if key in seen:
                continue
            seen.add(key)
            # scope
            if addr in ("127.0.0.1", "::1", "127.0.0.54"):
                scope = "localhost"
            elif addr in ("0.0.0.0", "*", "::"):
                scope = "toate interfetele"
            else:
                scope = addr
            rows.append({
                "proto": proto, "addr": addr, "port": int(port), "scope": scope,
                "name": name or "—", "pid": pid, "user": user, "cmd": fullcmd,
            })
    rows.sort(key=lambda r: (r["proto"] != "tcp", r["port"]))
    return rows


class Win(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Servere Localhost",
                         default_width=720, default_height=620)
        self.admin = False
        self.filter_text = ""
        self.auto_id = None

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        toolbar.add_top_bar(header)

        title = Adw.WindowTitle(title="Servere Localhost", subtitle="ce asculta pe aceasta masina")
        header.set_title_widget(title)
        self.title = title

        # refresh
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Reimprospateaza")
        btn_refresh.connect("clicked", lambda *_: self.refresh())
        header.pack_start(btn_refresh)

        # auto-refresh toggle
        self.tg_auto = Gtk.ToggleButton(icon_name="media-playback-start-symbolic",
                                        tooltip_text="Auto-refresh (3s)", active=True)
        self.tg_auto.connect("toggled", self.on_auto)
        header.pack_start(self.tg_auto)

        # admin toggle (pkexec) — ca sa vezi si procesele altor useri
        self.tg_admin = Gtk.ToggleButton(icon_name="channel-secure-symbolic",
                                         tooltip_text="Arata toate procesele (cere parola)")
        self.tg_admin.connect("toggled", self.on_admin)
        header.pack_end(self.tg_admin)

        # search
        self.search = Gtk.SearchEntry(placeholder_text="filtreaza dupa port sau proces…")
        self.search.set_hexpand(False)
        self.search.set_size_request(220, -1)
        self.search.connect("search-changed", self.on_search)
        header.pack_end(self.search)

        # continut
        self.status = Adw.StatusPage(icon_name="network-server-symbolic",
                                     title="Se incarca…", vexpand=True)
        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,
                                   css_classes=["boxed-list"], margin_top=12,
                                   margin_bottom=12, margin_start=12, margin_end=12)
        clamp = Adw.Clamp(maximum_size=760, child=self.listbox)
        self.scroller = Gtk.ScrolledWindow(vexpand=True, child=clamp)

        self.stack = Gtk.Stack()
        self.stack.add_named(self.scroller, "list")
        self.stack.add_named(self.status, "empty")
        toolbar.set_content(self.stack)

        # bara de jos: numar servere
        self.footer = Gtk.Label(margin_top=6, margin_bottom=6, css_classes=["dim-label"])
        toolbar.add_bottom_bar(self.footer)

        self.set_content(toolbar)
        self.refresh()
        self.start_auto()

    # --- actiuni ---
    def on_auto(self, btn):
        btn.set_icon_name("media-playback-start-symbolic" if btn.get_active()
                          else "media-playback-pause-symbolic")
        if btn.get_active():
            self.start_auto(); self.refresh()
        else:
            self.stop_auto()

    def start_auto(self):
        self.stop_auto()
        self.auto_id = GLib.timeout_add_seconds(3, self._tick)

    def stop_auto(self):
        if self.auto_id:
            GLib.source_remove(self.auto_id); self.auto_id = None

    def _tick(self):
        self.refresh()
        return True

    def on_admin(self, btn):
        self.admin = btn.get_active()
        self.refresh()

    def on_search(self, entry):
        self.filter_text = entry.get_text().lower()
        self.refresh()

    def open_url(self, url):
        try:
            subprocess.Popen(["xdg-open", url])
        except Exception:
            pass

    # --- render ---
    def refresh(self):
        try:
            rows = collect(self.admin)
        except Exception as e:
            rows = []
        # filtru
        if self.filter_text:
            f = self.filter_text
            rows = [r for r in rows if f in str(r["port"]) or f in r["name"].lower()
                    or f in r["proto"]]
        # goleste lista
        child = self.listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.listbox.remove(child)
            child = nxt

        if not rows:
            self.status.set_title("Niciun server activ" if not self.filter_text
                                  else "Nimic care sa se potriveasca")
            self.status.set_description("Nu asculta nimic pe localhost acum."
                                        if not self.filter_text else None)
            self.stack.set_visible_child_name("empty")
        else:
            for r in rows:
                self.listbox.append(self.make_row(r))
            self.stack.set_visible_child_name("list")

        n_tcp = sum(1 for r in rows if r["proto"] == "tcp")
        n_udp = len(rows) - n_tcp
        self.footer.set_text(f"{len(rows)} servere  ·  {n_tcp} TCP · {n_udp} UDP"
                             + ("  ·  vedere admin" if self.admin else ""))
        return False

    def make_row(self, r):
        row = Adw.ActionRow()
        badge = "TCP" if r["proto"] == "tcp" else "UDP"
        row.set_title(f"<b>{r['port']}</b>  ·  {GLib.markup_escape_text(r['name'])}")
        row.set_use_markup(True)
        sub = f"{badge} · {r['scope']}"
        if r["pid"]:
            sub += f" · PID {r['pid']}"
        if r["user"]:
            sub += f" · {r['user']}"
        row.set_subtitle(GLib.markup_escape_text(sub))
        if r["cmd"]:
            row.set_tooltip_text(r["cmd"])

        icon = Gtk.Image(icon_name=("network-transmit-receive-symbolic"
                                    if r["proto"] == "tcp" else "network-wireless-symbolic"))
        row.add_prefix(icon)

        # buton deschide in browser pt porturi web
        is_web = r["proto"] == "tcp" and r["port"] not in NONWEB_PORTS and (
            r["port"] in WEB_PORTS or r["port"] >= 1024)
        if is_web:
            scheme = "https" if r["port"] in (443, 8443) else "http"
            url = f"{scheme}://127.0.0.1:{r['port']}"
            b = Gtk.Button(icon_name="web-browser-symbolic", valign=Gtk.Align.CENTER,
                           tooltip_text=f"Deschide {url}", css_classes=["flat"])
            b.connect("clicked", lambda *_, u=url: self.open_url(u))
            row.add_suffix(b)
        return row


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        w = self.props.active_window or Win(self)
        w.present()


if __name__ == "__main__":
    App().run(None)
