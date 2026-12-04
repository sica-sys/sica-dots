#!/usr/bin/env python3
"""Se souvenir de la session : sauve les fenêtres (appli + bureau) et les rouvre à la connexion.
Usage : Session.py sauver | restaurer | boucle | bascule | etat"""
import json, os, re, shlex, subprocess, sys, time, glob
H = os.path.expanduser("~")
CONF = H + "/.config/hypr/UserScripts/bureau.conf"
FICHIER = H + "/.config/hypr/UserScripts/session.json"
IGNORER = {"", "kitty-dropterm", "rofi", "wofi", "swaync", "waybar", "hyprlock", "wlogout"}
TERMINAUX = {"kitty", "alacritty", "foot", "ghostty", "wezterm"}

def actif():
    try:
        for l in open(CONF):
            if l.startswith("session_memoire="):
                return l.strip().split("=", 1)[1] == "on"
    except OSError:
        pass
    return False

def regler(v):
    try: l = [x for x in open(CONF) if not x.startswith("session_memoire=")]
    except OSError: l = []
    l.append("session_memoire=%s\n" % v)
    open(CONF, "w").writelines(l)

def hypr(*a):
    return subprocess.run(["hyprctl", *a], capture_output=True, text=True, timeout=10).stdout

def clients():
    try: return json.loads(hypr("clients", "-j"))
    except Exception: return []

def flatpaks():
    try:
        s = subprocess.run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True, timeout=10).stdout
        return [x.strip() for x in s.splitlines() if x.strip()]
    except Exception: return []

def bureau_exec(classe):
    c = classe.lower()
    dossiers = ["/usr/share/applications", "/usr/local/share/applications", H + "/.local/share/applications",
                "/var/lib/flatpak/exports/share/applications", H + "/.local/share/flatpak/exports/share/applications"]
    for d in dossiers:
        for f in glob.glob(d + "/*.desktop"):
            nom = os.path.basename(f)[:-8].lower()
            try: txt = open(f, errors="ignore").read()
            except OSError: continue
            m = re.search(r"^StartupWMClass=(.+)$", txt, re.M)
            if (m and m.group(1).strip().lower() == c) or nom == c or nom.endswith("." + c):
                e = re.search(r"^Exec=(.+)$", txt, re.M)
                if e: return re.sub(r"\s%[a-zA-Z]", "", e.group(1)).strip()
    return None

def commande(cl, flat):
    classe = cl.get("class", "")
    if classe.lower() in TERMINAUX: return classe.lower()
    for fid in flat:
        if fid.lower() == classe.lower(): return "flatpak run " + fid
    ex = bureau_exec(classe)
    if ex: return ex
    try:
        a = open("/proc/%d/cmdline" % cl["pid"], "rb").read().split(b"\0")
        a = [x.decode() for x in a if x]
        if a and not a[0].startswith(("bwrap", "python")): return shlex.join(a)
    except Exception: pass
    return None

def sauver():
    flat = flatpaks(); out = []
    for cl in clients():
        ws = cl.get("workspace", {}).get("name", "")
        if not cl.get("mapped") or cl.get("floating") or cl.get("class", "") in IGNORER or not ws.lstrip("-").isdigit():
            continue
        cmd = commande(cl, flat)
        if cmd: out.append({"ws": int(ws), "class": cl["class"], "cmd": cmd})
    if out:   # on n'écrase jamais une bonne sauvegarde par une liste vide
        tmp = FICHIER + ".tmp"
        json.dump(out, open(tmp, "w"), indent=1, ensure_ascii=False); os.replace(tmp, FICHIER)

def compte(classe):
    return sum(1 for c in clients() if c.get("class") == classe)

def restaurer():
    try: liste = json.load(open(FICHIER))
    except Exception: return
    time.sleep(8)
    for e in liste:
        deja = compte(e["class"])
        voulu = sum(1 for x in liste[:liste.index(e) + 1] if x["class"] == e["class"])
        if deja >= voulu: continue
        avant = {c["address"] for c in clients()}
        subprocess.Popen(["bash", "-c", e["cmd"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(40):
            time.sleep(0.75)
            nouv = [c for c in clients() if c["address"] not in avant and c.get("class") == e["class"]]
            if nouv:
                hypr("dispatch", "hl.dsp.window.move({ window = 'address:%s', workspace = %d, follow = false })" % (nouv[0]["address"], e["ws"]))
                break
    subprocess.run(["notify-send", "🧠 Session", "Tes applis ont été rouvertes."], timeout=5)

def main():
    m = sys.argv[1] if len(sys.argv) > 1 else "etat"
    if m == "sauver":
        if actif(): sauver()
    elif m == "restaurer":
        if actif(): restaurer()
    elif m == "boucle":
        while True:
            time.sleep(120)
            if actif(): sauver()
    elif m == "bascule":
        n = "off" if actif() else "on"; regler(n)
        if n == "on": sauver()
        subprocess.run(["notify-send", "🧠 Session", "Je me souviendrai de ta session." if n == "on" else "Je ne sauvegarde plus ta session."], timeout=5)
    else:
        print("oui" if actif() else "non")
main()
