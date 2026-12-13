#!/usr/bin/env python3
"""🔋 Batteries du ThinkPad : les deux batteries (BAT0 interne, BAT1 amovible) avec pourcentage, état, usure, cycles, puissance et temps restant.
   Batteries.py            → ouvre la fenêtre (Échap = fermer ; se met à jour toute seule)
   Batteries.py court      → « 54 % · 80 % » (pour les menus)
   Batteries.py resume     → « Batteries 54 % + 80 % · sur batterie, environ 3 h 40 » (pour Ma journée ; « ⚠️ » sous 20 % sur batterie)
   Batteries.py texte      → tout le détail (terminal)       Batteries.py mesurer → mémorise la santé du jour (1 mesure par jour)
   Batteries.py journal    → (minuteur, chaque minute) sur batterie seulement : note les watts et les 3 programmes les plus gourmands
   13/12 : partie « Qui consomme ? » (processeur par programme, ≈ watts sur batterie), « Dernière fois sur batterie » et verdict batterie / usage.
   Tout est lu dans /sys/class/power_supply/ (rien n'est installé, rien n'est envoyé). Une valeur que le système ne donne pas n'est pas affichée."""
import os, sys, json, glob, subprocess, datetime as dt

SYS = "/sys/class/power_supply"
HIST = os.path.expanduser("~/.local/share/batteries/historique.json")
NOMS = {"BAT0": "Interne (BAT0)", "BAT1": "Amovible (BAT1)"}
ETATS = {"discharging": "se vide", "charging": "en charge", "full": "pleine", "not charging": "charge en pause", "unknown": "état inconnu", "idle": "au repos"}
SEUIL_BAS = 20


def lire(chemin):
    try: return open(chemin).read().strip()
    except OSError: return ""


def nombre(chemin):
    t = lire(chemin)
    try: return float(t)
    except ValueError: return None


def une_batterie(rep):
    """dict d'une batterie depuis son dossier sysfs (None si ce n'est pas une batterie lisible)"""
    if lire(os.path.join(rep, "type")) != "Battery": return None
    n = lambda k: nombre(os.path.join(rep, k))
    nom = os.path.basename(rep)
    v = n("voltage_now") or n("voltage_min_design")                       # µV
    def wh(energie, charge):
        e = n(energie)
        if e is not None: return e / 1e6                                  # µWh → Wh
        c = n(charge)
        return c * v / 1e12 if (c is not None and v) else None            # µAh × µV → Wh
    now, full, design = wh("energy_now", "charge_now"), wh("energy_full", "charge_full"), wh("energy_full_design", "charge_full_design")
    p = n("power_now")
    watts = p / 1e6 if p is not None else ((n("current_now") * v / 1e12) if (n("current_now") is not None and v) else None)
    pct = n("capacity")
    if pct is None and now is not None and full: pct = 100 * now / full
    cyc = n("cycle_count")
    return {"nom": nom, "etiquette": NOMS.get(nom, nom), "pct": pct, "etat": lire(os.path.join(rep, "status")).lower(),
            "now": now, "full": full, "design": design, "watts": watts if watts is None else abs(watts),
            "usure": (100 * full / design) if (full and design) else None,
            "cycles": int(cyc) if cyc and cyc > 0 else None,
            "seuil_bas": n("charge_control_start_threshold"), "seuil_haut": n("charge_control_end_threshold")}


def secteur(racine=None):
    for f in glob.glob(os.path.join(racine or SYS, "A*", "online")) + glob.glob(os.path.join(racine or SYS, "ucsi-source-psy-*", "online")):
        if lire(f) == "1": return True
    return False


def lire_tout(racine=None):
    """{'bats': [...], 'secteur': bool, 'pct': total %, 'watts': W, 'heures': temps restant (h) ou None, 'mode': 'batterie'|'charge'|'secteur'}"""
    racine = racine or SYS
    bats = [b for b in (une_batterie(r) for r in sorted(glob.glob(os.path.join(racine, "BAT*")))) if b]
    sec = secteur(racine)
    now = sum(b["now"] for b in bats if b["now"] is not None); full = sum(b["full"] for b in bats if b["full"])
    watts = sum(b["watts"] for b in bats if b["watts"])
    dech = any(b["etat"] == "discharging" for b in bats); char = any(b["etat"] == "charging" for b in bats)
    pct = (100 * now / full) if full else (sum(b["pct"] for b in bats if b["pct"] is not None) / len(bats) if bats else None)
    heures = None
    if watts and watts > 0.5:
        if dech and not char: heures = now / watts
        elif char: heures = (full - now) / watts
    mode = "charge" if char else ("batterie" if dech and not sec else ("secteur" if sec else "batterie"))
    if dech and not char: mode = "batterie"
    return {"bats": bats, "secteur": sec, "pct": pct, "watts": watts, "heures": heures, "mode": mode}


def duree(h):
    if h is None: return ""
    m = int(round(h * 60)); return "%d h %02d" % (m // 60, m % 60) if m >= 60 else "%d min" % m


def court(d=None):
    d = d or lire_tout()
    return " · ".join("%d %%" % round(b["pct"]) for b in d["bats"] if b["pct"] is not None)


def etat_phrase(d):
    if d["mode"] == "charge": return "⚡ en charge" + (", environ %s avant d'être pleines" % duree(d["heures"]) if d["heures"] else "")
    if d["mode"] == "secteur": return "🔌 sur secteur"
    return "🔋 sur batterie" + (", environ %s" % duree(d["heures"]) if d["heures"] else "")


def resume(d=None):
    """une ligne pour Ma journée ; '' s'il n'y a aucune batterie"""
    d = d or lire_tout()
    if not d["bats"]: return ""
    alerte = d["mode"] == "batterie" and d["pct"] is not None and d["pct"] < SEUIL_BAS
    return ("⚠️ " if alerte else "🔋 ") + "Batteries " + " + ".join("%d %%" % round(b["pct"]) for b in d["bats"] if b["pct"] is not None) + " · " + etat_phrase(d).split(" ", 1)[1]


def lignes_detail(b):
    """les lignes d'une carte : seules les valeurs que le système donne"""
    l = []
    if b["etat"]: l.append("État : " + ETATS.get(b["etat"], b["etat"]))
    if b["usure"] is not None: l.append("Santé : %d %% de la capacité d'origine (usure %d %%)" % (round(b["usure"]), 100 - round(b["usure"])))   # « usure » = ce qui est perdu
    if b["cycles"] is not None: l.append("Cycles de charge : %d" % b["cycles"])
    if b["watts"]: l.append("Puissance : %.1f W" % b["watts"])
    if b["seuil_bas"] is not None and b["seuil_haut"] is not None: l.append("Seuils de charge : %d à %d %%" % (b["seuil_bas"], b["seuil_haut"]))
    return l


def texte(d):
    if not d["bats"]: return "Aucune batterie trouvée."
    out = []
    for b in d["bats"]:
        out.append("%s : %s" % (b["etiquette"], ("%d %%" % round(b["pct"])) if b["pct"] is not None else "?")); out += ["   " + x for x in lignes_detail(b)]
    out.append("Au total : %d %% · %s" % (round(d["pct"]), etat_phrase(d)) + (" · %.1f W" % d["watts"] if d["watts"] else ""))
    return "\n".join(out)


# ───────────── historique de la santé (1 mesure par jour) ─────────────
def charger_hist(chemin=None):
    try: h = json.load(open(chemin or HIST, encoding="utf-8")); return h if isinstance(h, dict) else {}
    except (OSError, ValueError): return {}


def mesurer(d, chemin=None, jour=None):
    """mémorise l'usure et les cycles du jour (remplace la mesure du même jour) → l'historique"""
    chemin = chemin or HIST; h = charger_hist(chemin); jour = (jour or dt.date.today()).isoformat()
    h[jour] = {b["nom"]: {"usure": round(b["usure"], 1) if b["usure"] is not None else None, "cycles": b["cycles"]} for b in d["bats"]}
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"; json.dump(h, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, chemin)
    return h


def evolution(d, hist, aujourdhui=None):
    """phrase sur la plus ancienne mesure (≥ 1 jour) : « BAT0 : usure 89 % → 88 % depuis le 20/10 » ; '' s'il n'y a rien à comparer"""
    aujourdhui = (aujourdhui or dt.date.today()).isoformat()
    jours = sorted(j for j in hist if j < aujourdhui)
    if not jours: return ""
    j = jours[0]; bouts = []
    for b in d["bats"]:
        av = (hist[j] or {}).get(b["nom"], {}).get("usure")
        if av is not None and b["usure"] is not None: bouts.append("%s : usure %d %% → %d %%" % (b["nom"], round(av), round(b["usure"])))
    return ("Depuis le %s · " % dt.date.fromisoformat(j).strftime("%d/%m") + " · ".join(bouts)) if bouts else ""


# ── 13/12 : qui consomme ? ──
CONSO = os.path.expanduser("~/.local/share/batteries/conso.jsonl")
NOMS_PROG = {"tauonmb": "Tauon (musique)", "Hyprland": "Hyprland (effets du bureau)", "waybar": "Waybar", "cava": "Cava",
             "zen": "Zen (navigateur)", "firefox": "Firefox", "Isolated Web Co": "Firefox (onglets)", "Isolate": "Firefox (onglets)",
             "claude": "Claude Code", "nordvpnd": "NordVPN", "ollama": "IA locale (Ollama)", "kitty": "Kitty", "pipewire": "Son (PipeWire)",
             "Web Content": "Firefox (onglets)", "bitwarden": "Bitwarden", "python3": "Scripts perso (Python)", "swaync": "Notifications"}


def instant_cpu():
    """{nom du programme: temps processeur cumulé (tics)} pour tous les processus"""
    out = {}
    for d in glob.glob("/proc/[0-9]*/stat"):
        try:
            t = open(d).read(); nom = t[t.index("(") + 1:t.rindex(")")]; f = t[t.rindex(")") + 2:].split()
            out[nom] = out.get(nom, 0) + int(f[11]) + int(f[12])
        except Exception: pass
    return out


def gourmands(avant, apres, secondes, n=6):
    """[(nom lisible, % d'un cœur)] entre deux instantanés, du plus gourmand au moins gourmand"""
    hz = os.sysconf("SC_CLK_TCK"); L = {}
    for k, v in apres.items():
        d = v - avant.get(k, v)
        if d > 0:
            nm = NOMS_PROG.get(k, NOMS_PROG.get(k.split("-")[0], k)); L[nm] = L.get(nm, 0) + 100 * d / hz / max(secondes, 0.1)
    return sorted(L.items(), key=lambda x: -x[1])[:n]


def journal_minute():
    """lancé chaque minute : sur batterie seulement, note watts + % + 3 plus gourmands (mesure sur 3 s)"""
    import time
    d = lire_tout()
    if d["mode"] != "batterie" or not d["watts"]: return
    a = instant_cpu(); time.sleep(3); g = gourmands(a, instant_cpu(), 3, 3)
    os.makedirs(os.path.dirname(CONSO), exist_ok=True)
    with open(CONSO, "a") as f:
        f.write(json.dumps({"t": int(time.time()), "w": round(d["watts"], 2), "pct": round(d["pct"] or 0, 1),
                            "top": [[x, round(y)] for x, y in g]}, ensure_ascii=False) + "\n")
    try:
        L = open(CONSO).read().splitlines()
        if len(L) > 20000: open(CONSO, "w").write("\n".join(L[-15000:]) + "\n")
    except OSError: pass


def derniere_seance():
    """résumé de la dernière période sur batterie (mesures à moins de 5 min d'écart) ou None"""
    try: L = [json.loads(l) for l in open(CONSO) if l.strip()]
    except Exception: return None
    if not L: return None
    s = [L[-1]]
    for x in reversed(L[:-1]):
        if s[0]["t"] - x["t"] > 300: break
        s.insert(0, x)
    moy = sum(x["w"] for x in s) / len(s); cpt = {}
    for x in s:
        for nm, c in x["top"]: cpt[nm] = cpt.get(nm, 0) + c
    top = sorted(cpt.items(), key=lambda x: -x[1])[:3]
    return {"debut": s[0]["t"], "minutes": max(1, (s[-1]["t"] - s[0]["t"]) // 60 + 1), "moy": moy,
            "de": s[0]["pct"], "a": s[-1]["pct"], "top": [(nm, c / len(s)) for nm, c in top]}


def verdict(d):
    us = [b["usure"] for b in d["bats"] if b["usure"]]
    if not us: return ""
    m = min(us)
    if m >= 80: return "✅ Tes batteries vont bien (santé %d %% au plus bas) : si elles se vident vite, c'est ce qui tourne qui consomme, pas les batteries." % round(m)
    if m >= 60: return "🟠 Une batterie s'use (santé %d %%) : elle tient moins longtemps, mais la consommation compte aussi." % round(m)
    return "🔴 Une batterie est très usée (santé %d %%) : c'est sans doute elle le problème." % round(m)


# ───────────── fenêtre ─────────────
def fenetre():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("batteries")
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.94); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .gros { font-size: 20px; font-weight: 800; }
    .pct { font-size: 24px; font-weight: 800; color: #56d6c0; }
    .muted { color: #9a94b8; font-size: 12px; }
    .carte { background-color: alpha(white, 0.06); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    .total { background-color: alpha(white, 0.07); border-radius: 10px; padding: 10px 14px; }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 6px 14px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    progressbar trough { background-color: alpha(white, 0.12); min-height: 12px; border-radius: 6px; }
    progressbar progress { background-color: #56d6c0; min-height: 12px; border-radius: 6px; }
    progressbar.bas progress { background-color: #fab387; }
    """
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(css))
    except Exception: p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    V = Gtk.Orientation.VERTICAL

    def cls(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    win = Gtk.Window(title="Batteries"); win.set_default_size(900, 720)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    corps = Gtk.Box(orientation=V, spacing=14); corps.set_border_width(20)
    tete = Gtk.Box(spacing=10); titre = cls(Gtk.Label(label="🔋  Mes batteries", xalign=0), "gros"); tete.pack_start(titre, True, True, 0)
    etat = cls(Gtk.Label(label="", xalign=0), "muted"); tete.pack_end(etat, False, False, 0); corps.pack_start(tete, False, False, 0)
    cartes = Gtk.Box(spacing=16, homogeneous=True); corps.pack_start(cartes, False, False, 0)
    total = cls(Gtk.Label(label="", xalign=0), "total"); total.set_line_wrap(True); corps.pack_start(total, False, False, 0)
    hist = cls(Gtk.Label(label="", xalign=0), "muted"); hist.set_line_wrap(True); corps.pack_start(hist, False, False, 0)
    verd = cls(Gtk.Label(label="", xalign=0), "total"); verd.set_line_wrap(True); corps.pack_start(verd, False, False, 0)
    corps.pack_start(cls(Gtk.Label(label="⚡  Qui consomme ? (processeur, mesuré toutes les 5 s)", xalign=0), "gros"), False, False, 0)
    conso = Gtk.Box(orientation=V, spacing=4); corps.pack_start(conso, False, False, 0)
    seance = cls(Gtk.Label(label="", xalign=0), "muted"); seance.set_line_wrap(True); corps.pack_start(seance, False, False, 0)
    bas = Gtk.Box(spacing=8); corps.pack_start(bas, False, False, 0)
    info = cls(Gtk.Label(label="", xalign=0), "muted"); info.set_line_wrap(True); corps.pack_start(info, False, False, 0)
    win.add(corps)

    etat_cpu = {}

    def dessiner(*_):
        d = lire_tout()
        for c in cartes.get_children(): cartes.remove(c)
        if not d["bats"]: etat.set_text("Aucune batterie trouvée"); total.set_text(""); return True
        etat.set_text("%s · %.1f W consommés" % (etat_phrase(d), d["watts"]) if d["watts"] else etat_phrase(d))
        for b in d["bats"]:
            c = cls(Gtk.Box(orientation=V, spacing=8), "carte"); c.set_border_width(14)
            r = Gtk.Box(); r.pack_start(Gtk.Label(label=b["etiquette"], xalign=0), True, True, 0)
            r.pack_end(cls(Gtk.Label(label=("%d %%" % round(b["pct"])) if b["pct"] is not None else "?"), "pct"), False, False, 0); c.pack_start(r, False, False, 0)
            barre = Gtk.ProgressBar(); barre.set_fraction((b["pct"] or 0) / 100.0)
            if b["pct"] is not None and b["pct"] < SEUIL_BAS and d["mode"] == "batterie": barre.get_style_context().add_class("bas")
            c.pack_start(barre, False, False, 0)
            for l in lignes_detail(b): c.pack_start(Gtk.Label(label=l, xalign=0), False, False, 0)
            cartes.pack_start(c, True, True, 0)
        total.set_text("Au total · %d %% · %s" % (round(d["pct"]), etat_phrase(d)))
        hist.set_text(evolution(d, charger_hist())); verd.set_text(verdict(d))
        import time as _t
        maintenant = (_t.monotonic(), instant_cpu()); avant = etat_cpu.get("a"); etat_cpu["a"] = maintenant
        for c in conso.get_children(): conso.remove(c)
        if avant:
            g = gourmands(avant[1], maintenant[1], maintenant[0] - avant[0]); tot = sum(x for _n, x in g) or 1
            for nm, pc in g:
                r = Gtk.Box(spacing=10); l = Gtk.Label(label=nm, xalign=0); l.set_size_request(260, -1); r.pack_start(l, False, False, 0)
                br = Gtk.ProgressBar(); br.set_fraction(min(1, pc / 100)); br.set_valign(Gtk.Align.CENTER)
                if pc >= 40: br.get_style_context().add_class("bas")
                r.pack_start(br, True, True, 0)
                txt = "%d %% d'un cœur" % round(pc)
                if d["mode"] == "batterie" and d["watts"]: txt += " · ≈ %.1f W" % (max(0, d["watts"] - 4) * pc / tot)
                r.pack_start(cls(Gtk.Label(label=txt), "muted"), False, False, 0); conso.pack_start(r, False, False, 0)
        else: conso.pack_start(cls(Gtk.Label(label="mesure en cours… (5 s)", xalign=0), "muted"), False, False, 0)
        conso.show_all()
        se = derniere_seance()
        if se:
            ent = sum(b["full"] for b in d["bats"] if b["full"])
            seance.set_text("🔋 Dernière fois sur batterie (%s, %d min) : %.0f → %.0f %% · moyenne %.1f W · à ce rythme, batteries pleines ≈ %s · plus gourmands : %s" % (
                dt.datetime.fromtimestamp(se["debut"]).strftime("%d/%m %H:%M"), se["minutes"], se["de"], se["a"], se["moy"],
                duree(ent / se["moy"]) if se["moy"] > 0.5 and ent else "?", ", ".join("%s %d %%" % (n, c) for n, c in se["top"])))
        else: seance.set_text("🔋 Pas encore de mesure sur batterie : débranche le chargeur, la consommation sera notée chaque minute.")
        cartes.show_all(); return True

    def memoriser(*_):
        mesurer(lire_tout()); info.set_text("📈 Santé du jour mémorisée (une mesure par jour). Elle sera comparée aux prochaines."); dessiner()

    b1 = Gtk.Button(label="🔄  Actualiser"); b1.connect("clicked", dessiner); bas.pack_start(b1, False, False, 0)
    b2 = Gtk.Button(label="📈  Mémoriser la santé du jour"); b2.connect("clicked", memoriser); bas.pack_start(b2, False, False, 0)
    info.set_text("L'usure = capacité pleine actuelle ÷ capacité d'origine. Une valeur que le système ne donne pas n'est pas affichée.   Échap = fermer")
    dessiner(); GLib.timeout_add_seconds(5, dessiner); win.show_all(); Gtk.main()


def deja_ouvert():
    """vrai si une AUTRE fenêtre de cet outil tourne déjà (sans compter ce processus ni le shell qui l'a lancé)"""
    moi = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-f", r"python3?\s.*Batteries\.py(\s|$)"], capture_output=True, text=True)
    return any(int(p) not in moi for p in r.stdout.split())


def main(argv):
    a = argv[1] if len(argv) > 1 else ""
    if a == "court": print(court(lire_tout())); return 0
    if a == "resume": print(resume(lire_tout())); return 0
    if a == "texte": print(texte(lire_tout())); return 0
    if a == "mesurer": mesurer(lire_tout()); print("Santé du jour mémorisée"); return 0
    if a == "journal": journal_minute(); return 0
    if a in ("-h", "--help"): print(__doc__); return 0
    if deja_ouvert(): return 0
    fenetre(); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
