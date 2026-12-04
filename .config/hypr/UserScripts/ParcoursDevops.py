#!/usr/bin/env python3
"""🗺️ Mon parcours DevOps : 12 étapes de 2 semaines (+ Kubernetes), guidées jour par jour.

Contenu (cours, jours, validation, bonus, certificat) : AtelierData/devops.json (des données, pas du code).
Ta progression : ~/.local/share/atelier-code/devops-etat.json
Règle : une étape dure au moins 14 jours. Si tu la valides avant, les bonus s'ouvrent ; l'étape suivante s'ouvre après les 14 jours.

  ParcoursDevops.py              → la fenêtre
  ParcoursDevops.py aujourdhui   → la tâche du jour en JSON (carte de Ma journée)
  ParcoursDevops.py fait         → coche la tâche du jour
  ParcoursDevops.py focus        → les paquets de révision de l'étape en cours (mode étape de Révisions)
"""
import os, sys, json, subprocess, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__))
DONNEES = os.path.join(ICI, "AtelierData", "devops.json")
ETAT = os.path.expanduser("~/.local/share/atelier-code/devops-etat.json")


# ═══════════════════════════ logique (sans fenêtre) ═══════════════════════════
def donnees(): return json.load(open(DONNEES, encoding="utf-8"))


def etat():
    try: e = json.load(open(ETAT, encoding="utf-8")); neuf = False
    except (OSError, ValueError): e = {}; neuf = True
    e.setdefault("etape", 1); e.setdefault("debut_etape", str(dt.date.today()))
    for k in ("jours", "validation", "bonus"): e.setdefault(k, {})
    e.setdefault("valides", []); e.setdefault("dates", {})
    if neuf and not os.environ.get("DEVOPS_ESSAI"): sauver(e)      # la date de début de l'étape 1 est fixée à la 1re ouverture
    return e


def sauver(e):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    tmp = ETAT + ".tmp"; json.dump(e, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, ETAT)


def etape_n(d, n): return next(x for x in d["etapes"] if x["n"] == n)


def coches(e, cle, n): return set(e[cle].get(str(n), []))


def basculer(e, cle, n, i):
    s = coches(e, cle, n)
    s.symmetric_difference_update({i}); e[cle][str(n)] = sorted(s); sauver(e)


def jours_ecoules(e):
    try: return (dt.date.today() - dt.date.fromisoformat(e["debut_etape"])).days
    except ValueError: return 0


def date_fin(e, d):
    try: return dt.date.fromisoformat(e["debut_etape"]) + dt.timedelta(days=d.get("minimum_jours", 14))
    except ValueError: return dt.date.today()


def validee(e, x): return len(coches(e, "validation", x["n"])) >= len(x["validation"])


def peut_passer(e, d, x): return validee(e, x) and dt.date.today() >= date_fin(e, d)


def passer(e, d):
    """étape validée et 14 jours passés → étape suivante"""
    x = etape_n(d, e["etape"])
    if not peut_passer(e, d, x): return False
    if x["n"] not in e["valides"]: e["valides"].append(x["n"])
    e["dates"][str(x["n"])] = {"debut": e["debut_etape"], "valide": str(dt.date.today())}   # pour le Défi (étapes rangées par mois)
    if any(y["n"] == x["n"] + 1 for y in d["etapes"]):
        e["etape"] = x["n"] + 1; e["debut_etape"] = str(dt.date.today())
    sauver(e); return True


def tache_du_jour(e, d):
    x = etape_n(d, e["etape"]); faits = coches(e, "jours", x["n"])
    i = next((k for k in range(len(x["jours"])) if k not in faits), None)
    return x, i


def aujourdhui():
    d, e = donnees(), etat(); x, i = tache_du_jour(e, d)
    lien = next((c["url"] for c in x["cours"]), "")
    return {"etape": x["n"], "total": len(d["etapes"]), "titre": x["titre"], "jour": (i + 1) if i is not None else None,
            "jours": len(x["jours"]), "tache": x["jours"][i] if i is not None else "Tous les jours sont faits : place à la validation ✅",
            "fait": len(coches(e, "jours", x["n"])), "lien": lien, "valide": validee(e, x),
            "fin": str(date_fin(e, d)), "paquet": x["paquet"]}


def calendrier(e=None, d=None):
    """→ [(n, titre, mois_parcours, début, fin, validée)] pour les étapes 1 à 12 : dates réelles si connues, sinon prévues (14 jours chacune)"""
    d = d or donnees(); e = e or etat(); duree = d.get("minimum_jours", 14); out = []
    cour = e["etape"]; debut_cour = dt.date.fromisoformat(e["debut_etape"])
    for x in d["etapes"]:
        n = x["n"]
        if n > 12: continue
        h = e["dates"].get(str(n))
        if h: deb, fin = dt.date.fromisoformat(h["debut"]), dt.date.fromisoformat(h["valide"])
        elif n == cour: deb = debut_cour; fin = max(dt.date.today(), deb + dt.timedelta(days=duree))
        elif n > cour: deb = debut_cour + dt.timedelta(days=duree * (n - cour)); fin = deb + dt.timedelta(days=duree)
        else: deb = fin = debut_cour                                   # validée avant que les dates soient notées
        out.append((n, x["titre"], x["mois"], deb, fin, n in e["valides"]))
    return out


def focus():
    d, e = donnees(), etat(); x = etape_n(d, e["etape"])
    return {"paquet": x["paquet"], "focus": x["focus"], "etape": x["n"], "titre": x["titre"]}


def ouvrir_lien(url):
    if url.startswith("atelier:"): subprocess.Popen(["bash", os.path.join(ICI, "Atelier.sh"), "ouvrir"], start_new_session=True)
    elif url: subprocess.Popen(["xdg-open", url], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ═══════════════════════════ fenêtre ═══════════════════════════
CSS = """
window { background-color: #12131a; color: #e9e7f4; }
label { color: #e9e7f4; }
.cote { background-color: #151721; border-right: 1px solid #2a2d3e; }
.mois { color: #9b98ad; font-size: 10px; font-weight: 700; margin-top: 8px; }
button { background-image: none; background-color: #1b1d29; color: #e9e7f4; border: 1px solid #2a2d3e; border-radius: 4px; box-shadow: none; text-shadow: none; padding: 5px 10px; }
button:hover { border-color: #c678dd; }
button.et { background-color: transparent; border-color: transparent; padding: 6px 8px; }
button.et.ici { background-color: alpha(#c678dd, 0.22); border-color: #c678dd; }
button.et.fait label { color: #9b98ad; }
button.et:disabled label { color: #5d5a70; }
button.pri { background-color: #c678dd; border-color: #c678dd; } button.pri label { color: #12131a; font-weight: 700; }
.titre { font-size: 21px; font-weight: 800; }
.eyebrow { color: #9b98ad; font-size: 10px; font-weight: 700; }
.doux { color: #9b98ad; }
.carte { background-color: #1b1d29; border: 1px solid #2a2d3e; border-radius: 6px; }
.valid { border: 1px dashed #f2c06b; border-radius: 6px; }
.valid .eyebrow { color: #f2c06b; }
.auj { background-color: alpha(#c678dd, 0.18); border-radius: 4px; }
.ok label { color: #5dcaa5; }
check { border-radius: 3px; }
link { color: #c678dd; }
"""


def fenetre():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango
    sys.path.insert(0, ICI)
    import Responsive
    try:
        import CouleurCava; css = CouleurCava.teinter(CSS)
    except Exception: css = CSS
    p = Gtk.CssProvider(); p.load_from_data(css.encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    D = donnees(); E = etat(); S = {"vue": E["etape"]}

    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    def lbl(t, *n, wrap=True):
        l = Gtk.Label(label=t, xalign=0); l.set_line_wrap(wrap)
        if wrap: l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        return cls(l, *n)

    win = Gtk.Window(title="Mon parcours DevOps"); win.set_default_size(1000, 720)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda _w, ev: Gtk.main_quit() if ev.keyval == Gdk.KEY_Escape else False)
    hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("🗺️ Mon parcours DevOps"); win.set_titlebar(hb)
    b_aide = Gtk.Button(label="❓"); b_aide.set_tooltip_text("Comment ça marche ?"); hb.pack_start(b_aide)
    b_liste = Gtk.ToggleButton(label="☰"); hb.pack_start(b_liste)
    corps = Gtk.Box(orientation=H); win.add(corps)
    cote = cls(Gtk.Box(orientation=V, spacing=2), "cote"); cote.set_border_width(10); cote.set_size_request(250, -1)
    sc_c = Gtk.ScrolledWindow(); sc_c.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc_c.add(cote)
    corps.pack_start(sc_c, False, False, 0)
    droite = Gtk.Box(orientation=V, spacing=12); droite.set_border_width(18)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(droite)
    corps.pack_start(sc, True, True, 0)
    Responsive.replier(win, sc_c, 760, b_liste)

    def remplir_cote():
        for w in cote.get_children(): cote.remove(w)
        mois = None
        for x in D["etapes"]:
            if x["mois"] != mois:
                mois = x["mois"]; cote.pack_start(lbl(mois.upper(), "mois", wrap=False), False, False, 0)
            fait = x["n"] in E["valides"]; ouv = x["n"] <= E["etape"]
            b = cls(Gtk.Button(), "et"); b.set_relief(Gtk.ReliefStyle.NONE)
            etat_txt = "✓" if fait else ("▶" if x["n"] == E["etape"] else ("·" if ouv else "🔒"))
            row = Gtk.Box(spacing=8); row.pack_start(lbl(f"{x['n']:02d}", "doux", wrap=False), False, False, 0)
            l = lbl(x["titre"], wrap=False); l.set_ellipsize(Pango.EllipsizeMode.END); row.pack_start(l, True, True, 0)
            row.pack_end(lbl(etat_txt, wrap=False), False, False, 0); b.add(row)
            if fait: cls(b, "fait")
            if x["n"] == S["vue"]: cls(b, "ici")
            b.set_sensitive(ouv); b.connect("clicked", lambda _b, n=x["n"]: (S.update(vue=n), tout()))
            cote.pack_start(b, False, False, 0)
        cote.show_all()

    def case(texte, coche, rappel, sensible=True):
        c = Gtk.CheckButton(); c.set_active(coche); c.set_sensitive(sensible)
        l = lbl(texte); c.add(l); c.connect("toggled", lambda *_: rappel()); return c

    def section(titre, *classes):
        b = cls(Gtk.Box(orientation=V, spacing=6), *(classes or ("carte",))); b.set_border_width(12)
        b.pack_start(lbl(titre.upper(), "eyebrow", wrap=False), False, False, 0); return b

    def remplir_detail():
        for w in droite.get_children(): droite.remove(w)
        x = etape_n(D, S["vue"]); courante = x["n"] == E["etape"]
        fin = date_fin(E, D); ecoule = jours_ecoules(E)
        debut = date_fin(E, D) - dt.timedelta(days=D.get("minimum_jours", 14))
        en_cours = (f"Étape en cours · jour {ecoule + 1} · validation possible dès le {fin.strftime('%d/%m')}" if ecoule >= 0
                    else f"Commence le {debut.strftime('%d/%m')}")
        quand = (en_cours if courante
                 else ("Étape validée ✓" if x["n"] in E["valides"] else "À venir"))
        droite.pack_start(lbl(f"ÉTAPE {x['n']:02d} · {x['mois'].upper()}", "eyebrow", wrap=False), False, False, 0)
        droite.pack_start(lbl(x["titre"], "titre"), False, False, 0)
        droite.pack_start(lbl(x["but"], "doux"), False, False, 0)
        droite.pack_start(lbl(quand, "doux"), False, False, 0)
        # cours
        s = section("Cours")
        for c in x["cours"]:
            ligne = Gtk.Box(spacing=8)
            b = cls(Gtk.Button(label="▶ Ouvrir"), "pri" if c is x["cours"][0] else ""); b.connect("clicked", lambda _b, u=c["url"]: ouvrir_lien(u))
            ligne.pack_start(b, False, False, 0)
            ligne.pack_start(lbl(f"{c['titre']}\n{c['source']} · " + ("✓ lien vérifié" if c["verifie"] else "🔎 lien à confirmer (ouvre le catalogue)"), wrap=True), True, True, 0)
            s.pack_start(ligne, False, False, 0)
        droite.pack_start(s, False, False, 0)
        # jours
        s = section("Jour par jour (2 h par jour)")
        faits = coches(E, "jours", x["n"]); prochain = next((k for k in range(len(x["jours"])) if k not in faits), None)
        for i, j in enumerate(x["jours"]):
            boite = Gtk.Box(); c = case(f"J{i + 1} · {j}", i in faits, lambda i=i: (basculer(E, "jours", x["n"], i), tout()), courante)
            boite.pack_start(c, True, True, 0)
            if courante and i == prochain: cls(boite, "auj"); boite.pack_end(lbl("← aujourd'hui", "doux", wrap=False), False, False, 6)
            s.pack_start(boite, False, False, 0)
        droite.pack_start(s, False, False, 0)
        # validation + bonus
        rangee = Responsive.Rangee(12)
        v = section("✅ Validation", "valid")
        okv = coches(E, "validation", x["n"])
        for i, crit in enumerate(x["validation"]):
            v.pack_start(case(crit, i in okv, lambda i=i: (basculer(E, "validation", x["n"], i), tout()), courante), False, False, 0)
        if courante and validee(E, x):
            if peut_passer(E, D, x):
                b = cls(Gtk.Button(label="➡ Passer à l'étape suivante"), "pri"); b.connect("clicked", lambda *_: (passer(E, D), S.update(vue=E["etape"]), tout()))
                v.pack_start(b, False, False, 4)
            else:
                v.pack_start(cls(lbl(f"🎉 Validée en avance ! Les bonus sont ouverts. L'étape suivante s'ouvre le {fin.strftime('%d/%m')}."), "ok"), False, False, 4)
        v.set_size_request(320, -1); rangee.pack_start(v)
        bo = section("➕ Bonus" + ("" if validee(E, x) else " · s'ouvrent quand tu as validé"))
        okb = coches(E, "bonus", x["n"])
        for i, t in enumerate(x["bonus"]):
            bo.pack_start(case(t, i in okb, lambda i=i: (basculer(E, "bonus", x["n"], i), tout()), courante and validee(E, x)), False, False, 0)
        bo.set_size_request(320, -1); rangee.pack_start(bo)
        droite.pack_start(rangee, False, False, 0)
        if x["certificat"] and x["certificat"] != "—":
            droite.pack_start(cls(lbl("🏆 " + x["certificat"]), "carte"), False, False, 0)
        droite.pack_start(lbl(f"🃏 Révisions de l'étape : paquet « {x['paquet']} »", "doux"), False, False, 0)
        droite.show_all()

    def tout(): remplir_cote(); remplir_detail()

    def aide(*_):
        d = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK, text="🗺️ Comment ça marche ?")
        d.format_secondary_text("Chaque étape dure au moins 2 semaines.\n\n• Chaque jour : coche la tâche du jour (elle apparaît aussi dans Ma journée).\n"
                                "• Ta journée de 2 h : 15 min Révisions du thème · 60 min cours · 30 min pratique dans la bulle · 15 min journal #devops.\n"
                                "• Validation : coche les critères quand tu les as vraiment réussis.\n• Validée avant les 2 semaines ? Les bonus s'ouvrent.\n"
                                "• Après 2 semaines et la validation : « Passer à l'étape suivante ».\n\nÉchap = fermer.")
        d.run(); d.destroy()
    b_aide.connect("clicked", aide)
    tout(); win.show_all(); Gtk.main()


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "aujourdhui": print(json.dumps(aujourdhui(), ensure_ascii=False))
    elif a == "focus": print(json.dumps(focus(), ensure_ascii=False))
    elif a == "fait":
        d, e = donnees(), etat(); x, i = tache_du_jour(e, d)
        if i is not None: basculer(e, "jours", x["n"], i); print(f"✓ J{i + 1} coché")
    else: fenetre()
