#!/usr/bin/env python3
"""🎯 Mode mission (maquette https://claude.ai/artifact/VnzZNhgL7GbWSYTiqB4uqV validée par Sica le 11/12)
   Même style que la console 🛡️ : menu déroulant sous la pastille 🎯 de la barre Cyber (ou Super+Ctrl+M).
   Mission.py          → briefing (pas de mission) ou panneau « en mission » (mission en cours)
   Mission.py statut   → texte JSON pour la Waybar (pastille 🎯 + chrono)
   Lancer : barre Cyber, VPN THM, « ne pas déranger », 4 terminaux en grille sur un bureau neuf ($CIBLE = IP),
            note de machine depuis ton modèle, musique (option). Tout ce que la mission a allumé, elle le remet à la fin.
   Fin : débriefing (durée, flags, scans lus dans ~/Pentest/loot, note, cartes de révision). État : ~/.local/state/mission.json"""
import os, sys, json, time, glob, subprocess
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
ETAT = os.path.expanduser("~/.local/state/mission.json")
LOOT = os.path.expanduser("~/Pentest/loot")
WB = os.path.expanduser("~/.config/hypr/waybar")


def lire():
    try: return json.load(open(ETAT))
    except Exception: return None


def ecrire(e):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    if e is None:
        try: os.remove(ETAT)
        except FileNotFoundError: pass
    else: json.dump(e, open(ETAT + ".t", "w")); os.replace(ETAT + ".t", ETAT)
    subprocess.run(["pkill", "-RTMIN+14", "waybar"], stderr=subprocess.DEVNULL)


def ecoule(e):
    """secondes de mission (pauses retirées)"""
    fin = e.get("pause_depuis") or time.time()
    return max(0, int(fin - e["debut"] - e.get("pauses", 0)))


def mmss(s): s = int(s); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def chrono(e):
    """ce qu'affiche le chrono : temps restant (durée choisie) ou temps passé (libre)"""
    d = e.get("duree", 0)
    return mmss(max(0, d - ecoule(e))) if d else mmss(ecoule(e))


def loot_depuis(e):
    return sorted((os.path.basename(f) for f in glob.glob(os.path.join(LOOT, "*")) if os.path.getmtime(f) >= e["debut"]),
                  key=lambda f: os.path.getmtime(os.path.join(LOOT, f)))


def sh(*cmd, attendre=False):
    if attendre: return subprocess.run(list(cmd), capture_output=True, text=True).stdout
    subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def hypr(lua): subprocess.run(["hyprctl", "dispatch", lua], capture_output=True)


def barre_cyber(): return "Cyber" in os.path.realpath(os.path.join(WB, "config"))


def vpn_on(): return subprocess.run(["pgrep", "-x", "openvpn"], capture_output=True).returncode == 0


# ───────────── statut pour la Waybar ─────────────
def statut():
    e = lire()
    if not e:
        print(json.dumps({"text": "🎯", "tooltip": "Mode mission : clic = briefing", "class": "repos"})); return
    d = e.get("duree", 0)
    if d and ecoule(e) >= d and not e.get("alerte"):
        e["alerte"] = True; ecrire(e); sh("notify-send", "-u", "critical", "🎯 Temps de mission écoulé", f"{e['cible']} · fais le point ou prolonge")
    p = " ⏸" if e.get("pause_depuis") else ""
    print(json.dumps({"text": f"🎯 {e['cible']} · {chrono(e)}{p}", "tooltip": f"Mission {e['cible']} ({e['ip'] or 'sans IP'}) · clic = panneau",
                      "class": "fini" if d and ecoule(e) >= d else "mission"}))


# ───────────── actions ─────────────
def lancer(cible, ip, plateforme, duree, opts):
    e = {"cible": cible, "ip": ip, "plateforme": plateforme, "duree": duree, "debut": time.time(), "pauses": 0, "flags": 0, "opts": opts}
    if opts.get("barre") and not barre_cyber(): sh(os.path.join(ICI, "CyberBar.sh")); e["barre_changee"] = True
    if opts.get("vpn") and plateforme == "thm" and not vpn_on(): sh("bash", os.path.join(ICI, "CyberTHM.sh")); e["vpn_lance"] = True
    if opts.get("dnd") and "true" not in sh("swaync-client", "-D", attendre=True): sh("swaync-client", "-dn"); e["dnd_mis"] = True
    if opts.get("note"):
        try:
            import notes_cyber as NC
            src = {"thm": "thm", "htb": "htb"}.get(plateforme, "labo"); NC.sources_cyber()
            f = os.path.join(NC.CY, src, NC.slug(cible) + ".md")
            if not os.path.exists(f):
                m = NC.modele_defaut(); txt = open(os.path.join(NC.MODELES, m + ".md"), encoding="utf-8").read() if m else NC.MODELE_DEPART
                open(f, "w", encoding="utf-8").write(NC.remplir_modele(txt, cible, ip, src.upper(), time.strftime("%d/%m/%Y"), NC.ip_vpn()))
            e["note"] = f
        except Exception as x: sh("notify-send", "🎯 Note non créée", str(x))
    if opts.get("terms"):
        pris = {w.get("id") for w in json.loads(sh("hyprctl", "-j", "workspaces", attendre=True) or "[]")}
        ws = next(i for i in range(1, 30) if i not in pris); e["ws"] = ws
        hypr(f"hl.dsp.focus({{ workspace = '{ws}' }})"); time.sleep(.3)
        env = dict(os.environ, CIBLE=ip, MISSION=cible); os.makedirs(os.path.expanduser("~/Pentest"), exist_ok=True)
        for i in range(4):
            subprocess.Popen(["kitty", "--title", f"mission · {cible} · {i + 1}", "--directory", os.path.expanduser("~/Pentest")], env=env,
                             start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.35)
    if e.get("note"): sh("python3", os.path.join(ICI, "Notes.py"), e["note"])
    if opts.get("musique"): sh("playerctl", "-p", "tauonsica", "play")
    ecrire(e)


def terminer():
    """range tout ce que la mission a allumé, garde le bilan pour le débriefing"""
    e = lire()
    if not e: return None
    e["fin"] = time.time(); e["duree_reelle"] = ecoule(e); e["scans"] = loot_depuis(e); rangé = []
    if e.get("vpn_lance") and vpn_on(): sh("bash", os.path.join(ICI, "CyberTHM.sh")); rangé.append("VPN coupé")
    if e.get("barre_changee") and barre_cyber(): sh(os.path.join(ICI, "CyberBar.sh")); rangé.append("barre normale remise")
    if e.get("dnd_mis"): sh("swaync-client", "-df"); rangé.append("notifications rallumées")
    for c in json.loads(sh("hyprctl", "-j", "clients", attendre=True) or "[]"):
        if c.get("title", "").startswith(f"mission · {e['cible']}"): hypr(f"hl.dsp.window.close({{ window = 'address:{c['address']}' }})")
    if e.get("ws"): rangé.append("terminaux de mission fermés")
    e["range"] = rangé; ecrire(None); return e


# ───────────── fenêtre (même style que la console 🛡️) ─────────────
def fenetre():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    import deroulant
    if not deroulant.basculer("mission"): return
    try:
        import CouleurCava; A = "#%02x%02x%02x" % tuple(CouleurCava.accent())
    except Exception: A = "#ff3b4e"
    css = Gtk.CssProvider(); css.load_from_data(f"""
.console {{ background-color: #070a12; border: 1px solid alpha({A},0.45); border-radius: 14px; }}
.console * {{ font-family: "JetBrains Mono"; }}
.barre {{ color: #6f7896; font-size: 11px; padding: 8px 14px; border-bottom: 1px solid alpha(white,0.06); }}
.rouge {{ color: #ff3b4e; font-weight: bold; }} .ok {{ color: #5cff9d; }} .cy {{ color: #3fe0ff; }}
.titre {{ color: #ffffff; font-size: 20px; font-weight: bold; }}
.lab {{ color: #6f7896; font-size: 11px; }}
.txt {{ color: #d6dcf0; font-size: 13px; }}
.chrono {{ color: #ffffff; font-size: 44px; font-weight: bold; }}
.gros {{ color: #ffffff; font-size: 24px; font-weight: bold; }}
entry {{ background: #05060a; color: #ffffff; border: 1px solid alpha(white,0.12); border-radius: 10px; padding: 7px 10px; caret-color: {A}; box-shadow: none; }}
entry.ip {{ color: #3fe0ff; }}
button {{ background: alpha(white,0.06); color: #e6e9f2; border: 1px solid alpha(white,0.14); border-radius: 999px; padding: 4px 12px; font-size: 12px; min-height: 0; box-shadow: none; background-image: none; }}
button:hover {{ background: alpha(white,0.14); }}
button.on {{ background: #ff3b4e; border-color: #ff3b4e; color: #ffffff; }}
button.go {{ background: #ff3b4e; border-color: #ff3b4e; color: #ffffff; font-weight: bold; padding: 9px; border-radius: 12px; }}
button.fin {{ background: #1d0a0e; border-color: #ff3b4e; color: #ffd0d5; }}
checkbutton {{ color: #d6dcf0; font-size: 13px; }}
.pied {{ color: #6f7896; font-size: 11px; padding: 6px 14px; border-top: 1px solid alpha(white,0.06); }}
""".encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    w = Gtk.Window(title="Mission"); w.set_default_size(560, -1); w.set_size_request(560, -1)
    boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); boite.get_style_context().add_class("console"); w.add(boite)
    deroulant.poser(w, 560, "mission", echap=True)
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as LS
        LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
    except (ValueError, ImportError): pass

    def cl(wd, *c):
        for x in c: wd.get_style_context().add_class(x)
        return wd

    def L(t, *c, x=0.0):
        l = Gtk.Label(label=t, xalign=x); l.set_line_wrap(True); return cl(l, *c)

    def B(t, cb, *c):
        b = Gtk.Button(label=t); b.set_can_focus(False); b.connect("clicked", lambda *_: cb()); return cl(b, *c)

    corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    for m in ("start", "end", "top", "bottom"): getattr(corps, "set_margin_" + m)(16)
    haut = Gtk.Box(spacing=8); cl(haut, "barre"); boite.pack_start(haut, False, False, 0); boite.pack_start(corps, True, True, 0)
    pied = L("", "pied"); boite.pack_start(pied, False, False, 0)
    haut.pack_start(L("● ● ●  sica@cyber — mission"), True, True, 0)
    etat_l = L("", "rouge"); haut.pack_start(etat_l, False, False, 0)
    haut.pack_start(B("✕", Gtk.main_quit), False, False, 0)
    e = lire()

    if not e:                                               # ── 1 · briefing
        etat_l.set_text("● prêt"); pied.set_text("Entrée = lancer · Échap = fermer · seulement sur tes labos et des machines autorisées")
        corps.pack_start(L("🎯 Nouvelle mission", "titre"), False, False, 4)
        corps.pack_start(L("Cible (nom de la machine)", "lab"), False, False, 0)
        nom = Gtk.Entry(); nom.set_placeholder_text("ex. Blue"); corps.pack_start(nom, False, False, 0)
        corps.pack_start(L("Adresse IP de la cible", "lab"), False, False, 0)
        ip = cl(Gtk.Entry(), "ip"); ip.set_placeholder_text("ex. 10.10.24.87"); corps.pack_start(ip, False, False, 0)
        choix = {"plat": "thm", "duree": 3000}

        def groupe(titre, cle, options):
            corps.pack_start(L(titre, "lab"), False, False, 0); r = Gtk.Box(spacing=6); bs = []
            def pick(v, b):
                choix[cle] = v
                for x in bs: x.get_style_context().remove_class("on")
                b.get_style_context().add_class("on")
            for t, v in options:
                b = Gtk.Button(label=t); b.set_can_focus(False); bs.append(b); b.connect("clicked", lambda bb, v=v: pick(v, bb)); r.pack_start(b, False, False, 0)
                if v == choix[cle]: b.get_style_context().add_class("on")
            corps.pack_start(r, False, False, 0)
        groupe("Plateforme", "plat", [("TryHackMe", "thm"), ("HackTheBox", "htb"), ("Mon labo (bulle)", "labo")])
        groupe("Durée", "duree", [("25 min", 1500), ("50 min", 3000), ("1 h 30", 5400), ("Libre", 0)])
        corps.pack_start(L("Ce qui se prépare", "lab"), False, False, 4)
        cases = {}
        for cle, t, defaut in (("barre", "Barre Cyber", True), ("vpn", "VPN TryHackMe (si plateforme THM)", True), ("terms", "4 terminaux en grille sur un bureau neuf ($CIBLE = l'IP)", True),
                               ("note", "Note de machine depuis ton modèle", True), ("dnd", "Ne pas déranger", True), ("musique", "Musique de concentration (Tauon)", False)):
            c = Gtk.CheckButton(label=t); c.set_active(defaut); cases[cle] = c; corps.pack_start(c, False, False, 0)
        err = L("", "rouge"); corps.pack_start(err, False, False, 0)

        def go(*_):
            n = nom.get_text().strip()
            if not n: err.set_text("Écris au moins le nom de la cible."); return
            Gtk.main_quit()
            lancer(n, ip.get_text().strip(), choix["plat"], choix["duree"], {k: c.get_active() for k, c in cases.items()})
        nom.connect("activate", go); ip.connect("activate", go)
        corps.pack_start(B("▶  LANCER LA MISSION", go, "go"), False, False, 8)
        w.connect("show", lambda *_: nom.grab_focus())

    else:                                                   # ── 2 · en mission
        pied.set_text("Échap = fermer le panneau (la mission continue)")
        corps.pack_start(L(f"🎯 Mission {e['cible']}", "titre"), False, False, 0)
        ch = L("", "chrono", x=0.5); corps.pack_start(ch, False, False, 4)
        infos = L("", "txt"); corps.pack_start(infos, False, False, 0)

        def maj():
            x = lire()
            if not x: return False
            etat_l.set_text("⏸ en pause" if x.get("pause_depuis") else "● en cours")
            ch.set_text(chrono(x) + ("  restant" if x.get("duree") else ""))
            import notes_cyber as NC
            infos.set_text(f"Cible   {x['cible']} · {x['ip'] or 'sans IP'}\nVPN     {('connecté · ' + NC.ip_vpn()) if NC.ip_vpn() else 'coupé'}\n"
                           f"Scans   {len(loot_depuis(x))}\nFlags   {x.get('flags', 0)}")
            return True
        maj(); GLib.timeout_add(1000, maj)

        def flag():
            x = lire(); x["flags"] = x.get("flags", 0) + 1; ecrire(x); maj(); sh("notify-send", "🚩 Flag noté", f"{x['flags']} flag(s) pour {x['cible']}")

        def pause():
            x = lire()
            if x.get("pause_depuis"): x["pauses"] = x.get("pauses", 0) + time.time() - x.pop("pause_depuis")
            else: x["pause_depuis"] = time.time()
            ecrire(x); maj()

        def note():
            x = lire()
            if x.get("note"): sh("python3", os.path.join(ICI, "Notes.py"), x["note"])
            Gtk.main_quit()

        def terms():
            x = lire()
            if x.get("ws"): hypr(f"hl.dsp.focus({{ workspace = '{x['ws']}' }})")
            Gtk.main_quit()

        def fin():
            bilan = terminer(); vider(corps); debrief(bilan)
        g = Gtk.Grid(); g.set_column_spacing(6); g.set_row_spacing(6); g.set_column_homogeneous(True)
        for i, (t, f) in enumerate((("🚩 Flag trouvé", flag), ("⏸ Pause / reprendre", pause), ("📝 Note", note), ("🖥 Terminaux", terms))):
            g.attach(B(t, f), i % 2, i // 2, 1, 1)
        g.attach(B("■  Fin de mission", fin, "fin"), 0, 2, 2, 1); corps.pack_start(g, False, False, 8)

    def vider(b):
        for c in b.get_children(): b.remove(c)

    def debrief(x):                                         # ── 3 · débriefing
        etat_l.set_text("■ terminée"); pied.set_text("Échap = fermer")
        corps.pack_start(L(f"✅ Mission {x['cible']}", "titre"), False, False, 4)
        r = Gtk.Box(spacing=10, homogeneous=True)
        for v, t in ((mmss(x["duree_reelle"]), "durée"), (str(x.get("flags", 0)), "flags"), (str(len(x["scans"])), "scans")):
            c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); c.pack_start(L(v, "gros", x=0.5), False, False, 0); c.pack_start(L(t, "lab", x=0.5), False, False, 0); r.pack_start(c, True, True, 0)
        corps.pack_start(r, False, False, 6)
        corps.pack_start(L("Résultats rangés dans ~/Pentest/loot", "lab"), False, False, 0)
        corps.pack_start(L("\n".join("▸ " + s for s in x["scans"][-8:]) or "aucun scan pendant la mission", "txt"), False, False, 0)
        corps.pack_start(L("Ce qui a été rangé", "lab"), False, False, 4)
        corps.pack_start(L("\n".join("▸ " + s for s in x["range"]) or "rien à ranger", "txt"), False, False, 0)
        bb = Gtk.Box(spacing=6, homogeneous=True)

        def cartes():
            try:
                import notes_cyber as NC
                n = NC.envoyer_cartes(NC.cartes_de_note(open(x["note"], encoding="utf-8").read()))
                sh("notify-send", "🃏 Cartes envoyées", f"{n} carte(s) dans tes Révisions" if isinstance(n, int) else "dans tes Révisions")
            except Exception as er: sh("notify-send", "🃏 Pas de cartes", str(er))
        if x.get("note"): bb.pack_start(B("📝 Ouvrir la note", lambda: (sh("python3", os.path.join(ICI, "Notes.py"), x["note"]), Gtk.main_quit())), True, True, 0)
        if x.get("note"): bb.pack_start(B("🃏 Créer des cartes", cartes), True, True, 0)
        bb.pack_start(B("✓ Fermer", Gtk.main_quit, "fin"), True, True, 0); corps.pack_start(bb, False, False, 8)
        corps.show_all()

    w.connect("destroy", Gtk.main_quit); w.show_all(); Gtk.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "statut": statut()
    else: fenetre()
