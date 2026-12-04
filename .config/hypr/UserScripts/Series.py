#!/usr/bin/env python3
"""🎬 Mes séries (GTK3) – fiche à gauche, carrousel d'affiches à droite (maquette D2).
   Series.py            → ouvre la fenêtre (relancer le raccourci = fermer) · Échap ou ✕ = fermer
   Series.py --donnees  → affiche ce que le script voit (séries, épisodes, état) sans ouvrir de fenêtre
   Series.py --lire TITRE N  → (interne) lance mpv à partir de l'épisode N et note où tu en es
Liste : series/series.txt (Titre|dossier, fichier ou lien) · affiches : series/jaquettes · état : series/etat.json
Clavier : ← → = changer de série · Entrée = reprendre · N = épisode suivant · Échap = fermer. Erreurs : ~/.cache/series.log"""
import os, sys, re, json, glob, time, socket, subprocess, traceback

HOME = os.path.expanduser("~")
U = os.path.join(HOME, ".config/hypr/UserScripts")
D = os.path.join(U, "series")
LISTE = os.path.join(D, "series.txt")
JAQ = os.path.join(D, "jaquettes")
ETAT = os.path.join(D, "etat.json")
CONF = os.path.join(U, "bureau.conf")
LOG = os.path.expanduser("~/.cache/series.log")
VID = (".mp4", ".mkv", ".avi", ".webm", ".mov", ".m4v")


def log(m):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as f: f.write(time.strftime("%H:%M:%S ") + m + "\n")
    except Exception: pass


def conf(cle, defaut):
    try:
        v = [l.split("=", 1)[1].strip() for l in open(CONF, encoding="utf-8") if l.startswith(cle + "=")]
        return v[-1] if v else defaut
    except Exception: return defaut


def nat(s): return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]
def nom_fichier(t): return t.replace("/", "-")
def fmt(s):
    s = int(max(0, s)); h, r = divmod(s, 3600); m, sec = divmod(r, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


# ───────────── données ─────────────
class Serie:
    def __init__(self, titre, chemin):
        self.titre = titre
        c = chemin if os.path.exists(chemin) else chemin.rstrip()      # espace en trop à la fin d'un chemin
        self.chemin = c
        self._eps = None
    @property
    def genre(self):
        if self.chemin.startswith("http"): return "lien"
        if os.path.isdir(self.chemin): return "dossier"
        if os.path.isfile(self.chemin): return "fichier"
        return "absent"
    def eps(self):
        if self._eps is None:
            if self.genre == "dossier":
                r = []
                for rac, _, fs in os.walk(self.chemin):
                    r += [os.path.join(rac, f) for f in fs if f.lower().endswith(VID)]
                self._eps = sorted(r, key=lambda p: nat(os.path.relpath(p, self.chemin)))
            elif self.genre == "fichier": self._eps = [self.chemin]
            else: self._eps = []
        return self._eps
    def image(self):
        for f in sorted(glob.glob(os.path.join(glob.escape(JAQ), glob.escape(nom_fichier(self.titre)) + ".*"))):
            if os.path.isfile(f): return f
        return None


def charger_series():
    r = []
    try:
        for l in open(LISTE, encoding="utf-8"):
            l = l.rstrip("\n")
            if "|" not in l: continue
            t, c = l.split("|", 1)
            if t.strip(): r.append(Serie(t, c))
    except Exception: pass
    return r


def charger_etat():
    try: return json.load(open(ETAT, encoding="utf-8"))
    except Exception: return {}


def ecrire_etat(e):
    try:
        os.makedirs(D, exist_ok=True); tmp = ETAT + ".tmp"
        json.dump(e, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, ETAT)
    except Exception: log("etat: " + traceback.format_exc())


# ───────────── lecture : mpv + suivi ─────────────
def ipc(sock, prop):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(0.6); s.connect(sock)
        s.sendall((json.dumps({"command": ["get_property", prop]}) + "\n").encode()); buf = b""
        while True:
            ch = s.recv(65536)
            if not ch: return None
            buf += ch
            for ligne in buf.split(b"\n"):
                try: d = json.loads(ligne)
                except ValueError: continue
                if "error" in d: return d.get("data") if d["error"] == "success" else None
    except Exception: return None
    finally:
        try: s.close()
        except Exception: pass


def joli(t):
    """« Lord-of-Mysteies » → « Lord of Mysteies » (affichage seulement ; le nom dans series.txt ne change pas)"""
    return re.sub(r"\s+", " ", re.sub(r"[-_.]+", " ", t)).strip()


def mode_lire(titre, idx, depart=None):
    s = next((x for x in charger_series() if x.titre == titre), None)
    if not s: return
    if s.genre == "lien": subprocess.Popen(["xdg-open", s.chemin], start_new_session=True); return
    f = s.eps()
    if not f: subprocess.run(["notify-send", "-a", "Mes séries", "❌ Introuvable", f"{s.chemin} · déplacé ou renommé ?"]); return
    idx = max(0, min(idx, len(f) - 1)); sock = f"/tmp/mpv-series-{os.getpid()}.sock"
    cmd = ["mpv", "--force-window=immediate", "--save-position-on-quit", "--input-ipc-server=" + sock]
    if depart is not None: cmd += ["--{", "--no-resume-playback", f"--start={max(0, int(depart))}", f[idx], "--}"] + f[idx + 1:]   # seulement ce 1er épisode
    else: cmd += f[idx:]
    try: p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        subprocess.Popen(["xdg-open", f[idx]], start_new_session=True); return
    e = charger_etat(); en = e.setdefault(titre, {}); en.update(ep=idx, fini=False); ecrire_etat(e)
    dernier = (idx, 0, 0)
    while p.poll() is None:
        time.sleep(1.5)
        pp = ipc(sock, "playlist-pos"); tp = ipc(sock, "time-pos"); du = ipc(sock, "duration")
        if isinstance(pp, int) and isinstance(tp, (int, float)):
            dernier = (idx + pp, tp, du or 0)
            e = charger_etat(); en = e.setdefault(titre, {}); en.update(ep=dernier[0], pos=round(tp), dur=round(du or 0), fini=False); ecrire_etat(e)
    ep, tp, du = dernier
    if ep >= len(f) - 1 and du and tp >= du * 0.9:
        e = charger_etat(); e.setdefault(titre, {}).update(fini=True, pos=0); ecrire_etat(e)
    try: os.remove(sock)
    except Exception: pass


def lancer_lecture(titre, idx, depart=None):
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--lire", titre, str(idx)] + ([str(int(depart))] if depart is not None else []), start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def accent():
    """Couleur Cava : la plus vive du dégradé de ~/.config/cava/config ; sinon bordure Hyprland ; sinon rose."""
    import colorsys
    try:
        best = None
        for l in open(os.path.expanduser("~/.config/cava/config"), encoding="utf-8", errors="replace"):
            m = re.match(r"\s*gradient_color_\d+\s*=\s*['\"]?#([0-9a-fA-F]{6})", l)
            if not m: continue
            c = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
            h, sa, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
            if v < 0.35 or sa < 0.25: continue
            if best is None or sa * v > best[0]: best = (sa * v, c)
        if best: return best[1]
    except Exception: pass
    try:
        t = subprocess.run(["hyprctl", "-j", "getoption", "general:col.active_border"], capture_output=True, text=True, timeout=3).stdout
        h = re.findall(r"[0-9a-fA-F]{8}", t)
        if h: c = h[0][2:]; return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except Exception: pass
    return (255, 107, 147)


if "--donnees" in sys.argv:
    et = charger_etat()
    for s in charger_series():
        print(f"{s.titre!r}: {s.genre} · {len(s.eps())} fichier(s) · affiche={s.image()} · état={et.get(s.titre)}")
    print("contour_cava =", conf("contour_cava", "on")); sys.exit(0)
if "--lire" in sys.argv:
    i = sys.argv.index("--lire"); a = sys.argv[i + 1:]
    mode_lire(a[0], int(a[1]), int(a[2]) if len(a) > 2 and a[2].lstrip("-").isdigit() else None); sys.exit(0)

# ───────────── interface ─────────────
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0"); gi.require_version("Pango", "1.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, PangoCairo
GLib.set_prgname("series")

PID = os.path.expanduser("~/.cache/series.pid")
def deja_ouvert():
    try:
        p = int(open(PID).read().strip())
        if p != os.getpid() and "Series.py" in open(f"/proc/{p}/cmdline").read():
            os.kill(p, 15); return True
    except Exception: pass
    try:
        os.makedirs(os.path.dirname(PID), exist_ok=True); open(PID, "w").write(str(os.getpid()))
    except Exception: pass
    return False

CSS = b"""
window.fond { background-color: rgba(@FOND@,0.88); border-radius: 22px; border: 2px solid @CONTOUR@; }
.titre { color: #ffffff; font-weight: bold; font-size: 15px; }
.info { color: #c9c2e6; font-size: 13px; }
.petit { color: #a79fc8; font-size: 12px; }
button { background: rgba(255,255,255,0.07); color: #ece6ff; border-radius: 4px; border: 1px solid rgba(255,255,255,0.14); padding: 7px 13px; box-shadow: none; background-image: none; text-shadow: none; }
button:hover { background: rgba(255,255,255,0.20); }
button.fort { background: @ACC@; color: #0b0f18; font-weight: bold; border: 1px solid @ACC@; }
button.fort:hover { background: @ACC@; }
.pilule button { border-radius: 4px; }
.pilule button.actif { background: rgba(@ACCRGB@,0.24); border: 1px solid @CONTOUR@; color: #ffffff; }
button.chip { padding: 5px 11px; border-radius: 4px; font-size: 12px; }
button.chip.vu { color: #a6e3a1; background: rgba(166,227,161,0.10); border-color: rgba(166,227,161,0.30); }
button.petitbt { padding: 4px 10px; font-size: 12px; }
menu menuitem { padding: 6px 12px; }
button.chip.on { background: @ACC@; color: #0b0f18; font-weight: bold; border: 1px solid @ACC@; }
progressbar trough { background: rgba(255,255,255,0.15); min-height: 6px; border-radius: 3px; border: none; }
progressbar progress { background: @ACC@; min-height: 6px; border-radius: 3px; border: none; }
scrolledwindow { background: transparent; }
"""

def rrect(cr, x, y, w, h, r):
    import math
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()

def lbl(t="", cls="info", wrap=False, xalign=0.0):
    l = Gtk.Label(label=t); l.get_style_context().add_class(cls); l.set_xalign(xalign)
    if wrap: l.set_line_wrap(True)
    return l
def classe(w, nom, on):
    sc = w.get_style_context(); (sc.add_class if on else sc.remove_class)(nom)
def vider(b):
    for c in b.get_children(): b.remove(c)
def bouton(texte, cb, cls=None):
    b = Gtk.Button(label=texte); b.set_can_focus(False); b.connect("clicked", cb)
    if cls: classe(b, cls, True)
    return b


class Fenetre(Gtk.Window):
    def __init__(self):
        super().__init__(title="Mes séries")
        self.set_wmclass("series", "series"); self.set_role("series")
        self.set_default_size(1140, 640); self.set_decorated(False); self.set_resizable(False)
        a = accent(); self.acc = tuple(v / 255 for v in a)
        self.contour_on = conf("contour_cava", "on") != "off"
        contour = ("#%02x%02x%02x" % a) if self.contour_on else "rgba(255,255,255,0.30)"
        self.contour = self.acc if self.contour_on else (1, 1, 1)
        fond = tuple(round(0.10 * v + 0.90 * b) for v, b in zip(a, (14, 8, 28)))
        css = (CSS.replace(b"@ACCRGB@", b"%d,%d,%d" % a).replace(b"@ACC@", b"#%02x%02x%02x" % a)
               .replace(b"@FOND@", b"%d,%d,%d" % fond).replace(b"@CONTOUR@", contour.encode()))
        sp = Gtk.CssProvider(); sp.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), sp, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        vis = Gdk.Screen.get_default().get_rgba_visual()
        if vis is not None: self.set_visual(vis)
        self.get_style_context().add_class("fond")
        self.tout = charger_series(); self.etat = charger_etat()
        self.onglet = "cours"; self.vue = []; self.sel = 0; self.pos = 0.0; self.cible = 0; self.anim = None
        self.rects = []; self.covers = {}
        self.connect("key-press-event", self.touche); self.connect("destroy", lambda *a: Gtk.main_quit())
        self.construire(); self.filtrer(); self.show_all(); self.maj_fiche()

    # ----- construction
    def construire(self):
        racine = Gtk.Box(spacing=18)
        for m in ("top", "bottom", "start", "end"): getattr(racine, "set_margin_" + m)(18)
        self.add(racine)
        g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); g.set_size_request(350, -1); g.set_hexpand(False); g.set_halign(Gtk.Align.START)
        self.hero = Gtk.DrawingArea(); self.hero.set_size_request(350, 330); self.hero.connect("draw", self.dessiner_hero)
        g.pack_start(self.hero, False, False, 0)
        self.l_info = lbl("", "info", wrap=True); g.pack_start(self.l_info, False, False, 0)
        for l_ in (self.l_info,): l_.set_max_width_chars(36); l_.set_ellipsize(Pango.EllipsizeMode.END); l_.set_lines(2)
        self.barre = Gtk.ProgressBar(); g.pack_start(self.barre, False, False, 2)
        self.l_reprise = lbl("", "petit", wrap=True); self.l_reprise.set_max_width_chars(36); self.l_reprise.set_ellipsize(Pango.EllipsizeMode.END); g.pack_start(self.l_reprise, False, False, 0)
        bb = Gtk.Box(spacing=8)
        self.b_rep = bouton("▶ Reprendre", lambda *_: self.reprendre(), "fort"); self.b_suiv = bouton("⏭ Suivant", lambda *_: self.suivant())
        self.b_epi = bouton("☰ Épisodes", lambda *_: self.liste_episodes())
        for b in (self.b_rep, self.b_suiv, self.b_epi): bb.pack_start(b, False, False, 0)
        g.pack_start(bb, False, False, 4)
        bb2 = Gtk.Box(spacing=8)
        self.b_avant = bouton("⏪ 2 min avant", lambda *_: self.reprendre(recul=120), "petitbt")
        self.b_debut = bouton("⏮ Début de l'ép.", lambda *_: self.reprendre(depart=0), "petitbt")
        self.b_prec = bouton("↩ Précédent", lambda *_: self.precedent(), "petitbt")
        for b in (self.b_avant, self.b_debut, self.b_prec): bb2.pack_start(b, False, False, 0)
        g.pack_start(bb2, False, False, 0)
        g.pack_start(lbl("clic droit sur un épisode : vu, pas vu, « je reprends ici »", "petit"), False, False, 2)
        racine.pack_start(g, False, False, 0)
        d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        t = Gtk.Box(spacing=8); t.get_style_context().add_class("pilule"); self.b_onglet = {}
        for cle, nom in (("cours", "▶ En cours"), ("toutes", "📚 Toutes"), ("finies", "✅ Terminées")):
            b = bouton(nom, lambda _b, c=cle: self.choisir_onglet(c)); self.b_onglet[cle] = b; t.pack_start(b, False, False, 0)
        t.pack_start(bouton("🖼 Affiche", lambda *_: self.action("Affiche")), False, False, 0)
        d.pack_start(t, False, False, 0)
        self.car = Gtk.DrawingArea(); self.car.set_vexpand(True); self.car.set_hexpand(True)
        self.car.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.car.connect("draw", self.dessiner_car); self.car.connect("button-press-event", self.clic_car); self.car.connect("scroll-event", self.molette)
        d.pack_start(self.car, True, True, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw.set_size_request(-1, 76)
        self.chips = Gtk.FlowBox(); self.chips.set_selection_mode(Gtk.SelectionMode.NONE); self.chips.set_max_children_per_line(30)
        self.chips.set_min_children_per_line(5); self.chips.set_homogeneous(False); self.chips.set_halign(Gtk.Align.CENTER)
        sw.add(self.chips); d.pack_start(sw, False, False, 0)
        bas = Gtk.Box(spacing=10); bas.set_halign(Gtk.Align.CENTER)
        bas.pack_start(bouton("➕ Ajouter", lambda *_: self.action("Ajouter")), False, False, 0)
        bas.pack_start(bouton("➖ Retirer", lambda *_: self.action("Retirer")), False, False, 0)
        bas.pack_start(bouton("❓ Aide", lambda *_: self.aide()), False, False, 0)
        if os.environ.get("MENU_RETOUR"): bas.pack_start(bouton("↩ Menu", lambda *_: self.menu()), False, False, 0)
        d.pack_start(bas, False, False, 0); racine.pack_start(d, True, True, 0)
        x = Gtk.Button(label="✕"); x.set_can_focus(False); x.connect("clicked", lambda *_: self.fermer())
        x.set_halign(Gtk.Align.END); x.set_valign(Gtk.Align.START); x.set_margin_top(0)
        self.x = x
        ov = Gtk.Overlay(); self.remove(racine); ov.add(racine); x.set_margin_top(14); x.set_margin_end(14); ov.add_overlay(x); self.add(ov)

    def fermer(self, *a): Gtk.main_quit()
    def touche(self, w, ev):
        k = ev.keyval
        if k == Gdk.KEY_Escape: self.fermer()
        elif k in (Gdk.KEY_Left, Gdk.KEY_h): self.deplacer(-1)
        elif k in (Gdk.KEY_Right, Gdk.KEY_l): self.deplacer(1)
        elif k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space): self.reprendre()
        elif k in (Gdk.KEY_n, Gdk.KEY_N): self.suivant()
        else: return False
        return True

    # ----- données de la vue
    def etat_de(self, s): return self.etat.get(s.titre, {})
    def filtrer(self, garder=None):
        if self.onglet == "finies": v = [s for s in self.tout if self.etat_de(s).get("fini")]
        elif self.onglet == "cours": v = [s for s in self.tout if not self.etat_de(s).get("fini")]
        else: v = list(self.tout)
        self.vue = v
        i = next((k for k, s in enumerate(v) if garder and s.titre == garder), 0)
        self.sel = self.cible = i; self.pos = float(i)
        for c, b in self.b_onglet.items(): classe(b, "actif", c == self.onglet)
    def courante(self): return self.vue[self.sel] if self.vue else None
    def choisir_onglet(self, c):
        s = self.courante(); self.onglet = c; self.filtrer(s.titre if s else None); self.maj_fiche(); self.car.queue_draw()
    def deplacer(self, n):
        if not self.vue: return
        self.sel = max(0, min(len(self.vue) - 1, self.sel + n)); self.cible = self.sel; self.demarrer_anim(); self.maj_fiche()
    def demarrer_anim(self):
        if self.anim is None: self.anim = GLib.timeout_add(16, self.pas)
    def pas(self):
        d = self.cible - self.pos
        if abs(d) < 0.01: self.pos = float(self.cible); self.anim = None; self.car.queue_draw(); return False
        self.pos += d * 0.25; self.car.queue_draw(); return True
    def molette(self, w, ev):
        if ev.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT): self.deplacer(-1)
        elif ev.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT): self.deplacer(1)
        elif ev.direction == Gdk.ScrollDirection.SMOOTH:
            if ev.delta_y + ev.delta_x > 0.3: self.deplacer(1)
            elif ev.delta_y + ev.delta_x < -0.3: self.deplacer(-1)
        return True
    def clic_car(self, w, ev):
        for k, x, y, ww, hh in self.rects:
            if x <= ev.x <= x + ww and y <= ev.y <= y + hh:
                if k == self.sel: self.reprendre()
                else: self.deplacer(k - self.sel)
                break
        return True

    # ----- fiche
    def maj_fiche(self):
        s = self.courante(); vider(self.chips)
        if not s:
            self.l_info.set_text("Aucune série ici." if self.tout else "Ta liste est vide : clique sur ➕ Ajouter.")
            self.l_reprise.set_text(""); self.barre.set_fraction(0)
            for b in (self.b_rep, self.b_suiv, self.b_epi, self.b_avant, self.b_debut, self.b_prec): b.set_sensitive(False)
            self.hero.queue_draw(); return
        for b in (self.b_rep, self.b_suiv, self.b_epi, self.b_avant, self.b_debut, self.b_prec): b.set_sensitive(True)
        e = self.etat_de(s); f = s.eps(); n = len(f); ep = min(e.get("ep", 0), max(0, n - 1))
        pos, dur = e.get("pos", 0), e.get("dur", 0)
        if s.genre == "absent":
            self.l_info.set_text("❌ Introuvable (dossier ou fichier déplacé ?). Retire-la puis rajoute-la.")
        elif s.genre == "lien": self.l_info.set_text("🔗 Lien web · s'ouvre dans le navigateur")
        elif s.genre == "fichier": self.l_info.set_text("🎞️ " + os.path.basename(s.chemin))
        else: self.l_info.set_text(f"{n} épisode{'s' if n > 1 else ''} · épisode {ep + 1} sur {n}" + (" · terminée ✅" if e.get("fini") else ""))
        self.barre.set_fraction(min(1.0, pos / dur) if dur else (1.0 if e.get("fini") else 0.0))
        if e.get("fini"): self.l_reprise.set_text("terminée · ▶ pour revoir")
        elif pos: self.l_reprise.set_text(f"reprendre à {fmt(pos)}" + (f" · {ep} épisode{'s' if ep > 1 else ''} vu{'s' if ep > 1 else ''}" if ep else ""))
        else: self.l_reprise.set_text("pas encore commencée" if "ep" not in e else "")
        self.b_suiv.set_sensitive(s.genre == "dossier" and ep < n - 1); self.b_prec.set_sensitive(s.genre == "dossier" and ep > 0)
        self.b_avant.set_sensitive(bool(pos) and s.genre != "lien"); self.b_debut.set_sensitive(s.genre != "lien")
        self.b_epi.set_sensitive(s.genre == "dossier" and n > 1)
        if s.genre == "dossier" and n > 1:
            for i in range(n):
                vu = i < ep or (i == ep and e.get("fini")); cur = i == ep
                b = Gtk.Button(label=("▶ " if cur else "") + f"{i + 1}" + (" ✓" if vu else "")); b.set_can_focus(False)
                classe(b, "chip", True); classe(b, "vu", vu); classe(b, "on", cur)
                b.connect("clicked", lambda _b, i=i: self.jouer(i))
                b.connect("button-press-event", lambda _b, ev, i=i: self.menu_episode(ev, i) if ev.button == 3 else False)
                b.set_tooltip_text(f"Épisode {i + 1} · clic = lire · clic droit = vu / pas vu / je reprends ici"); self.chips.add(b)
            self.chips.show_all()
        self.hero.queue_draw()

    # ----- actions
    def jouer(self, i):
        s = self.courante()
        if not s: return
        lancer_lecture(s.titre, i); self.fermer()
    def reprendre(self, recul=None, depart=None):
        s = self.courante()
        if not s: return
        e = self.etat_de(s); ep = e.get("ep", 0)
        if e.get("fini"): ep = 0
        if recul is not None: depart = max(0, e.get("pos", 0) - recul)        # ⏪ un peu avant (endormi devant l'épisode)
        if depart is not None: lancer_lecture(s.titre, ep, depart); self.fermer(); return
        self.jouer(ep)
    def precedent(self):
        s = self.courante()
        if not s: return
        self.jouer(max(0, self.etat_de(s).get("ep", 0) - 1))
    def changer_etat(self, s, **kw):
        e = charger_etat(); x = e.setdefault(s.titre, {}); x.update(kw); ecrire_etat(e); self.etat = e; self.maj_fiche()
    def menu_episode(self, ev, i):
        """clic droit sur un épisode : on choisit où on en est sans rien regarder"""
        s = self.courante()
        if not s: return False
        n = len(s.eps()); m = Gtk.Menu()
        for texte, fn in ((f"▶  Lire l'épisode {i + 1}", lambda: self.jouer(i)),
                          (f"📍  Je reprends ici (épisode {i + 1})", lambda: self.changer_etat(s, ep=i, pos=0, dur=0, fini=False)),
                          ("↩  Marquer pas vu (et les suivants)", lambda: self.changer_etat(s, ep=min(i, self.etat_de(s).get("ep", 0)), pos=0, dur=0, fini=False)),
                          ("✓  Marquer vu jusqu'ici", lambda: self.changer_etat(s, ep=min(i + 1, n - 1), pos=0, dur=0, fini=i >= n - 1))):
            it = Gtk.MenuItem(label=texte); it.connect("activate", lambda _it, fn=fn: fn()); m.append(it)
        m.show_all(); m.popup_at_pointer(ev); return True
    def suivant(self):
        s = self.courante()
        if not s: return
        e = self.etat_de(s); self.jouer(min(e.get("ep", 0) + 1, max(0, len(s.eps()) - 1)))
    def liste_episodes(self):
        s = self.courante()
        if not s: return
        T = subprocess.run(["bash", os.path.join(U, "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        noms = [f"{i + 1:>3}   {os.path.splitext(os.path.basename(p))[0]}" for i, p in enumerate(s.eps())]
        cmd = ["rofi", "-dmenu", "-i", "-format", "i", "-p", "Épisodes"] + (["-theme", T] if T and os.path.exists(T) else [])
        try:
            r = subprocess.run(cmd, input="\n".join(noms), capture_output=True, text=True).stdout.strip()
            if r.isdigit(): self.jouer(int(r))
        except Exception: log("épisodes: " + traceback.format_exc())
    def action(self, nom):
        subprocess.Popen(["bash", os.path.join(D, "MesSeries.sh"), nom], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.fermer()
    def aide(self):
        subprocess.Popen([sys.executable, os.path.join(U, "Guide.py"), "18"], start_new_session=True); self.fermer()
    def menu(self):
        subprocess.Popen(["bash", "-c", os.environ.get("MENU_RETOUR", "true")], start_new_session=True); self.fermer()

    # ----- dessin
    def couverture(self, s, w, h):
        cle = (s.titre, w, h)
        if cle in self.covers: return self.covers[cle]
        pb = None
        f = s.image()
        if f:
            try:
                src = GdkPixbuf.Pixbuf.new_from_file(f); sw_, sh_ = src.get_width(), src.get_height()
                k = max(w / sw_, h / sh_); nw, nh = max(w, int(sw_ * k + 0.5)), max(h, int(sh_ * k + 0.5))
                big = src.scale_simple(nw, nh, GdkPixbuf.InterpType.BILINEAR)
                pb = big.new_subpixbuf((nw - w) // 2, (nh - h) // 2, w, h)
            except Exception: log("affiche: " + traceback.format_exc()); pb = None
        self.covers[cle] = pb; return pb

    def texte(self, cr, t, x, y, taille, gras=False, rgba=(1, 1, 1, 1), largeur=None):
        lay = PangoCairo.create_layout(cr)
        lay.set_font_description(Pango.FontDescription(f"JetBrainsMono Nerd Font {'Bold ' if gras else ''}{taille}"))
        if largeur: lay.set_width(int(largeur * Pango.SCALE)); lay.set_ellipsize(Pango.EllipsizeMode.END)
        lay.set_text(t, -1); cr.set_source_rgba(*rgba); cr.move_to(x, y); PangoCairo.show_layout(cr, lay)
        return lay.get_pixel_size()

    def poster(self, cr, s, w, h, alpha=1.0):
        """affiche dans un rectangle (0,0,w,h) arrondi ; sans image : fond + initiales"""
        rrect(cr, 0, 0, w, h, 26); cr.save(); cr.clip()
        pb = self.couverture(s, w, h)
        if pb is not None:
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0); cr.paint_with_alpha(alpha)
        else:
            cr.set_source_rgba(0.16, 0.14, 0.24, alpha); cr.paint()
            cr.set_source_rgba(self.acc[0], self.acc[1], self.acc[2], 0.18 * alpha); cr.arc(w / 2, h * 0.42, w * 0.32, 0, 6.3); cr.fill()
            ini = "".join(m[0].upper() for m in s.titre.split()[:2]) or "?"
            lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription(f"JetBrainsMono Nerd Font Bold {int(w / 6)}"))
            lay.set_text(ini, -1); tw, th = lay.get_pixel_size(); cr.set_source_rgba(0.96, 0.95, 1, alpha)
            cr.move_to((w - tw) / 2, h * 0.42 - th / 2); PangoCairo.show_layout(cr, lay)
        cr.restore()

    def dessiner_hero(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height(); s = self.courante()
        if not s: return False
        cr.save(); self.poster(cr, s, W, H)
        rrect(cr, 0, 0, W, H, 26); cr.clip()
        y0 = H * 0.55; n = 28
        for i in range(n):                                   # dégradé sombre en bas (par bandes, sans dépendance cairo)
            cr.set_source_rgba(0.03, 0.02, 0.06, 0.92 * ((i + 1) / n) ** 1.6)
            cr.rectangle(0, y0 + (H - y0) * i / n, W, (H - y0) / n + 1); cr.fill()
        cr.restore()
        self.texte(cr, joli(s.titre), 16, H - 40, 15, True, (1, 1, 1, 1), W - 32)
        for i in range(5, 0, -1):
            cr.set_source_rgba(self.contour[0], self.contour[1], self.contour[2], 0.05 * (6 - i) if self.contour_on else 0)
            cr.set_line_width(2); rrect(cr, 1 - i, 1 - i, W - 2 + 2 * i, H - 2 + 2 * i, 26 + i); cr.stroke()
        cr.set_source_rgba(self.contour[0], self.contour[1], self.contour[2], 0.95 if self.contour_on else 0.30); cr.set_line_width(2)
        rrect(cr, 1, 1, W - 2, H - 2, 26); cr.stroke()
        return False

    def dessiner_car(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height(); self.rects = []
        if not self.vue:
            self.texte(cr, "Rien à afficher dans cet onglet.", W / 2 - 150, H / 2 - 10, 12, False, (0.7, 0.68, 0.85, 1)); return False
        cx, cy = W / 2, H / 2; bw, bh = 165, 250
        for k in sorted(range(len(self.vue)), key=lambda i: -abs(i - self.pos)):
            d = k - self.pos; a = abs(d)
            if a > 2.6: continue
            sc = 1.14 - 0.34 * min(a, 1) - 0.06 * max(0, min(a - 1, 1))
            al = 1 - 0.5 * min(a, 1) - 0.25 * max(0, min(a - 1, 1))
            ww, hh = bw * sc, bh * sc
            dx = (min(a, 1) * (ww / 2 + 78) + max(0, a - 1) * 120) * (1 if d >= 0 else -1) if a > 0.001 else 0
            x, y = cx + dx - ww / 2, cy - hh / 2
            self.rects.append((k, x, y, ww, hh))
            cr.save(); cr.translate(x, y); cr.scale(ww / 330, hh / 500)
            self.poster(cr, self.vue[k], 330, 500, max(0.0, al))
            centre = a < 0.5
            if centre:
                if self.contour_on:
                    for i in range(6, 0, -1):
                        cr.set_source_rgba(self.contour[0], self.contour[1], self.contour[2], 0.04 * (7 - i)); cr.set_line_width(6)
                        rrect(cr, 3 - i * 4, 3 - i * 4, 324 + i * 8, 494 + i * 8, 26 + i * 4); cr.stroke()
                cr.set_source_rgba(self.contour[0], self.contour[1], self.contour[2], 0.95 if self.contour_on else 0.40)
                cr.set_line_width(5); rrect(cr, 2.5, 2.5, 325, 495, 26); cr.stroke()
            else:
                cr.set_source_rgba(1, 1, 1, 0.14 * al); cr.set_line_width(3); rrect(cr, 1.5, 1.5, 327, 497, 26); cr.stroke()
            cr.restore()
        return False


def main():
    if deja_ouvert(): return
    try:
        Fenetre(); Gtk.main()
    except Exception:
        log("fenetre: " + traceback.format_exc())
        subprocess.Popen(["notify-send", "-a", "Mes séries", "⚠️ Erreur", "voir ~/.cache/series.log (ou : SERIES_ANCIEN=1 bash MesSeries.sh)"])
    finally:
        try:
            if open(PID).read().strip() == str(os.getpid()): os.remove(PID)
        except Exception: pass

main()
