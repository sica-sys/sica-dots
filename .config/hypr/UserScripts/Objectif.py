#!/usr/bin/env python3
"""🎯 Objectif du jour : combien d'exercices il te reste, quoi travailler en priorité, rappel quotidien (menu Rofi + notification)
   Objectif.py            → ouvre le menu (Super+Alt+G → 🎓 Apprendre → 🧠 RÉVISER → 🎯)
   Objectif.py notif      → envoie la notification du jour (silencieux si l'objectif est déjà atteint)
   Objectif.py notif toujours → l'envoie quand même
Il s'appuie sur 📊 Ma progression (même carnet de jours) : exercices des ateliers, cartes de révision, entretien, + défis CTF réussis aujourd'hui.
Réglages : ~/.local/share/atelier-code/objectif.json (objectif par jour, heure du rappel). Le rappel utilise un minuteur systemd utilisateur
(~/.config/systemd/user/objectif-jour.timer) que ce menu crée et supprime : rien d'autre n'est modifié."""
import os, sys, re, json, time, subprocess, importlib.util, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.expanduser("~/.local/share/atelier-code")
REGLAGES = os.path.join(DOSSIER, "objectif.json")
SYSTEMD = os.path.expanduser("~/.config/systemd/user")
CIBLES = [5, 10, 15, 20, 30, 50, 75, 100]
HEURES = ["08:00", "12:30", "18:00", "19:30", "21:00"]
CIBLE_DEFAUT = 15


# ═══════════════════════════ outils ═══════════════════════════
def charger_module(nom, fichier):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, fichier))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def lire_reglages(chemin=None):
    d = {"cible": CIBLE_DEFAUT, "rappel": ""}
    try:
        with open(chemin or REGLAGES, encoding="utf-8") as f: lu = json.load(f)
        if isinstance(lu, dict):
            if isinstance(lu.get("cible"), int) and 1 <= lu["cible"] <= 500: d["cible"] = lu["cible"]
            if isinstance(lu.get("rappel"), str) and re.fullmatch(r"\d\d:\d\d", lu["rappel"]): d["rappel"] = lu["rappel"]
    except (OSError, ValueError):
        pass
    return d


def ecrire_reglages(d, chemin=None):
    chemin = chemin or REGLAGES
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True); tmp = chemin + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, chemin)
    except OSError:
        pass


def ctf_aujourdhui(dossier, jour):
    """défis CTF réussis aujourd'hui (date locale) et défi du jour proposé"""
    try:
        with open(os.path.join(dossier, "ctf.json"), encoding="utf-8") as f: d = json.load(f)
        res = d.get("resolus", {}) if isinstance(d.get("resolus"), dict) else {}
    except (OSError, ValueError):
        res = {}
    n = sum(1 for v in res.values() if isinstance(v, dict) and isinstance(v.get("t"), int) and dt.date.fromtimestamp(v["t"]).toordinal() == jour)
    return n, res


def barre(fait, cible, n=12):
    k = min(n, int(n * fait / cible)) if cible else 0
    return "▓" * k + "░" * (n - k)


def serie(comptes, cible, today):
    """jours d'affilée où l'objectif est atteint : on compte depuis aujourd'hui s'il est atteint, sinon depuis hier"""
    n, d = 0, today if comptes.get(today, 0) >= cible else today - 1
    while comptes.get(d, 0) >= cible: n += 1; d -= 1
    return n


def semaines(comptes, cible, today, n=4):
    """les n dernières semaines (lundi → dimanche), la plus ancienne d'abord :
    [{"num": 46, "atteints": 5, "jours": 7, "en_cours": True}] · jours = jours déjà passés (7 sauf la semaine en cours)"""
    out = []
    lundi = today - dt.date.fromordinal(today).weekday()
    for k in range(n - 1, -1, -1):
        deb = lundi - 7 * k
        jours = [deb + i for i in range(7) if deb + i <= today]
        out.append({"num": dt.date.fromordinal(deb).isocalendar()[1], "atteints": sum(1 for d in jours if comptes.get(d, 0) >= cible),
                    "jours": len(jours), "en_cours": k == 0})
    return out


def jour_rate(comptes, cible, d, today):
    """vrai pour un jour passé où l'objectif n'est pas atteint (aujourd'hui n'est jamais « raté », il n'est pas fini)"""
    return d < today and comptes.get(d, 0) < cible


# ═══════════════════════════ calcul du jour ═══════════════════════════
def calcul(dossier=DOSSIER, today=None, ecrire=True, reglages=None, prog=None, ctf=None):
    pg = prog or charger_module("progres_obj", "Progres.py")
    today = today or pg.aujourdhui()
    r = pg.tout_calculer(dossier, today, ecrire)
    cfg = reglages or lire_reglages(os.path.join(dossier, "objectif.json"))
    carnet = pg.charger_carnet(dossier)
    comptes = {d: n for d, n in pg.activite(carnet, r["rev"]["jours"], today, 30)}
    n_ctf, resolus_ctf = ctf_aujourdhui(dossier, today)
    comptes[today] = comptes.get(today, 0) + n_ctf                      # les défis CTF réussis aujourd'hui comptent aussi
    fait, cible = comptes[today], cfg["cible"]
    out = {"fait": fait, "cible": cible, "reste": max(0, cible - fait), "atteint": fait >= cible, "serie": serie(comptes, cible, today),
           "comptes": comptes, "dues": r["rev"]["dues"], "faibles": r["faibles"], "neufs": r["neufs"], "today": today, "n_ctf": n_ctf, "rappel": cfg["rappel"], "jour_ctf": None}
    try:
        m = ctf or charger_module("ctf_obj", "CTF.py")
        j = m.defi_du_jour(resolus_ctf, today); out["jour_ctf"] = (j["id"], j["titre"], j["id"] in resolus_ctf)
    except Exception:
        pass
    return out


def priorites(c):
    """liste de (texte, action) dans l'ordre : cartes dues, thèmes à revoir, thèmes à découvrir, défi CTF du jour, entretien"""
    out = []
    if c["dues"]: out.append((f"🃏  Révisions : {c['dues']} carte(s) à revoir maintenant", "revisions"))
    for cle, nom, t, tx, tot in c["faibles"][:2]: out.append((f"🔁  Revoir : {nom} › {t}  ·  {tx} % de réussite sur {tot}", cle))
    for cle, nom, t in c["neufs"][:2]: out.append((f"🌱  Découvrir : {nom} › {t}", cle))
    if c["jour_ctf"] and not c["jour_ctf"][2]: out.append((f"🏴  Défi CTF du jour : {c['jour_ctf'][1]}", "ctf"))
    out.append(("🎤  Un entretien rapide : une question à l'écrit, avec correction", "entretien"))
    return out


def resume(c):
    if c["atteint"]: tete = f"🎉 Objectif atteint : {c['fait']} / {c['cible']} exercices aujourd'hui"
    else: tete = f"🎯 Aujourd'hui : {c['fait']} / {c['cible']} exercices  {barre(c['fait'], c['cible'])}  ·  il en reste {c['reste']}"
    if c["serie"]: tete += f"  ·  🔥 série de {c['serie']} jour(s)"
    return tete


def texte_notification(c):
    p = priorites(c)[0][0].split("  ", 1)[-1] if priorites(c) else ""
    return resume(c) + ("\nCommence par : " + p if not c["atteint"] else ""), c["atteint"]


# ═══════════════════════════ rappel quotidien (minuteur systemd utilisateur) ═══════════════════════════
def unites(heure, script=None):
    script = script or os.path.join(ICI, "Objectif.py")
    service = ("[Unit]\nDescription=Objectif du jour (notification)\n\n[Service]\nType=oneshot\n"
               f"ExecStart=/usr/bin/python3 {script} notif\n")
    timer = ("[Unit]\nDescription=Rappel quotidien : objectif du jour\n\n[Timer]\n"
             f"OnCalendar=*-*-* {heure}:00\nPersistent=false\nUnit=objectif-jour.service\n\n[Install]\nWantedBy=timers.target\n")
    return service, timer


def regler_rappel(heure, dossier_systemd=None, lancer=subprocess.run):
    """heure « HH:MM » → crée et active le minuteur ; heure vide → le désactive et supprime les 2 fichiers. Renvoie True si tout s'est bien passé."""
    d = dossier_systemd or SYSTEMD
    f_s, f_t = os.path.join(d, "objectif-jour.service"), os.path.join(d, "objectif-jour.timer")
    try:
        if heure:
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", heure): return False
            os.makedirs(d, exist_ok=True); s, t = unites(heure)
            open(f_s, "w", encoding="utf-8").write(s); open(f_t, "w", encoding="utf-8").write(t)
            lancer(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=20)
            r = lancer(["systemctl", "--user", "enable", "--now", "objectif-jour.timer"], capture_output=True, timeout=20)
            return getattr(r, "returncode", 0) == 0
        lancer(["systemctl", "--user", "disable", "--now", "objectif-jour.timer"], capture_output=True, timeout=20)
        for f in (f_s, f_t):
            if os.path.exists(f): os.remove(f)
        lancer(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=20)
        return True
    except Exception:
        return False


# ═══════════════════════════ menu Rofi ═══════════════════════════
def lancer_outil(cle):
    pg = charger_module("progres_obj", "Progres.py")
    cmd = {"ctf": ["python3", "CTF.py", "jour"], "entretien": ["python3", "Entretien.py"], "progres": ["python3", "Progres.py"]}.get(cle) or list(pg.LANCEURS[cle])
    cmd = list(cmd); cmd[1] = os.path.join(ICI, cmd[1])
    subprocess.Popen(["setsid", "-f"] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def lignes_menu(c, retour=False):
    L = []
    if retour: L.append("↩️  Retour")
    L.append(resume(c))
    L.append("── À FAIRE EN PRIORITÉ ──")
    L += [t for t, _ in priorites(c)]
    L.append("── RÉGLAGES ──")
    L.append(f"🎯  Objectif : {c['cible']} exercices par jour (changer)")
    L.append(f"⏰  Rappel quotidien : {'à ' + c['rappel'] if c['rappel'] else 'désactivé'} (changer)")
    L.append("📊  Ouvrir Ma progression")
    return L


AIDE = ("🎯 Objectif du jour : un petit but chaque jour pour rester régulier.\n"
        "Un exercice = une question d'atelier (réseau, logs, web, crypto, entretien), une carte de révision ou un défi CTF réussi.\n"
        "Les lignes « À faire en priorité » te disent par quoi commencer : cartes à revoir, thèmes où tu réussis moins de 75 %, thèmes jamais essayés, défi CTF du jour. Un clic ouvre l'outil.\n"
        "🔥 La série compte les jours d'affilée où tu atteins ton objectif.\n"
        "⏰ Rappel quotidien : une notification à l'heure choisie (silencieuse si l'objectif est déjà atteint). Désactivable ici à tout moment.\n"
        "Les chiffres viennent de 📊 Ma progression : ouvre-la de temps en temps pour mettre le compteur du jour à jour.")


def rofi(th, entrees, prompt, lignes=14):
    r = subprocess.run(["rofi", "-dmenu", "-i", "-p", prompt, "-theme", th, "-theme-str",
                        f"window {{ width: 900px; }} listview {{ lines: {lignes}; columns: 1; }} element-icon {{ enabled: false; }}"],
                       input="\n".join(entrees), capture_output=True, text=True)
    return r.stdout.strip()


def menu():
    th = subprocess.run(["bash", os.path.join(ICI, "RofiMenus.sh")], capture_output=True, text=True).stdout.strip()
    retour = os.environ.get("MENU_RETOUR", "")
    while True:
        c = calcul(); L = lignes_menu(c, bool(retour)); prio = priorites(c)
        r = rofi(th, L, "🎯 Objectif du jour")
        if not r: return
        if r.startswith("❓"): rofi(th, AIDE.split("\n"), "🎯 Comment ça marche ?", 9); continue
        if r.startswith("↩️"): subprocess.Popen(["setsid", "-f", "bash", "-c", retour], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
        if r.startswith("──") or r.startswith(("🎯 Aujourd", "🎉")): continue
        if r.startswith("🎯  Objectif"):
            ch = rofi(th, [f"{'⭐ ' if n == c['cible'] else ''}{n} exercices par jour" for n in CIBLES], "🎯 Objectif par jour", 8)
            m = re.search(r"(\d+) exercices", ch)
            if m: cfg = lire_reglages(); cfg["cible"] = int(m.group(1)); ecrire_reglages(cfg)
            continue
        if r.startswith("⏰"):
            ch = rofi(th, ["🚫  Désactiver le rappel"] + [f"⏰  Tous les jours à {h}" for h in HEURES], "⏰ Rappel quotidien", 8)
            if ch.startswith("🚫"): ok = regler_rappel(""); cfg = lire_reglages(); cfg["rappel"] = ""; ecrire_reglages(cfg)
            else:
                m = re.search(r"(\d\d:\d\d)", ch)
                if m:
                    ok = regler_rappel(m.group(1)); cfg = lire_reglages(); cfg["rappel"] = m.group(1) if ok else ""; ecrire_reglages(cfg)
                    subprocess.Popen(["notify-send", "-a", "Objectif du jour", "⏰ Rappel " + ("réglé à " + m.group(1) if ok else "impossible (systemd utilisateur indisponible ?)")])
            continue
        if r.startswith("📊"): lancer_outil("progres"); return
        for texte, cle in prio:
            if r == texte: lancer_outil(cle); return


def notifier(toujours=False):
    c = calcul(); txt, atteint = texte_notification(c)
    if atteint and not toujours: return
    subprocess.Popen(["notify-send", "-a", "Objectif du jour", "🎯 Objectif du jour", txt])


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__)
    elif arg == "notif": notifier(len(sys.argv) > 2 and sys.argv[2] == "toujours")
    else: menu()
