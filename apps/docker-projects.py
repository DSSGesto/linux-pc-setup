#!/usr/bin/env python3
"""Proiecte Docker — dashboard cu containerele tale si porturile localhost.
Grupat pe proiect Compose. Deschide servicii web in browser, copiaza porturi db.
Actiuni per proiect: start/stop/restart, deschide folder/terminal/editor.
Toggle: arata containere oprite, ascunde servicii interne (db/redis)."""
import gi, re, subprocess, shutil, threading, json, os
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

APP_ID = "ro.gesto.DockerProjects"
CONFIG = os.path.expanduser("~/.config/docker-projects.json")

NONWEB = {5432, 6379, 3306, 1025, 11211, 27017, 1433, 5672, 9092, 2181, 26379}
DELIM = "\x1f"
FMT = (f'{{{{.Names}}}}{DELIM}{{{{.Label "com.docker.compose.project"}}}}{DELIM}'
       f'{{{{.Label "com.docker.compose.service"}}}}{DELIM}{{{{.Image}}}}{DELIM}'
       f'{{{{.State}}}}{DELIM}{{{{.Status}}}}{DELIM}'
       f'{{{{.Label "com.docker.compose.project.working_dir"}}}}{DELIM}{{{{.Ports}}}}')
PORT_RE = re.compile(r'(?:0\.0\.0\.0|127\.0\.0\.1):(\d+)->(\d+)/(tcp|udp)')

TERMS = [(["ptyxis", "--new-window", "-d"], True), (["kgx", "--working-directory"], False),
         (["gnome-terminal", "--working-directory"], False), (["konsole", "--workdir"], True)]
EDITORS = ["phpstorm", "code", "codium", "subl"]


def load_cfg():
    try:
        return json.load(open(CONFIG))
    except Exception:
        return {"auto": True, "show_stopped": False, "web_only": False}


def save_cfg(c):
    try:
        json.dump(c, open(CONFIG, "w"))
    except Exception:
        pass


def docker_ps(show_stopped):
    args = ["docker", "ps", "-a" if show_stopped else "", "--format", FMT]
    args = [a for a in args if a]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            return None, (r.stderr.strip() or "docker a returnat eroare")
    except FileNotFoundError:
        return None, "docker nu e instalat"
    except Exception as e:
        return None, str(e)

    projects = {}
    for line in r.stdout.splitlines():
        f = line.split(DELIM)
        if len(f) < 8:
            continue
        name, proj, svc, image, state, status, wdir, ports = f[:8]
        running = state == "running"
        if not proj and not running:
            continue  # containere moarte fara proiect -> junk, le sarim
        proj = proj or "(fără proiect)"
        pubs, seen = [], set()
        for hp, cp, proto in PORT_RE.findall(ports):
            if hp in seen:
                continue
            seen.add(hp)
            pubs.append((int(hp), int(cp), proto))
        pubs.sort()
        p = projects.setdefault(proj, {"wdir": wdir, "containers": []})
        if wdir and not p["wdir"]:
            p["wdir"] = wdir
        p["containers"].append({"name": name, "svc": svc or name, "image": image,
                                "running": running, "status": status, "ports": pubs})
    return projects, None


def icon_btn(icon, tip, cb, css=None):
    b = Gtk.Button(icon_name=icon, tooltip_text=tip, valign=Gtk.Align.CENTER,
                   css_classes=(css or ["flat"]))
    b.connect("clicked", lambda *_: cb())
    return b


class Win(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Proiecte Docker",
                         default_width=700, default_height=660)
        self.cfg = load_cfg()
        self.filter_text = ""
        self.auto_id = None
        self._groups = []

        tb = Adw.ToolbarView()
        hdr = Adw.HeaderBar()
        tb.add_top_bar(hdr)
        hdr.set_title_widget(Adw.WindowTitle(title="Proiecte Docker",
                                             subtitle="containere & porturi localhost"))

        hdr.pack_start(icon_btn("view-refresh-symbolic", "Reîmprospătează", self.refresh))
        self.tg_auto = Gtk.ToggleButton(icon_name="media-playback-start-symbolic",
                                        tooltip_text="Auto-refresh (5s)", active=self.cfg["auto"])
        self.tg_auto.connect("toggled", self.on_auto)
        hdr.pack_start(self.tg_auto)

        # toggle: arata si oprite
        self.tg_stopped = Gtk.ToggleButton(icon_name="view-reveal-symbolic",
                                           tooltip_text="Arată și containerele oprite",
                                           active=self.cfg["show_stopped"])
        self.tg_stopped.connect("toggled", self.on_toggle, "show_stopped")
        hdr.pack_end(self.tg_stopped)
        # toggle: doar web (ascunde db/redis/interne)
        self.tg_web = Gtk.ToggleButton(icon_name="web-browser-symbolic",
                                       tooltip_text="Doar servicii web (ascunde db/redis/smtp)",
                                       active=self.cfg["web_only"])
        self.tg_web.connect("toggled", self.on_toggle, "web_only")
        hdr.pack_end(self.tg_web)

        self.search = Gtk.SearchEntry(placeholder_text="caută proiect / serviciu / port…")
        self.search.set_size_request(210, -1)
        self.search.connect("search-changed", self.on_search)
        hdr.pack_end(self.search)

        self.toast = Adw.ToastOverlay()
        self.page = Adw.PreferencesPage()
        self.status = Adw.StatusPage(icon_name="network-server-symbolic",
                                     title="Se încarcă…", vexpand=True)
        self.stack = Gtk.Stack()
        self.stack.add_named(self.page, "list")
        self.stack.add_named(self.status, "empty")
        self.toast.set_child(self.stack)
        tb.set_content(self.toast)

        self.footer = Gtk.Label(margin_top=6, margin_bottom=6, css_classes=["dim-label"])
        tb.add_bottom_bar(self.footer)

        self.set_content(tb)
        self.refresh()
        if self.cfg["auto"]:
            self.start_auto()

    # --- toggles / auto ---
    def on_auto(self, b):
        b.set_icon_name("media-playback-start-symbolic" if b.get_active()
                        else "media-playback-pause-symbolic")
        self.cfg["auto"] = b.get_active(); save_cfg(self.cfg)
        (self.start_auto if b.get_active() else self.stop_auto)()

    def on_toggle(self, b, key):
        self.cfg[key] = b.get_active(); save_cfg(self.cfg)
        self.refresh()

    def start_auto(self):
        self.stop_auto()
        self.auto_id = GLib.timeout_add_seconds(5, lambda: (self.refresh(), True)[1])

    def stop_auto(self):
        if self.auto_id:
            GLib.source_remove(self.auto_id); self.auto_id = None

    def on_search(self, e):
        self.filter_text = e.get_text().lower().strip()
        self.refresh()

    # --- actiuni ---
    def open_url(self, url):
        subprocess.Popen(["xdg-open", url])
        self.toast.add_toast(Adw.Toast(title=f"Deschid {url}", timeout=2))

    def copy(self, text):
        self.get_clipboard().set(text)
        self.toast.add_toast(Adw.Toast(title=f"Copiat: {text}", timeout=2))

    def open_folder(self, d):
        if d:
            subprocess.Popen(["xdg-open", d])

    def open_term(self, d):
        if not d:
            return
        for base, sep_arg in TERMS:
            if shutil.which(base[0]):
                subprocess.Popen(base + [d] if sep_arg else base[:1] + [base[1] + "=" + d])
                return
        self.toast.add_toast(Adw.Toast(title="Niciun terminal găsit", timeout=2))

    def open_editor(self, d):
        if not d:
            return
        for e in EDITORS:
            if shutil.which(e):
                subprocess.Popen([e, d]); return
        self.toast.add_toast(Adw.Toast(title="Niciun editor găsit", timeout=2))

    def compose_action(self, verb, names, proj):
        self.toast.add_toast(Adw.Toast(title=f"{verb} {proj}…", timeout=1))

        def worker():
            try:
                subprocess.run(["docker", verb] + names, capture_output=True, timeout=90)
            except Exception:
                pass
            GLib.idle_add(self._done, verb, proj)
        threading.Thread(target=worker, daemon=True).start()

    def _done(self, verb, proj):
        self.toast.add_toast(Adw.Toast(title=f"{proj}: {verb} gata", timeout=2))
        self.refresh()
        return False

    # --- render ---
    def project_header(self, proj, wdir, names):
        box = Gtk.Box(spacing=2, valign=Gtk.Align.CENTER)
        if wdir:
            box.append(icon_btn("folder-open-symbolic", f"Deschide folder: {wdir}",
                                lambda: self.open_folder(wdir)))
            box.append(icon_btn("utilities-terminal-symbolic", "Deschide terminal aici",
                                lambda: self.open_term(wdir)))
            box.append(icon_btn("applications-engineering-symbolic", "Deschide în editor",
                                lambda: self.open_editor(wdir)))
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL, margin_start=4, margin_end=4)
        box.append(sep)
        box.append(icon_btn("media-playback-start-symbolic", "Start proiect",
                            lambda: self.compose_action("start", names, proj)))
        box.append(icon_btn("view-refresh-symbolic", "Restart proiect",
                            lambda: self.compose_action("restart", names, proj)))
        box.append(icon_btn("media-playback-stop-symbolic", "Stop proiect",
                            lambda: self.compose_action("stop", names, proj), css=["flat"]))
        return box

    def refresh(self):
        projects, err = docker_ps(self.cfg["show_stopped"])
        for g in self._groups:
            self.page.remove(g)
        self._groups = []

        if err is not None:
            self.status.set_icon_name("dialog-warning-symbolic")
            self.status.set_title("Docker indisponibil")
            self.status.set_description(err)
            self.stack.set_visible_child_name("empty")
            self.footer.set_text("")
            return False

        n_cont = n_ports = n_proj = 0
        for proj in sorted(projects):
            wdir = projects[proj]["wdir"]
            conts = projects[proj]["containers"]
            # toggle: doar web -> ascunde serviciile fara niciun port web
            if self.cfg["web_only"]:
                conts = [c for c in conts if any(p == "tcp" and cp not in NONWEB
                                                 for _, cp, p in c["ports"])]
            # filtru text
            if self.filter_text:
                ft = self.filter_text
                conts = [c for c in conts if ft in proj.lower() or ft in c["svc"].lower()
                         or ft in c["image"].lower()
                         or any(ft in str(hp) for hp, _, _ in c["ports"])]
            if not conts:
                continue
            n_proj += 1
            names = [c["name"] for c in conts]
            group = Adw.PreferencesGroup(title=proj)
            group.set_header_suffix(self.project_header(proj, wdir, names))
            for c in conts:
                n_cont += 1
                dot = ("🟢" if ("healthy" in c["status"] or "health" not in c["status"])
                       else "🟡") if c["running"] else "🔴"
                row = Adw.ActionRow(title=f"{dot}  {c['svc']}",
                                    subtitle=f"{c['image']} · {c['status']}")
                row.set_tooltip_text(c["name"])
                if not c["ports"]:
                    if not c["running"]:
                        row.set_subtitle(row.get_subtitle() + " · oprit")
                for hp, cp, proto in c["ports"]:
                    n_ports += 1
                    if proto == "tcp" and cp not in NONWEB:
                        scheme = "https" if cp in (443, 8443) else "http"
                        url = f"{scheme}://localhost:{hp}"
                        b = Gtk.Button(valign=Gtk.Align.CENTER, css_classes=["suggested-action"],
                                       tooltip_text=f"Deschide {url}",
                                       child=Gtk.Label(label=f"🌐 {hp}"))
                        b.connect("clicked", lambda *_, u=url: self.open_url(u))
                    else:
                        b = Gtk.Button(valign=Gtk.Align.CENTER, css_classes=["flat"],
                                       tooltip_text=f"Copiază localhost:{hp}  (→{cp} {proto})",
                                       child=Gtk.Label(label=f"⧉ {hp}", css_classes=["dim-label"]))
                        b.connect("clicked", lambda *_, t=f"localhost:{hp}": self.copy(t))
                    row.add_suffix(b)
                group.add(row)
            self.page.add(group)
            self._groups.append(group)

        if n_proj == 0:
            self.status.set_icon_name("network-server-symbolic")
            self.status.set_title("Niciun container" + (" pornit" if not self.cfg["show_stopped"] else ""))
            self.status.set_description("Pornește un proiect (docker compose up) și apasă refresh."
                                        if not self.filter_text else "Nimic care să se potrivească.")
            self.stack.set_visible_child_name("empty")
        else:
            self.stack.set_visible_child_name("list")
        flags = []
        if self.cfg["web_only"]:
            flags.append("doar web")
        if self.cfg["show_stopped"]:
            flags.append("+oprite")
        self.footer.set_text(f"{n_proj} proiecte · {n_cont} containere · {n_ports} porturi"
                             + ("  ·  " + " · ".join(flags) if flags else ""))
        return False


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        (self.props.active_window or Win(self)).present()


if __name__ == "__main__":
    App().run(None)
