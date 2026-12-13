#!/usr/bin/env python3
"""🎬 Titres des démos : l'onglet du Studio SICA où tu changes le texte et le style des titres qui s'affichent pendant les démos vidéo.
  TitresDemos.py        → la page seule dans une fenêtre (sinon : Studio SICA → onglet « Titres des démos »)
Tes réglages : ~/.config/intros-sica/titres-demos.json (voir demos/Titres.py). Enregistré tout seul à chaque changement."""
import os, sys, time, glob, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); U = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(U, "demos")); sys.path.insert(0, U)
import Titres
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
V = Gtk.Orientation.VERTICAL

CSS = b"""
.choisi { background-color: alpha(#c678dd, 0.12); border: 1px solid #c678dd; border-radius: 10px; }
.ligne { border: 1px solid transparent; border-radius: 10px; padding: 4px; }
button.pilule { border-radius: 10px; padding: 4px 10px; }
button.pilule.on { background-color: alpha(#c678dd, 0.25); border-color: #c678dd; color: #ffffff; font-weight: bold; }
.etiq { background-color: alpha(#c678dd, 0.15); color: #e0b6ef; border-radius: 10px; padding: 2px 9px; font-size: 11px; }
.grp { border-radius: 10px; padding: 7px 10px; }
.auto { color: #9a94b8; font-style: italic; font-size: 11px; }
"""


def cava():
    try:
        from CavaLiquide import conf, palette, hexrgb
        return palette(conf(), pour_waybar=True) or [hexrgb("#c678dd")]
    except Exception:
        return [(0.78, 0.47, 0.87)]


def intros():
    """[(libellé, chemin)] des intros SICA en format PC (paysage) déjà générées."""
    try:
        import moteur; d = moteur.dossier_sortie()
    except Exception:
        d = os.path.expanduser("~/Videos/Intros-SICA")
    L = [f for f in sorted(glob.glob(os.path.join(d, "*.mp4")), key=os.path.getmtime, reverse=True) if "-mobile" not in f and "-carre" not in f]
    return [("Intro : " + os.path.basename(f)[:-4].replace("intro-", "").replace("-pc", "").replace("-", " "), f) for f in L]


def page():
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w
    def lab(t, *n, wrap=False):
        l = Gtk.Label(label=t, xalign=0); l.set_line_wrap(wrap); return cls(l, *n)

    C = Titres.charger(); CLIPS = Titres.clips(); CS = cava()
    groupes = []
    for g, *_ in CLIPS:
        if g not in groupes: groupes.append(g)
    E = {"grp": groupes[0] if groupes else "", "sel": None, "t0": time.time(),
         "st": Titres.style(C), "duree": 2.5, "apercu": ("Titre", "sous-titre")}

    def sauver(): Titres.sauver(C); info.set_text("✓ Enregistré")

    racine = Gtk.Box(orientation=V, spacing=0)
    corps = Gtk.Box(spacing=0); racine.pack_start(corps, True, True, 0)

    # ----- gauche : recherche + groupes -----
    g = Gtk.Box(orientation=V, spacing=6); g.set_border_width(14); g.set_size_request(230, -1); corps.pack_start(g, False, False, 0)
    cherche = Gtk.SearchEntry(); cherche.set_placeholder_text("Chercher un clip ou un titre"); g.pack_start(cherche, False, False, 0)
    g.pack_start(lab("GROUPES", "sect"), False, False, 4)
    bg = {}
    for nom in groupes:
        n = sum(1 for x in CLIPS if x[0] == nom)
        b = cls(Gtk.Button(), "grp"); bx = Gtk.Box(spacing=6); bx.pack_start(lab(nom.replace("-", " · ", 1)), True, True, 0); bx.pack_end(lab(str(n), "muted"), False, False, 0)
        b.add(bx); b.connect("clicked", lambda _b, k=nom: (E.update(grp=k), cherche.set_text(""), remplir())); g.pack_start(b, False, False, 0); bg[nom] = b

    # ----- centre : les clips -----
    sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); corps.pack_start(sw, True, True, 0)
    centre = Gtk.Box(orientation=V, spacing=12); centre.set_border_width(14); sw.add(centre)

    # ----- droite : aperçu + style -----
    d = Gtk.Box(orientation=V, spacing=10); d.set_border_width(14); d.set_size_request(360, -1); corps.pack_start(d, False, False, 0)
    d.pack_start(lab("APERÇU EN DIRECT", "sect"), False, False, 0)
    zone = Gtk.DrawingArea(); zone.set_size_request(330, 186); d.pack_start(cls(zone, "apercu"), False, False, 0)
    def dessin(w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        cr.set_source_rgb(.02, .024, .04); cr.paint()
        du = float(E["duree"]); t = (time.time() - E["t0"]) % (du + .8)
        Titres.dessiner(cr, W, H, t, du, E["apercu"][0], E["apercu"][1], E["st"], CS, echelle=W / 1920 * 1.5)
    zone.connect("draw", dessin); GLib.timeout_add(33, lambda: (zone.queue_draw(), True)[1])

    def rangee(titre, choix, cle):
        d.pack_start(lab(titre, "sect"), False, False, 0)
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(5); fb.set_min_children_per_line(3); d.pack_start(fb, False, False, 0)
        bs = {}
        for k, nom in choix.items():
            b = cls(Gtk.Button(label=nom), "pilule"); b.connect("clicked", lambda _b, k=k: (E["st"].__setitem__(cle, k), E.update(t0=time.time()), maj_pilules())); fb.add(b); bs[k] = b
        return bs
    b_fx = rangee("APPARITION", Titres.FX, "fx"); b_co = rangee("COULEUR", Titres.COULEURS, "couleur"); b_po = rangee("POSITION", Titres.POSITIONS, "position")
    ld = Gtk.Box(spacing=8); d.pack_start(ld, False, False, 0)
    ld.pack_start(lab("DURÉE", "sect"), False, False, 0)
    sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 6, .5); sc.set_draw_value(False); ld.pack_start(sc, True, True, 0)
    lab_d = lab("2,5 s"); ld.pack_start(lab_d, False, False, 0)
    def f_duree(*_): E["duree"] = sc.get_value(); lab_d.set_text(f"{E['duree']:.1f} s".replace(".", ",")); E["t0"] = time.time()
    sc.connect("value-changed", f_duree)
    d.pack_start(lab("La durée ne change que le titre choisi. Le style par défaut garde la durée prévue dans chaque clip.", "muted", wrap=True), False, False, 0)
    def maj_pilules():
        for bs, cle in ((b_fx, "fx"), (b_co, "couleur"), (b_po, "position")):
            for k, b in bs.items():
                (b.get_style_context().add_class if E["st"].get(cle) == k else b.get_style_context().remove_class)("on")
    bb = Gtk.Box(spacing=6); d.pack_end(bb, False, False, 0)
    b_un = Gtk.Button(label="Ce titre seulement"); b_tous = Gtk.Button(label="Style par défaut (tous)")
    bb.pack_start(b_un, True, True, 0); bb.pack_start(b_tous, True, True, 0)

    # ----- bas -----
    bas = Gtk.Box(spacing=10); bas.set_border_width(10); racine.pack_start(bas, False, False, 0)
    bas.pack_start(lab("Avant la démo", "muted"), False, False, 0)
    AV = [("Compte à rebours 3-2-1", "compte"), ("Rien", "rien")] + intros()
    cb = Gtk.ComboBoxText()
    for nom, _ in AV: cb.append_text(nom)
    cb.set_active(next((i for i, (_, v) in enumerate(AV) if v == C.get("avant")), 0)); bas.pack_start(cb, False, False, 0)
    cb.connect("changed", lambda *_: (C.__setitem__("avant", AV[max(0, cb.get_active())][1]), sauver()))
    info = lab("", "muted"); bas.pack_start(info, True, True, 0)
    b_rz = cls(Gtk.Button(label="Remettre les textes d'origine"), "danger"); bas.pack_end(b_rz, False, False, 0)

    # ----- logique -----
    def cle_de(clip, t): return f"{clip}|{t}"
    def choisir(sel, apercu):
        E["sel"] = sel; E["apercu"] = apercu
        kind, clip, x = sel
        if kind == "orig": perso = C["titres"].get(cle_de(clip, x[0]), {}).get("style"); E["duree"] = float((perso or {}).get("duree") or x[2])
        else: perso = (C["ajouts"].get(clip, [{}] * (x + 1))[x] or {}).get("style"); E["duree"] = float((perso or {}).get("duree") or 2.5)
        E["st"] = Titres.style(C, perso); sc.set_value(E["duree"]); E["t0"] = time.time(); maj_pilules()
        for r in lignes: r[0].get_style_context().remove_class("choisi")
        for r in lignes:
            if r[1] == sel: r[0].get_style_context().add_class("choisi")
    lignes = []
    def etiquette(perso):
        return Titres.FX.get((perso or {}).get("fx"), "Par défaut") if perso else "Par défaut"

    def ligne_titre(boite, clip, x, i=None):
        """une ligne (titre d'origine si i est None, sinon titre ajouté n° i)"""
        r = cls(Gtk.Box(spacing=8), "ligne"); boite.pack_start(r, False, False, 0)
        e1 = Gtk.Entry(); e2 = Gtk.Entry(); e1.set_hexpand(True); e2.set_hexpand(True)
        if i is None:
            t, so, du, modif = x; p = C["titres"].get(cle_de(clip, t), {})
            e1.set_placeholder_text(t); e2.set_placeholder_text(so or "(pas de sous-titre)")
            e1.set_text(p.get("titre", "")); e2.set_text(p.get("sous", ""))
            sel = ("orig", clip, x)
            if not modif:
                e1.set_sensitive(False); e2.set_sensitive(False); e1.set_tooltip_text("Texte automatique (il change pendant le clip) : seul le style s'applique.")
            def maj(*_):
                k = cle_de(clip, t); q = C["titres"].setdefault(k, {})
                for champ, e in (("titre", e1), ("sous", e2)):
                    v = e.get_text().strip()
                    if v: q[champ] = v
                    else: q.pop(champ, None)
                if not q: C["titres"].pop(k, None)
                E["apercu"] = (e1.get_text() or t, e2.get_text() or so); sauver(); compte()
            ap = lambda: (e1.get_text() or t, e2.get_text() or so)
            et = cls(lab(etiquette(p.get("style"))), "etiq")
        else:
            a = C["ajouts"][clip][i]; e1.set_placeholder_text("Ton titre"); e2.set_placeholder_text("Sous-titre"); e1.set_text(a.get("titre", "")); e2.set_text(a.get("sous", ""))
            sel = ("ajout", clip, i)
            def maj(*_): a["titre"] = e1.get_text().strip(); a["sous"] = e2.get_text().strip(); E["apercu"] = (a["titre"] or "Ton titre", a["sous"]); sauver(); compte()
            ap = lambda: (e1.get_text() or "Ton titre", e2.get_text())
            et = cls(lab("Ajouté · au début du clip"), "etiq")
        r.pack_start(e1, True, True, 0); r.pack_start(e2, True, True, 0); r.pack_start(et, False, False, 0)
        if i is not None:
            bx = Gtk.Button(label="✕"); bx.set_tooltip_text("Retirer ce titre ajouté")
            bx.connect("clicked", lambda *_: (C["ajouts"][clip].pop(i), C["ajouts"].pop(clip) if not C["ajouts"][clip] else None, sauver(), remplir())); r.pack_start(bx, False, False, 0)
        for e in (e1, e2):
            e.connect("changed", maj); e.connect("focus-in-event", lambda *_: (choisir(sel, ap()), False)[1])
        bsel = Gtk.Button(label="Choisir"); bsel.connect("clicked", lambda *_: choisir(sel, ap())); r.pack_start(bsel, False, False, 0)
        lignes.append((r, sel, et))

    def remplir():
        for c in centre.get_children(): centre.remove(c)
        lignes.clear(); q = cherche.get_text().strip().lower()
        for nom, b in bg.items():
            (b.get_style_context().add_class if (nom == E["grp"] and not q) else b.get_style_context().remove_class)("choisi")
        tete = Gtk.Box(spacing=10); centre.pack_start(tete, False, False, 0)
        tete.pack_start(lab(("Recherche : " + q) if q else E["grp"].split("-", 1)[-1], "titre"), False, False, 0)
        tete.pack_start(lab("case vide = texte d'origine (en gris)", "muted"), False, False, 0)
        n = 0
        for grp, f, nom, T in CLIPS:
            if q:
                if q not in (nom + " " + f + " " + " ".join(t[0] + " " + t[1] for t in T)).lower(): continue
            elif grp != E["grp"]: continue
            n += 1
            carte = cls(Gtk.Box(orientation=V, spacing=6), "carte"); carte.set_border_width(10); centre.pack_start(carte, False, False, 0)
            h = Gtk.Box(spacing=8); carte.pack_start(h, False, False, 0)
            h.pack_start(lab(nom), False, False, 0); h.pack_start(lab(f, "muted"), False, False, 0)
            ba = Gtk.Button(label="+ Ajouter un titre"); h.pack_end(ba, False, False, 0)
            ba.connect("clicked", lambda _b, f=f: (C["ajouts"].setdefault(f, []).append({"titre": "", "sous": ""}), sauver(), remplir()))
            if not T and not C["ajouts"].get(f): carte.pack_start(lab("Pas de titre dans ce clip.", "auto"), False, False, 0)
            for x in T: ligne_titre(carte, f, x)
            for i in range(len(C["ajouts"].get(f, []))): ligne_titre(carte, f, None, i)
        if not n: centre.pack_start(lab("Aucun clip ne correspond.", "muted"), False, False, 0)
        centre.show_all()

    def compte():
        n = len(C["titres"]) + sum(len(v) for v in C["ajouts"].values())
        info.set_text(f"{len(CLIPS)} clips · {n} titre(s) changé(s) ou ajouté(s)")

    def appliquer_un(*_):
        if not E["sel"]: info.set_text("Choisis d'abord un titre (bouton « Choisir » ou clic dans une case)."); return
        kind, clip, x = E["sel"]; s = {k: E["st"][k] for k in ("fx", "couleur", "position")}; s["duree"] = round(E["duree"], 1)
        if kind == "orig": C["titres"].setdefault(cle_de(clip, x[0]), {})["style"] = s
        else: C["ajouts"][clip][x]["style"] = s
        sauver(); sel = E["sel"]; remplir(); choisir(sel, E["apercu"]); info.set_text("✓ Style appliqué à ce titre")
    def appliquer_tous(*_):
        C["defaut"] = {k: E["st"][k] for k in ("fx", "couleur", "position")}; sauver(); remplir(); info.set_text("✓ Style par défaut pour tous les titres (sauf ceux réglés un par un)")
    def remettre(*_):
        dlg = Gtk.MessageDialog(transient_for=racine.get_toplevel(), modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO,
                                text="Remettre tous les textes et styles d'origine ?\nTes titres ajoutés seront retirés aussi.")
        r = dlg.run(); dlg.destroy()
        if r == Gtk.ResponseType.YES:
            C["titres"].clear(); C["ajouts"].clear(); C["defaut"] = dict(Titres.DEFAUT); sauver(); E["st"] = Titres.style(C); maj_pilules(); remplir(); compte()
    b_un.connect("clicked", appliquer_un); b_tous.connect("clicked", appliquer_tous); b_rz.connect("clicked", remettre)
    cherche.connect("search-changed", lambda *_: remplir())

    maj_pilules(); remplir(); compte()
    return racine


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    w = Gtk.Window(title="Titres des démos"); w.set_default_size(1280, 820); w.connect("destroy", Gtk.main_quit)
    try:
        import Studio; Studio.style(Gtk, Gdk)
    except Exception:
        pass
    w.add(page()); w.show_all(); Gtk.main()
