#!/usr/bin/env python3
"""🍅 Pomodoro (clic droit sur le module Super Productivity · Super+Z → Outils · clic droit sur 🍅 dans la barre)
   Pomodoro.py menu                → démarrer (25/5, 50/10, 15/3, tes durées à toi…) ou piloter celui en cours
   Pomodoro.py start T P [L]       → travail T min, pause P min, grande pause L min tous les 4 🍅
   Pomodoro.py pause | stop | passer | etat (JSON pour la barre) | compte (🍅 du jour)
Pendant le travail, la tâche Super Productivity en cours tourne ; pendant la pause, elle s'arrête.
Options (gardées) : « Ne pas déranger » pendant le travail · Cava en rouge tomate au travail / vert menthe en pause."""
import os, sys, json, time, subprocess, re, importlib.util, datetime as dt

U = os.path.expanduser("~/.config/hypr/UserScripts")
C = os.path.expanduser("~/.cache/pomodoro"); os.makedirs(C, exist_ok=True)
ETAT, OPT, HIST, COMPTE = (os.path.join(C, f) for f in ("etat.json", "options.json", "historique.json", "compte.json"))
CONF = os.path.join(U, "bureau.conf")
ROUGE, VERT = "#ff6347", "#5fd7a0"            # tomate au travail · menthe en pause
SONS = ["/usr/share/sounds/freedesktop/stereo/complete.oga", "/usr/share/sounds/freedesktop/stereo/bell.oga"]
THEME = (__import__("subprocess").run(["bash", __import__("os").path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip() or os.path.expanduser("~/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))

def lj(f, d):
    try: return json.load(open(f))
    except Exception: return d
def ej(f, v): json.dump(v, open(f, "w"))
def notif(t, c="", *x): subprocess.Popen(["notify-send", "-a", "Pomodoro", *x, t, c])
def options(): return {"dnd": True, "cava": False, **lj(OPT, {})}
def sp():
    try:
        spec = importlib.util.spec_from_file_location("spw", f"{U}/superprod/sp-waybar.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    except Exception: return None

def son():
    for s in SONS:
        if os.path.exists(s):
            subprocess.Popen(["paplay", s], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return

def dnd(on):
    if options()["dnd"]: subprocess.run(["swaync-client", "-dn" if on else "-df"], capture_output=True)

def conf_get(k):
    try:
        for l in open(CONF):
            if l.startswith(k + "="): v = l.strip().split("=", 1)[1]
        return v
    except Exception: return None
def conf_set(k, v):
    try: lignes = [l for l in open(CONF) if not l.startswith(k + "=")]
    except OSError: lignes = []
    lignes.append(f"{k}={v}\n"); open(CONF, "w").writelines(lignes)
def cava(couleur):
    """couleur de la Cava pendant le pomodoro (on garde l'ancienne pour la remettre)"""
    if not options()["cava"]: return
    e = lj(ETAT, {})
    if couleur is None:
        if e.get("cava_avant"): conf_set("cava_couleur", e["cava_avant"])
    else:
        if not e.get("cava_avant"): e["cava_avant"] = conf_get("cava_couleur") or "wallust"; ej(ETAT, e)
        conf_set("cava_couleur", couleur)
    subprocess.Popen(["python3", f"{U}/ChorusTheme.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def tache_sp(demarrer):
    m = sp()
    if not m: return
    e = lj(ETAT, {})
    try:
        if demarrer and e.get("tache"): m.api("POST", f"/tasks/{e['tache']}/start", {})
        elif not demarrer:
            cur = m.courant()
            if cur: e["tache"] = cur["id"]; ej(ETAT, e); m.api("POST", "/task-control/stop", {})
        m.rafraichir()
    except Exception: pass

def mmss(s): s = max(0, int(s)); return f"{s // 60:02d}:{s % 60:02d}"
def compte_jour():
    c = lj(COMPTE, {}); return c.get(dt.date.today().isoformat(), 0)

# ───────── moteur (un seul processus tourne) ─────────
def phase(e, nom, minutes):
    e.update(phase=nom, fin=time.time() + minutes * 60, duree=minutes * 60, en_pause=False, reste=None); ej(ETAT, e)

def boucle():
    e = lj(ETAT, {})
    while True:
        time.sleep(1)
        e = lj(ETAT, {})
        if not e.get("actif"): return
        if e.get("en_pause") or time.time() < e.get("fin", 0): continue
        if e["phase"] == "travail":
            c = lj(COMPTE, {}); j = dt.date.today().isoformat(); c[j] = c.get(j, 0) + 1; ej(COMPTE, c)
            e["fait"] = e.get("fait", 0) + 1
            longue = e["fait"] % 4 == 0
            tache_sp(False); dnd(False); cava(VERT); son()
            phase(e, "longue" if longue else "pause", e["L"] if longue else e["P"])
            notif(f"🍅 ×{compte_jour()} · {'Grande pause' if longue else 'Pause'} !", f"{e['L'] if longue else e['P']} min · lève-toi, bois un verre d'eau ☕")
        else:
            son(); phase(e, "travail", e["T"]); tache_sp(True); cava(ROUGE)
            notif("💪 Au travail !", f"{e['T']} min de concentration"); time.sleep(4); dnd(True)   # la notif passe avant « Ne pas déranger »

def start(T, P, L):
    if lj(ETAT, {}).get("actif"): stop(silence=True)
    e = {"actif": True, "T": T, "P": P, "L": L, "fait": 0}
    m = sp()
    try:
        cur = m.courant() if m else None
        if cur: e["tache"] = cur["id"]; e["titre"] = cur["title"]
    except Exception: pass
    phase(e, "travail", T)
    h = [x for x in lj(HIST, []) if x != [T, P, L]]; ej(HIST, ([[T, P, L]] + h)[:5])
    cava(ROUGE)
    notif(f"🍅 Pomodoro {T}/{P} lancé", (f"sur « {e['titre']} »" if e.get("titre") else "aucune tâche SP en cours") + " · clic sur 🍅 = pause")
    time.sleep(3); dnd(True)
    if os.fork() == 0:
        os.setsid(); boucle(); os._exit(0)

def basculer_pause():
    e = lj(ETAT, {})
    if not e.get("actif"): return
    if e.get("en_pause"):
        e["fin"] = time.time() + e.get("reste", 0); e["en_pause"] = False
        if e["phase"] == "travail": tache_sp(True)
        notif("▶ Pomodoro repris", "", "-t", "1500")
    else:
        e["reste"] = e["fin"] - time.time(); e["en_pause"] = True
        if e["phase"] == "travail": tache_sp(False)
        notif("⏸ Pomodoro en pause", "clic sur 🍅 pour reprendre", "-t", "2000")
    ej(ETAT, e)

def passer():
    e = lj(ETAT, {})
    if e.get("actif"): e["fin"] = time.time() - 1; e["en_pause"] = False; ej(ETAT, e)

def stop(silence=False):
    e = lj(ETAT, {})
    if not e.get("actif"): return
    if e["phase"] == "travail" and not e.get("en_pause"): tache_sp(False)
    dnd(False); cava(None)
    ej(ETAT, {"actif": False})
    if not silence: notif("⏹ Pomodoro arrêté", f"🍅 ×{compte_jour()} aujourd'hui")

def etat():
    e = lj(ETAT, {})
    if not e.get("actif"): return None
    reste = e.get("reste", 0) if e.get("en_pause") else e["fin"] - time.time()
    ic = "🍅" if e["phase"] == "travail" else "☕"
    t = f"{'⏸ ' if e.get('en_pause') else ''}{ic} {mmss(reste)}"
    if e["phase"] == "travail" and e.get("titre"): t += f"  {e['titre'][:20]}"
    return {"text": t, "class": "pomodoro-" + e["phase"],
            "tooltip": f"Pomodoro {e['T']}/{e['P']} · {'travail' if e['phase'] == 'travail' else 'pause'} · 🍅 ×{compte_jour()} aujourd'hui\nclic : ⏸ pause / ▶ reprendre · clic droit : menu (passer, arrêter)"}

# ───────── menu Rofi ─────────
def rofi(prompt, lignes, mesg=None, libre=False):
    cmd = ["rofi", "-dmenu", "-i", "-p", prompt, "-theme-str", "listview { lines: 10; } element-icon { enabled: false; }"]
    if os.path.exists(THEME): cmd[1:1] = ["-theme", THEME]
    if not libre: cmd.append("-no-custom")
    if mesg: cmd += ["-mesg", mesg]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None

def lire_durees(t):
    """« 40/8 », « 40 8 20 », « 1h30/15 », « 45 » → (T, P, L)"""
    def mn(x):
        m = re.fullmatch(r"(?:(\d+)\s*h)?\s*(\d+)?\s*(?:min|m)?", x.strip())
        return (int(m.group(1) or 0) * 60 + int(m.group(2) or 0)) if m and (m.group(1) or m.group(2)) else None
    p = [mn(x) for x in re.split(r"[/,; ]+", t.strip()) if x.strip()]
    if not p or None in p or p[0] <= 0: return None
    T = p[0]; P = p[1] if len(p) > 1 else max(3, round(T / 5)); L = p[2] if len(p) > 2 else max(P * 3, 15)
    return T, P, L

def menu():
    o = options(); e = lj(ETAT, {}); retour = os.environ.get("MENU_RETOUR")
    opt_l = [f"🔕  Ne pas déranger pendant le travail : {'oui' if o['dnd'] else 'non'}",
             f"🎨  Cava rouge tomate au travail / vert menthe en pause : {'oui' if o['cava'] else 'non'}"]
    if e.get("actif"):
        x = etat()
        l = (["↩️  Retour au menu"] if retour else []) + [("▶  Reprendre" if e.get("en_pause") else "⏸  Pause"), "⏭  Passer à la suite", "⏹  Arrêter"] + opt_l
        c = rofi("🍅 Pomodoro", l, f"{x['text']} · 🍅 ×{compte_jour()} aujourd'hui")
    else:
        pre = [(25, 5, 15), (50, 10, 20), (15, 3, 10)]
        hist = [tuple(h) for h in lj(HIST, []) if tuple(h) not in pre]
        l = (["↩️  Retour au menu"] if retour else []) + [f"🍅  {T} min travail · {P} min pause" + ("   (classique)" if (T, P) == (25, 5) else "") for T, P, L in pre]
        l += [f"🕘  {T} / {P} / {L}   (déjà utilisé)" for T, P, L in hist]
        l += ["✎  Mes durées…   (ex. 40/8 · 1h30/15 · 45)"] + opt_l
        c = rofi("🍅 Pomodoro", l, f"🍅 ×{compte_jour()} aujourd'hui · grande pause tous les 4 🍅 · la tâche Super Productivity en cours est chronométrée", libre=True)
    if not c: return
    if c.startswith("❓"): subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "Guide.py"), "pomodoro"], start_new_session=True); return
    if c.startswith(("←", "↩️")): subprocess.Popen(["bash", "-c", retour], start_new_session=True); return
    if c.startswith("🔕"): o["dnd"] = not o["dnd"]; ej(OPT, o); return menu()
    if c.startswith("🎨"):
        if o["cava"] and e.get("actif"): cava(None)
        o["cava"] = not o["cava"]; ej(OPT, o)
        if o["cava"] and e.get("actif"): cava(ROUGE if e["phase"] == "travail" else VERT)
        return menu()
    if c.startswith(("⏸", "▶")): return basculer_pause()
    if c.startswith("⏭"): return passer()
    if c.startswith("⏹"): return stop()
    if c.startswith("✎"):
        t = rofi("🍅 Mes durées", [], "travail / pause / grande pause en minutes · ex. 40/8 · 40/8/20 · 1h30/15 · 45 (pause calculée)", libre=True)
        d = lire_durees(t or "")
        if d: start(*d)
        elif t: notif("🍅 Je n'ai pas compris", f"« {t} » · exemple : 40/8")
        return
    m = re.match(r"\S+\s+(\d+)\s*(?:min travail · |/ )(\d+)(?:\s*min pause|\s*/\s*(\d+))?", c)
    if m:
        T, P = int(m.group(1)), int(m.group(2)); L = int(m.group(3)) if m.group(3) else {25: 15, 50: 20, 15: 10}.get(T, max(P * 3, 15))
        return start(T, P, L)
    d = lire_durees(c)                         # durées tapées directement dans la liste
    if d: start(*d)

if __name__ == "__main__":
    a = sys.argv[1:] or ["menu"]
    if a[0] == "menu": menu()
    elif a[0] == "start": start(*[int(x) for x in (a[1:4] + ["5", "15"])[:3]])
    elif a[0] == "pause": basculer_pause()
    elif a[0] == "passer": passer()
    elif a[0] == "stop": stop()
    elif a[0] == "compte": print(compte_jour())
    elif a[0] == "etat": print(json.dumps(etat() or {"text": "", "class": "rien"}))
