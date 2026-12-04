#!/usr/bin/env python3
"""📌 Tâches épinglées : une petite carte (une ligne par tâche) reste affichée dans un coin de l'écran, et une pastille dans Waybar liste toutes tes épingles.
   Les épingles comprennent la syntaxe des Notes : @demain 14h · ^lundi · @@lieu · ~30m · rem:1h · @chaque lundi · 1! · #tag
   Epingle.py menu       → le menu (Super+Alt+P) : épingler une tâche de Super Productivity, ou un texte libre, choisir le coin
   Epingle.py liste      → menu déroulant de toutes les épingles, sous la pastille 📌 de Waybar (liste-rofi = l'ancienne liste Rofi)
   Epingle.py carte      → la carte (couche GtkLayerShell, lancée toute seule ; se ferme quand il n'y a plus d'épingle)
   Epingle.py waybar     → texte JSON de la pastille Waybar (vide = pas d'épingle = pastille cachée)
   Epingle.py ajouter "texte" · Epingle.py retirer · Epingle.py etat (terminal)
Tes épingles sont dans ~/.local/state/taches-epinglees.json (un texte par épingle). Rien n'est envoyé nulle part."""
import os, sys, json, subprocess, time, uuid, fcntl, datetime as dt, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from notes_syntaxe import analyser, jolie_echeance, rappel_datetime, PRIOS, TAG_RE   # même syntaxe que dans Notes
ETAT = os.path.expanduser("~/.local/state/taches-epinglees.json")
REGLAGES = os.path.expanduser("~/.local/state/taches-epinglees-reglages.json")  # {"coin": "haut-gauche", "repliee": false}
COINS = ["haut-gauche", "haut-droite", "bas-gauche", "bas-droite"]
MASQUEE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "taches-epinglees-masquee")   # présent = carte masquée jusqu'au prochain démarrage (la pastille Waybar reste)
BATTEMENT = os.path.expanduser("~/.local/state/taches-epinglees-battement")  # touché toutes les 1,5 s par la carte : sert à savoir si elle est VRAIMENT affichée
JOURNAL = os.path.expanduser("~/.cache/epingle-carte.log")                    # erreurs éventuelles de la carte
SIGNAL = "14"                                                              # signal Waybar de la pastille
AIDE = "❓  Comment ça marche ?"
EXPLICATION = [
    "📌 Tu épingles une tâche importante : elle reste affichée dans une petite carte (une ligne par tâche), en haut à gauche, sur tous les bureaux.",
    "🎨 Le point de couleur = la priorité (1! rouge … 5! bleu) ; dessous : échéance, lieu, durée, rappel.",
    "➕ Champ « + tâche… » en bas de la carte : clic, tu écris, Entrée = épinglée (Échap = annuler). Même syntaxe que Notes : @demain 14h  ~30m  @@lieu  rem:1h  2!  #tag",
    "⏰ rem:1h (1 h avant l'échéance), rem:8:00, rem:in 5m : une vraie notification arrive à l'heure, même carte fermée.",
    "✅ Survole une ligne : ✓ Fait ou ✕ Retirer enlève l'épingle. La carte se ferme toute seule quand il n'y en a plus.",
    "▴ replie la carte en pastille « 📌 N ▾ » (gardé au redémarrage) ; « – » la masque jusqu'au prochain démarrage (Super+Alt+P → Afficher la carte).",
    "📐 Super+Alt+P → Coin de la carte : haut-gauche, haut-droite, bas-gauche ou bas-droite.",
    "📋 Dans Waybar, la pastille « 📌 N » : clic = menu déroulant de toutes les épingles (Échap, re-clic ou ✕ pour fermer), clic droit = menu.",
]


# ───────────── état ─────────────
def charger():
    try:
        with open(ETAT, encoding="utf8") as f: l = json.load(f)
        return [x for x in l if isinstance(x, dict) and x.get("texte")]
    except (OSError, ValueError):
        return []


def sauver(l):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    with open(ETAT + ".t", "w", encoding="utf8") as f: json.dump(l, f, ensure_ascii=False, indent=1)
    os.replace(ETAT + ".t", ETAT)
    subprocess.run(["pkill", "-RTMIN+" + SIGNAL, "-x", "waybar"], stderr=subprocess.DEVNULL)


def reglages():
    try:
        with open(REGLAGES, encoding="utf8") as f: r = json.load(f)
    except (OSError, ValueError): r = {}
    return {"coin": r.get("coin") if r.get("coin") in COINS else "haut-gauche", "repliee": bool(r.get("repliee"))}


def regler(**k):
    r = reglages(); r.update(k)
    os.makedirs(os.path.dirname(REGLAGES), exist_ok=True)
    with open(REGLAGES, "w", encoding="utf8") as f: json.dump(r, f)


def decoder(texte):
    """texte brut d'une épingle → (titre propre, détail « 📅 … · 📍 … · ⏰ … #tag », priorité « 1 »…« 5 » ou None)"""
    titre, info = analyser(texte)
    tags = TAG_RE.findall(texte)
    titre = TAG_RE.sub("", titre).strip() or titre
    detail = "  ·  ".join(x for x in (jolie_echeance(info), " ".join("#" + t for t in tags)) if x)
    return titre, detail, info.get("prio")


def programmer_rappels(p):
    """une notification (systemd --user) par rem: de l'épingle → noms des minuteurs, pour pouvoir les annuler"""
    titre, info = analyser(p["texte"]); units = []
    t0 = dt.datetime.fromisoformat(p["date"]) if p.get("date") else None
    for k, r in enumerate(info.get("rappels") or []):
        quand = rappel_datetime(info, t0, r)
        if not quand or quand <= dt.datetime.now(): continue
        unit = f"epingle-rem-{p['id']}-{k}"
        try:
            ok = subprocess.run(["systemd-run", "--user", "--quiet", f"--unit={unit}", f"--on-calendar={quand:%Y-%m-%d %H:%M:%S}",
                                 "--timer-property=AccuracySec=1s", "notify-send", "-a", "Épingle", "-u", "critical", "⏰ Rappel", "📌 " + titre[:120]],
                                capture_output=True, timeout=5).returncode == 0
        except Exception: ok = False
        if ok: units.append(unit + ".timer")
    return units


def annuler_rappels(p):
    for u in p.get("rappels") or []:
        subprocess.run(["systemctl", "--user", "stop", u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ajouter(texte):
    texte = texte.strip()
    if not texte: return
    l = charger()
    if any(x["texte"] == texte for x in l): return
    p = {"id": uuid.uuid4().hex[:8], "texte": texte, "date": dt.datetime.now().isoformat(timespec="seconds")}
    if "rem:" in texte: p["rappels"] = programmer_rappels(p)
    l.append(p)
    sauver(l)
    try: os.remove(MASQUEE)
    except OSError: pass
    lancer_carte()


def retirer_id(i):
    l = charger()
    for x in l:
        if x["id"] == i: annuler_rappels(x)
    sauver([x for x in l if x["id"] != i])


def tout_retirer():
    for x in charger(): annuler_rappels(x)
    sauver([])


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Épingle", t, c])


def carte_active():
    """Vrai seulement si la carte a donné signe de vie il y a moins de 6 s (un vieux processus sans fenêtre ne compte plus)."""
    try: return time.time() - os.path.getmtime(BATTEMENT) < 6
    except OSError: return False


def toucher_battement():
    os.makedirs(os.path.dirname(BATTEMENT), exist_ok=True)
    with open(BATTEMENT, "w") as f: f.write(str(time.time()))


def lancer_carte(force=False):
    """Affiche la carte s'il y a des épingles (force=True : on relance même si elle se croit déjà affichée)."""
    try: os.remove(os.path.expanduser("~/.local/state/taches-epinglees-masquee"))      # ancien emplacement (survivait aux redémarrages)
    except OSError: pass
    if not charger() or os.path.exists(MASQUEE): return
    if not force and carte_active(): return
    subprocess.run(["pkill", "-f", "Epingle.py carte"], stderr=subprocess.DEVNULL)    # un processus bloqué ne doit pas empêcher d'en lancer un neuf
    time.sleep(0.3)
    toucher_battement()                                                                # évite un double lancement pendant les premières secondes
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    try: journal = open(JOURNAL, "w")
    except OSError: journal = subprocess.DEVNULL
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "carte"], start_new_session=True, stdout=journal, stderr=journal)


# ───────────── Super Productivity (même API locale que sp-waybar.py) ─────────────
def taches_sp():
    base, hdr = "http://127.0.0.1:3876", os.path.expanduser("~/.config/superprod/api-header")
    try: tok = open(hdr).read().strip().split("Bearer ", 1)[1]
    except Exception: return None
    try:
        req = urllib.request.Request(base + "/tasks?tagId=TODAY", headers={"Authorization": "Bearer " + tok})
        j = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3))
        l = j.get("data") if j.get("ok") else None
        return [t["title"] for t in (l or []) if not t.get("parentId") and not t.get("isDone") and t.get("title")]
    except Exception:
        return None


# ───────────── rofi ─────────────
def theme():
    try:
        p = subprocess.run(["bash", os.path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception:
        return []


def rofi(prompt, lignes, mesg=None, libre=False, lines=10):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    if mesg: cmd += ["-mesg", mesg]
    if not libre: cmd.append("-no-custom")
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


def aide():
    rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION))


def court(t, n=70): return t if len(t) <= n else t[: n - 1] + "…"


def resume(p, n=70):
    titre, detail, _ = decoder(p["texte"])
    return court(titre, n) + (f"   {detail}" if detail else "")


def gerer(p):
    c = rofi("📌", ["✅  Fait (retirer l'épingle)", "✕  Retirer l'épingle", "←  Retour à la liste"], mesg=court(p["texte"], 120), lines=3)
    if c and c[0] in "✅✕": retirer_id(p["id"]); return True
    return False


def liste():
    while True:
        l = charger()
        if not l: notif("📌 Aucune tâche épinglée"); return
        lignes = [f"{PRIOS[decoder(x['texte'])[2]][0] if decoder(x['texte'])[2] else '📌'}  {resume(x)}" for x in l] + ["🗑️  Tout retirer"]
        c = rofi(f"📌 Épinglées ({len(l)})", lignes, mesg="Choisis une épingle pour la terminer ou la retirer", lines=min(len(lignes), 14))
        if c is None: return
        if c == AIDE: aide(); continue
        if c.startswith("🗑️"):
            if rofi("🗑️ Tout retirer ?", ["Oui, tout retirer", "Non"], lines=2) == "Oui, tout retirer": tout_retirer()
            continue
        i = lignes.index(c)
        if 0 <= i < len(l): gerer(l[i])


def epingler_sp():
    """choisir une tâche d'aujourd'hui dans Super Productivity (Rofi) et l'épingler · Vrai si une tâche a été épinglée"""
    ts = taches_sp()
    if ts is None: notif("Super Productivity ne répond pas", "Ouvre-le, ou épingle un texte libre."); return False
    if not ts: notif("Aucune tâche aujourd'hui dans Super Productivity"); return False
    t = rofi("📌 Quelle tâche ?", ts, lines=min(len(ts), 12))
    if t: ajouter(t); notif("📌 Épinglée", t); return True
    return False


def menu():
    while True:
        l = charger()
        coin = reglages()["coin"]
        lignes = ["📌  Épingler une tâche de Super Productivity (aujourd'hui)", "✍️  Épingler un texte libre"]
        if l: lignes += [f"📋  Voir et gérer mes épingles ({len(l)})", "👁️  Afficher la carte"]
        lignes.append(f"📐  Coin de la carte : {coin}  (clic = coin suivant)")
        c = rofi("📌 Tâche épinglée", lignes, lines=len(lignes))
        if c is None: return
        if c == AIDE: aide()
        elif c.startswith("📐"):
            regler(coin=COINS[(COINS.index(coin) + 1) % len(COINS)]); lancer_carte(force=True)
        elif c.startswith("✍️"):
            t = rofi("✍️ Texte à épingler", [], mesg="Écris la tâche puis Entrée · syntaxe des Notes : @demain 14h  ~30m  @@lieu  rem:1h  2!  #tag", libre=True, lines=1)
            if t: ajouter(t); notif("📌 Épinglée", t); return
        elif c.startswith("📌"):
            if epingler_sp(): return
        elif c.startswith("📋"): liste(); return
        elif c.startswith("👁️"):
            try: os.remove(MASQUEE)
            except OSError: pass
            lancer_carte(force=True); return


# ───────────── Waybar ─────────────
def waybar():
    l = charger()
    lancer_carte()                                   # la carte revient toute seule au démarrage s'il y a des épingles
    if not l: print(json.dumps({"text": "", "class": "vide"})); return
    tip = "\n".join("📌 " + resume(x, 50) for x in l) + "\n\nClic : liste · clic droit : menu"
    print(json.dumps({"text": f"📌 {len(l)}" if len(l) > 1 else "📌", "tooltip": tip, "class": "epingle"}, ensure_ascii=False))


# ───────────── carte compacte (une ligne par tâche) ─────────────
CSS = b"""
window { background-color: transparent; }
.carte { background-color: rgba(38, 34, 51, 0.96); border: 1px solid #c678dd; border-radius: 10px; }
.tete { padding: 6px 8px 4px 10px; }
label.tag { color: #e5b8f2; font-size: 11px; font-weight: bold; }
.ligne { border-radius: 6px; padding: 4px 6px; }
.ligne:hover { background-color: alpha(white, 0.06); }
label.titre { color: #f1eff8; font-size: 13px; font-weight: bold; }
label.detail { color: #b8b3c9; font-size: 11px; }
label.suite { color: #b8b3c9; font-size: 11px; padding: 2px 10px 4px 10px; }
button { background-image: none; background-color: transparent; color: #b8b3c9; border: none; box-shadow: none; text-shadow: none;
         padding: 0 5px; min-height: 0; min-width: 0; border-radius: 5px; }
button:hover { background-color: alpha(#c678dd, 0.28); color: #f1eff8; }
.actions button { background-color: alpha(white, 0.08); color: #e8e6f0; font-size: 11px; }
entry { background-color: alpha(white, 0.06); color: #f1eff8; border: 1px solid alpha(#c678dd, 0.45); border-radius: 6px;
        font-family: monospace; font-size: 11px; min-height: 0; padding: 3px 7px; box-shadow: none; }
entry:focus { border-color: #c678dd; }
.ajout { border-top: 1px solid alpha(#c678dd, 0.3); padding: 6px 8px 8px 8px; }
"""
MAX_LIGNES = 6
LARGEUR = 300
_VERROU = []


def ligne_gtk(x, survol=True):
    """une épingle en une ligne : ● priorité · titre · détail (📅 📍 ⏱ ⏰ #tag) · ✓ ✕ (au survol si survol=True)"""
    from gi.repository import Gtk, Gdk, GLib, Pango
    titre, detail, prio = decoder(x["texte"])
    ev = Gtk.EventBox(); ev.set_tooltip_text(x["texte"])
    ligne = Gtk.Box(spacing=8); ligne.get_style_context().add_class("ligne"); ev.add(ligne)
    pt = Gtk.Label(xalign=0.5, valign=Gtk.Align.START)
    pt.set_markup(f"<span foreground='{PRIOS[prio][2] if prio else '#8d87a3'}'>●</span>"); ligne.pack_start(pt, False, False, 0)
    tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    for texte, classe in ((titre, "titre"), (detail, "detail")):
        if not texte: continue
        a = Gtk.Label(label=texte, xalign=0); a.set_ellipsize(Pango.EllipsizeMode.END); a.set_max_width_chars(1); a.get_style_context().add_class(classe)
        tx.pack_start(a, False, False, 0)
    ligne.pack_start(tx, True, True, 0)
    act = Gtk.Box(spacing=3, valign=Gtk.Align.CENTER); act.get_style_context().add_class("actions")
    for lab, tip in (("✓", "Fait : retire l'épingle"), ("✕", "Retirer l'épingle")):
        k = Gtk.Button(label=lab); k.set_tooltip_text(tip); k.connect("clicked", lambda _b, i=x["id"]: retirer_id(i)); act.pack_start(k, False, False, 0)
    ligne.pack_end(act, False, False, 0)
    if survol:
        def bouger(_ev, e, dedans):
            if e.detail != Gdk.NotifyType.INFERIOR: act.set_opacity(1 if dedans else 0)
            return False
        ev.connect("enter-notify-event", bouger, True); ev.connect("leave-notify-event", bouger, False)
        GLib.idle_add(lambda: (act.set_opacity(0), False)[1])
    return ev


def carte():
    f = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "epingle-carte.lock"), "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return                           # une autre carte tourne déjà
    _VERROU.append(f); toucher_battement()
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango
    import CouleurCava
    GLib.set_prgname("epingle")
    w = Gtk.Window(title="📌 Épinglée"); w.set_decorated(False); w.set_size_request(LARGEUR, -1); w.set_resizable(False)
    LS = None
    try:        # couche haute (GtkLayerShell) : au-dessus des fenêtres, sur tous les bureaux, mais pas une fenêtre (absente de Super+A)
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
        LS.init_for_window(w); LS.set_namespace(w, "epingle"); LS.set_layer(w, LS.Layer.TOP)
        LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)          # le clavier seulement quand on clique dans le champ « + tâche »
        haut, gauche = reglages()["coin"].split("-")
        for e, m in ((LS.Edge.TOP if haut == "haut" else LS.Edge.BOTTOM, 10), (LS.Edge.LEFT if gauche == "gauche" else LS.Edge.RIGHT, 20)):
            LS.set_anchor(w, e, True); LS.set_margin(w, e, m)
    except (ValueError, ImportError): LS = None   # sans GtkLayerShell : simple fenêtre flottante
    scr = w.get_screen(); vis = scr.get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    p = Gtk.CssProvider(); p.load_from_data(CouleurCava.teinter(CSS))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); boite.get_style_context().add_class("carte"); w.add(boite)
    memo = {"m": None}

    def lacher_clavier():
        """rend le clavier à la fenêtre d'avant (après Entrée ou Échap dans le champ)"""
        if not LS: return
        LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)
        GLib.timeout_add(250, lambda: (LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND), False)[1])

    def masquer(*_):
        open(MASQUEE, "w").close(); Gtk.main_quit()

    def replier(*_):
        regler(repliee=not reglages()["repliee"]); construire()

    def touche(champ, e):
        if e.keyval == Gdk.KEY_Escape: champ.set_text(""); lacher_clavier(); return True
        return False

    def valider(champ):
        t = champ.get_text().strip(); champ.set_text("")
        if t: ajouter(t)
        lacher_clavier()

    def construire():
        for c in boite.get_children(): boite.remove(c)
        l = charger()
        if not l: Gtk.main_quit(); return
        repliee = reglages()["repliee"]
        tete = Gtk.Box(spacing=2); tete.get_style_context().add_class("tete")
        t = Gtk.Label(label=f"📌 {len(l)}" if repliee else f"📌 ÉPINGLÉES · {len(l)}", xalign=0); t.get_style_context().add_class("tag")
        tete.pack_start(t, True, True, 0)
        for lab, tip, fn in (("–", "Masquer la carte jusqu'au prochain démarrage (Super+Alt+P pour la revoir)", masquer),
                             ("▾" if repliee else "▴", "Déplier la carte" if repliee else "Replier en pastille", replier)):
            b = Gtk.Button(label=lab); b.set_tooltip_text(tip); b.connect("clicked", fn); tete.pack_end(b, False, False, 0)
        boite.pack_start(tete, False, False, 0)
        if repliee:
            w.set_size_request(-1, -1); boite.show_all(); w.resize(10, 10); return
        w.set_size_request(LARGEUR, -1)
        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=4, margin_end=4, margin_bottom=2)
        for x in list(reversed(l))[:MAX_LIGNES]: lst.pack_start(ligne_gtk(x), False, False, 0)
        boite.pack_start(lst, False, False, 0)
        if len(l) > MAX_LIGNES:
            s = Gtk.Button(label=f"+ {len(l) - MAX_LIGNES} autre(s) · voir la liste"); s.get_style_context().add_class("suite")
            s.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.abspath(__file__), "liste"], start_new_session=True))
            boite.pack_start(s, False, False, 0)
        aj = Gtk.Box(); aj.get_style_context().add_class("ajout")
        champ = Gtk.Entry(); champ.set_placeholder_text("+ tâche…  @demain 14h  rem:1h  2!")
        champ.set_tooltip_text("Entrée = épingler · Échap = annuler\nSyntaxe des Notes : @demain 14h · ^lundi · @@lieu · ~30m · rem:1h · @chaque lundi · 1! · #tag")
        champ.connect("activate", valider); champ.connect("key-press-event", touche)
        aj.pack_start(champ, True, True, 0); boite.pack_start(aj, False, False, 0)
        boite.show_all(); w.resize(LARGEUR, 10)

    def surveiller():
        toucher_battement()
        try: m = (os.path.getmtime(ETAT), os.path.getmtime(REGLAGES) if os.path.exists(REGLAGES) else 0)
        except OSError: m = None
        if m != memo["m"]: memo["m"] = m; construire()
        return True

    surveiller(); GLib.timeout_add(1500, surveiller)
    w.connect("destroy", Gtk.main_quit)
    w.show_all(); Gtk.main()




# ───────────── menu déroulant sous la pastille 📌 (clic gauche) ─────────────
CSS_DEROULE = b"""
.fond { padding: 10px 10px 12px 10px; }
label.grand { color: #f1eff8; font-size: 14px; font-weight: bold; }
label.compte { color: #b8b3c9; font-size: 11px; }
label.aide { color: #d8d4e6; font-size: 11px; padding: 4px 6px; }
label.vide { color: #b8b3c9; font-size: 12px; padding: 10px 6px; }
.bouton { background-color: alpha(white, 0.07); border: 1px solid alpha(#c678dd, 0.40); color: #e8e6f0; font-size: 12px; padding: 4px 9px; }
.bouton.danger { border-color: alpha(#ff6b6b, 0.6); }
"""


def deroule():
    """📌 clic sur la pastille : toutes les épingles dans un menu posé juste sous la pastille (Échap, re-clic ou ✕ = fermer)"""
    import deroulant
    if not deroulant.basculer("epingle-liste"): return
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    import CouleurCava
    GLib.set_prgname("epingle-liste")
    L = 340
    w = Gtk.Window(title="📌 Mes épingles"); w.set_size_request(L, -1); w.set_resizable(False)
    deroulant.poser(w, L, "epingle-liste")
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    p = Gtk.CssProvider(); p.load_from_data(CouleurCava.teinter(CSS + CSS_DEROULE))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); boite.get_style_context().add_class("carte"); boite.get_style_context().add_class("fond")
    w.add(boite)
    hmax = int(Gdk.Screen.get_default().get_height() * 0.55)
    memo = {"m": None, "vider": False}

    def bouton(lab, tip, fn, *classes):
        b = Gtk.Button(label=lab); b.set_tooltip_text(tip); b.connect("clicked", fn)
        for c in ("bouton",) + classes: b.get_style_context().add_class(c)
        return b

    def vider(b):
        if not memo["vider"]: memo["vider"] = True; b.set_label("🗑️ Sûr ? Re-clique pour tout retirer"); return
        tout_retirer()

    def sp(*_):
        w.hide(); epingler_sp(); Gtk.main_quit()

    def construire():
        for c in boite.get_children(): boite.remove(c)
        l = charger(); memo["vider"] = False
        tete = Gtk.Box(spacing=6)
        t = Gtk.Label(label="📌 Mes épingles", xalign=0); t.get_style_context().add_class("grand"); tete.pack_start(t, True, True, 0)
        n = Gtk.Label(label=str(len(l))); n.get_style_context().add_class("compte"); tete.pack_start(n, False, False, 0)
        tete.pack_end(bouton("✕", "Fermer (Échap ou re-clic sur 📌)", lambda *_: Gtk.main_quit()), False, False, 0)
        boite.pack_start(tete, False, False, 0)
        explic = Gtk.Label(label="\n".join(EXPLICATION), xalign=0); explic.set_line_wrap(True); explic.set_max_width_chars(44)
        explic.get_style_context().add_class("aide"); explic.set_no_show_all(True)
        _ba = bouton(AIDE, "Montrer / cacher l'explication", lambda *_: explic.set_visible(not explic.get_visible())); _ba.set_no_show_all(True)   # 01/12 : ❓ caché
        boite.pack_start(_ba, False, False, 0)
        boite.pack_start(explic, False, False, 0)
        if l:
            lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            for x in reversed(l): lst.pack_start(ligne_gtk(x, survol=False), False, False, 0)
            defil = Gtk.ScrolledWindow(); defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            defil.set_max_content_height(hmax); defil.set_propagate_natural_height(True); defil.add(lst)
            boite.pack_start(defil, False, False, 0)
        else:
            v = Gtk.Label(label="Aucune épingle. Écris une tâche ci-dessous, Entrée = épinglée.", xalign=0); v.set_line_wrap(True)
            v.get_style_context().add_class("vide"); boite.pack_start(v, False, False, 0)
        champ = Gtk.Entry(); champ.set_placeholder_text("+ tâche…  @demain 14h  rem:1h  2!")
        champ.set_tooltip_text("Entrée = épingler\nSyntaxe des Notes : @demain 14h · ^lundi · @@lieu · ~30m · rem:1h · @chaque lundi · 1! · #tag")
        champ.connect("activate", lambda c: (ajouter(c.get_text()), c.set_text("")) if c.get_text().strip() else None)
        boite.pack_start(champ, False, False, 0)
        pied = Gtk.Box(spacing=6)
        pied.pack_start(bouton("📌 Tâche de Super Productivity…", "Épingler une tâche d'aujourd'hui de Super Productivity", sp), True, True, 0)
        if l: pied.pack_start(bouton("🗑️ Tout retirer", "Retire toutes les épingles (demande confirmation)", vider, "danger"), False, False, 0)
        boite.pack_start(pied, False, False, 0)
        boite.show_all(); w.resize(L, 10)

    def surveiller():
        try: m = os.path.getmtime(ETAT)
        except OSError: m = None
        if m != memo["m"]: memo["m"] = m; construire()
        return True

    surveiller(); GLib.timeout_add(1000, surveiller)
    w.connect("destroy", Gtk.main_quit)
    w.show_all(); Gtk.main()


def main():
    a = sys.argv[1:] or ["menu"]
    c = a[0]
    if c == "menu": os.execv(sys.executable, [sys.executable, os.path.join(HERE, "EpinglePoste.py")])   # Super+Alt+P : la fenêtre (18/11)
    elif c == "menu-rofi": menu()
    elif c == "liste": deroule()                     # clic sur la pastille 📌 : menu déroulant
    elif c == "liste-rofi": liste()
    elif c == "carte": carte()
    elif c == "waybar": waybar()
    elif c == "ajouter": ajouter(" ".join(a[1:]))
    elif c == "retirer": tout_retirer()
    elif c == "etat":
        for x in charger(): print("📌", resume(x, 90), "·", x.get("date", ""))
    else: print(__doc__)


if __name__ == "__main__":
    main()
