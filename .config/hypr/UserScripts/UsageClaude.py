#!/usr/bin/env python3
"""✳ Consommation Claude : où tu en es de ta session et de ta semaine, et ce qui consomme le plus.
   UsageClaude.py fenetre → ouvre la fenêtre (clic sur la pastille ✳ de la Waybar, ou Super+Z → Barres)
   UsageClaude.py menu    → menu rofi (clic droit) : aide, ouvrir, actualiser, page d'utilisation
   UsageClaude.py waybar  → texte JSON de la pastille (pourcentage de la session) + info-bulle au survol
   UsageClaude.py actualiser → redemande les chiffres tout de suite
   UsageClaude.py etat    → résumé dans le terminal
D'où viennent les chiffres : la même requête que la commande /usage de Claude Code, avec la connexion de Claude Code
(~/.claude/.credentials.json). Rien d'autre n'est envoyé nulle part. Les tokens par jour et par modèle sont comptés
dans les journaux locaux de Claude Code (~/.claude/projects). La répartition par agent est lue dans
~/.local/share/claude-usage/agents.json quand des agents y écrivent (rien tant qu'il n'y en a pas)."""
import os, sys, re, json, time, glob, fcntl, subprocess, traceback, datetime as dt, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CREDS = os.path.expanduser("~/.claude/.credentials.json")
PROJETS = os.path.expanduser("~/.claude/projects")
CACHE_DIR = os.path.expanduser("~/.cache/claude-usage")
CACHE = os.path.join(CACHE_DIR, "usage.json")
LOCAL = os.path.join(CACHE_DIR, "local.json")
AGENTS = os.path.expanduser("~/.local/share/claude-usage/agents.json")      # {"AAAA-MM-JJ": {"agent": tokens}}
ICONE = os.path.join(HERE, "icones", "claude-code.svg")   # le png du même nom sert à la Waybar
URL = "https://api.anthropic.com/api/oauth/usage"
FRAICHEUR = 120                                                                # secondes avant de redemander
AIDE = "❓  Comment ça marche ?"
EXPLICATION = [
    "✳ La pastille de la Waybar montre le pourcentage de ta session Claude en cours. Survol : session, semaine, heure de remise à zéro.",
    "📊 Un clic ouvre la fenêtre : limites (session et semaine), utilisation par produit, crédits, puis le bouton Détailler (agents, jours, modèles).",
    "🌐 Les pourcentages viennent de ton compte, avec la connexion de Claude Code sur ce PC (la même demande que /usage). Rien d'autre n'est envoyé.",
    "🔑 Si la pastille affiche « — » : Claude Code doit être connecté sur ce PC (une seule fois), et sa connexion se renouvelle quand tu l'ouvres.",
    "🔢 Les tokens par jour et par modèle sont comptés dans les journaux locaux de Claude Code : presque vides tant que tu ne l'utilises pas.",
    "🤖 « Par agent » se remplira quand les agents écriront leur consommation dans ~/.local/share/claude-usage/agents.json.",
    "🎨 Barre verte jusqu'à 80 %, jaune de 80 à 99 %, rouge à 100 %.",
]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
J3 = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
PRODUITS = [("Cowork", "seven_day_cowork"), ("Claude Code et applis", "seven_day_oauth_apps"),
            ("Opus (limite hebdo)", "seven_day_opus"), ("Sonnet (limite hebdo)", "seven_day_sonnet")]
_VERROUS = []


def verrou(nom):
    f = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), nom + ".lock"), "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return False
    _VERROUS.append(f); return True


def journal_erreur(nom):
    d = os.path.expanduser("~/.cache"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, nom + "-erreur.log")
    with open(p, "w", encoding="utf8") as f: f.write(traceback.format_exc())
    subprocess.Popen(["notify-send", "-a", nom, "⚠️ " + nom + " : erreur", "Détail dans " + p])


# ───────────── les chiffres du compte ─────────────
def lire_creds():
    try:
        with open(CREDS, encoding="utf8") as f: return json.load(f).get("claudeAiOauth") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def appeler():
    """Retourne (données, plan, erreur). Erreur : 'pas-connecte', 'expire', 'refuse', 'reseau'."""
    o = lire_creds()
    if not o.get("accessToken"): return None, "", "pas-connecte"
    exp = o.get("expiresAt")
    if isinstance(exp, (int, float)) and exp / 1000 < time.time(): return None, o.get("subscriptionType") or "", "expire"
    req = urllib.request.Request(URL, headers={"Authorization": "Bearer " + o["accessToken"], "anthropic-beta": "oauth-2025-04-20",
                                               "Accept": "application/json", "User-Agent": "claude-usage-waybar"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r: data = json.load(r)
    except urllib.error.HTTPError as e:
        return None, o.get("subscriptionType") or "", "refuse" if e.code in (401, 403) else "reseau"
    except Exception:
        return None, o.get("subscriptionType") or "", "reseau"
    return (data if isinstance(data, dict) else None), o.get("subscriptionType") or "", None


def lire_cache():
    try:
        with open(CACHE, encoding="utf8") as f: c = json.load(f)
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def donnees(force=False):
    """{'d': données ou None, 'plan': str, 't': instant des données, 'err': None ou code}"""
    c = lire_cache()
    if not force and c.get("d") and time.time() - c.get("t", 0) < FRAICHEUR:
        return {"d": c["d"], "plan": c.get("plan", ""), "t": c["t"], "err": None}
    d, plan, err = appeler()
    if d is not None:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(CACHE + ".t", "w", encoding="utf8") as f: json.dump({"d": d, "plan": plan, "t": time.time()}, f)
        os.replace(CACHE + ".t", CACHE)
        return {"d": d, "plan": plan, "t": time.time(), "err": None}
    return {"d": c.get("d"), "plan": plan or c.get("plan", ""), "t": c.get("t", 0), "err": err}


def pct(periode):
    try: return float((periode or {}).get("utilization"))
    except (TypeError, ValueError): return None


def en_pct(p): return "—" if p is None else f"{int(round(p))} %"


def heure_reset(periode):
    try:
        s = (periode or {}).get("resets_at")
        if not s: return ""
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone()
        if d.date() == dt.date.today(): return f"à {d:%H:%M}"
        return f"le {JOURS[d.weekday()]} à {d:%H:%M}"
    except Exception:
        return ""


def barre_txt(p, n=10):
    f = 0 if p is None else max(0, min(n, int(round(p / 100 * n))))
    return "▰" * f + "▱" * (n - f)


def niveau(p):
    if p is None: return "off"
    return "crit" if p >= 100 else "warn" if p >= 80 else "ok"


def plan_txt(plan):
    return {"pro": "Pro", "max": "Max", "team": "Team", "enterprise": "Enterprise", "free": "Gratuit"}.get(str(plan).lower(), str(plan).capitalize() if plan else "")


def age_txt(t):
    if not t: return "jamais"
    m = int((time.time() - t) / 60)
    return "à l'instant" if m < 1 else f"il y a {m} min" if m < 60 else f"il y a {m // 60} h"


MESSAGES = {"pas-connecte": "Claude Code n'est pas connecté sur ce PC (voir ❓ dans le menu).",
            "expire": "La connexion de Claude Code a expiré : ouvre Claude Code une fois pour la renouveler.",
            "refuse": "Anthropic a refusé la demande : reconnecte Claude Code.",
            "reseau": "Pas de réponse d'Anthropic pour l'instant (réseau)."}


# ───────────── les chiffres locaux (tokens) ─────────────
def nom_modele(m):
    r = re.match(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?$", m or "")
    if r: return f"{r.group(1).capitalize()} {r.group(2)}" + (f".{r.group(3)}" if r.group(3) else "")
    return m or "inconnu"


def lire_fichier_jsonl(p):
    """{date: {modèle: tokens}} pour un fichier de journal de Claude Code (messages dédoublonnés)."""
    res, vus = {}, set()
    try:
        with open(p, encoding="utf8", errors="replace") as f:
            for ligne in f:
                if '"usage"' not in ligne: continue
                try: o = json.loads(ligne)
                except ValueError: continue
                msg = o.get("message") if isinstance(o, dict) else None
                if not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict): continue
                cle = (msg.get("id"), o.get("requestId"))
                if cle[0] and cle in vus: continue
                vus.add(cle)
                u = msg["usage"]
                n = sum(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                try: d = dt.datetime.fromisoformat(str(o.get("timestamp")).replace("Z", "+00:00")).astimezone().date().isoformat()
                except ValueError: continue
                m = msg.get("model") or "inconnu"
                if m.startswith("<"): continue
                res.setdefault(d, {}); res[d][m] = res[d].get(m, 0) + n
    except OSError:
        pass
    return res


def tokens_locaux():
    """(par_jour {date: total}, par_modèle {nom: total}) sur les 7 derniers jours."""
    try:
        with open(LOCAL, encoding="utf8") as f: cache = json.load(f)
    except (OSError, ValueError): cache = {}
    neuf, limite = {}, time.time() - 8 * 86400
    for p in glob.glob(os.path.join(PROJETS, "**", "*.jsonl"), recursive=True):
        try: st = os.stat(p)
        except OSError: continue
        if st.st_mtime < limite: continue
        e = cache.get(p)
        if not (e and e.get("m") == st.st_mtime and e.get("s") == st.st_size): e = {"m": st.st_mtime, "s": st.st_size, "j": lire_fichier_jsonl(p)}
        neuf[p] = e
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(LOCAL + ".t", "w", encoding="utf8") as f: json.dump(neuf, f)
        os.replace(LOCAL + ".t", LOCAL)
    except OSError:
        pass
    debut = (dt.date.today() - dt.timedelta(days=6)).isoformat()
    jour, modele = {}, {}
    for e in neuf.values():
        for d, ms in e["j"].items():
            if d < debut: continue
            for m, n in ms.items():
                jour[d] = jour.get(d, 0) + n; k = nom_modele(m); modele[k] = modele.get(k, 0) + n
    return jour, modele


def tokens_agents():
    """{agent: tokens} sur les 7 derniers jours, lu dans le fichier que les agents rempliront."""
    try:
        with open(AGENTS, encoding="utf8") as f: j = json.load(f)
    except (OSError, ValueError): return {}
    debut = (dt.date.today() - dt.timedelta(days=6)).isoformat(); res = {}
    for d, ags in (j.items() if isinstance(j, dict) else []):
        if d < debut or not isinstance(ags, dict): continue
        for a, n in ags.items():
            try: res[a] = res.get(a, 0) + int(n)
            except (TypeError, ValueError): pass
    return res


def fmt_tok(n):
    if n >= 1e6: return f"{n / 1e6:.1f} M".replace(".", ",")
    if n >= 1e3: return f"{n / 1e3:.0f} K"
    return str(int(n))


# ───────────── Waybar ─────────────
def signaler(): subprocess.run(["pkill", "-RTMIN+17", "-x", "waybar"], stderr=subprocess.DEVNULL)


def waybar():
    u = donnees(); d = u["d"]
    if not d:
        msg = MESSAGES.get(u["err"], "Pas encore de données.")
        print(json.dumps({"text": "", "tooltip": "Consommation Claude\n" + msg + "\n\nClic : fenêtre · clic droit : menu", "class": "off"}, ensure_ascii=False)); return
    s, w = d.get("five_hour"), d.get("seven_day"); ps, pw = pct(s), pct(w)
    haut = max([x for x in (ps, pw) if x is not None] or [None]) if (ps is not None or pw is not None) else None
    tip = "Consommation Claude" + (f" · forfait {plan_txt(u['plan'])}" if u["plan"] else "")
    tip += f"\nSession   {barre_txt(ps)}  {en_pct(ps)}  {heure_reset(s)}"
    tip += f"\nSemaine   {barre_txt(pw)}  {en_pct(pw)}  {heure_reset(w)}"
    ag = sorted(tokens_agents().items(), key=lambda kv: -kv[1])
    if ag: tip += f"\nPlus gourmand : {ag[0][0]} ({fmt_tok(ag[0][1])} tokens)"
    if u["err"]: tip += f"\n⚠ Données {age_txt(u['t'])} : " + MESSAGES.get(u["err"], "")
    tip += "\n\nClic : fenêtre · clic droit : menu"
    print(json.dumps({"text": en_pct(ps), "tooltip": tip, "class": niveau(haut) + (" vieux" if u["err"] else "")}, ensure_ascii=False))


# ───────────── rofi ─────────────
def theme():
    try:
        p = subprocess.run(["bash", os.path.join(HERE, "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
        return ["-theme", p] if p and os.path.isfile(p) else []
    except Exception:
        return []


def rofi(prompt, lignes, lines=8):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, *theme(), "-no-custom", "-theme-str", f"listview {{ lines: {lines}; }} element-icon {{ enabled: false; }}"]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return None if r.returncode else r.stdout.rstrip("\n")


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Claude", t, c])


def menu():
    lignes = ["📊  Ouvrir la fenêtre", "🔄  Actualiser maintenant", "🌐  Ouvrir ma page d'utilisation (claude.ai)"]
    while True:
        c = rofi("✳ Consommation Claude", lignes, lines=len(lignes))
        if c is None: return
        if c == AIDE: rofi("❓ Comment ça marche ?", EXPLICATION, lines=len(EXPLICATION))
        elif c.startswith("📊"): subprocess.Popen([sys.executable, os.path.abspath(__file__), "fenetre"], start_new_session=True); return
        elif c.startswith("🔄"): actualiser(); return
        elif c.startswith("🌐"): subprocess.Popen(["xdg-open", "https://claude.ai/settings/usage"], start_new_session=True); return


def actualiser():
    u = donnees(force=True); signaler()
    if u["d"] and not u["err"]:
        notif("✳ Chiffres actualisés", f"Session {en_pct(pct(u['d'].get('five_hour')))} · semaine {en_pct(pct(u['d'].get('seven_day')))}")
    else:
        notif("✳ Pas de chiffres", MESSAGES.get(u["err"], "Pas de données."))


# ───────────── la fenêtre ─────────────
CSS = b"""
window { background-color: transparent; }
.fond { background-color: rgba(30, 27, 38, 0.97); border: 2px solid #8a5a44; border-radius: 12px; }
label.titre { color: #f2d9cc; font-size: 20px; font-weight: bold; }
label.plan { color: #b8b3c9; font-size: 12px; }
label.section { color: #b8b3c9; font-size: 12px; font-weight: bold; letter-spacing: 2px; }
label.ligne { color: #e8e6f0; font-size: 14px; }
label.gras { color: #e8e6f0; font-size: 16px; font-weight: bold; }
label.val { color: #b8b3c9; font-size: 13px; }
label.reset { color: #b8b3c9; font-size: 13px; }
label.etat { color: #cfd6ee; font-size: 14px; }
label.ok { color: #a6e3a1; font-weight: bold; } label.warn { color: #f9e2af; font-weight: bold; } label.crit { color: #f38ba8; font-weight: bold; }
label.top { color: #f9e2af; font-size: 18px; font-weight: bold; }
progressbar trough { min-height: 12px; border-radius: 6px; background-color: alpha(white, 0.12); }
progressbar progress { min-height: 12px; border-radius: 6px; background-color: #89b4fa; background-image: none; }
progressbar.ok progress { background-color: #a6e3a1; } progressbar.warn progress { background-color: #f9e2af; } progressbar.crit progress { background-color: #f38ba8; }
progressbar.agent progress { background-color: #fab387; } progressbar.jour progress { background-color: #89b4fa; } progressbar.modele progress { background-color: #cba6f7; }
button { background-image: none; background-color: alpha(white, 0.08); color: #e8e6f0; border: 1px solid alpha(#d97757, 0.55);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 8px 18px; min-height: 34px; }
button:hover { background-color: alpha(#d97757, 0.3); }
button.detail { background-color: #d97757; color: #15131c; font-weight: bold; }
.carte { background-color: alpha(white, 0.05); border-radius: 10px; }
.fond { padding: 6px; }
"""


# 01/12 : habillage Super+Z (cartes, jauges arrondies, puces fines) par-dessus l'ancien style
STYLE_SICA = b"""
.fond { background-color: transparent; border: none; border-radius: 0; padding: 0; }
label.section { color: #8d92a3; font-size: 10.5px; letter-spacing: 1px; font-family: "JetBrains Mono", monospace; }
label.reset { color: #8d92a3; font-size: 11.5px; }
label.ligne { font-size: 13px; }
label.grandpct { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 24px; color: #ecedf2; }
label.grandpct.ok { color: #a6e3a1; } label.grandpct.warn { color: #f9e2af; } label.grandpct.crit { color: #f38ba8; }
progressbar trough { min-height: 10px; border-radius: 999px; background-color: alpha(white, 0.10); }
progressbar progress { min-height: 10px; border-radius: 999px; }
progressbar.rythme progress { background-color: #89b4fa; }
progressbar.jour7 trough, progressbar.jour7 progress, progressbar.aujourdhui trough, progressbar.aujourdhui progress { min-height: 8px; }
progressbar.jour7 progress { background-color: #d97757; } progressbar.aujourdhui progress { background-color: #f9e2af; }
label.puce { border: 1px solid #2b2e38; border-radius: 999px; padding: 1px 9px; font-size: 11px; color: #8d92a3; }
button { border-radius: 10px; border-color: #2b2e38; background-color: alpha(#1a1c23, 0.85); padding: 6px 14px; min-height: 0; }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.16); }
button.detail { background-color: alpha(#c678dd, 0.30); color: #ecedf2; border-color: #c678dd; }
.carte { border: 1px solid #2b2e38; background-color: alpha(#1a1c23, 0.80); border-radius: 12px; }
scrolledwindow, viewport { background-color: transparent; }
"""


def position_sous_pastille(largeur=580, haut_barre=44):
    """Coordonnées (x, y) pour placer la fenêtre juste sous la pastille cliquée (là où est la souris)."""
    try:
        c = json.loads(subprocess.run(["hyprctl", "cursorpos", "-j"], capture_output=True, text=True, timeout=2).stdout)
        mons = json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=2).stdout)
        # 01/12 : toujours sous l'icône ✳ — si la souris est dans la barre (clic sur l'icône), on retient sa position ;
        # sinon (ouverture depuis Super+Z, un raccourci…), on reprend la dernière position connue de l'icône
        memo = os.path.expanduser("~/.cache/claude-usage-x")
        if c["y"] <= haut_barre:
            try: open(memo, "w").write(str(c["x"]))
            except OSError: pass
        else:
            try: c["x"] = int(open(memo).read())
            except Exception: pass
        cx = c["x"]; m = next((m for m in mons if m["x"] <= cx < m["x"] + m["width"] / (m.get("scale") or 1)), mons[0])
        mw = m["width"] / (m.get("scale") or 1)
        x = max(m["x"] + 8, min(cx - largeur / 2, m["x"] + mw - largeur - 8))
        return int(x), int(m["y"] + haut_barre)
    except Exception:
        return None


def fenetre():
    pidf = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "claude-usage.pid")
    if not verrou("claude-usage"):                      # déjà ouverte : un second clic sur la pastille la ferme
        try: os.kill(int(open(pidf).read().strip()), 15)
        except Exception: pass
        return
    with open(pidf, "w") as f: f.write(str(os.getpid()))
    pos = position_sous_pastille()
    import gi, deroulant
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    try:
        gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell; LS = True
    except Exception:
        LS = False
    try: import CouleurCava; css = CouleurCava.teinter(CSS); sty = CouleurCava.teinter(STYLE_SICA)
    except Exception: css = CSS; sty = STYLE_SICA
    import StyleSica as SS                                  # 01/12 : habillage de Super+Z (maquette validée)
    css = css + SS.css().encode() + sty
    GLib.set_prgname("claude-usage")
    w = Gtk.Window(title="✳ Consommation Claude"); w.set_default_size(580, 10); w.set_resizable(False)
    if LS:      # vrai menu déroulant : posé sur la barre, sous la pastille, sans se faire déplacer ni fermer par le focus
        GtkLayerShell.init_for_window(w); GtkLayerShell.set_namespace(w, "claude-usage")
        GtkLayerShell.set_layer(w, GtkLayerShell.Layer.OVERLAY)
        for e, m in ((GtkLayerShell.Edge.TOP, deroulant.HAUT_MENU), (GtkLayerShell.Edge.LEFT, max(0, (pos[0] if pos else 8) - deroulant.OREILLE))):   # même écart que les autres menus
            GtkLayerShell.set_anchor(w, e, True); GtkLayerShell.set_margin(w, e, m)
        try: GtkLayerShell.set_keyboard_mode(w, GtkLayerShell.KeyboardMode.ON_DEMAND)
        except Exception: pass
    else: w.set_decorated(False)
    vis = w.get_screen().get_rgba_visual()
    if vis: w.set_visual(vis)
    w.set_app_paintable(True)
    if LS: deroulant.souder(w)          # menu soudé à la barre (02/12)
    p = Gtk.CssProvider(); p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    etat = {"vue": "principal", "pret": False, "arme": False, "dedans": False}

    def cls(x, *c):
        for k in c: x.get_style_context().add_class(k)
        return x

    def lab(t, *c, xalign=0): return cls(Gtk.Label(label=t, xalign=xalign), *c)

    def barre(frac, *c):
        b = cls(Gtk.ProgressBar(), *c); b.set_fraction(max(0.0, min(1.0, frac))); return b

    racine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); w.add(racine); SS.peindre(racine)
    tete, statut, zb = SS.entete("✳ CLAUDE"); racine.pack_start(tete, False, False, 0)
    b_maj = SS.bouton("🔄", "Actualiser"); b_maj.connect("clicked", lambda *_: (donnees(force=True), signaler(), construire()))
    b_x = SS.bouton("✕", "Fermer (ou Échap, ou re-clic sur l'icône)"); b_x.connect("clicked", lambda *_: Gtk.main_quit())
    zb.pack_start(b_maj, False, False, 0); zb.pack_start(b_x, False, False, 0)
    fil = SS.fil("CLAUDE › CONSOMMATION", "CLAUDE"); fil.set_margin_start(16); fil.set_margin_end(16); fil.set_margin_top(10)
    racine.pack_start(fil, False, False, 0)
    fond = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14), "fond"); fond.set_border_width(10); racine.pack_start(fond, True, True, 0)
    racine.pack_end(SS.pied("clic sur ✳ = ouvrir / fermer · Échap = fermer"), False, False, 0)
    corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
    defil = Gtk.ScrolledWindow(); defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    defil.set_propagate_natural_height(True); defil.set_max_content_height(900); corps.set_margin_start(6); corps.set_margin_end(22); corps.set_margin_top(4); corps.set_margin_bottom(10); defil.add(corps); fond.pack_start(defil, True, True, 0)

    def section(titre): corps.pack_start(lab(titre, "section"), False, False, 0)

    def rangee_barre(nom, frac, val, *c, large=130):
        r = Gtk.Box(spacing=14)
        n = lab(nom, "ligne"); n.set_size_request(large, -1); r.pack_start(n, False, False, 0)
        r.pack_start(barre(frac, *c), True, True, 0)
        v = lab(val, "val", xalign=1); v.set_size_request(80, -1); r.pack_start(v, False, False, 0)
        corps.pack_start(r, False, False, 0)

    def entete(u):
        fil.fil.set_text("CLAUDE › " + ("CONSOMMATION" if etat["vue"] == "principal" else "DÉTAIL"))
        d = u["d"] or {}; ps, pw = pct(d.get("five_hour")), pct(d.get("seven_day")); hm = max([x for x in (ps, pw) if x is not None] or [0])
        mot, coul = ("LIMITE", "#f38ba8") if hm >= 100 else ("PRESQUE PLEIN", "#fab387") if (ps or 0) >= 80 else ("À MOITIÉ", "#f9e2af") if (ps or 0) >= 40 else ("EN BONNE VOIE", "#5fd38d")
        plan = ("FORFAIT " + plan_txt(u["plan"]).upper() + " · ") if u["plan"] else ""
        statut.set_markup(f"STATUS: <span foreground='{coul}'>● {mot}</span> · {GLib.markup_escape_text(plan)}données {GLib.markup_escape_text(age_txt(u['t']) if u.get('t') else '—')}")
        return
        h = Gtk.Box(spacing=10)
        try:
            from gi.repository import GdkPixbuf
            h.pack_start(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(ICONE, 34, 34)), False, False, 0)
        except Exception:
            h.pack_start(lab("✳", "titre"), False, False, 0)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        col.pack_start(lab("Claude", "titre"), False, False, 0)
        if u["plan"]: col.pack_start(lab("FORFAIT " + plan_txt(u["plan"]).upper(), "plan"), False, False, 0)
        h.pack_start(col, True, True, 0)
        ba = Gtk.Button(label="❓"); ba.set_tooltip_text("Comment ça marche ?"); ba.set_no_show_all(True)   # 01/12 : ❓ caché
        ba.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.abspath(__file__), "menu"])); h.pack_end(ba, False, False, 0)
        bx = Gtk.Button(label="✕"); bx.set_tooltip_text("Fermer (ou Échap, ou re-clic sur l'icône)")
        bx.connect("clicked", lambda *_: Gtk.main_quit()); h.pack_end(bx, False, False, 0)
        corps.pack_start(h, False, False, 0)

    def construire():
        for c in corps.get_children(): corps.remove(c)
        u = donnees(); d = u["d"] or {}
        entete(u)
        if etat["vue"] == "principal": vue_principale(u, d)
        else: vue_detail(u, d)
        corps.show_all()
        _, nat = corps.get_preferred_height_for_width(540)           # hauteur réelle du contenu : évite le bas coupé
        defil.set_min_content_height(min(nat + 4, 900)); w.resize(580, 10)

    def carres(p, n=20, couleur=None):
        """▰▰▰▱▱… comme dans l'infobulle de la barre (Pango, police à chasse fixe)"""
        k = 0 if p is None else min(n, round(n * p / 100)); c = couleur or {"ok": "#a6e3a1", "warn": "#f9e2af", "crit": "#f38ba8"}.get(niveau(p), "#a6e3a1")
        return f"<span font_family='monospace' size='x-large' foreground='{c}'>{'▰' * k}</span><span font_family='monospace' size='x-large' foreground='#5a5470'>{'▱' * (n - k)}</span>"

    def mk(markup, *c, xalign=0):
        l = lab("", *c, xalign=xalign); l.set_markup(markup); l.set_line_wrap(True); return l

    def reste_txt(per):
        try:
            r = dt.datetime.fromisoformat(per["resets_at"]).astimezone(); m = int((r - dt.datetime.now().astimezone()).total_seconds() // 60)
            return f"dans {m} min" if m < 60 else f"dans {m // 60} h {m % 60:02d}" if m < 1440 else f"dans {m // 1440} j"
        except Exception: return ""

    def vue_principale(u, d):
        s, wk = d.get("five_hour"), d.get("seven_day"); ps, pw = pct(s), pct(wk)
        haut = max([x for x in (ps, pw) if x is not None] or [0])
        if not u["d"]: phrase, coul = MESSAGES.get(u["err"], "Pas encore de données."), "#a9a3bd"
        elif haut >= 100: phrase, coul = "🔴 Limite atteinte : attends la remise à zéro.", "#f38ba8"
        elif ps is not None and ps >= 80: phrase, coul = f"🟠 Session presque pleine : il reste {round(100 - ps)} % jusqu'à {heure_reset(s).replace('à ', '')}.", "#fab387"
        elif ps is not None and ps >= 40: phrase, coul = f"🟡 Session à moitié : il reste {round(100 - ps)} % ({reste_txt(s)}).", "#f9e2af"
        else: phrase, coul = "🟢 En bonne voie : tu as de la marge.", "#a6e3a1"
        if u["d"] and u["err"]: phrase += f"  (données {age_txt(u['t'])})"
        ph = SS.carte(); ph.pack_start(mk(f"<b><span foreground='{coul}'>{GLib.markup_escape_text(phrase)}</span></b>", "ligne"), False, False, 0)
        corps.pack_start(ph, False, False, 0)
        duo = Gtk.Box(spacing=10, homogeneous=True); corps.pack_start(duo, False, False, 0)
        for nom, per, p_ in (("SESSION (5 H)", s, ps), ("SEMAINE", wk, pw)):
            c = SS.carte(spacing=6); duo.pack_start(c, True, True, 0)
            l1 = Gtk.Box(); l1.pack_start(lab(nom, "section"), True, True, 0)
            if heure_reset(per): l1.pack_end(lab(f"remise {heure_reset(per)}", "reset", xalign=1), False, False, 0)
            c.pack_start(l1, False, False, 0)
            c.pack_start(lab(en_pct(p_), "grandpct", niveau(p_)), False, False, 0)
            c.pack_start(barre((p_ or 0) / 100, niveau(p_)), False, False, 0)
            if reste_txt(per): c.pack_start(lab(reste_txt(per), "reset"), False, False, 0)
        # rythme de la semaine : consommation comparée au temps écoulé (la semaine finit à la remise à zéro)
        try:
            fin = dt.datetime.fromisoformat(wk["resets_at"]).astimezone(); ecoule = 100 * (1 - (fin - dt.datetime.now().astimezone()).total_seconds() / (7 * 86400))
            ecoule = max(0, min(100, round(ecoule)))
            avis = "en avance : ralentis un peu" if (pw or 0) > ecoule + 10 else "pile dans le rythme" if (pw or 0) >= ecoule - 10 else "large marge"
            c = SS.carte(spacing=6); corps.pack_start(c, False, False, 0)
            l1 = Gtk.Box(); l1.pack_start(lab("RYTHME DE LA SEMAINE", "section"), True, True, 0); l1.pack_end(lab(avis, "reset", xalign=1), False, False, 0)
            c.pack_start(l1, False, False, 0)
            ov = Gtk.Overlay(); ov.add(barre((pw or 0) / 100, "rythme"))
            trait = Gtk.DrawingArea(); trait.set_size_request(-1, 16)
            def dessin_trait(z, cr, e=ecoule):
                W = z.get_allocated_width(); x = round(W * e / 100); cr.set_source_rgba(1, 1, 1, 0.9); cr.rectangle(x - 1, 0, 2, z.get_allocated_height()); cr.fill()
            trait.connect("draw", dessin_trait); ov.add_overlay(trait); ov.set_overlay_pass_through(trait, True)
            c.pack_start(ov, False, False, 0)
            c.pack_start(lab(f"{en_pct(pw)} utilisés · {ecoule} % de la semaine écoulée (trait blanc)", "reset"), False, False, 0)
        except Exception: pass
        # 7 derniers jours (journaux de Claude Code sur ce PC)
        jour, modele = tokens_locaux()
        c7 = SS.carte(spacing=4); corps.pack_start(c7, False, False, 0)
        c7.pack_start(lab("7 DERNIERS JOURS · TOKENS SUR CE PC", "section"), False, False, 0)
        auj = dt.date.today(); jours = [auj - dt.timedelta(days=i) for i in range(6, -1, -1)]; mx = max([jour.get(j.isoformat(), 0) for j in jours] + [1])
        g = Gtk.Grid(column_spacing=10, row_spacing=3)
        for i, j in enumerate(jours):
            n = jour.get(j.isoformat(), 0); ici = j == auj
            g.attach(lab("auj." if ici else J3[j.weekday()].lower(), "reset", xalign=0), 0, i, 1, 1)
            b7 = barre(n / mx, "aujourdhui" if ici else "jour7"); b7.set_hexpand(True); b7.set_valign(Gtk.Align.CENTER); g.attach(b7, 1, i, 1, 1)
            g.attach(lab(fmt_tok(n), "reset", xalign=1), 2, i, 1, 1)
        c7.pack_start(g, False, False, 0)
        pu = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=6)
        tot = sum(modele.values()) or 1
        for k_, n in sorted(modele.items(), key=lambda kv: -kv[1])[:3]: pu.add(lab(f"🧠 {k_} · {round(100 * n / tot)} %", "puce"))
        ex = d.get("extra_usage")
        pu.add(lab("💳 crédits : " + ("activés" if isinstance(ex, dict) and ex.get("is_enabled") else "désactivés"), "puce"))
        c7.pack_start(pu, False, False, 4)
        bas = Gtk.Box(spacing=8, homogeneous=True)
        bd = cls(Gtk.Button(label="📊 Détailler (agents, modèles)"), "detail"); bd.connect("clicked", lambda *_: (etat.update(vue="detail"), construire()))
        bw = Gtk.Button(label="🌐 Ma page claude.ai"); bw.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", "https://claude.ai/settings/usage"], start_new_session=True))
        bas.pack_start(bd, True, True, 0); bas.pack_start(bw, True, True, 0); corps.pack_start(bas, False, False, 4)

    def vue_detail(u, d):
        br = Gtk.Button(label="←  Retour"); br.set_halign(Gtk.Align.START)
        br.connect("clicked", lambda *_: (etat.update(vue="principal"), construire())); corps.pack_start(br, False, False, 0)
        ag = sorted(tokens_agents().items(), key=lambda kv: -kv[1])
        section("PAR AGENT")
        if ag:
            carte = cls(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2), "carte"); carte.set_border_width(14)
            carte.pack_start(lab("AGENT LE PLUS GOURMAND", "section"), False, False, 0); carte.pack_start(lab(ag[0][0], "top"), False, False, 0)
            corps.pack_start(carte, False, False, 0)
            mx = max(v for _, v in ag) or 1
            for a, n in ag[:8]: rangee_barre(a, n / mx, fmt_tok(n), "agent")
        else:
            corps.pack_start(lab("Aucun agent n'a encore enregistré sa consommation.", "reset"), False, False, 0)
        jour, modele = tokens_locaux()
        section("TOKENS PAR JOUR (JOURNAUX DE CLAUDE CODE)")
        auj = dt.date.today(); jours = [auj - dt.timedelta(days=i) for i in range(6, -1, -1)]
        mx = max([jour.get(j.isoformat(), 0) for j in jours] + [1])
        for j in jours:
            n = jour.get(j.isoformat(), 0)
            rangee_barre("Auj." if j == auj else J3[j.weekday()], n / mx, fmt_tok(n), "jour", large=40)
        section("TOKENS PAR MODÈLE")
        if modele:
            mm = max(modele.values()) or 1
            for k, n in sorted(modele.items(), key=lambda kv: -kv[1])[:5]: rangee_barre(k, n / mm, fmt_tok(n), "modele")
        else:
            corps.pack_start(lab("Rien dans les journaux de Claude Code pour l'instant.", "reset"), False, False, 0)

    def touche(_w, ev):
        if ev.keyval == Gdk.KEY_Escape: Gtk.main_quit()
        return False

    w.connect("focus-in-event", lambda *_: (etat.update(arme=True), False)[1])
    w.connect("key-press-event", touche); w.connect("destroy", Gtk.main_quit)
    construire(); w.show_all()
    if pos and not LS:
        def placer():
            subprocess.run(["hyprctl", "dispatch", "movewindowpixel", f"exact {pos[0]} {pos[1]},class:claude-usage"], capture_output=True)
            return False
        GLib.timeout_add(120, placer); GLib.timeout_add(400, placer)
        GLib.timeout_add(60000, lambda: (construire(), True)[1])
    Gtk.main()


def etat_cmd():
    u = donnees()
    if not u["d"]: print("Pas de chiffres :", MESSAGES.get(u["err"], "?")); return
    d = u["d"]; print("Forfait :", plan_txt(u["plan"]) or "?", "· données", age_txt(u["t"]), ("· " + MESSAGES.get(u["err"], "")) if u["err"] else "")
    for nom, k in (("Session", "five_hour"), ("Semaine", "seven_day")): print(f"  {nom:<9} {en_pct(pct(d.get(k)))}  {heure_reset(d.get(k))}")
    for n, k in PRODUITS:
        if isinstance(d.get(k), dict): print(f"  {n:<24} {en_pct(pct(d.get(k)))}")
    jour, modele = tokens_locaux(); print("  Tokens locaux 7 j :", fmt_tok(sum(jour.values())), "·", ", ".join(f"{k} {fmt_tok(v)}" for k, v in modele.items()) or "rien")


def main():
    a = sys.argv[1:] or ["fenetre"]; c = a[0]
    if c == "fenetre":
        try: fenetre()
        except Exception: journal_erreur("claude-usage")
    elif c == "menu": menu()
    elif c == "waybar": waybar()
    elif c == "actualiser": actualiser()
    elif c == "etat": etat_cmd()
    else: print(__doc__)


if __name__ == "__main__":
    main()
