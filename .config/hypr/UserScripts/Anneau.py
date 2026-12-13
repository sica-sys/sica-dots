#!/usr/bin/env python3
"""💫 Anneau : le menu Super+Z en style HUD (maquette « anneau » validée par Sica le 10/12)
   À gauche, un anneau de 10 rubriques qui tourne vers celle choisie ; à droite, ses lignes dans un panneau de verre.
   UNE SEULE SOURCE : les lignes viennent de « BureauMenu.sh liste » ; chaque ligne lance « BureauMenu.sh @@clé ».
   Les groupes (CV…, Carte de visite…) s'ouvrent sur place sous leur ligne.
   Clavier : tape pour chercher partout · ← → rubrique · ↑ ↓ ligne · Entrée ouvrir · Échap fermer · Super+Z re-ferme.
   Anneau.py video → ouvert directement sur une rubrique (Super+Alt+Z = 🎬 Vidéo, dans l'anneau depuis le 13/12).
   Souris : clic sur l'anneau = rubrique · molette sur l'anneau = tourner · clic sur une ligne = ouvrir."""
import os, sys, math, subprocess, unicodedata
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import deroulant
BM = os.path.join(ICI, "BureauMenu.sh")
L, H = 1060, 640
RAYON = 18
POLICE = "JetBrains Mono"
TITRES = "Rajdhani, JetBrains Mono"
RUBS = [("accueil", "🏠", "Accueil"), ("barres", "🧭", "Barres"), ("perso", "🎨", "Look"), ("musique", "🎵", "Musique"),
        ("outils", "🧰", "Outils"), ("apprendre", "🎓", "Apprendre"), ("agenda", "📅", "Agenda"), ("pro", "💼", "Pro"),
        ("video", "🎬", "Vidéo"), ("sante", "🩺", "Santé")]
NAV = {"@perso": "perso", "@musique": "musique", "@outils": "outils", "@apprendre": "apprendre", "@agenda": "agenda",
       "@pro": "pro", "@barres": "barres", "@tout": "accueil", "@video": "video"}
ZONE_ANNEAU = (24, 96, 400, 400)       # x, y, largeur, hauteur de la zone de l'anneau
PAN = (450, 84, L - 450 - 24, H - 84 - 56)
LIG, TETE = 40, 32                     # hauteur d'une ligne / d'un petit titre


def sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def accent():
    try:
        import CouleurCava; return tuple(x / 255 for x in CouleurCava.accent())
    except Exception:
        return (1.0, 0.24, 0.54)


def separer(texte):
    """« 🧾  CV… » → ("🧾", "CV…")"""
    t = texte.strip(); p = t.split(" ", 1)
    if len(p) == 2 and p[0] and not p[0][0].isalnum(): return p[0], p[1].strip()
    return "•", t


def charger():
    """{rubrique: [ligne…]} où ligne = dict(type, ic, txt, cle, aide) ; + détail des groupes"""
    out = subprocess.run(["bash", BM, "liste"], capture_output=True, text=True, timeout=20).stdout
    rubs = {r[0]: [] for r in RUBS}; detail = {}; groupes = {}
    for l in out.splitlines():
        c = (l.split("\t") + [""] * 5)[:5]; rub, typ, txt, cle, aide = c
        if rub == "grp": groupes[txt] = cle.split(); continue
        if rub == "prodetail": ic, t = separer(txt); detail[cle] = {"type": "sub", "ic": ic, "txt": t, "cle": cle, "aide": aide}; continue
        if rub not in rubs: continue
        if typ == "cat":
            rubs[rub].append({"type": "cat", "txt": txt.strip(), "cle": "", "aide": ""}); continue
        if cle == "@tout": continue                                   # « ↩️ Retour » : inutile ici
        if rub == "accueil" and cle in NAV: continue                   # les rubriques sont déjà sur l'anneau
        ic, t = separer(txt)
        rubs[rub].append({"type": "it", "ic": ic, "txt": t, "cle": cle, "aide": aide})
    lignes_video(rubs, detail, groupes)
    return rubs, detail, groupes


def lignes_video(rubs, detail, groupes):
    """13/12 : la rubrique 🎬 Vidéo vit DANS l'anneau (avant : elle ouvrait l'ancienne fenêtre Bureau.py avec sa colonne Accueil…).
    Les données et les actions restent celles de Bureau.py (clips, options, format, démos) : une seule source."""
    try: import Bureau as B
    except Exception: rubs["video"] = []; return
    for k in [k for k in groupes if k.startswith("g_vid")]: groupes.pop(k)
    for k in [k for k in detail if k.startswith("clip:")]: detail.pop(k)
    C = B.clips(); ordre = []
    for c in C:
        if c[0] not in ordre: ordre.append(c[0])
    visite = [c for c in C if "Teaser" not in c[0]]
    R = []
    if B.demo_en_cours(): R.append({"type": "it", "ic": "■", "txt": "Arrêter la démo en cours", "cle": "vid:stop", "aide": "Super+Alt+Échap"})
    R.append({"type": "cat", "txt": "Démos de ma config", "cle": "", "aide": ""})
    R.append({"type": "it", "ic": "▶", "txt": f"Visite complète · {B.duree(sum(c[2] for c in visite))}", "cle": "vid:visite", "aide": f"{len(visite)} clips à la suite"})
    for i, g in enumerate(ordre):
        cg = [c for c in C if c[0] == g]; k = f"g_vid{i}"; nom = g.split("-", 1)[-1]
        R.append({"type": "it", "ic": "🎞️", "txt": f"{nom}…", "cle": k, "aide": f"{len(cg)} clip{'s' if len(cg) > 1 else ''} · {B.duree(sum(c[2] for c in cg))} · Entrée = déplier"})
        groupes[k] = [f"vidg:{i}"] + ["clip:" + c[4] for c in cg]
        detail[f"vidg:{i}"] = {"type": "sub", "ic": "▶", "txt": f"Tout le groupe · {B.duree(sum(c[2] for c in cg))}", "cle": f"vidg:{i}", "aide": nom}
        for c in cg: detail["clip:" + c[4]] = {"type": "sub", "ic": "▸", "txt": c[1] + (" · ◐ flouté" if c[3] else ""), "cle": "clip:" + c[4], "aide": B.duree(c[2])}
    R.append({"type": "cat", "txt": "Enregistrement · Entrée = changer", "cle": "", "aide": ""})
    for cle, titre, sous in B.OPTIONS:
        on = B.opt(cle) == "oui"
        R.append({"type": "it", "ic": "☑" if on else "☐", "txt": f"{titre.split(' ', 1)[-1]} : {'oui' if on else 'non'}", "cle": "vopt:" + cle, "aide": sous})
    pr = B.presentation()
    R.append({"type": "it", "ic": "☑" if pr else "☐", "txt": f"Mode présentation : {'oui' if pr else 'non'}", "cle": "vid:pres", "aide": "infos perso cachées partout"})
    R.append({"type": "it", "ic": "🎬", "txt": f"Format de la vidéo : {dict(B.FORMATS).get(B.format_actuel(), 'Paysage')}", "cle": "vid:format", "aide": "Entrée = format suivant"})
    R.append({"type": "cat", "txt": "Créer", "cle": "", "aide": ""})
    for ic, n, det, cle in B.CREER: R.append({"type": "it", "ic": ic, "txt": n, "cle": cle, "aide": det})
    rubs["video"] = R


def arrondi(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()


def texte(cr, t, x, y, taille, couleur, police=POLICE, gras=False, largeur=None, centre=False, alpha=1.0):
    lay = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription(f"{police} {'Bold ' if gras else ''}{taille}"); lay.set_font_description(fd)
    lay.set_text(t, -1)
    if largeur: lay.set_width(int(largeur * Pango.SCALE)); lay.set_ellipsize(Pango.EllipsizeMode.END)
    w, h = lay.get_pixel_size()
    cr.set_source_rgba(*couleur, alpha); cr.move_to(x - (w / 2 if centre else 0), y - h / 2); PangoCairo.show_layout(cr, lay)
    return w


class Anneau:
    def __init__(self):
        self.rubs, self.detail, self.groupes = charger()
        self.cur = 0; self.angle = 0.0; self.sel = 0; self.defil = 0.0; self.ouvert = None
        self.ACC = accent(); self.vis = []; self.zones = []
        w = self.w = Gtk.Window(title="Anneau"); w.set_decorated(False); w.set_default_size(L, H); w.set_size_request(L, H)
        vis = w.get_screen().get_rgba_visual()
        if vis: w.set_visual(vis)
        w.set_app_paintable(True)
        try:
            gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
            LS.init_for_window(w); LS.set_namespace(w, "anneau"); LS.set_layer(w, LS.Layer.OVERLAY)
            LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
        except (ValueError, ImportError):
            pass
        r, g, b = (int(c * 255) for c in self.ACC)
        css = Gtk.CssProvider(); css.load_from_data(f"""
window {{ background-color: transparent; }}
entry.cherche {{ background-color: alpha(black, 0.5); color: #e8eaf6; border: 1px solid alpha(white, 0.12); border-radius: 12px;
  padding: 6px 12px; font-family: "{POLICE}"; font-size: 13px; box-shadow: none; caret-color: rgb({r},{g},{b}); }}
entry.cherche:focus {{ border-color: rgba({r},{g},{b},0.85); }}
""".encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        ov = Gtk.Overlay(); w.add(ov)
        self.zone = Gtk.DrawingArea(); self.zone.set_size_request(L, H); ov.add(self.zone)
        self.zone.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.zone.connect("draw", self.dessiner); self.zone.connect("button-press-event", self.clic)
        self.zone.connect("scroll-event", self.molette); self.zone.connect("motion-notify-event", self.survol)
        e = self.e = Gtk.SearchEntry(); e.get_style_context().add_class("cherche"); e.set_placeholder_text("Chercher dans tout le bureau…")
        e.set_halign(Gtk.Align.START); e.set_valign(Gtk.Align.START); e.set_margin_start(110); e.set_margin_top(20); e.set_size_request(520, -1)
        e.connect("changed", lambda *_: (setattr(self, "sel", 0), setattr(self, "defil", 0.0), self.zone.queue_draw()))
        e.connect("activate", lambda *_: self.activer())
        ov.add_overlay(e)
        w.connect("key-press-event", self.touche); w.connect("destroy", Gtk.main_quit)
        w.show_all(); e.grab_focus()
        GLib.timeout_add(16, self.animer)

    # ── données affichées ──
    def lignes(self):
        q = sans_accents(self.e.get_text().strip())
        if q:
            res = []
            for rid, ic, nom in RUBS:
                for l in self.rubs[rid]:
                    if l["type"] == "it" and q in sans_accents(l["txt"] + " " + l["aide"]) and not l["cle"].startswith("g_"):
                        res.append(dict(l, aide=nom))
            for l in self.detail.values():
                if q in sans_accents(l["txt"] + " " + l["aide"]): res.append(dict(l, type="it", aide="Pro"))
            return res
        res = []
        for l in self.rubs[RUBS[self.cur][0]]:
            res.append(l)
            if l["cle"] == self.ouvert:
                res += [self.detail[k] for k in self.groupes.get(l["cle"], []) if k in self.detail]
        return res

    def choisissables(self):
        return [i for i, l in enumerate(self.vis) if l["type"] != "cat"]

    # ── actions ──
    def aller(self, i):
        self.cur = i % len(RUBS); self.sel = 0; self.defil = 0.0; self.ouvert = None; self.e.set_text(""); self.zone.queue_draw()

    def activer(self, idx=None):
        ch = self.choisissables()
        if not ch: return
        l = self.vis[ch[min(self.sel, len(ch) - 1)] if idx is None else idx]
        cle = l["cle"]
        if cle.startswith("g_"):
            self.ouvert = None if self.ouvert == cle else cle; self.zone.queue_draw(); return
        if cle == "@complet": self.e.grab_focus(); return
        if self.video(cle): return
        if cle in NAV:
            self.aller([r[0] for r in RUBS].index(NAV[cle])); return
        env = dict(os.environ, BUREAU_RETOUR=f"python3 {os.path.abspath(__file__)}")
        cmd = ["python3", os.path.join(ICI, "Bureau.py"), "video"] if cle == "@video" else ["bash", BM, "@@" + cle]
        subprocess.Popen(cmd, env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Gtk.main_quit()

    def video(self, cle):
        """actions de la rubrique 🎬 Vidéo ; True = géré (les réglages restent ouverts pour en changer plusieurs)"""
        import Bureau as B
        rester = False
        if cle == "vid:stop": subprocess.run(["pkill", "-f", "demos/Demo.sh"])
        elif cle == "vid:visite": C = B.clips(); B.lancer_demo("Visite complète", [c[4] for c in C if "Teaser" not in c[0]])
        elif cle.startswith("vidg:"):
            C = B.clips(); ordre = list(dict.fromkeys(c[0] for c in C)); g = ordre[int(cle[5:])]
            B.lancer_demo(g.split("-", 1)[-1], [c[4] for c in C if c[0] == g])
        elif cle.startswith("clip:"): B.lancer(cle)
        elif cle.startswith("vopt:"): k = cle[5:]; B.set_opt(k, "non" if B.opt(k) == "oui" else "oui"); rester = True
        elif cle == "vid:pres": subprocess.run([os.path.join(ICI, "Presentation.sh"), "off" if B.presentation() else "on"]); rester = True
        elif cle == "vid:format":
            f = [x[0] for x in B.FORMATS]; i = (f.index(B.format_actuel()) + 1) % len(f) if B.format_actuel() in f else 0
            open(B.FORMAT, "w").write(f[i] + "\n"); rester = True
        elif cle.startswith("cmd:"): B.lancer(cle)
        else: return False
        if rester: lignes_video(self.rubs, self.detail, self.groupes); self.zone.queue_draw(); return True
        Gtk.main_quit(); return True

    def touche(self, w, ev):
        k = Gdk.keyval_name(ev.keyval); vide = not self.e.get_text()
        if k == "Escape": Gtk.main_quit(); return True
        if k in ("Right", "Tab") and vide: self.aller(self.cur + 1); return True
        if k in ("Left", "ISO_Left_Tab") and vide: self.aller(self.cur - 1); return True
        n = len(self.choisissables())
        if k == "Down": self.sel = min(self.sel + 1, max(n - 1, 0)); self.suivre(); return True
        if k == "Up": self.sel = max(self.sel - 1, 0); self.suivre(); return True
        if k in ("Return", "KP_Enter"): self.activer(); return True
        return False

    def suivre(self):
        """fait défiler pour que la ligne choisie reste visible"""
        ch = self.choisissables()
        if ch:
            y = self.y_de(ch[min(self.sel, len(ch) - 1)]); hv = PAN[3] - 70
            if y - self.defil < 0: self.defil = y
            elif y + LIG - self.defil > hv: self.defil = y + LIG - hv
        self.zone.queue_draw()

    def y_de(self, idx):
        y = 0
        for l in self.vis[:idx]: y += TETE if l["type"] == "cat" else LIG
        return y

    # ── souris ──
    def segment(self, x, y):
        ax, ay, aw, ah = ZONE_ANNEAU; c = (ax + aw / 2, ay + ah / 2); dx, dy = x - c[0], y - c[1]; d = math.hypot(dx, dy)
        r1 = aw * 0.47; r2 = aw * 0.31
        if not (r2 <= d <= r1): return None
        a = (math.degrees(math.atan2(dy, dx)) + 90 + self.angle) % 360; pas = 360 / len(RUBS)
        return int(((a + pas / 2) % 360) // pas)

    def clic(self, w, ev):
        s = self.segment(ev.x, ev.y)
        if s is not None: self.aller(s); return True
        for (x, y, ww, hh, idx) in self.zones:
            if x <= ev.x <= x + ww and y <= ev.y <= y + hh:
                self.sel = self.choisissables().index(idx); self.activer(idx); return True
        return False

    def survol(self, w, ev):
        for (x, y, ww, hh, idx) in self.zones:
            if x <= ev.x <= x + ww and y <= ev.y <= y + hh:
                s = self.choisissables().index(idx)
                if s != self.sel: self.sel = s; self.zone.queue_draw()
                return

    def molette(self, w, ev):
        ok, dx, dy = ev.get_scroll_deltas()
        if not ok: dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(ev.direction, 0)
        if ev.x < PAN[0]: self.aller(self.cur + (1 if dy > 0 else -1)); return True
        total = sum(TETE if l["type"] == "cat" else LIG for l in self.vis)
        self.defil = max(0.0, min(self.defil + dy * 60, max(0.0, total - (PAN[3] - 70)))); self.zone.queue_draw(); return True

    def animer(self):
        cible = self.cur * 360 / len(RUBS); d = (cible - self.angle + 540) % 360 - 180
        if abs(d) > 0.2: self.angle += d * 0.2; self.zone.queue_draw()
        else: self.angle = cible % 360
        return True

    # ── dessin ──
    def dessiner(self, w, cr):
        A = self.ACC; BL = (0.91, 0.92, 0.96); DOUX = (0.55, 0.58, 0.70); CY = (0.25, 0.88, 1.0)
        cr.set_operator(0); cr.paint(); cr.set_operator(2)
        arrondi(cr, 1, 1, L - 2, H - 2, RAYON); cr.set_source_rgba(0.04, 0.045, 0.085, 0.97); cr.fill_preserve()
        cr.set_source_rgba(*A, 0.45); cr.set_line_width(1.2); cr.stroke()
        for yy in range(4, H - 4, 4):                                   # fines lignes de balayage
            cr.set_source_rgba(1, 1, 1, 0.018); cr.rectangle(2, yy, L - 4, 1); cr.fill()
        texte(cr, "SICA", 28, 36, 15, A, TITRES, True)
        sante = next((l["txt"] for l in self.rubs["accueil"] if l["cle"] == "sante"), "")
        texte(cr, "● " + (sante.split(":")[-1].strip() if sante else "en ligne"), 660, 36, 10, CY, largeur=L - 690)

        # anneau
        ax, ay, aw, ah = ZONE_ANNEAU; cx, cy = ax + aw / 2, ay + ah / 2; r1 = aw * 0.47; r2 = aw * 0.31; n = len(RUBS); pas = 360 / n
        cr.set_source_rgba(*CY, 0.25); cr.set_dash([2, 6]); cr.set_line_width(1); cr.arc(cx, cy, r1 + 10, 0, 2 * math.pi); cr.stroke(); cr.set_dash([])
        for i, (rid, ic, nom) in enumerate(RUBS):
            a0 = math.radians(i * pas - pas / 2 + 1.5 - 90 - self.angle); a1 = math.radians(i * pas + pas / 2 - 1.5 - 90 - self.angle)
            on = i == self.cur
            cr.new_path(); cr.arc(cx, cy, r1, a0, a1); cr.arc_negative(cx, cy, r2, a1, a0); cr.close_path()
            cr.set_source_rgba(*(A if on else (1, 1, 1)), 0.33 if on else 0.045); cr.fill_preserve()
            cr.set_source_rgba(*(A if on else (1, 1, 1)), 0.95 if on else 0.13); cr.set_line_width(2 if on else 1); cr.stroke()
            am = math.radians(i * pas - 90 - self.angle); rm = (r1 + r2) / 2
            texte(cr, ic, cx + rm * math.cos(am), cy + rm * math.sin(am), 17, BL, centre=True)
        cr.move_to(cx - 9, cy - r1 - 20); cr.line_to(cx + 9, cy - r1 - 20); cr.line_to(cx, cy - r1 - 6); cr.close_path(); cr.set_source_rgb(*CY); cr.fill()
        rid, ic, nom = RUBS[self.cur]
        grad_r = r2 * 0.95
        cr.arc(cx, cy, grad_r, 0, 2 * math.pi); cr.set_source_rgba(*A, 0.10); cr.fill()
        texte(cr, ic, cx, cy - 30, 34, BL, centre=True)
        texte(cr, nom, cx, cy + 16, 19, BL, TITRES, True, centre=True)
        nb = sum(1 for l in self.rubs[rid] if l["type"] == "it")
        texte(cr, f"{nb} ligne{'s' if nb > 1 else ''}", cx, cy + 42, 9, DOUX, centre=True)
        texte(cr, "← → rubrique · ↑ ↓ ligne · Entrée ouvrir · Échap fermer", ax + 6, H - 30, 9, DOUX)

        # panneau
        px, py, pw, ph = PAN
        arrondi(cr, px, py, pw, ph, 16); cr.set_source_rgba(0.09, 0.10, 0.17, 0.75); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.08); cr.set_line_width(1); cr.stroke()
        self.vis = self.lignes(); q = self.e.get_text().strip()
        texte(cr, "Résultats" if q else nom, px + 18, py + 30, 22, BL, TITRES, True)
        nch = len(self.choisissables())
        texte(cr, f"{nch} trouvé{'s' if nch > 1 else ''}" if q else ("tape pour chercher partout" if nch else ""), px + pw - 220, py + 32, 9, DOUX, largeur=200)
        cr.save(); cr.rectangle(px + 4, py + 56, pw - 8, ph - 62); cr.clip()
        self.zones = []; y = py + 60 - self.defil; ch = self.choisissables(); selidx = ch[min(self.sel, len(ch) - 1)] if ch else -1
        for idx, l in enumerate(self.vis):
            if l["type"] == "cat":
                texte(cr, l["txt"].replace("━", "").strip(), px + 22, y + TETE / 2 + 4, 9, A, gras=True, alpha=0.9); y += TETE; continue
            sous = l["type"] == "sub"; xx = px + (44 if sous else 12); ww = pw - (56 if sous else 24)
            if idx == selidx:
                arrondi(cr, xx, y + 2, ww, LIG - 4, 10); cr.set_source_rgba(*A, 0.17); cr.fill_preserve(); cr.set_source_rgba(*A, 0.5); cr.stroke()
            if sous: cr.set_source_rgba(*A, 0.8); cr.rectangle(xx - 10, y + 6, 2, LIG - 12); cr.fill()
            texte(cr, l["ic"], xx + 18, y + LIG / 2, 13, BL, centre=True)
            fin = " ›" if l["cle"].startswith("g_") else ""
            aw_ = 0 if sous else 210
            texte(cr, l["txt"] + fin, xx + 40, y + LIG / 2, 11, BL if not sous else (0.85, 0.86, 0.94), largeur=ww - 52 - aw_)
            if aw_ and l["aide"]: texte(cr, l["aide"], xx + ww - aw_, y + LIG / 2, 9, DOUX, largeur=aw_ - 12)
            if py + 56 <= y + LIG / 2 <= py + ph: self.zones.append((xx, y, ww, LIG, idx))
            y += LIG
        if not self.vis: texte(cr, "Rien trouvé : essaie un autre mot", px + 24, py + 90, 11, DOUX)
        cr.restore()
        return False


def main():
    if not deroulant.basculer("anneau"): return            # Super+Z une 2e fois = ferme
    subprocess.run(["pkill", "-x", "rofi"], stderr=subprocess.DEVNULL)
    a = Anneau()
    if len(sys.argv) > 1 and sys.argv[1] in [r[0] for r in RUBS]: a.aller([r[0] for r in RUBS].index(sys.argv[1]))   # « Anneau.py video » = ouvert sur 🎬
    Gtk.main()


if __name__ == "__main__":
    main()
