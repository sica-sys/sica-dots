#!/usr/bin/env python3
"""☀️ Ma journée : UNE fenêtre, 4 onglets (Super+O)
   Aujourd'hui · Objectif du jour · Ma progression · Mon défi
   • chaque onglet garde tout le contenu de son ancienne fenêtre ;
   • boutons du bas toujours visibles : Agenda, Notes, Santé, ?, Fermer ;
   • « En un coup d'œil » (onglet Aujourd'hui) se met à jour quand tu changes d'onglet,
     quand tu modifies un objectif du défi, ou quand tu reviens sur la fenêtre ;
   • lancé par Resume.py (ouvrir) : `Resume.py objectif|progres|defi` ouvre directement le bon onglet,
     et si la fenêtre est déjà ouverte, elle est ramenée devant sur cet onglet."""
import os, sys, signal, time, importlib.util, datetime as dt, threading, subprocess

ICI = os.path.dirname(os.path.abspath(__file__))
C = os.path.expanduser("~/.cache/resume"); os.makedirs(C, exist_ok=True)
ONGLETS = [("jour", "☀️  Aujourd’hui"), ("objectif", "🎯  Objectif du jour"), ("progres", "📊  Ma progression"), ("defi", "🏔️  Mon défi")]


def module(nom, fichier):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, fichier))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def coup_d_oeil(O, D, P):
    """phrase « Objectif du jour : 1 / 15 exercices · Défi : jour 1 sur 92 · Progression : 0 % » (un morceau manquant est simplement omis)"""
    bouts = []
    try:
        c = O.calcul(ecrire=False); bouts.append(f"Objectif du jour : {c['fait']} / {c['cible']} exercices")
    except Exception: pass
    try:
        today = dt.date.today(); d = D.charger(today=today); pr = D.periode(d, today)
        if pr["etat"] == "en cours": bouts.append(f"Défi : jour {pr['jour']} sur {pr['total']}")
        elif pr["etat"] == "avant": bouts.append(f"Défi : commence dans {pr['restants']} jour(s)")
        else: bouts.append("Défi : période terminée")
        f, t = D.progression_mois(d, D.cle_mois(today))
        if t: bouts.append(f"objectifs du mois {f} / {t}")
    except Exception: pass
    try:
        q = P.tout_calculer(ecrire=False)["quiz"]
        fr = [P.fraction_quiz(q[cle]["themes"]) for cle, _, _ in P.MODULES]
        bouts.append(f"Progression : {round(100 * sum(fr) / len(fr))} %")
    except Exception: pass
    try:
        r = module("candid_j", "Candidatures.py").resume()
        if r: bouts.append("🔔 " + r)
    except Exception: pass
    try:
        r = module("batt_j", "Batteries.py").resume()
        if r: bouts.append(r)
    except Exception: pass
    return " · ".join(bouts) if bouts else "Rien à afficher pour l'instant"


CSS_AUJ = b"""
window { background-color: rgba(23, 21, 34, 0.96); }
button.tuile { padding: 10px 12px; border-radius: 14px; background-color: alpha(white, 0.08); border: none; }
button.tuile:hover { background-color: alpha(#c678dd, 0.22); }
.t-titre { color: #a29cb8; font-size: 12px; }
.t-val { font-size: 21px; font-weight: 800; }
.t-sous { color: #a29cb8; font-size: 12px; }
progressbar.or progress { background-color: #f9e2af; }
progressbar.bleu progress { background-color: #89b4fa; }
.heure { color: #a29cb8; font-family: monospace; font-size: 12px; }
.creneau { background-color: alpha(white, 0.04); border-radius: 9px; }
.maintenant { color: #f9e2af; font-weight: bold; font-family: monospace; font-size: 12px; }
.chip { background-color: alpha(white, 0.06); border-radius: 10px; }
.chip:hover { background-color: alpha(#c678dd, 0.2); }
.ia { background-image: linear-gradient(to right, alpha(#c678dd, 0.20), alpha(#c678dd, 0.04)); border: 1px solid alpha(#c678dd, 0.3); border-radius: 14px; }
button.plein { background-color: #c678dd; border-color: #c678dd; }
button.plein label { color: #1b1029; font-weight: bold; }
.lab { color: #a29cb8; font-size: 11.5px; font-weight: bold; letter-spacing: 1px; }
.phrase { font-size: 16px; font-weight: bold; }
.jr { background-color: alpha(white, 0.08); border-radius: 8px; min-width: 30px; min-height: 30px; border: 2px solid transparent; }
.jr.ok { background-color: alpha(#fab387, 0.5); } .jr.rate { background-color: alpha(#f38ba8, 0.16); } .jr.ici { border: 2px solid #f9e2af; }
.sem { padding: 3px 9px; background-color: alpha(white, 0.07); border-radius: 8px; color: #a29cb8; font-family: monospace; font-size: 12px; }
.sem.top { background-color: alpha(#f9e2af, 0.18); color: #f9e2af; font-weight: bold; } .sem.ici { border: 1px dashed #f9e2af; }
.sem { border: 1px solid transparent; }
.action { background-color: alpha(white, 0.08); border-radius: 12px; }
.ic { border-radius: 10px; min-width: 40px; min-height: 40px; font-size: 19px; }
.ic.rev { background-color: alpha(#f9e2af, 0.14); } .ic.rv { background-color: alpha(#fab387, 0.14); } .ic.dec { background-color: alpha(#a6e3a1, 0.12); } .ic.aj { background-color: alpha(#c678dd, 0.18); }
.tag { padding: 1px 6px; font-size: 10.5px; font-weight: bold; border-radius: 6px; }
.tag.rev { background-color: alpha(#f9e2af, 0.18); color: #f9e2af; } .tag.rv { background-color: alpha(#fab387, 0.18); color: #fab387; }
.tag.dec { background-color: alpha(#a6e3a1, 0.16); color: #a6e3a1; } .tag.aj { background-color: alpha(#c678dd, 0.22); color: #e5b8f2; }
button.x { border: none; background-color: transparent; color: #a29cb8; padding: 0 6px; }
button.x:hover { background-color: alpha(#f38ba8, 0.25); }
button.cat { border-radius: 8px; padding: 2px 9px; font-size: 12px; }
progressbar.peche progress { background-color: #fab387; }
.pointille { border: 1px dashed alpha(#c678dd, 0.5); border-radius: 14px; }
button.onglet { border: none; background-color: alpha(white, 0.04); }
button.onglet-actif { background-color: alpha(#c678dd, 0.45); border: none; }
button.onglet-actif label { color: #ece9f5; }
"""


PRIO = os.path.expanduser("~/.local/share/atelier-code/priorites.json")   # {"retires": [id…], "ajouts": [clé…]}
CATALOGUE = [   # ➕ Ajouter une priorité : tout Apprendre + Pro (clé = ligne de BureauMenu.sh, lancée par « BureauMenu.sh @@clé »)
    ("🧠 Réviser", [("revisions", "🃏", "Révisions")]),
    ("💻 Coder", [("atelier", "🧑‍💻", "Atelier de code")]),
    ("🛡️ Cyber", [("reseau", "🌐", "Atelier réseau"), ("webatelier", "🕸️", "Atelier web"), ("cryptoatelier", "🔐", "Atelier crypto"),
                  ("logs", "🔍", "Atelier logs / SOC"), ("ctf", "🏴", "CTF maison"), ("entretien", "🎤", "Simulateur d'entretien"),
                  ("thmsalle", "📚", "Nouvelle salle THM"), ("thm", "🎯", "TryHackMe (VPN)")]),
    ("🖥️ Terminal", [("arct", "🐧", "Arc Academy"), ("gshell", "🎮", "GameShell"), ("clishe", "💬", "Clishe")]),
    ("💼 Pro", [("cvcyber", "🧾", "CV cyber"), ("candid", "🎯", "Candidatures"), ("lettre", "✉️", "Lettre de motivation"),
               ("pitchcyber", "🎤", "Pitch 30 s"), ("certifs", "🏆", "Certificats"), ("entretiencomplet", "⏱️", "Entretien chronométré")]),
]


def lire_prio():
    try:
        import json; d = json.load(open(PRIO, encoding="utf-8"))
        return {"retires": [str(x) for x in d.get("retires", [])], "ajouts": [str(x) for x in d.get("ajouts", [])]}
    except Exception: return {"retires": [], "ajouts": []}


def ecrire_prio(d):
    import json; os.makedirs(os.path.dirname(PRIO), exist_ok=True)
    with open(PRIO + ".t", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(PRIO + ".t", PRIO)


def actions_prioritaires(c, prio):
    """[(id, icône, titre, étiquette, détail, % ou None, lanceur)] : suggestions automatiques (moins celles retirées) + tes ajouts"""
    out = []
    if c["dues"]: out.append(("auto:revisions", "🃏", f"{c['dues']} carte(s) à revoir", "Révisions", "maintenant", None, ("obj", "revisions")))
    for cle, nom, th, tx, tot in c["faibles"][:2]: out.append((f"auto:revoir:{cle}:{th}", "🔁", th, "Revoir", f"{nom} · {tx} % sur {tot}", tx, ("obj", cle)))
    for cle, nom, th in c["neufs"][:2]: out.append((f"auto:decouvrir:{cle}:{th}", "🌱", th, "Découvrir", nom, None, ("obj", cle)))
    if c.get("jour_ctf") and not c["jour_ctf"][2]: out.append(("auto:ctf", "🏴", c["jour_ctf"][1], "CTF du jour", "un défi « trouve le flag »", None, ("obj", "ctf")))
    out.append(("auto:entretien", "🎤", "Un entretien rapide", "Entretien", "une question à l'écrit, avec correction", None, ("obj", "entretien")))
    out = [a for a in out if a[0] not in prio["retires"]]
    noms = {k: (ic, nm, g) for g, l in CATALOGUE for k, ic, nm in l}
    for k in prio["ajouts"]:
        if k in noms: ic, nm, g = noms[k]; out.append((f"ajout:{k}", ic, nm, "Ajouté", g, None, ("menu", k)))
    return out


def anneau(Gtk, pct, couleur="#c678dd", texte=None, taille=46):
    """petit anneau de progression (DrawingArea)"""
    import math
    z = Gtk.DrawingArea(); z.set_size_request(taille, taille)
    def dessin(_w, cr):
        r = taille / 2 - (4 if taille < 80 else 8); c = taille / 2
        cr.set_line_width(6 if taille < 80 else 12); cr.set_source_rgba(1, 1, 1, 0.1); cr.arc(c, c, r, 0, 2 * math.pi); cr.stroke()
        if pct > 0:
            cr.new_path(); cr.set_source_rgb(*(int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)))
            cr.arc(c, c, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(pct, 100) / 100); cr.stroke()
        s = texte if texte is not None else f"{round(pct)}"
        cr.new_path(); cr.set_source_rgb(0.93, 0.91, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(max(11, taille / 6))
        e = cr.text_extents(s); cr.move_to(c - e.width / 2 - e.x_bearing, c + e.height / 2); cr.show_text(s)
    z.connect("draw", dessin); return z


def donnees_coup(O, D, P):
    """chiffres des 4 tuiles (chaque morceau peut manquer)"""
    r = {}
    try:
        c = O.calcul(ecrire=False); s = O.semaines(c["comptes"], c["cible"], c["today"], 1)[0]
        r["obj"] = (c["fait"], c["cible"], c["serie"], s["atteints"], s["jours"])
    except Exception: pass
    try:
        today = dt.date.today(); d = D.charger(today=today); pr = D.periode(d, today); r["defi"] = pr
    except Exception: pass
    try:
        q = P.tout_calculer(ecrire=False)["quiz"]
        fr = [P.fraction_quiz(q[cle]["themes"]) for cle, _, _ in P.MODULES]; r["prog"] = round(100 * sum(fr) / len(fr))
    except Exception: pass
    try:
        B = module("batt_j", "Batteries.py"); b = B.lire_tout()
        if b["bats"]: r["batt"] = ([round(x["pct"]) for x in b["bats"] if x["pct"] is not None], B.etat_phrase(b), b["pct"])
    except Exception: pass
    return r


def fenetre(onglet="jour"):
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("resume-jour")
    V = Gtk.Orientation.VERTICAL
    R = module("resume_j", "Resume.py"); O = module("objectif_j", "Objectif.py")
    D = module("defi_j", "Defi.py"); P = module("progres_j", "Progres.py")
    cls, L, carte, lancer = R.outils(Gtk)

    win = Gtk.Window(title="Ma journée"); win.set_default_size(920, 820)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)

    # les onglets Progression et Défi chargent leur style en premier ; celui de « Ma journée » passe en dernier (même look partout)
    pg = P.fenetre(integre=True, parent=win)
    etat = {"onglet": "jour", "t": 0.0}
    coup = {}
    def maj_coup():
        if "maj" in coup: coup["maj"]()
    df = D.fenetre(integre=True, parent=win, au_changement=maj_coup)
    R.charger_css(Gtk, Gdk)

    corps = Gtk.Box(orientation=V, spacing=10); corps.set_border_width(18)
    # en-tête
    maintenant = dt.datetime.now(); auj = maintenant.date()
    haut = Gtk.Box(spacing=8)
    salut = "Bonjour ☀️" if 5 <= maintenant.hour < 18 else "Bonsoir 🌙"
    haut.pack_start(L(salut.replace(" ", (f" {R.prenom()} " if R.prenom() else " "), 1), "bonjour"), False, False, 0)
    date_txt = f"{R.JOURS[auj.weekday()]} {auj.day} {R.MOIS[auj.month - 1]} · {maintenant:%H:%M}"
    ldate = L(date_txt, "sous"); haut.pack_end(ldate, False, False, 0)
    corps.pack_start(haut, False, False, 0)
    try:   # météo de la barre (Meteo.py, ville fixe) : wttr.in se trompait de ville avec le VPN
        import json as _j; Mt = module("meteo_j", "Meteo.py"); dm = _j.load(open(os.path.expanduser("~/.cache/meteo/derniere.json")))
        cm = dm["current"]; ldate.set_text(f"{date_txt} · {Mt.icone(cm['weather_code'], bool(cm.get('is_day', 1)))} {round(cm['temperature_2m'])}° à {dm.get('_lieu', 'Paris')}")
    except Exception: pass

    # boutons d'onglets
    barre = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True); boutons = {}     # 📐 4 onglets → 2×2 si étroit
    for i, (cle, nom) in enumerate(ONGLETS):
        b = cls(Gtk.Button(label=nom), "onglet"); b.connect("clicked", lambda _b, k=cle: aller(k)); barre.attach(b, i, 0, 1, 1); boutons[cle] = b
        b.get_child().set_ellipsize(3)                                  # 📐 le nom se raccourcit (…) plutôt que d'élargir la fenêtre
    ADAPT = {"cols": 4, "etroit": False, "onglets": 4}
    corps.pack_start(barre, False, False, 0)

    # pages
    stack = Gtk.Stack(); stack.set_transition_type(Gtk.StackTransitionType.NONE)
    stack.set_hhomogeneous(False); stack.set_vhomogeneous(False)        # 📐 seule la page affichée compte pour la largeur
    def defiler(widget):
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(widget); return sc
    box_jour = Gtk.Box(orientation=V, spacing=12); box_jour.set_border_width(2)
    p2 = Gtk.CssProvider(); p2.load_from_data(__import__("CouleurCava").teinter(CSS_AUJ))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p2, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)

    # ── 4 tuiles (remplacent « En un coup d'œil ») · clic = l'onglet ──
    grille = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True); box_jour.pack_start(grille, False, False, 0)

    def tuile(titre, val, sous="", frac=None, couleur="", ring=None, vers=None, cmd=None):
        bt = cls(Gtk.Button(), "tuile"); v = Gtk.Box(orientation=V, spacing=4)
        h = Gtk.Box(); h.pack_start(L(titre, "t-titre"), True, True, 0)
        if ring: h.pack_end(ring, False, False, 0)
        v.pack_start(h, False, False, 0)
        lv = L("", "t-val"); lv.set_markup(val); v.pack_start(lv, False, False, 0)
        if sous: v.pack_start(L(sous, "t-sous", wrap=True), False, False, 0)
        if frac is not None:
            pb = cls(Gtk.ProgressBar(), couleur); pb.set_fraction(max(0.0, min(1.0, frac))); v.pack_start(pb, False, False, 2)
        bt.add(v)
        if vers: bt.connect("clicked", lambda *_: aller(vers))
        elif cmd: bt.connect("clicked", lambda *_: lancer(*cmd))
        return bt

    def remplir_tuiles(r):
        for c in grille.get_children(): grille.remove(c)
        def pt(s): return f"<span size='small' foreground='#a29cb8' weight='normal'>{s}</span>"
        tu = []
        if "obj" in r:
            f, c, se, sa, sj = r["obj"]
            tu.append(tuile("🎯 Objectif", f"{f} {pt(f'/ {c} exercices')}", f"🔥 {se} jour(s) · semaine {sa}/7",
                            ring=anneau(Gtk, 100 * f / max(1, c), texte=f"{round(100 * f / max(1, c))}%"), vers="objectif"))
        if "defi" in r:
            pr = r["defi"]
            val = f"{pr['jour']} {pt(f'/ {pr['total']} jours')}" if pr["etat"] == "en cours" else ("bientôt" if pr["etat"] == "avant" else "terminé")
            tu.append(tuile("🏔️ Défi", val, frac=pr["pct"] / 100, couleur="or", vers="defi"))
        if "prog" in r:
            tu.append(tuile("📊 Progression", f"{r['prog']} {pt('%')}", frac=r["prog"] / 100, vers="progres"))
        if "batt" in r:
            pcts, phrase, tot = r["batt"]
            det = " · ".join(f"{n} {v} %" for n, v in zip(("interne", "externe"), pcts)) if len(pcts) == 2 else ""
            tu.append(tuile("🔋 Batteries", f"{round(tot)} {pt('%')}" if tot is not None else "—", " · ".join(x for x in (det, phrase) if x),
                            frac=(tot or 0) / 100, cmd=("python3", f"{ICI}/Batteries.py")))
        for i, w in enumerate(tu): grille.attach(w, i % ADAPT["cols"], i // ADAPT["cols"], 1, 1)
        grille.show_all()
        return False

    def maj_coup():
        threading.Thread(target=lambda: GLib.idle_add(remplir_tuiles, donnees_coup(O, D, P)), daemon=True).start()
    coup["maj"] = maj_coup

    # ── frise de la journée + (épingles, santé) ──
    deux = Gtk.Box(spacing=12, homogeneous=False); box_jour.pack_start(deux, False, False, 0)
    gauche = cls(Gtk.EventBox(), "carte"); gb = Gtk.Box(orientation=V, spacing=6); gb.set_border_width(14); gauche.add(gb)
    droite = Gtk.Box(orientation=V, spacing=12); droite.set_size_request(320, -1)
    deux.pack_start(gauche, True, True, 0); deux.pack_start(droite, False, False, 0)

    def construire_frise():
        h = Gtk.Box(spacing=6); h.pack_start(L("📅  MA JOURNÉE", "lab"), True, True, 0)
        h.pack_end(L("<span foreground='#89b4fa'>●</span> rendez-vous   <span foreground='#a6e3a1'>●</span> tâches", "t-sous"), False, False, 0)
        h.get_children()[-1].set_use_markup(True); gb.pack_start(h, False, False, 0)
        rv = R.rendezvous(); ta = R.taches()
        items = [(hh, "rdv", tt, None) for hh, tt in rv] + [(hh, "sp", tt, tid) for hh, tt, tid in (ta or [])]
        items.sort(key=lambda e: (e[0] == "", e[0]))
        now = dt.datetime.now().strftime("%H:%M"); place = False
        def creneau(heure, point, texte, tid=None, ici=False):
            r = Gtk.Box(spacing=8)
            lh = L(heure or "—", "heure"); lh.set_width_chars(6); lh.set_xalign(1); r.pack_start(lh, False, False, 0)
            lp = Gtk.Label(); lp.set_markup(f"<span foreground='{point}' size='large'>●</span>"); r.pack_start(lp, False, False, 0)
            if ici: r.pack_start(L("maintenant", "maintenant"), True, True, 0); gb.pack_start(r, False, False, 0); return
            ev = cls(Gtk.EventBox(), "creneau"); bx = Gtk.Box(spacing=8); bx.set_border_width(5); ev.add(bx)
            lt = L(texte); lt.set_ellipsize(3); bx.pack_start(lt, True, True, 0)
            if tid and R.SP:
                b = cls(Gtk.Button(label="▶"), "petit"); b.set_tooltip_text("Démarrer dans Super Productivity")
                def go(_b, tid=tid, t=texte):
                    try: R.SP.api("POST", f"/tasks/{tid}/start", {}); R.SP.rafraichir(); lancer("notify-send", "-a", "Super Productivity", "▶ Tâche démarrée", t)
                    except Exception as e: lancer("notify-send", "-a", "Super Productivity", "❌ Impossible de démarrer", R.SP.cause(e))
                b.connect("clicked", go); bx.pack_end(b, False, False, 0)
            r.pack_start(ev, True, True, 0); gb.pack_start(r, False, False, 0)
        for hh, typ, tt, tid in items:
            if not place and hh and hh > now: creneau(now, "#f9e2af", "", ici=True); place = True
            creneau(hh, "#89b4fa" if typ == "rdv" else "#a6e3a1", ("📅 " if typ == "rdv" else "✅ ") + tt, tid)
        if not items:
            gb.pack_start(L("Journée libre ✨  Aucun rendez-vous, aucune tâche prévue.", "t-sous", wrap=True), False, False, 4)
        if not place and items: creneau(now, "#f9e2af", "", ici=True)
        if ta is None:
            b = Gtk.Button(label="✅  Ouvrir Super Productivity"); b.set_halign(Gtk.Align.START)
            b.connect("clicked", lambda *_: lancer("flatpak", "run", "com.super_productivity.SuperProductivity")); gb.pack_start(b, False, False, 4)
            gb.pack_start(L("Super Productivity est fermé : ses tâches du jour apparaîtront ici.", "t-sous", wrap=True), False, False, 0)

    def construire_droite():
        # 📌 tâches épinglées (même chose que la pastille 📌 de la barre)
        try:
            E = module("epingle_j", "Epingle.py"); ep = E.charger()
        except Exception: E, ep = None, []
        c = cls(Gtk.EventBox(), "carte"); b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(14); c.add(b)
        b.pack_start(L(f"📌  TÂCHES ÉPINGLÉES · {len(ep)}" if ep else "📌  TÂCHES ÉPINGLÉES", "lab"), False, False, 0)
        if not ep: b.pack_start(L("Aucune : Super+Alt+P pour en épingler une.", "t-sous", wrap=True), False, False, 0)
        for x in ep[:5]:
            titre, detail, prio = E.decoder(x["texte"])
            coul = {"1": "#f38ba8", "2": "#fab387", "3": "#f9e2af", "4": "#a6e3a1", "5": "#89b4fa"}.get(prio or "", "#c678dd")
            bt = cls(Gtk.Button(), "chip"); bt.set_relief(Gtk.ReliefStyle.NONE); bx = Gtk.Box(spacing=8); bt.add(bx)
            pt = Gtk.Label(); pt.set_markup(f"<span foreground='{coul}'>●</span>"); bx.pack_start(pt, False, False, 0)
            vb = Gtk.Box(orientation=V); bx.pack_start(vb, True, True, 0)
            lt = L(titre); lt.set_ellipsize(3); vb.pack_start(lt, False, False, 0)
            if detail: ld = L(detail, "t-sous"); ld.set_ellipsize(3); vb.pack_start(ld, False, False, 0)
            bt.set_tooltip_text(x["texte"]); bt.connect("clicked", lambda *_: lancer("python3", f"{ICI}/Epingle.py", "liste-rofi"))
            b.pack_start(bt, False, False, 0)
        if len(ep) > 5: b.pack_start(L(f"… et {len(ep) - 5} autre(s)", "t-sous"), False, False, 0)
        droite.pack_start(c, False, False, 0)
        # 🩺 santé avec anneau
        pct, pb, n, e = R.sante()
        c = cls(Gtk.EventBox(), "carte"); h = Gtk.Box(spacing=12); h.set_border_width(14); c.add(h)
        h.pack_start(anneau(Gtk, pct or 0, "#a6e3a1" if (pct or 0) >= 80 else "#f9e2af", texte=str(pct) if pct is not None else "?"), False, False, 0)
        vb = Gtk.Box(orientation=V); h.pack_start(vb, True, True, 0)
        vb.pack_start(L(f"<b>Santé {pct} %</b>" if pct is not None else "<b>Santé pas encore mesurée</b>"), False, False, 0); vb.get_children()[0].set_use_markup(True)
        s = (f"{pb} chose(s) à faire · " if pb else "") + (f"🔄 {n} mise(s) à jour" if n else "✅ tout est à jour")
        if R.tomates(): s += f" · 🍅 ×{R.tomates()}"
        vb.pack_start(L(s, "t-sous", wrap=True), False, False, 0)
        ev = Gtk.EventBox(); ev.add(c); ev.connect("button-press-event", lambda *_: lancer(f"{ICI}/BilanSante.sh"))
        ev.set_tooltip_text("Clic : bilan de santé"); droite.pack_start(ev, False, False, 0)

    def construire_ia():
        c = cls(Gtk.EventBox(), "ia"); h = Gtk.Box(spacing=12); h.set_border_width(12); c.add(h)
        h.pack_start(L("🤖"), False, False, 0)
        vb = Gtk.Box(orientation=V); vb.pack_start(L("<b>Par quoi commencer ?</b>"), False, False, 0); vb.get_children()[0].set_use_markup(True)
        vb.pack_start(L("L'IA locale lit tes tâches et rendez-vous et te propose un ordre.", "t-sous"), False, False, 0); h.pack_start(vb, True, True, 0)
        b = cls(Gtk.Button(label="Demander"), "plein"); b.set_valign(Gtk.Align.CENTER); b.connect("clicked", lambda *_: lancer("python3", f"{ICI}/IA.py", "jour"))
        h.pack_end(b, False, False, 0); box_jour.pack_start(c, False, False, 0)

    def construire_devops():
        """🗺️ la tâche du jour de ton parcours DevOps (ParcoursDevops.py), sous les 4 tuiles"""
        import importlib.util
        s = importlib.util.spec_from_file_location("parcours_devops", f"{ICI}/ParcoursDevops.py")
        PD = importlib.util.module_from_spec(s); s.loader.exec_module(PD)
        c = cls(Gtk.EventBox(), "carte"); v = Gtk.Box(orientation=V, spacing=6); v.set_border_width(14); c.add(v)
        import Responsive
        haut = L("", "lab"); titre = L("", wrap=True); barre = Gtk.ProgressBar(); boutons = Responsive.Rangee(6)   # 📐 boutons qui passent à la ligne
        for w in (haut, titre, barre, boutons): v.pack_start(w, False, False, 0)
        def maj():
            a = PD.aujourdhui()
            jour = f" · jour {a['jour']} / {a['jours']}" if a["jour"] else " · tous les jours faits"
            haut.set_text(f"🗺️  DEVOPS · ÉTAPE {a['etape']} / {a['total']}{jour}")
            titre.set_markup(f"<b>{GLib.markup_escape_text(a['tache'])}</b>")
            barre.set_fraction(a["fait"] / max(1, a["jours"]))
            b_fait.set_sensitive(bool(a["jour"])); S["lien"] = a["lien"]
        S = {"lien": ""}
        b_cours = cls(Gtk.Button(label="▶ Ouvrir le cours"), "plein"); b_cours.connect("clicked", lambda *_: PD.ouvrir_lien(S["lien"]))
        b_bulle = Gtk.Button(label="🫧 Ouvrir la bulle"); b_bulle.connect("clicked", lambda *_: lancer("bash", f"{ICI}/Bulle.sh", "ouvrir"))
        b_fait = Gtk.Button(label="✓ Fait"); b_fait.connect("clicked", lambda *_: (subprocess.run(["python3", f"{ICI}/ParcoursDevops.py", "fait"], capture_output=True), maj()))
        b_tout = Gtk.Button(label="🗺️ Mon parcours"); b_tout.connect("clicked", lambda *_: lancer("python3", f"{ICI}/ParcoursDevops.py"))
        for b in (b_cours, b_bulle, b_fait, b_tout): boutons.pack_start(b)
        maj(); box_jour.pack_start(c, False, False, 0); box_jour.reorder_child(c, 1)     # juste sous les 4 tuiles

    for f in (construire_devops, construire_frise, construire_droite, construire_ia):
        try: f()
        except Exception as ex: box_jour.pack_start(L(f"Impossible d'afficher une partie d'« Aujourd'hui » : {ex}", "muted", wrap=True), False, False, 0)
    box_obj = Gtk.Box(orientation=V, spacing=12); box_obj.set_border_width(2)
    stack.add_named(defiler(box_jour), "jour"); stack.add_named(defiler(box_obj), "objectif")
    stack.add_named(pg.sc, "progres"); stack.add_named(df["sc"], "defi")
    corps.pack_start(stack, True, True, 0)

    vue_obj = {"ajout": bool(os.environ.get("JOURNEE_AJOUT"))}      # (variable de test : ouvrir directement la carte ➕)

    def reconstruire_obj():
        for c in box_obj.get_children(): box_obj.remove(c)
        try: construire_obj()
        except Exception as ex: box_obj.pack_start(L(f"Objectif du jour indisponible : {ex}", "muted", wrap=True), False, False, 0)
        box_obj.show_all()
        def en_haut():   # GTK fait défiler jusqu'au premier bouton : on revient en haut
            sc = box_obj.get_parent().get_parent() if box_obj.get_parent() else None
            if sc and hasattr(sc, "get_vadjustment"): sc.get_vadjustment().set_value(0)
            return False
        GLib.idle_add(en_haut)

    def construire_obj():
        o = R.objectif_module(); c = o.calcul(); prio = lire_prio()
        # ── en haut : grand anneau + phrase + 7 derniers jours + mes semaines ──
        hero = cls(Gtk.EventBox(), "carte"); hb = Gtk.Box(spacing=18); hb.set_border_width(16); hero.add(hb)
        import Responsive; Responsive.empiler(hb, 760)                 # 📐 l'anneau passe au-dessus du texte si étroit
        pct = 100 * c["fait"] / max(1, c["cible"])
        g = anneau(Gtk, pct, "#a6e3a1" if c["atteint"] else "#c678dd", texte=f"{c['fait']} / {c['cible']}", taille=140)
        hb.pack_start(g, False, False, 0)
        d = Gtk.Box(orientation=V, spacing=8); hb.pack_start(d, True, True, 0)
        h = Gtk.Box(); h.pack_start(L("🎯  OBJECTIF DU JOUR", "lab"), True, True, 0)
        if c["serie"]: h.pack_end(L(f"🔥 série de {c['serie']} jour(s)", "t-sous"), False, False, 0)
        d.pack_start(h, False, False, 0)
        if c["atteint"]: ph = f"🎉 Objectif atteint : {c['fait']} exercices aujourd'hui. Bravo !"
        elif c["fait"] == 0: ph = f"Il t'en reste {c['reste']} : une session de révisions suffit pour démarrer."
        elif c["reste"] <= 5: ph = f"Plus que {c['reste']} : tu y es presque !"
        else: ph = f"{c['fait']} de faits, il en reste {c['reste']}. Continue comme ça."
        d.pack_start(L(ph, "phrase", wrap=True), False, False, 0)
        jrs = Gtk.Box(spacing=6); d.pack_start(jrs, False, False, 0)
        J3 = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
        for k in range(6, -1, -1):
            j = c["today"] - k; ok = c["comptes"].get(j, 0) >= c["cible"]; rate = o.jour_rate(c["comptes"], c["cible"], j, c["today"])
            col = Gtk.Box(orientation=V, spacing=2)
            case = cls(Gtk.Label(label="🔥" if ok else "💤" if rate else "·"), "jr", "ok" if ok else "rate" if rate else "", "ici" if k == 0 else "")
            case.set_tooltip_text(f"{c['comptes'].get(j, 0)} exercice(s)"); col.pack_start(case, False, False, 0)
            col.pack_start(cls(Gtk.Label(label=J3[dt.date.fromordinal(j).weekday()]), "t-sous"), False, False, 0)
            jrs.pack_start(col, False, False, 0)
        d.pack_start(L("🔥 objectif atteint · 💤 jour raté · encadré jaune = aujourd'hui", "t-sous"), False, False, 0)
        sm = Responsive.Rangee(6); sm.pack_start(L("MES SEMAINES", "lab"), False, False, 4)   # 📐 les semaines passent à la ligne
        for s in o.semaines(c["comptes"], c["cible"], c["today"], 4):
            top = s["atteints"] == 7
            txt = f"S{s['num']} · {s['atteints']}/7" + (" 🏆" if top else "") + (" en cours" if s["en_cours"] else "")
            e = cls(Gtk.Label(label=txt), "sem", "top" if top else "", "ici" if s["en_cours"] else "")
            e.set_tooltip_text("🏆 = les 7 jours de la semaine remplis" if not s["en_cours"] else f"{s['jours']} jour(s) écoulé(s) cette semaine")
            sm.pack_start(e, False, False, 0)
        d.pack_start(sm, False, False, 2)
        box_obj.pack_start(hero, False, False, 0)

        # ── à faire en priorité ──
        pr = cls(Gtk.EventBox(), "carte"); pb_ = Gtk.Box(orientation=V, spacing=8); pb_.set_border_width(14); pr.add(pb_)
        h = Gtk.Box(); h.pack_start(L("À FAIRE EN PRIORITÉ", "lab"), True, True, 0)
        if prio["retires"]:
            br = cls(Gtk.Button(label="↺ Suggestions"), "cat"); br.set_tooltip_text("Remettre les suggestions automatiques que tu as retirées")
            br.connect("clicked", lambda *_: (ecrire_prio(dict(prio, retires=[])), reconstruire_obj())); h.pack_end(br, False, False, 0)
        ba = cls(Gtk.Button(label="➖ Fermer" if vue_obj["ajout"] else "➕ Ajouter"), "cat")
        ba.connect("clicked", lambda *_: (vue_obj.__setitem__("ajout", not vue_obj["ajout"]), reconstruire_obj())); h.pack_end(ba, False, False, 6)
        pb_.pack_start(h, False, False, 0)
        # ── ➕ ajouter : tout Apprendre + Pro ──
        if vue_obj["ajout"]:
            aj = cls(Gtk.EventBox(), "pointille"); ab = Gtk.Box(orientation=V, spacing=8); ab.set_border_width(14); aj.add(ab)
            ab.pack_start(L("➕  AJOUTER UNE PRIORITÉ · clic = ajouter", "lab"), False, False, 0)
            deja = set(prio["ajouts"])
            for groupe, items in CATALOGUE:
                fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, column_spacing=6, row_spacing=6)
                rg = Gtk.Box(spacing=8); lg = L(groupe, "lab"); lg.set_width_chars(12); rg.pack_start(lg, False, False, 0); rg.pack_start(fl, True, True, 0)
                for k, ic, nm in items:
                    b = cls(Gtk.Button(label=("✓ " if k in deja else "") + f"{ic} {nm}"), "cat"); b.set_sensitive(k not in deja)
                    def ajouter(_b, k=k):
                        d2 = lire_prio()
                        if k not in d2["ajouts"]: d2["ajouts"].append(k)
                        ecrire_prio(d2); reconstruire_obj()
                    b.connect("clicked", ajouter); fl.add(b)
                ab.pack_start(rg, False, False, 0)
            pb_.pack_start(aj, False, False, 4)

        style = {"Révisions": "rev", "Revoir": "rv", "Découvrir": "dec", "CTF du jour": "rv", "Entretien": "dec", "Ajouté": "aj"}
        acts = actions_prioritaires(c, prio)
        if not acts: pb_.pack_start(L("Rien en priorité : ➕ Ajouter pour choisir.", "t-sous"), False, False, 0)
        for i, (aid, ic, titre, tag, detail, taux, lanceur) in enumerate(acts):
            ev = cls(Gtk.EventBox(), "action"); r = Gtk.Box(spacing=10); r.set_border_width(10); ev.add(r)
            st = style.get(tag, "aj")
            r.pack_start(cls(Gtk.Label(label=ic), "ic", st), False, False, 0)
            vb = Gtk.Box(orientation=V, spacing=2); r.pack_start(vb, True, True, 0)
            lt = L(f"<b>{GLib.markup_escape_text(titre)}</b>"); lt.set_use_markup(True); lt.set_ellipsize(3); vb.pack_start(lt, False, False, 0)
            sb = Gtk.Box(spacing=8); vb.pack_start(sb, False, False, 0)
            tg = cls(Gtk.Label(label=tag.upper()), "tag", st); sb.pack_start(tg, False, False, 0)
            if detail: ld = L(detail, "t-sous"); ld.set_ellipsize(3); sb.pack_start(ld, False, False, 0)
            if taux is not None:
                pbr = cls(Gtk.ProgressBar(), "peche"); pbr.set_fraction(taux / 100); pbr.set_size_request(80, -1); pbr.set_valign(Gtk.Align.CENTER); sb.pack_start(pbr, False, False, 0)
            lab = {"Révisions": "▶ Commencer", "Revoir": "▶ Reprendre", "Découvrir": "▶ Découvrir"}.get(tag, "▶ Ouvrir")
            bgo = cls(Gtk.Button(label=lab), "plein" if i == 0 else ""); bgo.set_valign(Gtk.Align.CENTER)
            def go(_b, l=lanceur):
                if l[0] == "obj": o.lancer_outil(l[1])
                else: lancer("bash", f"{ICI}/BureauMenu.sh", "@@" + l[1])
            bx = cls(Gtk.Button(label="✕"), "x"); bx.set_tooltip_text("Retirer de mes priorités"); bx.set_valign(Gtk.Align.CENTER)
            bgo.connect("clicked", go); r.pack_end(bx, False, False, 0); r.pack_end(bgo, False, False, 0)
            def retirer(_b, aid=aid):
                d2 = lire_prio()
                if aid.startswith("ajout:"): d2["ajouts"] = [k for k in d2["ajouts"] if k != aid[6:]]
                else: d2["retires"].append(aid)
                ecrire_prio(d2); reconstruire_obj()
            bx.connect("clicked", retirer)
            pb_.pack_start(ev, False, False, 0)
        box_obj.pack_start(pr, False, False, 0)

        # ── réglages ──
        reg = Gtk.Box(spacing=8)
        def menu_choix(bouton, entrees, choisir):
            m = Gtk.Menu()
            for lib, val in entrees:
                it = Gtk.MenuItem(label=lib); it.connect("activate", lambda _i, v=val: choisir(v)); m.append(it)
            m.show_all(); m.popup_at_widget(bouton, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)
        b_cible = cls(Gtk.Button(label=f"🎯 Objectif : {c['cible']} / jour ▾"), "cat")
        def fixer_cible(n):
            cfg = o.lire_reglages(); cfg["cible"] = n; o.ecrire_reglages(cfg); reconstruire_obj(); maj_coup()
        b_cible.connect("clicked", lambda w: menu_choix(w, [(f"{'⭐ ' if n == c['cible'] else ''}{n} exercices par jour", n) for n in o.CIBLES], fixer_cible))
        b_rap = cls(Gtk.Button(label=f"⏰ Rappel : {c['rappel'] or 'désactivé'} ▾"), "cat")
        def fixer_rappel(hh):
            ok = o.regler_rappel(hh); cfg = o.lire_reglages(); cfg["rappel"] = hh if ok else ""; o.ecrire_reglages(cfg); reconstruire_obj()
            lancer("notify-send", "-a", "Objectif du jour", "⏰ Rappel " + (("réglé à " + hh) if (ok and hh) else ("désactivé" if ok else "impossible (systemd utilisateur indisponible ?)")))
        b_rap.connect("clicked", lambda w: menu_choix(w, [("🚫  Désactiver le rappel", "")] + [(f"⏰  Tous les jours à {x}", x) for x in o.HEURES], fixer_rappel))
        reg.pack_start(b_cible, False, False, 0); reg.pack_start(b_rap, False, False, 0)
        box_obj.pack_start(reg, False, False, 2)

    def rafraichir(cle):
        if cle == "objectif": reconstruire_obj()
        elif cle == "progres": pg.afficher()
        elif cle == "defi": df["rafraichir"]()
        maj_coup()

    def aller(cle):
        etat["onglet"] = cle
        for k, b in boutons.items():
            ctx = b.get_style_context()
            (ctx.add_class if k == cle else ctx.remove_class)("onglet-actif")
        stack.set_visible_child_name(cle)
        rafraichir(cle)

    # boutons du bas : toujours visibles
    corps.pack_start(R.boutons_bas(Gtk, lancer, Gtk.main_quit), False, False, 0)
    win.add(corps); win.show_all()

    # 📐 la fenêtre s'adapte EN DIRECT à sa largeur : tuiles 4 → 2 → 1 colonne, journée et épingles l'une sous l'autre, onglets 2×2
    def ranger(grid, n):
        w = sorted(grid.get_children(), key=lambda c: (grid.child_get_property(c, "top-attach"), grid.child_get_property(c, "left-attach")))
        for c in w: grid.remove(c)
        for i, c in enumerate(w): grid.attach(c, i % n, i // n, 1, 1)
    def appliquer():
        ranger(grille, ADAPT["cols"]); ranger(barre, ADAPT["onglets"])
        deux.set_orientation(Gtk.Orientation.VERTICAL if ADAPT["etroit"] else Gtk.Orientation.HORIZONTAL)
        droite.set_size_request(-1 if ADAPT["etroit"] else 320, -1)
        return False
    def adapter(_w, a):
        cols = 4 if a.width >= 800 else (2 if a.width >= 480 else 1)
        etroit = a.width < 860; ong = 4 if a.width >= 640 else 2
        if (cols, etroit, ong) != (ADAPT["cols"], ADAPT["etroit"], ADAPT["onglets"]):
            ADAPT.update(cols=cols, etroit=etroit, onglets=ong); GLib.idle_add(appliquer)
    win.connect("size-allocate", adapter)

    # retour sur la fenêtre (après un exercice, par exemple) : l'onglet affiché se remet à jour
    def retour(*_):
        if time.time() - etat["t"] > 3:
            etat["t"] = time.time(); rafraichir(etat["onglet"])
        return False
    win.connect("focus-in-event", retour)
    # `Resume.py defi` alors que la fenêtre est déjà ouverte : on change d'onglet
    def signal_onglet():
        try: cle = open(os.path.join(C, "onglet")).read().strip()
        except OSError: cle = ""
        if cle in boutons: aller(cle)
        win.present(); return True
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, signal_onglet)

    aller(onglet if onglet in boutons else "jour"); etat["t"] = time.time()
    try: open(os.path.join(C, "jour"), "w").write(auj.isoformat())
    except OSError: pass
    Gtk.main()


if __name__ == "__main__":
    a = next((x for x in sys.argv[1:] if x in dict(ONGLETS)), "jour")
    fenetre(a)
