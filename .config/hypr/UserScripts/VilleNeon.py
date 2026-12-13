#!/usr/bin/env python3
"""🏙️ Ville néon (Super+Alt+W, idée 10 validée par Sica le 10/12, démo https://claude.ai/artifact/J1eNfyvvSz9QwN1G7pBg67)
   Tes fenêtres vues du ciel : chaque bureau = un quartier, chaque fenêtre = un immeuble placé comme sur l'écran
   (les fenêtres flottantes sont rangées dans le « parc » au bas du quartier, pour que rien ne se chevauche).
   Les espaces spéciaux (tiroirs) forment une île à part, avec une limite : 4 tiroirs et 6 fenêtres par tiroir.
   VRAIES DONNÉES : hauteur = mémoire utilisée par l'appli ; fenêtres allumées = activité (processeur). Les immeubles se construisent quand une appli s'ouvre et s'écroulent quand elle se ferme.
   SOURIS : glisser dans le vide = tourner autour de la ville · molette = zoom · clic = choisir (fiche en bas à gauche)
            double-clic = y aller · glisser un immeuble sur un autre quartier = changer la fenêtre de bureau,
            ou dans le vide = l'envoyer sur un NOUVEAU bureau (1er numéro libre) · clic droit = menu.
   CLAVIER : flèches = immeuble voisin · Entrée = y aller · 1-9 = sauter à un bureau · S = style d'ouverture · Échap = fermer.
   Styles d'ouverture : Plongée · Ascenseur · Hologramme (mémorisé dans ~/.local/state/ville-neon.json).
   DÉCOR (11/12) : ciel selon l'heure réelle (soleil, lune dans sa vraie phase, étoiles), vraie météo (clair / nuages / pluie),\n   skyline au loin = ta Cava en direct, mer qui scintille avec les reflets des néons, île en grille néon, rues avec des voitures\n   (nombre = vrai trafic réseau), parcs (arbres, lampadaires), drone.\n   Léger : fond, sol et immeubles gardés en images ; seul ce qui bouge est redessiné (~20 images/s) ; données relues toutes les 2,5 s."""
import os, sys, json, math, time, random, subprocess
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import deroulant
ETAT = os.path.expanduser("~/.local/state/ville-neon.json")
POLICE = "Inter, JetBrains Mono"
COULEURS = [(1.0, 0.24, 0.54), (0.25, 0.88, 1.0), (0.71, 0.55, 1.0), (1.0, 0.62, 0.26), (0.36, 1.0, 0.62), (1.0, 0.82, 0.40), (1.0, 0.35, 0.35)]
VIOLET = (0.75, 0.45, 1.0)
STYLES = ["Plongée", "Ascenseur", "Hologramme"]
MAX_SPE, MAX_FEN_SPE = 4, 6
T_VOL, T_MONTEE, T_OUVRE, T_BATIR, T_CHUTE = 0.8, 0.9, 0.8, 1.0, 0.9
HZ = os.sysconf("SC_CLK_TCK")


def hypr(*a):
    try: return json.loads(subprocess.run(["hyprctl", "-j", *a], capture_output=True, text=True, timeout=3).stdout)
    except Exception: return []


def dispatch(lua):
    subprocess.Popen(["hyprctl", "dispatch", lua], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def accent():
    try:
        import CouleurCava; return tuple(x / 255 for x in CouleurCava.accent())
    except Exception:
        return COULEURS[0]


def musique():
    try:
        for l in subprocess.run(["playerctl", "-a", "metadata", "--format", "{{status}}\t{{playerName}}\t{{artist}} · {{title}}"],
                                capture_output=True, text=True, timeout=2).stdout.splitlines():
            st, j, t = (l.split("\t") + ["", "", ""])[:3]
            if st == "Playing": return j, t.strip(" ·")
    except Exception: pass
    return "", ""


def procs():
    """{pid: (ppid, ticks, rss_ko)} pour tout le système (lecture rapide de /proc)"""
    out = {}
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            st = open(f"/proc/{d}/stat").read(); r = st.rsplit(")", 1)[1].split()
            out[int(d)] = (int(r[1]), int(r[11]) + int(r[12]), int(r[21]) * 4)
        except Exception: pass
    return out


def arbre(pid, P, enfants):
    """somme (ticks, rss) du processus et de tous ses enfants (un navigateur = beaucoup de processus)"""
    t = r = 0; pile = [pid]; vus = set()
    while pile:
        p = pile.pop()
        if p in vus or p not in P: continue
        vus.add(p); t += P[p][1]; r += P[p][2]; pile += enfants.get(p, [])
    return t, r


def lire_meteo():
    """clair / nuages / pluie d'après la dernière météo de ton bureau (~/.cache/meteo/derniere.json)"""
    try:
        c = json.load(open(os.path.expanduser("~/.cache/meteo/derniere.json")))["current"]["weather_code"]
        return "clair" if c <= 1 else "pluie" if (51 <= c <= 67 or 80 <= c <= 82 or c >= 95) else "nuages"
    except Exception:
        return "clair"


def octets_reseau():
    try:
        return sum(int(l.split()[1]) + int(l.split()[9]) for l in open("/proc/net/dev").read().splitlines()[2:] if not l.strip().startswith("lo:"))
    except Exception:
        return 0


def lisse(v): return 0.0 if v <= 0 else 1.0 if v >= 1 else (2 * v * v if v < .5 else 1 - (-2 * v + 2) ** 2 / 2)


def texte(cr, t, x, y, taille, coul, alpha=1.0, gras=False, centre=True, contour=True):
    lay = PangoCairo.create_layout(cr); lay.set_font_description(Pango.FontDescription(f"{POLICE} {'Bold ' if gras else ''}{taille}"))
    lay.set_text(t, -1); w, h = lay.get_pixel_size(); x0 = x - (w / 2 if centre else 0); y0 = y - h / 2
    if contour:
        cr.move_to(x0, y0); PangoCairo.layout_path(cr, lay); cr.set_source_rgba(0.02, 0.02, 0.05, 0.85 * alpha); cr.set_line_width(4); cr.stroke()
    cr.move_to(x0, y0); cr.set_source_rgba(*coul, alpha); PangoCairo.show_layout(cr, lay)
    return w


def dans(px, py, pts):
    """le point est-il dans le polygone ?"""
    c = False; j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi: c = not c
        j = i
    return c


class Ville:
    def __init__(self):
        mon = next((m for m in hypr("monitors") if m.get("focused")), None) or {"width": 1920, "height": 1080, "x": 0, "y": 0}
        self.MW, self.MH, self.MX, self.MY = mon["width"], mon["height"], mon["x"], mon["y"]
        self.ws_actif = (mon.get("activeWorkspace") or {}).get("id")
        try: e = json.load(open(ETAT))
        except Exception: e = {}
        self.style = e.get("style", 0) % len(STYLES); self.yaw = float(e.get("yaw", 45)); self.zoom = 1.0
        self.ACC = accent(); self.joueur, self.titre = musique()
        self.bat = {}; self.quartiers = []; self.t_mesure = 0; self.zones = []; self.poly_q = []
        self.sel = None; self.survol = None; self.ouvre = None; self.fini = False
        self.glisse = None; self.tourne = None; self.dernier_clic = (0, None); self.sale = True; self.plein = True
        self.meteo = lire_meteo(); self.reseau = (time.monotonic(), octets_reseau()); self.voitures = 3
        self.cava = [0.0] * 40; self.rues = []; self.reflets = []; self.horizon = 300; self.nuit = True; self.cava_p = None
        self.demarrer_cava()
        self.t0 = time.monotonic(); self.lire(premiere=True)
        w = self.w = Gtk.Window(title="Ville néon"); w.set_decorated(False); w.set_app_paintable(True)
        vis = w.get_screen().get_rgba_visual()
        if vis: w.set_visual(vis)
        try:
            gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
            LS.init_for_window(w); LS.set_namespace(w, "ville-neon"); LS.set_layer(w, LS.Layer.OVERLAY)
            for ed in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, ed, True)
            LS.set_exclusive_zone(w, -1); LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
        except (ValueError, ImportError):
            w.fullscreen()
        z = self.z = Gtk.DrawingArea(); w.add(z)
        z.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.POINTER_MOTION_MASK
                     | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        z.connect("draw", self.dessiner); z.connect("button-press-event", self.appui); z.connect("button-release-event", self.relache)
        z.connect("motion-notify-event", self.bouge); z.connect("scroll-event", self.molette)
        w.connect("key-press-event", self.touche); w.connect("destroy", self.quitter); w.show_all()
        GLib.timeout_add(16, self.tic); GLib.timeout_add(2500, self.rafraichir)
        if "--test-plonge" in sys.argv:
            GLib.timeout_add(2400, lambda: (self.aller(next(iter(self.bat.values()), None)), False)[1])

    def demarrer_cava(self):
        """🎵 une petite Cava à elle (40 barres, 25 images/s) : la skyline au loin suit ta musique en direct"""
        conf = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "ville-cava.conf")
        try:
            open(conf, "w").write("[general]\nbars = 40\nframerate = 25\nsleep_timer = 3\n[output]\nmethod = raw\nraw_target = /dev/stdout\n"
                                  "data_format = ascii\nascii_max_range = 1000\n")
            import ctypes, signal as sg
            libc = ctypes.CDLL("libc.so.6")
            self.cava_p = subprocess.Popen(["cava", "-p", conf], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1,
                                           preexec_fn=lambda: libc.prctl(1, sg.SIGTERM))   # si la ville se ferme, cava aussi
            GLib.io_add_watch(self.cava_p.stdout, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, self.lire_cava)
        except Exception:
            self.cava_p = None

    def lire_cava(self, src, cond):
        if cond & GLib.IO_HUP: return False
        l = src.readline().strip().rstrip(";")
        if l:
            try:
                v = [int(x) / 1000 for x in l.split(";")]
                if len(v) == len(self.cava): self.cava = [a + (b - a) * .5 for a, b in zip(self.cava, v)]
            except ValueError: pass
        return True

    def maj_reseau(self):
        """🚗 nombre de voitures = vrai trafic réseau (Ko/s, échelle douce)"""
        t, o = time.monotonic(), octets_reseau(); t0, o0 = self.reseau; self.reseau = (t, o)
        kos = max(0, o - o0) / 1024 / max(.1, t - t0)
        self.voitures = int(min(40, 2 + 6 * math.log10(1 + kos)))          # (gardé pour plus tard : voitures retirées le 11/12)

    def quitter(self, *_):
        try:
            os.makedirs(os.path.dirname(ETAT), exist_ok=True); json.dump({"style": self.style, "yaw": round(self.yaw % 360, 1)}, open(ETAT, "w"))
        except Exception: pass
        if self.cava_p:
            try: self.cava_p.terminate()
            except Exception: pass
        self.fini = True; Gtk.main_quit()

    # ── lecture des fenêtres et des données ──
    def lire(self, premiere=False):
        fen = [c for c in hypr("clients") if c.get("mapped", True) and c["size"][0] > 40]
        noms = {w["id"]: w.get("name", str(w["id"])) for w in hypr("workspaces") if "id" in w}
        normaux = sorted({c["workspace"].get("id") for c in fen if (c["workspace"].get("id") or 0) > 0})
        pris = set(normaux) | {w["id"] for w in hypr("workspaces") if (w.get("id") or 0) > 0}
        self.libre = next(i for i in range(1, 100) if i not in pris)          # 1er numéro de bureau libre
        spe = []
        for c in fen:
            n = c["workspace"].get("name", "")
            if (c["workspace"].get("id") or 0) <= 0 and n.startswith("special") and n not in spe: spe.append(n)
        spe = spe[:MAX_SPE]
        lot_w = self.MW / self.MH * 4.0; lot_h = 4.0; parc = 1.3; marge = 1.8
        n = len(normaux) or 1; cols = 1 if n == 1 else 2 if n <= 4 else 3
        Q = []; places = {}
        for i, ws in enumerate(normaux):
            qx = (i % cols) * (lot_w + marge); qy = (i // cols) * (lot_h + parc + marge)
            Q.append({"nom": f"Bureau {noms.get(ws, ws)}", "ws": str(ws), "x": qx, "y": qy, "w": lot_w, "h": lot_h + parc, "spe": False, "actif": ws == self.ws_actif})
            flot = 0
            for c in [c for c in fen if c["workspace"].get("id") == ws]:
                if c.get("floating"):                                        # flottante → rangée dans le parc
                    places[c["address"]] = (qx + .2 + flot * 1.25, qy + lot_h + .2, 1.0, .9); flot += 1
                else:
                    x = (c["at"][0] - self.MX) / self.MW * lot_w; y = (c["at"][1] - self.MY) / self.MH * lot_h
                    w = c["size"][0] / self.MW * lot_w; h = c["size"][1] / self.MH * lot_h
                    places[c["address"]] = (qx + x + .1, qy + y + .1, max(.3, w - .2), max(.3, h - .2))
        fond = max((q["y"] + q["h"] for q in Q), default=0) + marge
        self.trop = 0
        for i, nom in enumerate(spe):                                        # 🏝️ l'île des tiroirs
            qx = i * 4.2; qy = fond
            Q.append({"nom": "Tiroir " + nom.split(":", 1)[-1], "ws": nom, "x": qx, "y": qy, "w": 3.6, "h": 2.6, "spe": True, "actif": False})
            liste = [c for c in fen if c["workspace"].get("name") == nom]; self.trop += max(0, len(liste) - MAX_FEN_SPE)
            for j, c in enumerate(liste[:MAX_FEN_SPE]):
                places[c["address"]] = (qx + .25 + (j % 3) * 1.12, qy + .25 + (j // 3) * 1.2, .9, .95)
        self.trop += sum(1 for c in fen if (c["workspace"].get("id") or 0) <= 0 and c["workspace"].get("name", "") not in spe)
        self.quartiers = Q
        tx = max((q["x"] + q["w"] for q in Q), default=lot_w); ty = max((q["y"] + q["h"] for q in Q), default=lot_h)
        self.centre = (tx / 2, ty / 2); self.taille = max(tx, ty, 6)
        # données réelles : mémoire et processeur de chaque appli (avec ses processus enfants)
        P = procs(); enfants = {}
        for p, (pp, _, _) in P.items(): enfants.setdefault(pp, []).append(p)
        maint = time.monotonic(); dt = maint - self.t_mesure if self.t_mesure else 0
        vus = set()
        for c in fen:
            a = c["address"]
            if a not in places: continue
            vus.add(a); ticks, rss = arbre(c.get("pid", 0), P, enfants); mo = rss / 1024
            b = self.bat.get(a)
            if not b:
                b = self.bat[a] = {"adr": a, "ne": maint if not premiere else None, "mort": None, "h": 0.0,
                                   "c": COULEURS[len(self.bat) % len(COULEURS)], "lum": [random.random() for _ in range(120)], "ticks": ticks, "cpu": 0.0}
            elif dt > 0:
                b["cpu"] = max(0.0, (ticks - b["ticks"]) / HZ / dt * 100); b["ticks"] = ticks
            x, y, w, d = places[a]; spe = c["workspace"].get("name", "").startswith("special")
            b.update({"x": x, "y": y, "w": w, "d": d, "ram": mo, "pid": c.get("pid", 0), "spe": spe,
                      "ws": c["workspace"].get("name", ""), "nom": (c.get("class") or c.get("title") or "?").split(".")[-1][:18],
                      "titre": c.get("title", ""), "flot": c.get("floating", False),
                      "cible": (0.55 if spe else 0.8) + min(6.0, max(0.0, math.log2(max(mo, 1) / 40))) * (0.35 if spe else 0.7),
                      "mus": bool(self.joueur) and self.joueur.lower() in (c.get("class", "") + c.get("title", "")).lower().replace(".", "")})
            if b["mort"] is not None: b["mort"] = None
        for a, b in self.bat.items():
            if a not in vus and b["mort"] is None: b["mort"] = maint             # fenêtre fermée → l'immeuble s'écroule
        self.t_mesure = maint; self.sale = True; self.plein = True

    def rafraichir(self):
        if self.fini: return False
        if self.ouvre is None and self.glisse is None: self.lire()
        self.joueur, self.titre = musique(); self.meteo = lire_meteo(); self.maj_reseau()
        return True

    # ── caméra ──
    def proj(self, x, y, z, W, H):
        k = self.k
        s = min(W, H) / (self.taille * 1.5) * self.zoom * self.cam_z
        a = math.radians(self.yaw * k); dx, dy = x - self.cam_x, y - self.cam_y
        rx = dx * math.cos(a) - dy * math.sin(a); ry = dx * math.sin(a) + dy * math.cos(a)
        return W / 2 + rx * s, H * .5 + ry * (1 - k * .45) * s - z * s * .55 * k, ry

    def preparer_camera(self, now):
        self.k = lisse((now - self.t0) / T_VOL)
        self.cam_x, self.cam_y = self.centre; self.cam_z = 1.0
        if self.ouvre and STYLES[self.style] == "Plongée":
            b, t1 = self.ouvre; p = lisse((now - t1) / T_OUVRE)
            self.cam_x += (b["x"] + b["w"] / 2 - self.cam_x) * p; self.cam_y += (b["y"] + b["d"] / 2 - self.cam_y) * p; self.cam_z = 1 + p * 5

    # ── dessin ──
    def dessiner(self, _w, cr):
        """3 images gardées en mémoire (fond, sol, immeubles) ; entre elles, ce qui bouge : skyline Cava, nuages, voitures…"""
        import cairo
        W, H = self.z.get_allocated_width(), self.z.get_allocated_height(); now = time.monotonic(); t = now - self.t0
        plein = self.plein or getattr(self, "anime", True) or self.glisse or self.tourne or getattr(self, "L_bat", None) is None
        if plein:
            self.calques = []
            self.preparer_camera(now)
            self.L_fond = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); self.fond(cairo.Context(self.L_fond), W, H)
            self.L_bat = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cv = cairo.Context(self.L_bat)
            self.sol(cv, W, H); self.scene(cv, W, H, now)                     # sol + immeubles = une seule image
            self.plein = False
            self.zones_anim = self.zones_animees(W, H)
        cr.set_operator(1); cr.set_source_surface(self.L_fond, 0, 0); cr.paint(); cr.set_operator(2)   # fond opaque : simple copie
        hor = self.horizon; nuit = self.nuit
        # ☁️ nuages qui défilent (selon la vraie météo)
        random.seed(9); nb = {"clair": 2, "nuages": 7, "pluie": 9}[self.meteo]
        for i in range(nb):
            nx = (random.random() * W + t * 8 * (1 + i % 3)) % (W + 240) - 120; ny = random.random() * hor * .7
            for j in range(4): cr.save(); cr.translate(nx + j * 26, ny + (j % 2) * 7); cr.scale(34, 13); cr.new_sub_path(); cr.arc(0, 0, 1, 0, 7); cr.restore()
        g = .22 if nuit else .88; cr.set_source_rgba(g, g, g + .08, .5 if self.meteo == "pluie" else .3); cr.fill()      # tous les nuages d'un coup
        # 🎵 skyline au loin = ta Cava en direct
        n = len(self.cava); bw = W / n
        hs = [26 + v * 85 * (1.5 if i % 5 == 0 else 1) + (i * 37 % 11) for i, v in enumerate(self.cava)]
        for i, h in enumerate(hs): cr.rectangle(i * bw, hor - h, bw - 1, h)
        cr.set_source_rgba(*((0.085, 0.09, 0.19) if nuit else (0.2, 0.22, 0.36)), 1); cr.fill()              # les tours d'un coup
        for i, h in enumerate(hs): cr.rectangle(i * bw, hor - h, bw - 1, 2)
        cr.set_source_rgba(*self.ACC, .45 + .5 * (sum(self.cava) / n)); cr.fill()                           # leurs liserés
        # 🌊 scintillement de la mer + reflets des néons
        for (rx, ry, c) in self.reflets:
            for k in range(5): cr.set_source_rgba(*c, .18 - k * .03); cr.rectangle(rx - 12 + math.sin(t * 2 + k) * 3, ry + 8 + k * 7, 24, 2); cr.fill()
        cr.set_source_surface(self.L_bat, 0, 0); cr.paint()
        # (11/12 : plus de voitures ni de drone, demande de Sica)
        for typ, d in self.calques:                                       # ce qui clignote, au-dessus des immeubles
            if typ == "toit":
                pts, c = d
                if math.sin(now * 6) > 0:
                    cr.move_to(*pts[0]); [cr.line_to(*v) for v in pts[1:]]; cr.close_path(); cr.set_source_rgba(1, .25, .25, .7); cr.fill()
            elif typ == "antenne":
                x, y = d; cr.set_source_rgba(1, .23, .23, 1) if math.sin(now * 3) > 0 else cr.set_source_rgba(.3, .06, .12, 1); cr.arc(x, y, 2.6, 0, 7); cr.fill()
            else:
                tx, ty = d; img = self.enseigne()
                cr.set_source_surface(img, tx - img.get_width() / 2, ty - img.get_height() / 2); cr.paint_with_alpha(.55 + .45 * math.sin(now * 5))
        # 🌧️ pluie
        if self.meteo == "pluie":
            cr.set_source_rgba(.67, .75, 1, .35); cr.set_line_width(1); random.seed(21)
            for _ in range(150):
                x = (random.random() * W + t * 40) % W; y = (random.random() * H + t * 420 * (.7 + random.random() * .6)) % H
                cr.move_to(x, y); cr.line_to(x - 3, y + 12)
            cr.stroke()
        return False

    def enseigne(self):
        """l'enseigne ♪ du morceau, dessinée une fois en petite image (redessinée seulement si le titre change)"""
        import cairo
        if getattr(self, "_ens", (None, None))[0] != self.titre:
            img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 360, 26); texte(cairo.Context(img), "♪ " + self.titre[:40], 180, 13, 10, self.ACC)
            self._ens = (self.titre, img)
        return self._ens[1]

    def zones_animees(self, W, H):
        """rectangles qui bougent : bande du ciel (nuages, skyline Cava), reflets, enseigne ♪"""
        Z = [(0, 0, W, int(self.horizon) + 4)]                              # (plus de voitures : les rues ne bougent plus)
        for (x, y, c) in self.reflets: Z.append((int(x) - 18, int(y), 36, 45))
        for typ, d in self.calques:
            if typ == "toit":
                xs = [p[0] for p in d[0]]; ys = [p[1] for p in d[0]]; Z.append((int(min(xs)) - 2, int(min(ys)) - 2, int(max(xs) - min(xs)) + 4, int(max(ys) - min(ys)) + 4))
            elif typ == "antenne": Z.append((int(d[0]) - 5, int(d[1]) - 5, 10, 10))
            else: Z.append((int(d[0]) - 170, int(d[1]) - 12, 340, 24))
        return Z

    def ciel(self, hr):
        k = [(0, (3, 4, 12), (11, 14, 36)), (5, (11, 15, 42), (58, 37, 80)), (6.5, (59, 74, 138), (255, 154, 107)), (9, (63, 127, 208), (159, 208, 255)),
             (17, (58, 111, 192), (168, 200, 240)), (19, (42, 32, 96), (255, 122, 89)), (20.5, (13, 13, 42), (74, 42, 96)), (22, (4, 5, 15), (18, 15, 42)), (24, (3, 4, 12), (11, 14, 36))]
        i = 0
        while i < len(k) - 2 and hr >= k[i + 1][0]: i += 1
        (h0, a0, b0), (h1, a1, b1) = k[i], k[i + 1]; f = (hr - h0) / ((h1 - h0) or 1)
        m = lambda p, q: tuple((p[j] * (1 - f) + q[j] * f) / 255 for j in range(3))
        return m(a0, a1), m(b0, b1)

    def fond(self, cr, W, H):
        """🌅 ciel selon l'heure réelle, soleil ou lune (vraie phase), étoiles, mer"""
        import cairo
        lt = time.localtime(); hr = lt.tm_hour + lt.tm_min / 60; self.nuit = hr < 6.5 or hr > 20
        hor = self.horizon = H * .30; c0, c1 = self.ciel(hr)
        g = cairo.LinearGradient(0, 0, 0, hor); g.add_color_stop_rgba(0, *c0, 1); g.add_color_stop_rgba(1, *c1, 1); cr.set_source(g); cr.rectangle(0, 0, W, hor + 2); cr.fill()
        if self.nuit:
            random.seed(5)
            for _ in range(120):
                cr.set_source_rgba(1, 1, 1, (.2 + .6 * random.random()) * (1 if self.meteo == "clair" else .4)); cr.rectangle(random.random() * W, random.random() * hor, 1.3, 1.3); cr.fill()
            f = ((hr + 4) % 24) / 10.5; ax = W * .1 + W * .8 * f; ay = hor - math.sin(min(1, f) * math.pi) * hor * .72
            phase = ((time.time() - 947182440) / 86400 / 29.530588) % 1             # 0 = nouvelle lune, .5 = pleine
            cr.set_source_rgba(.91, .93, 1, 1); cr.arc(ax, ay, 13, 0, 7); cr.fill()
            dec = 26 * (phase if phase < .5 else phase - 1) * 2                         # ombre qui glisse selon la phase
            if abs(dec) < 25.5: cr.set_source_rgba(*c0, 1); cr.arc(ax + (13 * 2 - abs(dec) * 1) * (1 if dec >= 0 else -1) * .5 if dec else ax, ay, 13, 0, 7); cr.fill()
        else:
            f = (hr - 6.5) / 13.5; ax = W * .1 + W * .8 * f; ay = hor - math.sin(f * math.pi) * hor * .75
            cr.set_source_rgba(1, .92, .66, .35); cr.arc(ax, ay, 26, 0, 7); cr.fill(); cr.set_source_rgba(1, .91, .66, 1); cr.arc(ax, ay, 16, 0, 7); cr.fill()
        g = cairo.LinearGradient(0, hor, 0, H); g.add_color_stop_rgba(0, *((0.027, 0.04, 0.1) if self.nuit else (0.11, 0.19, 0.31)), 1); g.add_color_stop_rgba(1, 0.008, 0.012, 0.03, 1)
        cr.set_source(g); cr.rectangle(0, hor, W, H - hor); cr.fill()
        random.seed(13)
        for i in range(70):                                                    # reflets fixes sur la mer
            cr.set_source_rgba(.47, .63, 1, .05 + .08 * random.random()); cr.rectangle(random.random() * W, hor + random.random() * (H - hor), 8 + random.random() * 26, 1); cr.fill()

    def sol(self, cr, W, H):
        """🟪 île + grille néon, 🚗 rues, quartiers, 🌳 parcs (arbres, lampadaires)"""
        A = self.ACC; k = self.k; P = lambda x, y, z=0: self.proj(x, y, z, W, H)
        nq = [q for q in self.quartiers]
        x0 = min((q["x"] for q in nq), default=0) - 1.3; y0 = min((q["y"] for q in nq), default=0) - 1.3
        x1 = max((q["x"] + q["w"] for q in nq), default=8) + 1.3; y1 = max((q["y"] + q["h"] for q in nq), default=6) + 1.3
        ile = [P(x0, y0)[:2], P(x1, y0)[:2], P(x1, y1)[:2], P(x0, y1)[:2]]
        cr.move_to(*ile[0]); [cr.line_to(*v) for v in ile[1:]]; cr.close_path(); cr.set_source_rgba(.07, .04, .14, .93); cr.fill_preserve()
        cr.set_source_rgba(*A, .5); cr.set_line_width(1.5); cr.stroke()
        cr.set_source_rgba(.7, .35, 1, .15 * k + .03); cr.set_line_width(1)
        for i in range(int(x0), int(x1) + 1): cr.move_to(*P(i, y0)[:2]); cr.line_to(*P(i, y1)[:2])
        for j in range(int(y0), int(y1) + 1): cr.move_to(*P(x0, j)[:2]); cr.line_to(*P(x1, j)[:2])
        cr.stroke()
        self.reflets = [(*P((x0 + x1) / 2 + (b["x"] - (x0 + x1) / 2), y1)[:2], b["c"]) for b in list(self.bat.values())[:12] if "x" in b and b["mort"] is None]
        bord = max(v[1] for v in ile); self.reflets = [(x, bord, c) for x, _y, c in self.reflets]
        # rues : entre les colonnes et les rangées de quartiers (+ une avenue au bord de l'île)
        norm = [q for q in nq if not q["spe"]]; xs = sorted({q["x"] for q in norm}); ys = sorted({q["y"] for q in norm})
        larg = max((q["w"] for q in norm), default=7); haut_q = max((q["h"] for q in norm), default=5)
        R = [((x + larg + xs[i + 1]) / 2, y0 + .4, (x + larg + xs[i + 1]) / 2, y1 - .4) for i, x in enumerate(xs[:-1])]
        R += [(x0 + .4, (y + haut_q + ys[i + 1]) / 2, x1 - .4, (y + haut_q + ys[i + 1]) / 2) for i, y in enumerate(ys[:-1])]
        R.append((x0 + .4, y1 - .55, x1 - .4, y1 - .55))
        self.rues = []
        for ax, ay, bx, by in R:
            p, q = P(ax, ay, .02)[:2], P(bx, by, .02)[:2]; self.rues.append((p, q))
            cr.set_source_rgba(.25, .88, 1, .3); cr.set_line_width(3); cr.move_to(*p); cr.line_to(*q); cr.stroke()
        self.poly_q = []
        for q in nq:
            pts = [P(x, y)[:2] for x, y in ((q["x"] - .3, q["y"] - .3), (q["x"] + q["w"] + .3, q["y"] - .3), (q["x"] + q["w"] + .3, q["y"] + q["h"] + .3), (q["x"] - .3, q["y"] + q["h"] + .3))]
            self.poly_q.append((pts, q))
            cible = bool(self.glisse) and self.glisse.get("sur") is q
            col = VIOLET if q["spe"] else (0.25, 0.88, 1.0); fort = q["actif"] or cible
            cr.move_to(*pts[0]); [cr.line_to(*v) for v in pts[1:]]; cr.close_path()
            cr.set_source_rgba(*col, (0.16 if cible else 0.05 + .04 * k) + (.05 if q["actif"] else 0)); cr.fill_preserve()
            cr.set_source_rgba(*(A if fort else col), .9 if fort else .3 + .3 * k); cr.set_line_width(2 if fort else 1); cr.stroke()
            lx, ly, _ = P(q["x"] - .2, q["y"] + q["h"] + .75)
            texte(cr, q["nom"] + ("  ● ici" if q["actif"] else ""), lx, ly, 10, A if q["actif"] else (0.6, 0.64, 0.8), centre=False)
            if not q["spe"]:                                             # 🌳 le parc du quartier : arbres et lampadaires
                for i in range(5):
                    px, py = q["x"] + .4 + i * (q["w"] - .8) / 4, q["y"] + q["h"] - .15
                    if any(b.get("x", -9) <= px <= b.get("x", -9) + b.get("w", 0) and b.get("y", -9) <= py <= b.get("y", -9) + b.get("d", 0) for b in self.bat.values()): continue
                    bx_, by_ = P(px, py)[:2]; hx, hy = P(px, py, .5)[:2]
                    if i % 2:
                        cr.set_source_rgba(.4, .42, .54, 1); cr.set_line_width(1.5); cr.move_to(bx_, by_); cr.line_to(hx, hy - 6); cr.stroke()
                        cr.set_source_rgba(1, .88, .54, .35); cr.arc(hx, hy - 7, 7, 0, 7); cr.fill(); cr.set_source_rgba(1, .88, .54, 1); cr.arc(hx, hy - 7, 3, 0, 7); cr.fill()
                    else:
                        cr.set_source_rgba(.11, .42, .31, 1); cr.arc(hx, hy, 7, 0, 7); cr.fill(); cr.set_source_rgba(.16, .55, .4, 1); cr.arc(hx - 2, hy - 3, 4, 0, 7); cr.fill()

    def scene(self, cr, W, H, now):
        A = self.ACC
        k = self.k; monte = lisse((now - self.t0 - T_VOL * .7) / T_MONTEE)
        self.zones = []; vivants = []; doux = False; anime = now - self.t0 < T_VOL + T_MONTEE or self.ouvre is not None
        for b in self.bat.values():
            if "x" not in b: continue
            if b["mort"] is not None:
                f = (now - b["mort"]) / T_CHUTE
                if f >= 1: continue
                hcur = b["cible"] * (1 - lisse(f)); anime = True
            elif b["ne"] is not None and now - b["ne"] < T_BATIR:
                hcur = b["cible"] * lisse((now - b["ne"]) / T_BATIR); anime = True
            else:
                hcur = b["cible"] * (monte if b["ne"] is None else 1)
            if self.ouvre and self.ouvre[0] is b and STYLES[self.style] == "Ascenseur":
                hcur *= 1 + 6 * lisse((now - self.ouvre[1]) / T_OUVRE)
            if b["cpu"] > 40 or b["mus"]: doux = True
            b["h"] = hcur; vivants.append(b)
        self.anime = anime; self.doux = doux
        if self.glisse and self.glisse.get("bouge"):
            vivants = [b for b in vivants if b is not self.glisse["b"]]
        vivants.sort(key=lambda b: self.proj(b["x"] + b["w"] / 2, b["y"] + b["d"] / 2, 0, W, H)[2])
        for b in vivants: self.immeuble(cr, b, W, H, now, A)
        if self.glisse and self.glisse.get("bouge"):                      # l'immeuble porté suit la souris
            gx, gy = self.glisse["pos"]; c = self.glisse["b"]["c"]
            cr.set_source_rgba(*c, .55); cr.rectangle(gx - 34, gy - 22, 68, 44); cr.fill()
            texte(cr, self.glisse["b"]["nom"], gx, gy, 11, (1, 1, 1), gras=True)
            if not self.glisse.get("sur"):                                 # lâché dans le vide = nouveau bureau
                cr.set_source_rgba(*self.ACC, .9); cr.set_dash([6, 4]); cr.set_line_width(2)
                cr.rectangle(gx - 70, gy - 48, 140, 96); cr.stroke(); cr.set_dash([])
                texte(cr, f"➕ Nouveau bureau {self.libre}", gx, gy + 36, 10, self.ACC, gras=True)
        self.fiche(cr, W, H, A)
        aide = f"VILLE NÉON · glisser = tourner · molette = zoom · clic = fiche · double-clic = y aller · clic droit = menu · S = style : {STYLES[self.style]} · Échap"
        texte(cr, aide, W / 2, H - 26, 10, (0.55, 0.58, 0.72))
        if self.trop: texte(cr, f"+{self.trop} fenêtre(s) de tiroirs non montrée(s) (limite {MAX_SPE} tiroirs × {MAX_FEN_SPE})", W / 2, H - 46, 9, (0.55, 0.58, 0.72))
        if not self.bat: texte(cr, "Aucune fenêtre ouverte : la ville dort", W / 2, H / 2, 16, (0.8, 0.82, 0.95))
        if self.ouvre:
            p = (now - self.ouvre[1]) / T_OUVRE
            if p > .7: cr.set_source_rgba(0.02, 0.025, 0.06, min(1, (p - .7) / .3)); cr.paint()

    def immeuble(self, cr, b, W, H, now, A):
        z = b["h"]; c = b["c"]; P = lambda x, y, zz: self.proj(x, y, zz, W, H)
        alpha = 1.0
        if self.ouvre and self.ouvre[0] is b and STYLES[self.style] == "Hologramme":
            p = (now - self.ouvre[1]) / T_OUVRE; alpha = max(0.0, 1 - p) * (0.5 + 0.5 * abs(math.sin(now * 40)))
        if b["mort"] is not None: alpha *= 1 - lisse((now - b["mort"]) / T_CHUTE) * .5
        coins = [(b["x"], b["y"]), (b["x"] + b["w"], b["y"]), (b["x"] + b["w"], b["y"] + b["d"]), (b["x"], b["y"] + b["d"])]
        bas = [P(x, y, 0) for x, y in coins]; haut = [P(x, y, z) for x, y in coins]
        faces = sorted(range(4), key=lambda i: (bas[i][2] + bas[(i + 1) % 4][2]) / 2)
        for i in faces:
            j = (i + 1) % 4; pts = [bas[i][:2], bas[j][:2], haut[j][:2], haut[i][:2]]
            if z > .02:
                cr.move_to(*pts[0]); [cr.line_to(*v) for v in pts[1:]]; cr.close_path()
                sombre = .06 + .03 * (i % 2); cr.set_source_rgba(sombre, sombre + .02, sombre + .1, .96 * alpha); cr.fill_preserve()
                cr.set_source_rgba(*c, .55 * alpha); cr.set_line_width(1.1); cr.stroke()
                act = min(1.0, .25 + b["cpu"] / 60)                          # plus l'appli travaille, plus il y a de lumières
                n_et = max(1, int(z * 2.2)); larg = math.dist(coins[i], coins[j]); n_col = max(1, int(larg * 2.4))
                cr.set_source_rgba(1, .82, .4, .85 * alpha)
                for et in range(n_et):
                    for co in range(n_col):
                        if b["lum"][(et * 7 + co * 3 + i * 11) % 120] > act: continue
                        u0 = (co + .3) / n_col; u1 = u0 + .45 / n_col; v0 = (et + .35) / n_et; v1 = v0 + .45 / n_et
                        q = [self._sur(bas[i], bas[j], haut[j], haut[i], u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
                        cr.move_to(*q[0]); [cr.line_to(*v) for v in q[1:]]; cr.close_path()
                cr.fill()
            if b["ne"] is not None and now - b["ne"] < T_BATIR:              # échafaudage pendant la construction
                cr.set_source_rgba(1, .82, .4, .7); cr.set_dash([3, 3]); cr.move_to(*bas[i][:2]); cr.line_to(bas[i][0], bas[i][1] - 60); cr.stroke(); cr.set_dash([])
        rouge = b["cpu"] > 40 and b["mort"] is None
        top = c
        # (11/12 : plus de toit rouge qui clignote, demande de Sica ; le processeur reste visible dans la fiche)
        sel = b is self.sel; sur = b is self.survol
        cr.move_to(*haut[0][:2]); [cr.line_to(*v[:2]) for v in haut[1:]]; cr.close_path()
        cr.set_source_rgba(*top, ((.7 if sel else .58 if sur else .45) if z > .02 else .16) * alpha); cr.fill_preserve()
        cr.set_source_rgba(*(A if sel else c), alpha); cr.set_line_width(3 if sel else 1.3); cr.stroke()
        if b["mort"] is not None:                                         # poussière
            f = (now - b["mort"]) / T_CHUTE; random.seed(hash(b["adr"]) & 0xffff)
            for _ in range(18):
                px, py = bas[random.randrange(4)][:2]
                cr.set_source_rgba(.8, .8, .9, .6 * (1 - f)); cr.arc(px + random.uniform(-30, 30) * f, py - random.uniform(0, 40) * (1 - f), 1.6, 0, 7); cr.fill()
        tx, ty = sum(v[0] for v in haut) / 4, sum(v[1] for v in haut) / 4
        texte(cr, b["nom"], tx, ty - 8, 11, (1, 1, 1), alpha, gras=True)
        if b["mus"] and self.titre: self.calques.append(("mus", (tx, ty - 28)))
        xs = [v[0] for v in bas + haut]; ys = [v[1] for v in bas + haut]
        if b["mort"] is None: self.zones.append((min(xs), min(ys), max(xs), max(ys), b))

    @staticmethod
    def _sur(a, b, c, d, u, v):
        """point (u, v) sur la face a-b-c-d (a, b en bas ; c, d en haut)"""
        x0 = a[0] + (b[0] - a[0]) * u; y0 = a[1] + (b[1] - a[1]) * u; x1 = d[0] + (c[0] - d[0]) * u; y1 = d[1] + (c[1] - d[1]) * u
        return x0 + (x1 - x0) * v, y0 + (y1 - y0) * v

    def fiche(self, cr, W, H, A):
        b = self.sel
        if not b or b["mort"] is not None or self.ouvre: return
        x, y, w, h = 28, H - 210, 380, 150; r = 14
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2); cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()
        cr.set_source_rgba(0.06, 0.07, 0.13, 0.92); cr.fill_preserve(); cr.set_source_rgba(*A, .6); cr.set_line_width(1.2); cr.stroke()
        texte(cr, b["nom"], x + 18, y + 24, 15, (1, 1, 1), gras=True, centre=False, contour=False)
        texte(cr, (b["titre"] or "")[:52], x + 18, y + 50, 9, (0.75, 0.78, 0.9), centre=False, contour=False)
        lieu = "tiroir " + b["ws"].split(":", 1)[-1] if b["spe"] else "bureau " + b["ws"]
        texte(cr, f"{lieu}{' · flottante' if b['flot'] else ''}", x + 18, y + 74, 10, (0.25, 0.88, 1.0), centre=False, contour=False)
        texte(cr, f"Mémoire {b['ram']:.0f} Mo  ·  Processeur {b['cpu']:.0f} %", x + 18, y + 98, 10, (1, .82, .4), centre=False, contour=False)
        texte(cr, "Entrée / double-clic = y aller · clic droit = menu", x + 18, y + 124, 9, (0.55, 0.58, 0.72), centre=False, contour=False)

    # ── actions ──
    def aller(self, b):
        if b is None or self.ouvre: return
        self.sel = b; self.ouvre = (b, time.monotonic())

    def tic(self):
        if self.fini: return False
        if self.ouvre and time.monotonic() - self.ouvre[1] >= T_OUVRE:
            dispatch(f"hl.dsp.focus({{ window = 'address:{self.ouvre[0]['adr']}' }})"); self.quitter(); return False
        # léger : 60 images/s seulement quand ça bouge vraiment (ouverture, construction, rotation, glisser) ;
        # enseigne qui clignote / toit rouge : 6 images/s ; sinon rien n'est redessiné
        now = time.monotonic()
        if self.sale or getattr(self, "anime", True) or self.glisse or self.tourne:
            if self.sale: self.plein = True
            self.sale = False; self.t_img = now; self.z.queue_draw()
        elif now - getattr(self, "t_img", 0) > 0.11:                      # décor vivant ~9 images/s : seulement les zones qui bougent
            self.t_img = now
            if self.meteo == "pluie": self.z.queue_draw()
            else:
                for r in getattr(self, "zones_anim", []): self.z.queue_draw_area(*r)
        return True

    def trouver(self, x, y):
        for x0, y0, x1, y1, b in reversed(self.zones):
            if x0 <= x <= x1 and y0 <= y <= y1: return b
        return None

    def quartier_sous(self, x, y):
        for pts, q in self.poly_q:
            if dans(x, y, pts): return q
        return None

    def appui(self, _w, ev):
        if self.ouvre: return True
        b = self.trouver(ev.x, ev.y); self.sale = True
        if ev.button == 3:
            if b: self.sel = b; self.menu(b, ev)
            return True
        if ev.button != 1: return True
        if b:
            t, avant = self.dernier_clic
            if avant is b and time.monotonic() - t < 0.35: self.aller(b); return True
            self.dernier_clic = (time.monotonic(), b); self.sel = b
            self.glisse = {"b": b, "x": ev.x, "y": ev.y, "bouge": False, "pos": (ev.x, ev.y), "sur": None}
        else:
            self.tourne = (ev.x, ev.y, self.yaw, False)
        return True

    def bouge(self, _w, ev):
        if self.glisse:
            g = self.glisse
            if abs(ev.x - g["x"]) + abs(ev.y - g["y"]) > 8: g["bouge"] = True
            g["pos"] = (ev.x, ev.y); g["sur"] = self.quartier_sous(ev.x, ev.y) if g["bouge"] else None
        elif self.tourne:
            x0, y0, yaw0, _ = self.tourne; self.yaw = yaw0 + (ev.x - x0) * 0.4; self.tourne = (x0, y0, yaw0, abs(ev.x - x0) > 4)
        else:
            s = self.trouver(ev.x, ev.y)
            if s is not self.survol: self.survol = s; self.sale = True
        return True

    def relache(self, _w, ev):
        if self.glisse:
            g = self.glisse; self.glisse = None; q = g.get("sur")
            if g["bouge"] and q and q["ws"] != g["b"]["ws"]: self.deplacer(g["b"], q["ws"])
            elif g["bouge"] and not q: self.deplacer(g["b"], str(self.libre))   # dans le vide → nouveau bureau
        elif self.tourne:
            if not self.tourne[3]: self.sel = None                   # simple clic dans le vide = désélectionner
            self.tourne = None
        self.sale = True
        return True

    def molette(self, _w, ev):
        ok, dx, dy = ev.get_scroll_deltas()
        if not ok: dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(ev.direction, 0)
        self.zoom = max(0.5, min(3.0, self.zoom * (0.9 if dy > 0 else 1.1))); self.sale = True; return True

    def deplacer(self, b, ws):
        dispatch(f"hl.dsp.window.move({{ workspace = '{ws}', window = 'address:{b['adr']}', follow = false }})")
        GLib.timeout_add(250, lambda: (self.lire(), False)[1])

    def menu(self, b, ev):
        m = Gtk.Menu()
        def item(t, f, parent=m):
            it = Gtk.MenuItem(label=t); it.connect("activate", lambda *_: f()); parent.append(it)
        relire = lambda: GLib.timeout_add(300, lambda: (self.lire(), False)[1])
        item("🎯  Y aller", lambda: self.aller(b))
        item("⛶  Plein écran", lambda: (dispatch(f"hl.dsp.window.fullscreen({{ window = 'address:{b['adr']}', mode = 'fullscreen' }})"), self.aller(b)))
        item("🪟  Flottante ↔ rangée", lambda: (dispatch(f"hl.dsp.window.float({{ window = 'address:{b['adr']}', action = 'toggle' }})"), relire()))
        sous = Gtk.Menu(); envoi = Gtk.MenuItem(label="📤  Envoyer vers"); envoi.set_submenu(sous); m.append(envoi)
        for i in range(1, 7): item(f"Bureau {i}", lambda i=i: self.deplacer(b, str(i)), sous)
        for q in self.quartiers:
            if q["spe"]: item(q["nom"], lambda q=q: self.deplacer(b, q["ws"]), sous)
        m.append(Gtk.SeparatorMenuItem())
        item("✕  Fermer la fenêtre", lambda: (dispatch(f"hl.dsp.window.close({{ window = 'address:{b['adr']}' }})"), relire()))
        m.show_all(); m.popup_at_pointer(ev); self.menu_ouvert = m

    def touche(self, _w, ev):
        k = Gdk.keyval_name(ev.keyval); self.sale = True
        if k == "Escape": self.quitter(); return True
        if self.ouvre: return True
        if k in ("s", "S"): self.style = (self.style + 1) % len(STYLES); return True
        if k in ("Return", "KP_Enter") and self.sel: self.aller(self.sel); return True
        if k and k.isdigit() and k != "0":
            bs = [b for b in self.bat.values() if b.get("ws") == k and b["mort"] is None]
            if bs: self.sel = bs[0]
            return True
        if k in ("Left", "Right", "Up", "Down"):
            pos = {id(b): ((x0 + x1) / 2, (y0 + y1) / 2) for x0, y0, x1, y1, b in self.zones}
            if not self.sel or id(self.sel) not in pos:
                self.sel = self.zones[0][4] if self.zones else None; return True
            sx, sy = pos[id(self.sel)]; dx, dy = {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}[k]
            meilleur = None
            for x0, y0, x1, y1, b in self.zones:
                if b is self.sel: continue
                vx, vy = (x0 + x1) / 2 - sx, (y0 + y1) / 2 - sy; avant = vx * dx + vy * dy
                if avant <= 5: continue
                score = avant + 2 * abs(vx * dy - vy * dx)
                if meilleur is None or score < meilleur[0]: meilleur = (score, b)
            if meilleur: self.sel = meilleur[1]
            return True
        return False


def main():
    if not deroulant.basculer("ville-neon"): return              # 2e appui = ferme
    import signal as sg
    v = Ville(); GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sg.SIGTERM, lambda: (v.quitter(), False)[1]); Gtk.main()


if __name__ == "__main__":
    main()
