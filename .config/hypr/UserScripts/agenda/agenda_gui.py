#!/usr/bin/env python3
# Agenda / Météo pour Waybar — modes : menu (déroulant sous la date) | mini | grand [AAAA-MM-JJ] | meteo | ajout
import sys, os, json, threading, subprocess, calendar, urllib.request, datetime as dt
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

MODE = sys.argv[1] if len(sys.argv) > 1 else "mini"
GLib.set_prgname({"mini": "agenda-mini", "grand": "agenda-grand", "meteo": "meteo-carte", "ajout": "agenda-ajout", "menu": "agenda-menu"}.get(MODE, "agenda-mini"))
HERE = os.path.dirname(os.path.realpath(__file__))
V = Gtk.Orientation.VERTICAL
MOIS = ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"]
JOURS = ["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"]

def css():
    p = Gtk.CssProvider()
    try: p.load_from_path(os.path.join(HERE, "style.css"))
    except Exception as e: print("CSS :", e)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)

def cls(w, *noms):
    for n in noms: w.get_style_context().add_class(n)
    return w

def label(txt, *noms, x=0.5):
    return cls(Gtk.Label(label=txt, xalign=x), *noms)

def carte(inner, *noms, marge=10):
    if hasattr(inner, "set_border_width"): inner.set_border_width(marge)
    else:   # un simple Label n'a pas de bordure : on utilise des marges
        for c in ("top", "bottom", "start", "end"): getattr(inner, "set_margin_" + c)(marge)
    e = cls(Gtk.EventBox(), *noms); e.add(inner); return e

def fenetre(titre, w, h):
    win = Gtk.Window(title=titre); win.set_default_size(w, h)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    return win

def evenements(debut, fin):
    res = {}
    try:
        out = subprocess.run(["khal", "list", "--day-format", "", "--format", "{start-date-long}|{start-time}|{title}|{location}",
                              debut.strftime("%d/%m/%Y"), fin.strftime("%d/%m/%Y")],
                             capture_output=True, text=True, timeout=10).stdout
    except Exception as e:
        print("khal :", e); return res
    for ligne in out.splitlines():
        p = ligne.split("|", 3)                       # date | heure | titre | salle (📍, vide si aucune)
        if len(p) < 3: continue
        if len(p) == 4 and p[3].strip(): p[2] = p[2].strip() + "  📍 " + p[3].strip()
        try: d = dt.datetime.strptime(p[0].strip(), "%d/%m/%Y").date()
        except ValueError: continue
        h = p[1].strip()
        res.setdefault(d, []).append((h + "  " if h else "") + p[2].strip())
    return res

# ---------- Super Productivity : tâches planifiées (API locale, la même que le module de la barre) ----------
def _sp():
    import importlib.util
    try:
        f = os.path.expanduser("~/.config/hypr/UserScripts/superprod/sp-waybar.py")
        spec = importlib.util.spec_from_file_location("spwaybar", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m
    except Exception as e:
        print("SP :", e); return None
SP = _sp()

def planning(debut, fin):
    """{date: [(heure, titre, id), …]} des tâches SP non faites prévues entre debut et fin · None si SP est fermé."""
    if not SP: return None
    try: taches = SP.api("GET", "/tasks") or []
    except Exception as e:
        print("SP :", e); return None
    res = {}
    for t in taches:
        if not isinstance(t, dict) or t.get("isDone") or not t.get("title"): continue
        h = ""; d = None
        if t.get("dueWithTime"):
            x = dt.datetime.fromtimestamp(t["dueWithTime"] / 1000); d = x.date(); h = x.strftime("%H:%M")
        elif t.get("dueDay"):
            try: d = dt.date.fromisoformat(t["dueDay"])
            except ValueError: pass
        if d and debut <= d <= fin: res.setdefault(d, []).append((h, t["title"], t.get("id")))
    for d in res: res[d].sort(key=lambda e: (e[0] == "", e[0]))
    return res

def demarrer(_b, tid, titre):
    try:
        SP.api("POST", f"/tasks/{tid}/start", {}); SP.rafraichir()
        subprocess.Popen(["notify-send", "-a", "Super Productivity", "▶ Tâche démarrée", titre])
    except Exception as e:
        subprocess.Popen(["notify-send", "-a", "Super Productivity", "❌ Impossible de démarrer", SP.cause(e) if SP else str(e)])


def bandeau_resume():
    """☀️ une ligne du résumé du jour, clic = la fenêtre du résumé (remplie en fond pour ne rien ralentir)"""
    import threading, importlib.util
    lab = Gtk.Label(label="☀️ …", xalign=0); lab.get_style_context().add_class("bandeau")
    ev = Gtk.EventBox(); ev.add(lab); ev.set_tooltip_text("Résumé du jour (clic pour l'ouvrir)")
    f = os.path.expanduser("~/.config/hypr/UserScripts/Resume.py")
    ev.connect("button-press-event", lambda *_: subprocess.Popen([sys.executable, f], start_new_session=True))
    def run():
        try:
            spec = importlib.util.spec_from_file_location("resume", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            t = m.ligne()
        except Exception as e: t = "☀️ Résumé du jour (clic pour l'ouvrir)"
        GLib.idle_add(lab.set_text, t)
    threading.Thread(target=run, daemon=True).start()
    return ev

class Mini:
    def __init__(self):
        self.auj = dt.date.today(); self.a, self.m = self.auj.year, self.auj.month
        self.win = fenetre("Calendrier", 320, 340)
        box = Gtk.Box(orientation=V, spacing=8); box.set_border_width(14)
        tete = Gtk.Box(spacing=6)
        b1 = cls(Gtk.Button(label="‹"), "nav"); b2 = cls(Gtk.Button(label="›"), "nav")
        self.titre = label("", "title")
        b1.connect("clicked", lambda *_: self.decale(-1)); b2.connect("clicked", lambda *_: self.decale(1))
        tete.pack_start(b1, False, False, 0); tete.pack_start(self.titre, True, True, 0); tete.pack_start(b2, False, False, 0)
        self.grille = Gtk.Grid(column_homogeneous=True, row_spacing=3, column_spacing=3)
        ev = evenements(self.auj, self.auj + dt.timedelta(days=1)).get(self.auj, [])
        pl = planning(self.auj, self.auj)
        sp = "" if pl is None else f" · ✅ {len(pl.get(self.auj, []))} tâche(s) Super Productivity"
        pied = label("Aujourd'hui · " + (", ".join(ev) if ev else "aucun événement") + sp, "foot", x=0); pied.set_line_wrap(True)
        for w in (tete, self.grille, Gtk.Separator(), pied): box.pack_start(w, False, False, 0)
        self.win.add(box); self.remplir(); self.win.show_all()
    def decale(self, n):
        m = self.m - 1 + n; self.a += m // 12; self.m = m % 12 + 1; self.remplir()
    def remplir(self):
        for c in self.grille.get_children(): self.grille.remove(c)
        self.titre.set_text(f"{MOIS[self.m-1]} {self.a}")
        for i, j in enumerate(["lu","ma","me","je","ve","sa","di"]): self.grille.attach(label(j, "dow"), i, 0, 1, 1)
        premier = dt.date(self.a, self.m, 1); n = calendar.monthrange(self.a, self.m)[1]
        ev = evenements(premier, premier + dt.timedelta(days=n))
        for d in range(1, n + 1):
            jour = dt.date(self.a, self.m, d); pos = premier.weekday() + d - 1
            b = cls(Gtk.Button(label=str(d)), "day")
            if jour == self.auj: cls(b, "today")
            if jour in ev: cls(b, "has-event"); b.set_tooltip_text("\n".join(ev[jour]))
            b.connect("clicked", self.ouvrir, jour)
            self.grille.attach(b, pos % 7, 1 + pos // 7, 1, 1)
        self.grille.show_all()
    def ouvrir(self, _b, jour):
        subprocess.Popen([sys.executable, os.path.realpath(__file__), "grand", jour.isoformat()], start_new_session=True)
        Gtk.main_quit()

class Deroule:
    """📅 clic sur la date : menu déroulant sous la pastille (calendrier du mois + la journée choisie) · Échap, re-clic ou ✕ = fermer"""
    AIDE = ("Un point vert sous un jour = quelque chose de prévu. Clic sur un jour = sa journée s'affiche dessous "
            "(rendez-vous de l'agenda + tâches Super Productivity).\n+ Nouveau = un rendez-vous ou une tâche · "
            "↗ Grand agenda = la grande fenêtre, sur le jour choisi · clic droit sur la date = bloc-notes.")
    def __init__(self):
        import deroulant
        self.auj = dt.date.today(); self.sel = self.auj; self.a, self.m = self.auj.year, self.auj.month
        self.win = fenetre("Agenda", 330, 10); cls(self.win, "menu-agenda"); self.win.set_size_request(330, -1)
        deroulant.poser(self.win, 330, "agenda-menu", echap=False)        # Échap déjà géré par fenetre()
        self.win.set_app_paintable(True)
        box = Gtk.Box(orientation=V, spacing=8); box.set_border_width(12)
        tete = Gtk.Box(spacing=6); tete.pack_start(label("📅 Agenda", "title", x=0), True, True, 0)
        bx = cls(Gtk.Button(label="✕"), "fermer"); bx.set_tooltip_text("Fermer (Échap ou re-clic sur la date)")
        bx.connect("clicked", lambda *_: Gtk.main_quit()); tete.pack_end(bx, False, False, 0)
        explic = label(self.AIDE, "muted", x=0); explic.set_line_wrap(True); explic.set_max_width_chars(40); explic.set_no_show_all(True)
        aide = Gtk.Button(label="❓ Comment ça marche ?"); aide.connect("clicked", lambda *_: explic.set_visible(not explic.get_visible()))
        nav = Gtk.Box(spacing=6)
        b1 = cls(Gtk.Button(label="‹"), "nav"); b2 = cls(Gtk.Button(label="›"), "nav"); self.titre = label("", "title")
        b1.set_tooltip_text("Mois précédent"); b2.set_tooltip_text("Mois suivant")
        b1.connect("clicked", lambda *_: self.decale(-1)); b2.connect("clicked", lambda *_: self.decale(1))
        nav.pack_start(b1, False, False, 0); nav.pack_start(self.titre, True, True, 0); nav.pack_start(b2, False, False, 0)
        self.grille = Gtk.Grid(column_homogeneous=True, row_spacing=3, column_spacing=3)
        self.jour = Gtk.Box(orientation=V, spacing=4)
        pied = Gtk.Box(spacing=6)
        nv = cls(Gtk.Button(label="+ Nouveau"), "accent"); nv.set_tooltip_text("Ajouter un rendez-vous ou une tâche Super Productivity")
        nv.connect("clicked", lambda *_: (subprocess.Popen([sys.executable, os.path.realpath(__file__), "ajout"], start_new_session=True), Gtk.main_quit()))
        gd = Gtk.Button(label="↗ Grand agenda"); gd.set_tooltip_text("La grande fenêtre de l'agenda, sur le jour choisi")
        gd.connect("clicked", lambda *_: (subprocess.Popen([sys.executable, os.path.realpath(__file__), "grand", self.sel.isoformat()], start_new_session=True), Gtk.main_quit()))
        pied.pack_start(nv, True, True, 0); pied.pack_start(gd, True, True, 0)
        for w in (tete, aide, explic, nav, self.grille, Gtk.Separator(), self.jour, pied): box.pack_start(w, False, False, 0)
        self.win.add(carte(box, "deroule", marge=12))
        self.remplir(); self.win.show_all()
    def decale(self, n):
        m = self.m - 1 + n; self.a += m // 12; self.m = m % 12 + 1; self.remplir()
    def choisir(self, _b, jour): self.sel = jour; self.remplir()
    def remplir(self):
        for c in self.grille.get_children(): self.grille.remove(c)
        self.titre.set_text(f"{MOIS[self.m-1]} {self.a}")
        for i, j in enumerate(["lu","ma","me","je","ve","sa","di"]): self.grille.attach(label(j, "dow"), i, 0, 1, 1)
        premier = dt.date(self.a, self.m, 1); n = calendar.monthrange(self.a, self.m)[1]; fin = premier + dt.timedelta(days=n - 1)
        ev = evenements(premier, fin + dt.timedelta(days=1)); pl = planning(premier, fin) or {}
        for d in range(1, n + 1):
            jour = dt.date(self.a, self.m, d); pos = premier.weekday() + d - 1
            b = cls(Gtk.Button(label=str(d)), "day")
            if jour == self.auj: cls(b, "today")
            if jour == self.sel and jour != self.auj: cls(b, "selected")
            if jour in ev or jour in pl:
                cls(b, "has-event"); b.set_tooltip_text("\n".join(ev.get(jour, []) + ["✅ " + t for _h, t, _i in pl.get(jour, [])]))
            b.connect("clicked", self.choisir, jour)
            self.grille.attach(b, pos % 7, 1 + pos // 7, 1, 1)
        self.grille.show_all()
        for c in self.jour.get_children(): self.jour.remove(c)
        js = self.sel
        nom = "Aujourd'hui" if js == self.auj else ("Demain" if js == self.auj + dt.timedelta(days=1) else JOURS[js.weekday()].capitalize())
        self.jour.pack_start(label(f"{nom}, {js.day} {MOIS[js.month-1]}", "title", x=0), False, False, 0)
        lignes = [(e.split("  ", 1) if "  " in e else ("journée", e)) for e in evenements(js, js + dt.timedelta(days=1)).get(js, [])]
        lignes += [(h or "—", "✅ " + t) for h, t, _i in (planning(js, js) or {}).get(js, [])]
        for h, t in lignes or [("", "Rien de prévu")]:
            r = Gtk.Box(spacing=8); r.pack_start(label(h, "heure", x=0), False, False, 0)
            tl = label(t, "jour-ligne", x=0); tl.set_line_wrap(True); r.pack_start(tl, True, True, 0); self.jour.pack_start(r, False, False, 0)
        self.jour.show_all(); self.win.resize(330, 10)

class Grand:
    def __init__(self, sel):
        self.auj = dt.date.today(); self.sel = sel; self.ev = {}
        self.win = fenetre("Agenda", 1100, 720)
        box = Gtk.Box(orientation=V, spacing=10); box.set_border_width(16)
        tete = Gtk.Box(spacing=6)
        prec = cls(Gtk.Button(label="‹"), "nav"); suiv = cls(Gtk.Button(label="›"), "nav")
        self.titre = label("", "title-big", x=0)
        auj = Gtk.Button(label="Aujourd'hui"); nouv = cls(Gtk.Button(label="+ Nouveau"), "accent")
        prec.connect("clicked", lambda *_: self.mois(-1)); suiv.connect("clicked", lambda *_: self.mois(1))
        auj.connect("clicked", lambda *_: self.choisir(self.auj)); nouv.connect("clicked", lambda *_: self.nouveau(self.sel))
        tete.pack_start(prec, False, False, 0); tete.pack_start(self.titre, False, False, 8); tete.pack_start(suiv, False, False, 0)
        notes = Gtk.Button(label="📝 Notes"); notes.set_tooltip_text("Ouvrir le bloc-notes")
        notes.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.expanduser("~/.config/hypr/UserScripts/Notes.py")], start_new_session=True))
        aide = Gtk.Button(label="❓"); aide.set_tooltip_text("Comment ça marche ? · rendez-vous, tâches Super Productivity, résumé du jour"); aide.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.expanduser("~/.config/hypr/UserScripts/Guide.py"), "agenda"], start_new_session=True))
        prec.set_tooltip_text("Mois précédent"); suiv.set_tooltip_text("Mois suivant"); auj.set_tooltip_text("Revenir à aujourd'hui")
        nouv.set_tooltip_text("Ajouter un rendez-vous (agenda) ou une tâche Super Productivity")
        tete.pack_end(aide, False, False, 0); tete.pack_end(nouv, False, False, 0); tete.pack_end(notes, False, False, 0); tete.pack_end(auj, False, False, 0)
        corps = Gtk.Box(spacing=12)
        self.grille = Gtk.Grid(column_homogeneous=True, row_spacing=4, column_spacing=4, hexpand=True, vexpand=True)
        cote = Gtk.Box(orientation=V, spacing=8)
        self.cote_titre = label("", "title", x=0); self.cote_liste = Gtk.Box(orientation=V, spacing=6)
        ajout = Gtk.Button(label="+ Ajouter ce jour"); ajout.set_tooltip_text("Un rendez-vous ou une tâche pour le jour choisi"); ajout.connect("clicked", lambda *_: self.nouveau(self.sel))
        cote.pack_start(self.cote_titre, False, False, 0); cote.pack_start(self.cote_liste, False, False, 0); cote.pack_end(ajout, False, False, 0)
        c = carte(cote, "side", marge=12); c.set_size_request(270, -1)
        corps.pack_start(self.grille, True, True, 0); corps.pack_start(c, False, False, 0)
        box.pack_start(bandeau_resume(), False, False, 0)
        box.pack_start(tete, False, False, 0); box.pack_start(corps, True, True, 0)
        self.win.add(box); self.remplir(); self.win.show_all()
    def mois(self, n):
        m = self.sel.month - 1 + n; self.choisir(dt.date(self.sel.year + m // 12, m % 12 + 1, 1))
    def choisir(self, j): self.sel = j; self.remplir()
    def remplir(self):
        for c in self.grille.get_children(): self.grille.remove(c)
        a, m = self.sel.year, self.sel.month
        self.titre.set_text(f"{MOIS[m-1].capitalize()} {a}")
        for i, j in enumerate(JOURS): self.grille.attach(label(j[:3] + ".", "dow"), i, 0, 1, 1)
        premier = dt.date(a, m, 1); n = calendar.monthrange(a, m)[1]
        self.ev = evenements(premier, premier + dt.timedelta(days=n))
        self.sp = planning(premier, premier + dt.timedelta(days=n))
        for d in range(1, n + 1):
            jour = dt.date(a, m, d); pos = premier.weekday() + d - 1
            b = cls(Gtk.Button(), "cell"); b.set_size_request(-1, 92)
            if jour == self.auj: cls(b, "today")
            if jour == self.sel: cls(b, "selected")
            v = Gtk.Box(orientation=V, spacing=2); v.set_valign(Gtk.Align.START)
            v.pack_start(label(str(d), "num", x=0), False, False, 0)
            evs = self.ev.get(jour, [])
            sps = (self.sp or {}).get(jour, [])
            puces = [(e, "chip") for e in evs] + [(("✅ " + (h + "  " if h else "") + t), "chip-sp") for h, t, _ in sps]
            for e, c in puces[:3]:
                l = label(e, c, x=0); l.set_ellipsize(Pango.EllipsizeMode.END); v.pack_start(l, False, False, 0)
            if len(puces) > 3: v.pack_start(label(f"+{len(puces)-3}", "more", x=0), False, False, 0)
            b.add(v); b.connect("clicked", lambda _b, j=jour: self.choisir(j))
            self.grille.attach(b, pos % 7, 1 + pos // 7, 1, 1)
        self.grille.show_all(); self.remplir_cote()
    def remplir_cote(self):
        for c in self.cote_liste.get_children(): self.cote_liste.remove(c)
        j = self.sel
        self.cote_titre.set_text(f"{JOURS[j.weekday()].capitalize()} {j.day} {MOIS[j.month-1]}")
        evs = self.ev.get(j, [])
        self.cote_liste.pack_start(label("📅 Rendez-vous", "section", x=0), False, False, 0)
        if not evs: self.cote_liste.pack_start(label("Aucun événement", "muted", x=0), False, False, 0)
        for e in evs:
            l = label(e, x=0); l.set_line_wrap(True); self.cote_liste.pack_start(carte(l, "event", marge=7), False, False, 0)
        self.cote_liste.pack_start(label("✅ Planifié dans Super Productivity", "section", x=0), False, False, 4)
        if self.sp is None:
            self.cote_liste.pack_start(label("Super Productivity fermé", "muted", x=0), False, False, 0)
        else:
            sps = self.sp.get(j, [])
            if not sps: self.cote_liste.pack_start(label("Rien de planifié", "muted", x=0), False, False, 0)
            for h, t, tid in sps:
                ligne = Gtk.Box(spacing=6)
                l = label((h or "—") + "  " + t, x=0); l.set_line_wrap(True)
                ligne.pack_start(l, True, True, 0)
                if tid:
                    b = cls(Gtk.Button(label="▶"), "play"); b.set_tooltip_text("Démarrer cette tâche dans Super Productivity")
                    b.connect("clicked", demarrer, tid, t); ligne.pack_end(b, False, False, 0)
                self.cote_liste.pack_start(carte(ligne, "task", marge=6), False, False, 0)
        dem = j + dt.timedelta(days=1)
        n_ev = len(self.ev.get(dem, [])); n_sp = len((self.sp or {}).get(dem, []))
        if dem.month == j.month:
            self.cote_liste.pack_start(label(f"Demain : {n_ev} rendez-vous · {n_sp} tâche(s)", "muted", x=0), False, False, 6)
        self.cote_liste.show_all()
    def nouveau(self, jour):
        d = Gtk.Dialog(title="Nouvel événement", transient_for=self.win, modal=True)
        d.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Ajouter", Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        g = Gtk.Grid(row_spacing=8, column_spacing=10); g.set_border_width(14)
        ch = {}
        for i, (k, t, val) in enumerate([("titre", "Titre", ""), ("date", "Date (jj/mm/aaaa)", jour.strftime("%d/%m/%Y")),
                                         ("debut", "Début (hh:mm, vide = journée)", ""), ("fin", "Fin (hh:mm, optionnel)", "")]):
            e = Gtk.Entry(text=val, activates_default=True, hexpand=True); ch[k] = e
            g.attach(label(t, x=0), 0, i, 1, 1); g.attach(e, 1, i, 1, 1)
        d.get_content_area().add(g); d.show_all()
        if d.run() == Gtk.ResponseType.OK and ch["titre"].get_text().strip():
            date, deb, fin = (ch[k].get_text().strip() for k in ("date", "debut", "fin"))
            args = ["khal", "new", date] + ([deb] if deb else []) + ([fin] if deb and fin else []) + [ch["titre"].get_text().strip()]
            r = subprocess.run(args, capture_output=True, text=True)
            if r.returncode: print(r.stderr)
            try: self.sel = dt.datetime.strptime(date, "%d/%m/%Y").date()
            except ValueError: pass
        d.destroy(); self.remplir()

class Ajout:
    """➕ Ajout rapide (clic droit sur la date) : un rendez-vous dans l'agenda en ligne (CalDAV) ou une tâche Super Productivity (facultatif)."""
    def __init__(self):
        self.win = fenetre("Ajouter", 520, 380)
        box = Gtk.Box(orientation=V, spacing=10); box.set_border_width(18)
        box.pack_start(label("➕  Ajouter", "title-big", x=0), False, False, 0)
        # où ?
        ou = Gtk.Box(spacing=6)
        self.b_ag = cls(Gtk.ToggleButton(label="📅  Rendez-vous (agenda)"), "choix")
        self.b_sp = cls(Gtk.ToggleButton(label="✅  Tâche Super Productivity"), "choix")
        self.b_ag.set_active(True)
        self.b_ag.connect("toggled", self.bascule, self.b_sp); self.b_sp.connect("toggled", self.bascule, self.b_ag)
        ou.pack_start(self.b_ag, True, True, 0); ou.pack_start(self.b_sp, True, True, 0)
        box.pack_start(ou, False, False, 0)
        # titre
        self.titre = Gtk.Entry(placeholder_text="Titre (ex. Dentiste, Finir le CV…)", activates_default=True, hexpand=True)
        box.pack_start(self.titre, False, False, 0)
        # date + raccourcis
        ld = Gtk.Box(spacing=6)
        self.date = Gtk.Entry(text=dt.date.today().strftime("%d/%m/%Y"), activates_default=True, width_chars=11)
        ld.pack_start(label("Date", "muted", x=0), False, False, 0); ld.pack_start(self.date, False, False, 0)
        for t, n in (("Aujourd'hui", 0), ("Demain", 1), ("+ 1 semaine", 7)):
            b = Gtk.Button(label=t); b.connect("clicked", lambda _b, n=n: self.date.set_text((dt.date.today() + dt.timedelta(days=n)).strftime("%d/%m/%Y")))
            ld.pack_start(b, False, False, 0)
        box.pack_start(ld, False, False, 0)
        # heures
        lh = Gtk.Box(spacing=6)
        self.deb = Gtk.Entry(placeholder_text="14:00", activates_default=True, width_chars=6)
        self.fin = Gtk.Entry(placeholder_text="15:00", activates_default=True, width_chars=6)
        for w in (label("De", "muted"), self.deb, label("à", "muted"), self.fin, label("vide = toute la journée", "muted")):
            lh.pack_start(w, False, False, 0)
        box.pack_start(lh, False, False, 0)
        self.info = label("", "muted", x=0); self.info.set_line_wrap(True); box.pack_start(self.info, False, False, 0)
        # boutons
        bas = Gtk.Box(spacing=6)
        ann = Gtk.Button(label="Annuler"); ann.connect("clicked", lambda *_: Gtk.main_quit())
        ok = cls(Gtk.Button(label="Ajouter"), "accent"); ok.set_can_default(True); ok.connect("clicked", self.ajouter)
        bas.pack_end(ok, False, False, 0); bas.pack_end(ann, False, False, 0)
        box.pack_end(bas, False, False, 0)
        self.win.add(box); self.win.show_all(); ok.grab_default(); self.titre.grab_focus()
    def bascule(self, b, autre):
        if b.get_active(): autre.set_active(False)
        elif not autre.get_active(): b.set_active(True)
        sp = self.b_sp.get_active()
        self.fin.set_sensitive(not sp)
        self.info.set_text("La tâche ira dans Super Productivity, prévue ce jour-là (à l'heure de début si tu en mets une)." if sp else "")
    def ajouter(self, *_):
        t = self.titre.get_text().strip(); d = self.date.get_text().strip(); h1 = self.deb.get_text().strip(); h2 = self.fin.get_text().strip()
        if not t: self.info.set_text("⚠️ Il manque le titre"); return
        try: jour = dt.datetime.strptime(d, "%d/%m/%Y").date()
        except ValueError: self.info.set_text("⚠️ Date au format jj/mm/aaaa"); return
        if self.b_sp.get_active():
            if not SP: self.info.set_text("⚠️ Module Super Productivity introuvable"); return
            corps = {"title": t, "dueDay": jour.isoformat()}
            if h1:
                try: corps = {"title": t, "dueWithTime": int(dt.datetime.combine(jour, dt.datetime.strptime(h1, "%H:%M").time()).timestamp() * 1000)}
                except ValueError: self.info.set_text("⚠️ Heure au format hh:mm"); return
            try: SP.api("POST", "/tasks", corps); SP.rafraichir()
            except Exception as e: self.info.set_text("❌ " + SP.cause(e)); return
            subprocess.Popen(["notify-send", "-a", "Super Productivity", "✅ Tâche ajoutée", f"{t} · {d}{' ' + h1 if h1 else ''}"])
        else:
            args = ["khal", "new", d] + ([h1] if h1 else []) + ([h2] if h1 and h2 else []) + [t]
            r = subprocess.run(args, capture_output=True, text=True)
            if r.returncode: self.info.set_text("❌ " + (r.stderr.strip() or "khal a refusé")); return
            subprocess.Popen(["notify-send", "-a", "Agenda", "📅 Rendez-vous ajouté", f"{t} · {d}{' ' + h1 if h1 else ''}{'–' + h2 if h1 and h2 else ''}"])
        Gtk.main_quit()

def icone(code):
    c = int(code)
    if c == 113: return "☀️"
    if c == 116: return "⛅"
    if c in (119, 122): return "☁️"
    if c in (143, 248, 260): return "🌫️"
    if c in (200, 386, 389, 392, 395): return "⛈️"
    if c in (179, 227, 230, 323, 326, 329, 332, 335, 338, 368, 371): return "❄️"
    return "🌧️"

class Meteo:
    def __init__(self):
        self.win = fenetre("Météo", 720, 340)
        self.box = Gtk.Box(spacing=18); self.box.set_border_width(18)
        self.box.pack_start(label("Chargement de la météo…", "muted"), True, True, 0)
        self.win.add(self.box); self.win.show_all()
        threading.Thread(target=self.charger, daemon=True).start()
    def charger(self):
        try:
            req = urllib.request.Request("https://wttr.in/?format=j1&lang=fr", headers={"User-Agent": "curl/8"})
            GLib.idle_add(self.afficher, json.load(urllib.request.urlopen(req, timeout=12)))
        except Exception as e:
            GLib.idle_add(self.erreur, str(e))
    def vider(self):
        for c in self.box.get_children(): self.box.remove(c)
    def erreur(self, msg):
        self.vider(); self.box.pack_start(label("Météo indisponible\n" + msg, "muted"), True, True, 0); self.box.show_all()
    def afficher(self, d):
        self.vider()
        cur = d["current_condition"][0]; auj = dt.date.today()
        lieu = d.get("nearest_area", [{}])[0].get("areaName", [{"value": ""}])[0]["value"]
        desc = (cur.get("lang_fr") or cur["weatherDesc"])[0]["value"]
        g = Gtk.Box(orientation=V, spacing=4); g.set_valign(Gtk.Align.CENTER)
        g.pack_start(label(f"{lieu} · {JOURS[auj.weekday()]} {auj.day} {MOIS[auj.month-1]}", "muted", x=0), False, False, 0)
        ligne = Gtk.Box(spacing=10)
        ligne.pack_start(label(icone(cur["weatherCode"]), "icon-big"), False, False, 0)
        ligne.pack_start(label(f'{cur["temp_C"]}°', "big-temp"), False, False, 0)
        g.pack_start(ligne, False, False, 0)
        g.pack_start(label(f'{desc} · ressenti {cur["FeelsLikeC"]}°', "info", x=0), False, False, 0)
        g.pack_start(label(f'Vent {cur["windspeedKmph"]} km/h · humidité {cur["humidity"]} %', "muted", x=0), False, False, 0)
        dr = Gtk.Box(spacing=10, homogeneous=True)
        for j in d["weather"][:3]:
            date = dt.date.fromisoformat(j["date"]); h = j["hourly"][len(j["hourly"]) // 2]
            pluie = max(int(x.get("chanceofrain", 0)) for x in j["hourly"])
            nom = "Aujourd'hui" if date == auj else f"{JOURS[date.weekday()][:3]}. {date.day}"
            c = Gtk.Box(orientation=V, spacing=4)
            for t, k in ((nom, "muted"), (icone(h["weatherCode"]), "icon"), (f'{j["maxtempC"]}° / {j["mintempC"]}°', "info"),
                         ((h.get("lang_fr") or h["weatherDesc"])[0]["value"], "muted"), (f"pluie {pluie} %", "muted")):
                l = label(t, k); l.set_line_wrap(True); c.pack_start(l, False, False, 0)
            dr.pack_start(carte(c, "card"), True, True, 0)
        self.box.pack_start(g, False, False, 0); self.box.pack_start(dr, True, True, 0); self.box.show_all()

css()
if MODE == "grand":
    try: j = dt.date.fromisoformat(sys.argv[2])
    except (IndexError, ValueError): j = dt.date.today()
    Grand(j)
elif MODE == "meteo": Meteo()
elif MODE == "ajout": Ajout()
elif MODE == "menu":
    sys.path.insert(0, os.path.dirname(HERE)); import deroulant
    if not deroulant.basculer("agenda-menu"): sys.exit(0)        # déjà ouvert : ce second clic sur la date l'a fermé
    Deroule()
else: Mini()
Gtk.main()
