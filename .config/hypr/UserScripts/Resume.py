#!/usr/bin/env python3
"""☀️ Ma journée (ex-« Résumé du jour » : rendez-vous, tâches, 🎯 objectif du jour, 🏔️ mon défi) (au premier démarrage de la journée · Super+Z → Agenda · bandeau de l'agenda et des notes)
   Resume.py          → la fenêtre
   Resume.py --auto   → seulement si pas encore vu aujourd'hui (après 5 h du matin)
   Resume.py --ligne  → une ligne courte (« ☀️ 1 rendez-vous · 4 tâches · 😄 100 % »)
Importable : donnees() et ligne() servent au bandeau de l'agenda et des notes."""
import os, sys, json, re, subprocess, threading, urllib.request, importlib.util, datetime as dt


def prenom():
    """Prénom du résumé : réglage « prenom= » de bureau.conf, sinon le nom d'utilisateur du système."""
    try:
        for l in open(os.path.expanduser("~/.config/hypr/UserScripts/bureau.conf"), encoding="utf-8"):
            if l.startswith("prenom="): return l.split("=", 1)[1].strip()
    except OSError: pass
    return os.environ.get("USER", "").capitalize()

U = os.path.expanduser("~/.config/hypr/UserScripts")
C = os.path.expanduser("~/.cache/resume"); os.makedirs(C, exist_ok=True)
NOTES = os.path.expanduser("~/Notes")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

def _sp():
    try:
        spec = importlib.util.spec_from_file_location("spw", f"{U}/superprod/sp-waybar.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    except Exception: return None
SP = _sp()

def lire(p):
    try: return open(p, encoding="utf-8").read()
    except OSError: return ""

def rendezvous():
    try:
        out = subprocess.run(["khal", "list", "--day-format", "", "--format", "{start-time}|{title}|{location}", "today", "today"],
                             capture_output=True, text=True, timeout=8).stdout
    except Exception: return []
    r = []
    for l in out.splitlines():
        if "|" in l:
            h, t, *lieu = l.split("|", 2)
            t = t.strip() + ("  📍 " + lieu[0].strip() if lieu and lieu[0].strip() else "")   # salle du cours
            r.append((h.strip(), t))
    return r

def taches():
    """tâches SP du jour : liste « Aujourd'hui » + prévues aujourd'hui · None si SP est fermé"""
    if not SP: return None
    auj = dt.date.today(); vues = {}; 
    try:
        for t in (SP.api("GET", "/tasks?tagId=TODAY") or []) + (SP.api("GET", "/tasks") or []):
            if not isinstance(t, dict) or t.get("isDone") or not t.get("title") or t.get("parentId"): continue
            h = ""
            if t.get("dueWithTime"):
                x = dt.datetime.fromtimestamp(t["dueWithTime"] / 1000)
                if x.date() != auj and "TODAY" not in (t.get("tagIds") or []): continue
                h = x.strftime("%H:%M")
            elif t.get("dueDay") and t["dueDay"] != auj.isoformat() and "TODAY" not in (t.get("tagIds") or []):
                continue
            elif not t.get("dueDay") and "TODAY" not in (t.get("tagIds") or []):
                continue
            vues[t.get("id")] = (h, t["title"], t.get("id"))
    except Exception:
        return None
    return sorted(vues.values(), key=lambda e: (e[0] == "", e[0], e[1].lower()))

def notes_epinglees():
    r = []
    for n in lire(os.path.join(NOTES, ".epingles")).split():
        p = os.path.join(NOTES, n)
        if os.path.exists(p):
            t = next((l.strip().lstrip("#").strip() for l in lire(p).splitlines() if l.strip()), n)
            r.append((t[:40], p))
    return r

def sante():
    try:
        pct, pb, _ = lire(os.path.expanduser("~/.cache/sante/score")).split()[:3]; pct, pb = int(pct), int(pb)
    except Exception: pct, pb = None, 0
    n = sum(len([l for l in lire(os.path.expanduser(f"~/.cache/mises-a-jour/{f}")).splitlines() if l.strip()]) for f in ("apt", "flatpak"))
    e = "🩺" if pct is None else "😄" if pct >= 95 else "🙂" if pct >= 80 else "😐" if pct >= 60 else "😟"
    return pct, pb, n, e

def meteo(attendre=True):
    """météo du jour (wttr.in), gardée 1 h en cache"""
    f = os.path.join(C, "meteo.json")
    try:
        if dt.datetime.now().timestamp() - os.path.getmtime(f) < 3600: return json.load(open(f))
    except Exception: pass
    if not attendre: return None
    try:
        req = urllib.request.Request("https://wttr.in/?format=j1&lang=fr", headers={"User-Agent": "curl/8"})
        d = json.load(urllib.request.urlopen(req, timeout=8))
        j = d["weather"][0]; cur = d["current_condition"][0]
        m = {"min": j["mintempC"], "max": j["maxtempC"], "maintenant": cur["temp_C"],
             "ciel": (cur.get("lang_fr") or cur["weatherDesc"])[0]["value"],
             "pluie": max(int(h.get("chanceofrain", 0)) for h in j["hourly"]), "code": int(cur["weatherCode"])}
        json.dump(m, open(f, "w")); return m
    except Exception: return None

def icone(c):
    if c == 113: return "☀️"
    if c == 116: return "🌤️"
    if c in (119, 122): return "☁️"
    if c in (143, 248, 260): return "🌫️"
    if c in (200, 386, 389, 392, 395): return "⛈️"
    if c in (179, 227, 230, 323, 326, 329, 332, 335, 338, 368, 371): return "❄️"
    return "🌧️"

def tomates():
    try: return json.load(open(os.path.expanduser("~/.cache/pomodoro/compte.json"))).get(dt.date.today().isoformat(), 0)
    except Exception: return 0

def objectif_module():
    """Objectif.py (🎯 Objectif du jour) · None s'il manque"""
    try:
        spec = importlib.util.spec_from_file_location("objectif_jour", f"{U}/Objectif.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    except Exception: return None

def ligne():
    rv = rendezvous(); ta = taches(); pct, pb, n, e = sante()
    bouts = [f"{len(rv)} rendez-vous" if rv else "aucun rendez-vous"]
    if ta is not None: bouts.append(f"{len(ta)} tâche{'s' if len(ta) > 1 else ''}")
    bouts.append(f"{e} {pct} %" if pct is not None else e)
    if n: bouts.append(f"🔄 {n}")
    t = tomates()
    if t: bouts.append(f"🍅 ×{t}")
    try:
        o = objectif_module(); c = o.calcul(ecrire=False) if o else None
        if c: bouts.append(f"🎯 {c['fait']}/{c['cible']}")
    except Exception: pass
    m = meteo(attendre=False)
    if m: bouts.insert(0, f"{icone(m['code'])} {m['min']}°→{m['max']}°")
    return "☀️ Aujourd'hui · " + " · ".join(bouts)

def carte_objectif(box, Gtk, cls, L, V, on_progres=None):
    o = objectif_module()
    if not o: return
    c = o.calcul()
    b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(14)
    haut = Gtk.Box(spacing=6)
    haut.pack_start(L("🎯  OBJECTIF DU JOUR", "titre-obj"), True, True, 0)
    if c["serie"]: haut.pack_end(L(f"🔥 série de {c['serie']} jour(s)", "muted"), False, False, 0)
    b.pack_start(haut, False, False, 0)
    b.pack_start(L(f"🎉 Objectif atteint : {c['fait']} / {c['cible']} exercices" if c["atteint"]
                   else f"{c['fait']} / {c['cible']} exercices · il en reste {c['reste']}"), False, False, 0)
    pb = Gtk.ProgressBar(); pb.set_fraction(min(1.0, c["fait"] / max(1, c["cible"]))); b.pack_start(pb, False, False, 2)
    b.pack_start(L("À FAIRE EN PRIORITÉ", "muted"), False, False, 0)
    for texte, cle in o.priorites(c)[:4]:
        bt = cls(Gtk.Button(label=texte), "lien"); bt.get_child().set_xalign(0)
        bt.connect("clicked", lambda _b, k=cle: o.lancer_outil(k)); b.pack_start(bt, False, False, 0)
    reg = Gtk.Box(spacing=6)
    def menu_choix(bouton, entrees, choisir):
        m = Gtk.Menu()
        for lib, val in entrees:
            it = Gtk.MenuItem(label=lib); it.connect("activate", lambda _i, v=val: choisir(v)); m.append(it)
        m.show_all(); m.popup_at_widget(bouton, Gdk_SOUTH, Gdk_NORTH, None)
    from gi.repository import Gdk
    Gdk_SOUTH, Gdk_NORTH = Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST
    b_cible = Gtk.Button(label=f"🎯  Objectif : {c['cible']} / jour")
    def fixer_cible(n):
        cfg = o.lire_reglages(); cfg["cible"] = n; o.ecrire_reglages(cfg); b_cible.set_label(f"🎯  Objectif : {n} / jour")
    b_cible.connect("clicked", lambda w: menu_choix(w, [(f"{'⭐ ' if n == c['cible'] else ''}{n} exercices par jour", n) for n in o.CIBLES], fixer_cible))
    b_rap = Gtk.Button(label=f"⏰  Rappel : {c['rappel'] or 'désactivé'}")
    def fixer_rappel(h):
        ok = o.regler_rappel(h); cfg = o.lire_reglages(); cfg["rappel"] = h if ok else ""; o.ecrire_reglages(cfg)
        b_rap.set_label(f"⏰  Rappel : {h if (ok and h) else 'désactivé'}")
        subprocess.Popen(["notify-send", "-a", "Objectif du jour", "⏰ Rappel " + (("réglé à " + h) if (ok and h) else ("désactivé" if ok else "impossible (systemd utilisateur indisponible ?)"))])
    b_rap.connect("clicked", lambda w: menu_choix(w, [("🚫  Désactiver le rappel", "")] + [(f"⏰  Tous les jours à {h}", h) for h in o.HEURES], fixer_rappel))
    b_prog = Gtk.Button(label="📊  Ma progression"); b_prog.connect("clicked", lambda *_: on_progres() if on_progres else o.lancer_outil("progres"))
    for w in (b_cible, b_rap, b_prog): reg.pack_start(w, False, False, 0)
    b.pack_start(reg, False, False, 4)
    e = cls(Gtk.EventBox(), "carte", "objectif"); e.add(b); box.pack_start(e, False, False, 0)

def carte_defi(box, Gtk, cls, L, V, lancer):
    """🏔️ Mon défi : une ligne de résumé + le chapitre du mois + un bouton qui ouvre la page complète (Defi.py)"""
    spec = importlib.util.spec_from_file_location("defi_jour", f"{U}/Defi.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    today = dt.date.today(); d = m.charger(today=today)
    b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(14)
    b.pack_start(L("🏔️  MON DÉFI", "titre"), False, False, 0)
    b.pack_start(L(m.resume(d, today).replace("🏔️ Défi : ", "")), False, False, 0)
    ch = d["chapitres"].get(m.cle_mois(today), {})
    if ch.get("objectif") or ch.get("mot"): b.pack_start(L(f"Chapitre {m.nom_mois(m.cle_mois(today))} : {ch.get('mot') or ch.get('objectif')}", "muted"), False, False, 0)
    bt = Gtk.Button(label="🏔️  Ouvrir Mon défi"); bt.connect("clicked", lambda *_: lancer("python3", f"{U}/Defi.py")); b.pack_start(bt, False, False, 2)
    e = cls(Gtk.EventBox(), "carte"); e.add(b); box.pack_start(e, False, False, 0)

# ───────────────────────── fenêtre ─────────────────────────
CSS_JOUR = b"""
    window { background-color: rgba(23, 21, 34, 0.90); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .bonjour { font-size: 22px; font-weight: 800; }
    .sous { color: #b9b4d4; font-size: 13px; }
    .titre { font-weight: bold; font-size: 13px; color: #c678dd; }
    .muted { color: #9a94b8; font-size: 12px; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    .objectif { background-color: alpha(#f9e2af, 0.07); border: 1px solid alpha(#f9e2af, 0.6); }
    .titre-obj { font-weight: bold; font-size: 13px; color: #f9e2af; }
    progressbar trough { min-height: 12px; border-radius: 6px; background-color: alpha(white, 0.12); }
    progressbar progress { min-height: 12px; border-radius: 6px; background-color: #a6e3a1; background-image: none; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.petit { padding: 0 8px; min-height: 0; }
    button.lien { border: none; background-color: transparent; padding: 1px 4px; }
    button.lien:hover { background-color: alpha(#c678dd, 0.2); }
    button.onglet { padding: 10px 14px; min-height: 28px; font-weight: 600; }
    button.onglet-actif { background-color: #f9e2af; border-color: #f9e2af; font-weight: 800; }
    button.onglet-actif label { color: #1e1e2e; }
    """

def charger_css(Gtk, Gdk):
    p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(CSS_JOUR))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)

def outils(Gtk):
    V = Gtk.Orientation.VERTICAL
    def cls(w, *n):
        for x in n:
            if x: w.get_style_context().add_class(x)
        return w
    def L(t, *n, wrap=False):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l
    def carte(titre, inner):
        b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(12)
        b.pack_start(L(titre, "titre"), False, False, 0); b.pack_start(inner, False, False, 0)
        e = cls(Gtk.EventBox(), "carte"); e.add(b); return e
    def lancer(*c): subprocess.Popen(list(c), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return cls, L, carte, lancer

def cartes_jour(box, Gtk, cls, L, V, carte, lancer, milieu=None):
    """rendez-vous, tâches Super Productivity, [milieu], notes épinglées, santé + bouton IA"""
    # rendez-vous
    rv = rendezvous(); b = Gtk.Box(orientation=V, spacing=3)
    if not rv: b.pack_start(L("Aucun rendez-vous aujourd'hui", "muted"), False, False, 0)
    for h, t in rv: b.pack_start(L(f"{h or 'journée'}   {t}", wrap=True), False, False, 0)
    box.pack_start(carte("📅  Aujourd'hui", b), False, False, 0)
    # tâches SP
    ta = taches(); b = Gtk.Box(orientation=V, spacing=3)
    if ta is None: b.pack_start(L("Super Productivity fermé", "muted"), False, False, 0)
    elif not ta: b.pack_start(L("Rien de prévu dans Super Productivity", "muted"), False, False, 0)
    for h, t, tid in (ta or [])[:8]:
        l = Gtk.Box(spacing=6); l.pack_start(L(f"{h or '—'}   {t}", wrap=True), True, True, 0)
        if tid and SP:
            bt = cls(Gtk.Button(label="▶"), "petit"); bt.set_tooltip_text("Démarrer dans Super Productivity")
            def go(_b, tid=tid, t=t):
                try: SP.api("POST", f"/tasks/{tid}/start", {}); SP.rafraichir(); lancer("notify-send", "-a", "Super Productivity", "▶ Tâche démarrée", t)
                except Exception as e: lancer("notify-send", "-a", "Super Productivity", "❌ Impossible de démarrer", SP.cause(e))
            bt.connect("clicked", go); l.pack_end(bt, False, False, 0)
        b.pack_start(l, False, False, 0)
    if ta and len(ta) > 8: b.pack_start(L(f"… et {len(ta) - 8} autres", "muted"), False, False, 0)
    box.pack_start(carte(f"✅  Super Productivity{f' · {len(ta)} tâche' + ('s' if len(ta) > 1 else '') if ta else ''}", b), False, False, 0)
    if milieu: milieu()
    # notes épinglées
    ne = notes_epinglees()
    if ne:
        b = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3)
        for t, pth in ne:
            bt = cls(Gtk.Button(label=f"📌 {t}"), "lien"); bt.connect("clicked", lambda *_: lancer("python3", f"{U}/Notes.py")); b.add(bt)
        box.pack_start(carte("📝  Notes épinglées", b), False, False, 0)
    # santé + 🤖 IA locale
    pct, pb, n, e = sante()
    txt = f"{e}  Santé {pct} %" if pct is not None else f"{e}  Santé pas encore mesurée"
    if pb: txt += f" · {pb} chose(s) à faire"
    txt += f" · 🔄 {n} mise{'s' if n > 1 else ''} à jour" if n else " · ✅ tout est à jour"
    if tomates(): txt += f" · 🍅 ×{tomates()} aujourd'hui"
    h = Gtk.Box(spacing=8); h.set_border_width(12); h.pack_start(L(txt), True, True, 0)
    if rv or ta:
        bia = Gtk.Button(label="🤖  Par quoi commencer ? (IA)"); bia.set_tooltip_text("L'IA locale lit tes tâches et rendez-vous et propose un ordre")
        bia.connect("clicked", lambda *_: lancer("python3", f"{U}/IA.py", "jour")); h.pack_end(bia, False, False, 0)
    e = cls(Gtk.EventBox(), "carte"); e.add(h); box.pack_start(e, False, False, 0)

def boutons_bas(Gtk, lancer, fermer, apres=None):
    try:
        import Responsive; bas = Responsive.Rangee(6)               # 📐 passent à la ligne si la fenêtre est étroite
    except Exception: bas = Gtk.Box(spacing=6)
    for t, c in (("📅  Agenda", [f"{U}/AgendaMeteo.sh", "agenda"]), ("📝  Notes", ["python3", f"{U}/Notes.py"]), ("🩺  Santé", [f"{U}/BilanSante.sh"])):
        bt = Gtk.Button(label=t); bt.connect("clicked", lambda _b, c=c: lancer(*c)); bas.pack_start(bt, False, False, 0)      # Ma journée reste ouverte
    fe = Gtk.Button(label="✕  Fermer"); fe.connect("clicked", lambda *_: fermer()); bas.pack_end(fe, False, False, 0)
    aide = Gtk.Button(label="❓"); aide.set_no_show_all(True); aide.set_tooltip_text("Comment ça marche ? · d'où viennent les infos, comment le rouvrir (Super+O)")
    aide.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.expanduser("~/.config/hypr/UserScripts/Guide.py"), "resume"], start_new_session=True))
    bas.pack_end(aide, False, False, 0)
    return bas

def fenetre():
    """ancienne fenêtre d'une seule page (secours si Journee.py est absent ou plante)"""
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("resume-jour")
    V = Gtk.Orientation.VERTICAL
    charger_css(Gtk, Gdk)
    cls, L, carte, lancer = outils(Gtk)
    win = Gtk.Window(title="Ma journée"); win.set_default_size(640, 760)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    box = Gtk.Box(orientation=V, spacing=12); box.set_border_width(20)
    maintenant = dt.datetime.now(); auj = maintenant.date()
    salut = "Bonjour" if maintenant.hour < 18 else "Bonsoir"
    box.pack_start(L(f"☀️  {salut}" + (f" {prenom()}" if prenom() else ""), "bonjour"), False, False, 0)
    box.pack_start(L(f"{JOURS[auj.weekday()].capitalize()} {auj.day} {MOIS[auj.month - 1]} · {maintenant:%H:%M}", "sous"), False, False, 0)
    lmeteo = L("🌡️  météo…", "sous"); box.pack_start(lmeteo, False, False, 0)
    def met(m):
        lmeteo.set_text(f"{icone(m['code'])}  {m['maintenant']}° maintenant · {m['min']}° → {m['max']}° · {m['ciel']} · pluie {m['pluie']} %" if m else "🌡️  météo indisponible")
    threading.Thread(target=lambda: GLib.idle_add(met, meteo()), daemon=True).start()
    def milieu():
        try: carte_objectif(box, Gtk, cls, L, V)
        except Exception: pass
        try: carte_defi(box, Gtk, cls, L, V, lancer)
        except Exception: pass
    cartes_jour(box, Gtk, cls, L, V, carte, lancer, milieu)
    box.pack_end(boutons_bas(Gtk, lancer, Gtk.main_quit), False, False, 0)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(box)
    win.add(sc); win.show_all()
    open(os.path.join(C, "jour"), "w").write(auj.isoformat())
    Gtk.main()

def ouvrir(onglet="jour"):
    """ouvre la fenêtre à 4 onglets (Journee.py) ; si elle est déjà ouverte, la ramène devant sur le bon onglet"""
    moi = os.getpid()
    autres = [p for p in subprocess.run(["pgrep", "-f", "UserScripts/Resume.py"], capture_output=True, text=True).stdout.split() if int(p) != moi]
    if autres:
        try:
            open(os.path.join(C, "onglet"), "w").write(onglet)
            import signal
            for p in autres: os.kill(int(p), signal.SIGUSR1)
        except Exception: pass
        subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(resume-jour)$' })"], capture_output=True)   # syntaxe Lua; return
    try:
        spec = importlib.util.spec_from_file_location("journee", f"{U}/Journee.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.fenetre(onglet)
    except Exception as e:
        print("Journee.py : " + repr(e), file=sys.stderr); fenetre()

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "--ligne": print(ligne()); sys.exit(0)
    if a == "--auto":
        if dt.datetime.now().hour < 5 or lire(os.path.join(C, "jour")).strip() == dt.date.today().isoformat(): sys.exit(0)
        # le résumé ne s'ouvre plus tout seul : une notification discrète (réglage Super+Z → Agenda → ☀️ Résumé au démarrage)
        mode = next((l.split("=", 1)[1].strip() for l in lire(os.path.join(U, "bureau.conf")).splitlines() if l.startswith("resume_auto=")), "notif")
        if mode == "off": sys.exit(0)
        if mode == "notif":
            try: txt = ligne()
            except Exception: txt = "☀️ Ta journée est prête"
            open(os.path.join(C, "jour"), "w").write(dt.date.today().isoformat())
            subprocess.run(["notify-send", "-a", "Ma journée", "-i", "weather-clear", "☀️ Ma journée", txt + "\n(Super+O → ☀️ ou Super+Z → Agenda pour le détail)"])
            sys.exit(0)
    ouvrir(next((x for x in sys.argv[1:] if x in ("jour", "objectif", "progres", "defi")), "jour"))
