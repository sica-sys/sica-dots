#!/usr/bin/env python3
"""👤 Fiche perso en menu soudé sous la pastille profil de la Waybar (maquette validée le 02/12).
7 habits, les mêmes que la fiche terminal : A améliorée · B encadrée · C SICA · D néon · E arcade · F contour · G ombre.
Pastilles A à G en bas (ou touche A à G) ; le choix est gardé dans ~/FichePerso/choix.txt (commun avec la version terminal).
Textes : ~/FichePerso/textes.conf · bannières : ~/FichePerso/sica.txt et banniere-*.txt · photo : ~/.config/profil-card/photo.png
Échap, ✕ ou un 2e clic sur 👤 = fermer."""
import os, sys, math, subprocess, html
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

U = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, U)
import deroulant, StyleSica as SS

F = os.path.expanduser("~/FichePerso")
PHOTO = os.path.expanduser("~/.config/profil-card/photo.png")
LARGEUR = 420
PRO = "pro" in sys.argv[1:]          # clic droit sur 👤 : la même fiche avec tes infos pro (~/FichePerso/pro/pro.conf)
NOM_MENU = "fiche-pro-menu" if PRO else "fiche-perso"
CHOIX = F + ("/pro/choix-menu.txt" if PRO else "/choix.txt")      # le style pro est gardé à part
STYLES = [("A", "améliorée"), ("B", "encadrée"), ("C", "SICA"), ("D", "néon"), ("E", "arcade"), ("F", "contour"), ("G", "ombre")]
if PRO: STYLES = STYLES[:2]          # côté pro : seulement A et B (pas les bannières SICA), demandé le 02/12
BANNIERE = {"C": "sica.txt", "D": "banniere-neon.txt", "E": "banniere-arcade.txt", "F": "banniere-contour.txt", "G": "banniere-ombre.txt"}
E = html.escape


# ─────────────── données ───────────────
def textes():
    d = {}
    try:
        for l in open(F + "/textes.conf", encoding="utf-8"):
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.rstrip("\n").split("=", 1); d[k.strip()] = v.strip()
    except OSError: pass
    return d


def style_choisi():
    try:
        s = open(CHOIX).read().strip().upper()
        return s if s in dict(STYLES) else "A"
    except OSError: return "A"


def allume():
    s = int(float(open("/proc/uptime").read().split()[0])); h, m = s // 3600, s % 3600 // 60
    return f"{h} h {m:02d}" if h else f"{m} min"


def musique():
    try:
        o = subprocess.run(["playerctl", "-p", "mpv,%any", "metadata", "--format", "{{artist}} – {{title}}"],
                           capture_output=True, text=True, timeout=1).stdout.strip()
    except Exception: o = ""
    return o.strip(" –") or "rien en ce moment"


def serie():
    try:
        import Revisions; return Revisions.Etat().serie()
    except Exception: return None


def devops():
    try:
        os.environ["DEVOPS_ESSAI"] = "1"; import ParcoursDevops as P
        d = P.donnees(); e = P.etat(); n = e["etape"]
        return n, len(d["etapes"]), P.etape_n(d, n).get("titre", "")
    except Exception: return None


def github():
    try:
        for l in open(F + "/pro/pro.conf", encoding="utf-8"):
            if l.startswith("GITHUB="):
                u = l.split("=", 1)[1].strip()
                return u if u.startswith("http") else "https://" + u
    except OSError: pass
    return "https://github.com/sica-sys"


def pro():
    d = {}
    try:
        for l in open(F + "/pro/pro.conf", encoding="utf-8"):
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.rstrip("\n").split("=", 1)
                if v.strip(): d.setdefault(k.strip(), []).append(v.strip())
    except OSError: pass
    return d


def morceaux(x):
    """« titre | dates | lieu » → (titre, dates, lieu)"""
    m = [p.strip() for p in x.split("|")] + ["", ""]; return m[0], m[1], m[2]


def infos():
    """tout ce que la fiche affiche, version perso ou version pro"""
    if not PRO:
        t = textes(); sr = serie(); dv = devops()
        cartes = [("allumé depuis", allume(), None, 1), ("série de révisions", f"🔥 {sr} jour{'s' if sr and sr > 1 else ''}" if sr is not None else "—", None, 1)]
        if dv:
            pb = Gtk.ProgressBar(); pb.set_fraction(dv[0] / dv[1]); cartes.append((f"parcours devops · étape {dv[0]} sur {dv[1]}", dv[2], pb, 2))
        cartes.append(("en ce moment", "♪ " + musique(), None, 2))
        a = [("╭─", f"<b>{E(t.get('NOM', 'Sica'))} {E(t.get('EMOJI', ''))}</b>"), ("│", f"  🥷 {E(t.get('BIO', ''))}"), ("├─ machine", ""),
             ("│", f"  󰌢 {E(t.get('SETUP', ''))}"), ("│", f"  󰔟 allumé depuis {allume()}"), ("├─ en ce moment", ""), ("│", f"  ♪ {E(musique())}"),
             ("│", f"  🔥 série de révisions : {sr if sr is not None else '—'}")] + ([("│", f"  🗺️ DevOps : étape {dv[0]}/{dv[1]}")] if dv else []) + \
            [("│", f"  󰏗 {E(t.get('PROJETS', ''))}"), ("╰─", f"<i>« {E(t.get('CITATION', ''))} »</i>")]
        return {"titre": "👤 PROFIL", "nom": f"{t.get('NOM', 'Sica')} {t.get('EMOJI', '')}".strip(), "bio": t.get("BIO", ""), "resume": t.get("RESUME", ""),
                "emoji": t.get("EMOJI", ""), "photo": PHOTO, "puces": [p.strip() for p in t.get("SETUP", "").split("·") if p.strip()] + ["🐧 Pop!_OS", "🎯 Red team"],
                "cartes": cartes, "cit": t.get("CITATION", ""), "arbre": a, "joueur": t.get("NOM", "SICA").upper()}
    P = pro(); un = lambda k: (P.get(k) or [""])[0]
    fo, ex, ce = P.get("FORMATION", []), P.get("EXPERIENCE", []), P.get("CERTIFICAT", [])
    cartes = []
    if fo: f0 = morceaux(fo[0]); cartes.append(("formation · " + f0[1], f"{f0[0]}\n{f0[2]}", None, 2))
    if ex: e0 = morceaux(ex[0]); cartes.append(("dernière expérience · " + e0[1], f"{e0[0]}\n{e0[2]}", None, 2))
    if ce: cartes.append((f"certificats · {len(ce)}", "\n".join("🎓 " + morceaux(c)[0] for c in ce), None, 2))
    cartes.append(("contact", f"📍 {un('VILLE')}  ·  ✉️ {un('EMAIL')}", None, 2))
    profil = un("PROFIL"); phrase = profil.split(". ")[0].rstrip(".") + "." if profil else ""
    a = [("╭─", f"<b>{E(un('NOM'))}</b>"), ("│", f"  💼 {E(un('TITRE'))}"), ("├─ compétences", "")] + \
        [("│", f"  • {E(c)}") for c in P.get("COMPETENCE", [])[:4]] + [("├─ parcours", "")] + \
        [("│", f"  🎓 {E(morceaux(x)[0])}") for x in fo[:1]] + [("│", f"  🧰 {E(morceaux(x)[0])}") for x in ex[:1]] + \
        [("│", f"  📜 {len(ce)} certificats")] + [("╰─", f"📍 {E(un('VILLE'))} · {E(un('EMAIL'))}")]
    photo_pro = os.path.join(F, "pro", un("PHOTO")) if un("PHOTO") else PHOTO
    return {"titre": "💼 PRO", "nom": un("NOM"), "bio": un("TITRE"), "resume": un("TITRE"), "emoji": "💼",
            "photo": photo_pro if os.path.exists(photo_pro) else PHOTO, "puces": P.get("COMPETENCE", [])[:6],
            "cartes": cartes, "cit": phrase, "arbre": a, "joueur": un("NOM").split(" ")[0].upper()}


def banniere(s):
    try: return [l.rstrip("\n") for l in open(os.path.join(F, BANNIERE[s]), encoding="utf-8") if l.strip()]
    except OSError: return ["SICA"]


# ─────────────── couleurs ───────────────
ACC = SS.accent()
CLAIR = tuple(x + (1 - x) * 0.55 for x in ACC)


def hx(c): return "#%02x%02x%02x" % tuple(int(max(0, min(1, x)) * 255) for x in c)


def mix(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def degrade(L, sens):
    """bannière en markup : sens 'h' = de gauche à droite, 'v' = de haut en bas"""
    w = max(map(len, L)) or 1; out = []
    for r, l in enumerate(L):
        if sens == "v": out.append(f'<span foreground="{hx(mix(ACC, CLAIR, r / max(len(L) - 1, 1)))}">{E(l)}</span>')
        else: out.append("".join(f'<span foreground="{hx(mix(ACC, CLAIR, i / w))}">{E(ch)}</span>' if ch.strip() else " " for i, ch in enumerate(l)))
    return "\n".join(out)


def ombre(L):
    """lettres en dégradé + ombre ▒ décalée d'une case en bas à droite (comme le style G du terminal)"""
    w = max(map(len, L)); G = [l.ljust(w + 1) for l in L] + [" " * (w + 1)]; sombre = hx(tuple(x * 0.35 for x in ACC)); out = []
    for r, l in enumerate(G):
        s = ""
        for c, ch in enumerate(l):
            if ch.strip(): s += f'<span foreground="{hx(mix(ACC, CLAIR, c / w))}">{E(ch)}</span>'
            elif r > 0 and c > 0 and G[r - 1][c - 1].strip(): s += f'<span foreground="{sombre}">▒</span>'
            else: s += " "
        out.append(s)
    return "\n".join(out)


CSS = f"""
label.f-nom {{ font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 22px; color: #ecedf2; }}
label.f-bio {{ color: #c9cbd6; font-size: 12px; }}
label.f-ban {{ font-family: "JetBrains Mono", monospace; font-size: 10px; }}
label.f-neon {{ font-weight: bold; text-shadow: 0 0 6px {hx(ACC)}, 0 0 14px alpha({hx(ACC)}, 0.7); }}
label.f-arbre {{ font-family: "JetBrains Mono", monospace; font-size: 11px; color: #dfe1ea; }}
label.f-puce {{ border: 1px solid #2b2e38; border-radius: 99px; padding: 1px 9px; font-size: 11px; color: #c9cbd6; }}
label.f-petit {{ font-family: "JetBrains Mono", monospace; font-size: 9.5px; color: #8d92a3; letter-spacing: 1px; }}
label.f-val {{ font-family: "JetBrains Mono", monospace; font-size: 14px; font-weight: bold; color: #ecedf2; }}
label.f-cit {{ font-style: italic; color: #c9cbd6; font-size: 12px; }}
.f-cit-box {{ border-left: 3px solid {hx(ACC)}; padding: 6px 10px; margin: 0 14px; }}
label.f-arcade {{ font-family: "JetBrains Mono", monospace; font-size: 11px; color: {hx(CLAIR)}; letter-spacing: 1px; }}
button.f-style {{ background-image: none; background-color: alpha(#1a1c23, 0.85); color: #8d92a3; border: 1px solid #2b2e38;
  border-radius: 99px; box-shadow: none; padding: 0 8px; min-height: 22px; min-width: 0; font-family: "JetBrains Mono", monospace; font-weight: bold; }}
button.f-style:hover {{ border-color: {hx(ACC)}; color: #ecedf2; }}
button.f-on {{ background-color: alpha({hx(ACC)}, 0.35); color: #ffffff; border-color: {hx(ACC)}; }}
progressbar trough {{ min-height: 6px; border-radius: 99px; background-color: alpha(white, 0.08); border: none; }}
progressbar progress {{ min-height: 6px; border-radius: 99px; background-color: {hx(ACC)}; border: none; }}
"""


def lab(texte, cls=None, markup=False, xalign=0.0):
    l = Gtk.Label(xalign=xalign)
    if markup: l.set_markup(texte)
    else: l.set_text(texte)
    if cls:
        for c in cls.split(): l.get_style_context().add_class(c)
    l.set_line_wrap(True); l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR); l.set_max_width_chars(34)   # sinon le label élargit le menu
    return l


def photo(taille, ronde, chemin=PHOTO):
    zone = Gtk.DrawingArea(); zone.set_size_request(taille, taille)
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(chemin); c = min(pb.get_width(), pb.get_height())
        pb = pb.new_subpixbuf((pb.get_width() - c) // 2, (pb.get_height() - c) // 2, c, c).scale_simple(taille, taille, GdkPixbuf.InterpType.BILINEAR)
    except Exception: pb = None

    def dessin(_z, cr):
        r = taille / 2 if ronde else 16
        cr.new_sub_path()
        for cx, cy, a in ((taille - r, r, -math.pi / 2), (taille - r, taille - r, 0), (r, taille - r, math.pi / 2), (r, r, math.pi)):
            cr.arc(cx, cy, r, a, a + math.pi / 2)
        cr.close_path(); cr.save(); cr.clip()
        if pb: Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0); cr.paint()
        cr.restore(); cr.set_source_rgba(*ACC, 1); cr.set_line_width(2)
        cr.new_sub_path()
        for cx, cy, a in ((taille - r, r, -math.pi / 2), (taille - r, taille - r, 0), (r, taille - r, math.pi / 2), (r, r, math.pi)):
            cr.arc(cx, cy, r - 1, a, a + math.pi / 2)
        cr.close_path(); cr.stroke()
        return False
    zone.connect("draw", dessin)
    return zone


def carte(titre, valeur=None, widget=None):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); b.get_style_context().add_class("sica-carte")
    b.pack_start(lab(titre.upper(), "f-petit"), False, False, 0)
    if valeur is not None: b.pack_start(lab(valeur, "f-val"), False, False, 0)
    if widget is not None: b.pack_start(widget, False, False, 0)
    return b


# ─────────────── fenêtre ───────────────
class Fiche:
    def __init__(self):
        self.style = style_choisi(); self.clignote = None
        w = self.w = Gtk.Window(title="👤 Fiche perso"); w.set_size_request(LARGEUR, -1)
        deroulant.poser(w, LARGEUR, NOM_MENU, echap=False)
        p = Gtk.CssProvider(); p.load_from_data((SS.css() + CSS).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        w.connect("key-press-event", self.touche); w.connect("destroy", Gtk.main_quit)

        racine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); w.add(racine); SS.peindre(racine)
        h, self.statut, bt = SS.entete(infos()["titre"])
        x = SS.bouton("✕", "Fermer (Échap)"); x.connect("clicked", lambda *_: w.destroy()); bt.pack_start(x, False, False, 0)
        racine.pack_start(h, False, False, 0)
        self.corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); self.corps.set_margin_top(12); self.corps.set_margin_bottom(4)
        racine.pack_start(self.corps, False, False, 0)

        bas = Gtk.Box(spacing=6); bas.set_margin_start(12); bas.set_margin_end(12); bas.set_margin_bottom(10)
        boutons = ((("📄 CV", "Ouvrir ton CV (PDF)", self.cv), ("🐙 GitHub", github(), self.ouvrir_github), ("🪪 Carte", "Ta carte de visite (style sombre)", self.carte),
                    ("🎤 Pitch", "Pitch 30 s cybersécurité, avec chrono", self.pitch), ("📋 Tout", "La fiche pro complète", self.complete)) if PRO else
                   (("🐙 GitHub", github(), self.ouvrir_github), ("🔳 QR", "QR code de ton GitHub (copié + enregistré)", self.qr),
                    ("✏️ Textes", "Modifier tes textes (textes.conf)", self.modifier), ("🖥️ Terminal", "L'ancienne fiche dans le terminal", self.terminal)))
        for t, info, f in boutons:
            b = SS.bouton(t, info); b.connect("clicked", lambda _b, f=f: f()); bas.pack_start(b, True, True, 0)
        racine.pack_start(bas, False, False, 0)

        pied = Gtk.Box(spacing=4); pied.get_style_context().add_class("sica-pied")
        st = lab("STYLE", "f-petit"); st.set_line_wrap(False); pied.pack_start(st, False, False, 4)
        self.pastilles = {}
        for s, nom in STYLES:
            b = Gtk.Button(label=s); b.set_tooltip_text(f"{s} · {nom}"); b.get_style_context().add_class("f-style")
            b.connect("clicked", lambda _b, s=s: self.changer(s)); pied.pack_start(b, False, False, 0); self.pastilles[s] = b
        racine.pack_start(pied, False, False, 0)
        self.construire(); w.show_all()

    # ── habits ──
    def construire(self):
        for c in self.corps.get_children(): self.corps.remove(c)
        if self.clignote: GLib.source_remove(self.clignote); self.clignote = None
        s = self.style; d = infos(); nom = d["nom"]
        self.statut.set_markup(f"style {s} · {dict(STYLES)[s]}")
        for k, b in self.pastilles.items():
            (b.get_style_context().add_class if k == s else b.get_style_context().remove_class)("f-on")
        C = self.corps

        def marge(wd): wd.set_margin_start(14); wd.set_margin_end(14); return wd

        if s in ("A", "B"):
            l = Gtk.Box(spacing=14); l.pack_start(photo(78, s == "B", d["photo"]), False, False, 0)
            if s == "A":
                v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); v.set_valign(Gtk.Align.CENTER)
                v.pack_start(lab(nom, "f-nom"), False, False, 0); v.pack_start(lab(d["bio"], "f-bio"), False, False, 0)
                l.pack_start(v, True, True, 0)
            else:
                l.pack_start(self.arbre(d), True, True, 0)
            C.pack_start(marge(l), False, False, 0)
        else:
            L = banniere(s)
            if s == "E":
                self.score = lab(f"1UP  {d['joueur'][:8]}     HI-SCORE {len(os.listdir(U)):03d}     CREDIT 01", "f-arcade", xalign=0.5)
                C.pack_start(self.score, False, False, 0)
            rendu = {"C": degrade(L, "h"), "D": f"<b>{degrade(L, 'v')}</b>", "E": f'<b><span foreground="{hx(CLAIR)}">{E(chr(10).join(L))}</span></b>',
                     "F": f'<b><span foreground="{hx(ACC)}">{E(chr(10).join(L))}</span></b>', "G": ombre(L)}[s]
            b = lab(rendu, "f-ban" + (" f-neon" if s == "D" else ""), markup=True, xalign=0.5); b.set_line_wrap(False); b.set_justify(Gtk.Justification.LEFT)
            C.pack_start(b, False, False, 0)
            if s == "F":
                w = max(map(len, L)); trait = "━" * max(4, (w - 6) // 2)
                C.pack_start(lab(f'<span foreground="{hx(CLAIR)}">{trait}  {E(d["emoji"])}  {trait}</span>', "f-ban", True, 0.5), False, False, 0)
            sous = d["resume"] if s == "C" else d["bio"]
            C.pack_start(lab(f"<b>{E(nom)}</b>  ·  {E(sous or '')}", "f-bio", True, 0.5), False, False, 0)
            if s == "E":
                self.piece = lab("— INSERT COIN —", "f-arcade", xalign=0.5); C.pack_start(self.piece, False, False, 0)
                self.clignote = GLib.timeout_add(600, lambda: (self.piece.set_opacity(1.3 - self.piece.get_opacity()), True)[1])

        if s != "B":
            pu = Gtk.FlowBox(); pu.set_selection_mode(Gtk.SelectionMode.NONE); pu.set_max_children_per_line(6); pu.set_min_children_per_line(2); pu.set_homogeneous(False); pu.set_column_spacing(6); pu.set_row_spacing(6)
            for x in d["puces"]:
                pl = lab(x, "f-puce"); pl.set_line_wrap(False); pu.add(pl)
            C.pack_start(marge(pu), False, False, 0)
            g = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
            col = ligne = 0
            for titre, val, wd, large in d["cartes"]:          # cartes d'une case (côte à côte) ou de deux (toute la largeur)
                if large == 2 and col: ligne += 1; col = 0
                g.attach(carte(titre, val, wd), col, ligne, large, 1)
                col += large
                if col >= 2: ligne += 1; col = 0
            g.set_margin_start(12); g.set_margin_end(12); C.pack_start(g, False, False, 0)
            if d["cit"]:
                cb = Gtk.Box(); cb.get_style_context().add_class("f-cit-box"); cb.pack_start(lab(f"« {d['cit']} »", "f-cit"), True, True, 0)
                C.pack_start(cb, False, False, 0)
        C.show_all()
        self.w.resize(LARGEUR, 1)          # la fenêtre reprend la taille du nouvel habit

    def arbre(self, d):
        a = hx(ACC)
        L = [f'<span foreground="{a}">{E(k)}</span>' + (f" {v}" if k in ("╭─", "╰─") else v) for k, v in d["arbre"]]
        l = lab("\n".join(x for x in L if x), "f-arbre", markup=True); l.set_max_width_chars(44); l.set_valign(Gtk.Align.CENTER)
        return l

    # ── actions ──
    def changer(self, s):
        self.style = s
        try: open(CHOIX, "w").write(s + "\n")
        except OSError: pass
        self.construire()

    def touche(self, _w, e):
        if e.keyval == Gdk.KEY_Escape: self.w.destroy(); return True
        k = (Gdk.keyval_name(e.keyval) or "").upper()
        if k in dict(STYLES): self.changer(k); return True
        return False

    def lancer(self, cmd):
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); self.w.destroy()

    def ouvrir_github(self): self.lancer(["xdg-open", github()])
    def qr(self): self.lancer(["python3", os.path.join(U, "QrCode.py"), github()])

    def modifier(self):
        kb = os.path.expanduser("~/.local/kitty.app/bin/kitty"); kb = kb if os.access(kb, os.X_OK) else "kitty"
        self.lancer([kb, "-e", os.environ.get("EDITOR", "nvim"), F + "/textes.conf"])

    def cv(self):
        c = (pro().get("CV") or ["CV-Sica.pdf"])[0]; self.lancer(["xdg-open", os.path.join(F, "pro", c)])

    def carte(self): self.lancer(["python3", os.path.join(U, "Carte.py"), "sombre"])
    def pitch(self): self.lancer(["python3", os.path.join(U, "Pitch.py"), "cyber"])
    def complete(self): self.lancer(["python3", os.path.join(F, "pro", "FichePro.py"), "--complete"])

    def terminal(self): self.lancer([os.path.expanduser("~/.config/hypr/scripts/ProfilCard.sh"), "terminal"])


if __name__ == "__main__":
    if not deroulant.basculer(NOM_MENU): sys.exit(0)
    autre = os.path.join(deroulant.RUN, ("fiche-perso" if PRO else "fiche-pro-menu") + ".pid")   # une seule fiche à la fois sous 👤
    try:
        pid = int(open(autre).read())
        if "FicheMenu" in open(f"/proc/{pid}/cmdline").read(): os.kill(pid, 15)
    except (OSError, ValueError): pass
    Fiche(); Gtk.main()
