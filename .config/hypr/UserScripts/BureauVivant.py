"""🧭 Bureau : les données EN DIRECT des rubriques Outils, Apprendre, Agenda, Pro, Barres et Santé.
Lecture seule : on réutilise les fonctions des outils (Resume, Objectif, Revisions, ParcoursDevops, Candidatures,
TempsEcran, UsageClaude, Batteries…). Chaque fonction renvoie une valeur par défaut si l'outil ne répond pas."""
import os, json, glob, hashlib, subprocess, time

H = os.path.expanduser("~"); U = os.path.join(H, ".config/hypr/UserScripts")
MINI = os.path.join(H, ".cache/bureau/mini")


def _sur(f, defaut=None):
    try: return f()
    except Exception: return defaut


def _json(p, d=None):
    try: return json.load(open(os.path.expanduser(p)))
    except Exception: return d


def conf(k, d=""):
    try:
        v = [l.split("=", 1)[1].strip() for l in open(os.path.join(U, "bureau.conf")) if l.startswith(k + "=")]
        return v[-1] if v else d
    except OSError: return d


# ── vignettes de documents (1re page du PDF, gardée en cache)
def mini_pdf(path, larg=220):
    os.makedirs(MINI, exist_ok=True)
    base = os.path.join(MINI, hashlib.md5(f"{path}:{_sur(lambda: os.path.getmtime(path), 0)}:{larg}".encode()).hexdigest()[:16])
    if not os.path.exists(base + ".png"):
        subprocess.run(["pdftoppm", "-png", "-f", "1", "-l", "1", "-singlefile", "-scale-to", str(larg * 2), path, base], capture_output=True, timeout=30)
    return base + ".png" if os.path.exists(base + ".png") else ""


def pdfs(dossier, exclure=(), n=8):
    l = [p for p in glob.glob(os.path.join(dossier, "**", "*.pdf"), recursive=True) if not any(x in p for x in exclure)]
    return sorted(l, key=os.path.getmtime, reverse=True)[:n]


# ── 📅 Agenda
def agenda():
    import Resume as R
    return {"rdv": _sur(R.rendezvous, []) or [], "meteo": _sur(R.meteo, {}) or {}, "notes": _sur(R.notes_epinglees, []) or [],
            "resume_auto": conf("resume_auto", "notif")}


# ── 🎓 Apprendre
def apprendre():
    d = {}
    import Objectif as O
    c = _sur(lambda: O.calcul(ecrire=False), {}) or {}
    d["fait"], d["cible"], d["serie_obj"] = c.get("fait", 0), c.get("cible", 20), c.get("serie", 0)
    try:
        import Revisions as R
        e = R.Etat(); s = e.stats()
        d["paquets"] = {k: v for k, v in s.get("paquets", {}).items()}
        d["dues"] = sum(v.get("dues", 0) for v in d["paquets"].values())
        d["nouvelles"] = sum(v.get("nouvelles", 0) for v in d["paquets"].values())
        d["total"] = sum(v.get("total", 0) for v in d["paquets"].values())
        d["reussite30"], d["serie"] = s.get("reussite30", 0), s.get("serie", 0)
        d["bilan"] = e.bilan_jours(7)                       # [(jour, réussies, ratées)]
    except Exception:
        d.update(paquets={}, dues=0, nouvelles=0, total=0, reussite30=0, serie=0, bilan=[])
    try:
        import ParcoursDevops as P
        dd, ee = P.donnees(), P.etat(); et = P.etape_n(dd, ee.get("etape", 1))
        d["devops"] = {"n": ee.get("etape", 1), "sur": len(dd.get("etapes", [])) or 13, "titre": et.get("titre", ""), "mois": et.get("mois", ""), "but": et.get("but", "")}
    except Exception: d["devops"] = None
    return d


# ── 💼 Pro
def pro():
    import Candidatures as C
    liste = _sur(C.charger, []) or []
    rel = _sur(lambda: C.relances(liste), []) or []
    statuts = {}
    for x in liste: statuts[x.get("statut", "?")] = statuts.get(x.get("statut", "?"), 0) + 1
    cv_dir = os.path.join(H, "Documents/CV")
    return {"candid": liste, "relances": rel, "statuts": statuts,
            "cvs": pdfs(cv_dir, ("carte__de__visite", "ancienne"), 8),
            "cartes": pdfs(os.path.join(cv_dir, "carte__de__visite"), (), 4),
            "certifs": _sur(lambda: __import__("Certificats").scanner(), []) or []}


# ── 🧰 Outils
def outils():
    po = _json("~/.cache/pomodoro/etat.json", {}) or {}
    tomates = (_json("~/.cache/pomodoro/compte.json", {}) or {}).get(time.strftime("%Y-%m-%d"), 0)
    reste = 0
    if po.get("actif"): reste = int(po.get("reste", 0) if po.get("en_pause") else po.get("fin", 0) - time.time())
    try: modeles = [l.split()[0] for l in subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=3).stdout.splitlines()[1:] if l.strip()]
    except Exception: modeles = []
    coffres = []
    try:
        for l in open(os.path.join(H, ".config/coffre-osint/coffres")):
            p = l.strip().split("|")
            if len(p) >= 3: coffres.append((p[0], subprocess.run(["mountpoint", "-q", p[2]]).returncode == 0))
    except OSError: pass
    return {"pomo": po, "pomo_reste": max(reste, 0), "tomates": tomates, "modeles": modeles, "coffres": coffres}


# ── 🧭 Barres
def barres():
    cfg = _sur(lambda: os.readlink(os.path.join(H, ".config/hypr/waybar/config")), "") or ""
    import TempsEcran as T
    apps = _sur(lambda: T.donnees_jour()[0], []) or []
    try:
        import UsageClaude as UC
        c = UC.lire_cache().get("d", {})
        claude = {"5h": UC.pct(c.get("five_hour")), "7j": UC.pct(c.get("seven_day")), "reset": _sur(lambda: UC.heure_reset(c.get("five_hour")), "")}
    except Exception: claude = {}
    masques = len((_json("~/.local/state/waybar-masques.json", {}) or {}).get("caches", []))
    dictee_on = subprocess.run(["pgrep", "-f", "Dictee.py demon|arecord.*dictee|pw-record.*dictee"], capture_output=True).returncode == 0
    return {"cyber": "Cyber" in cfg, "apps": apps, "ecran": sum(s for _, s in apps), "claude": claude, "masques": masques,
            "dictee": _sur(lambda: __import__("Dictee").reglages(), {}) or {}, "dictee_on": dictee_on}


# ── 🩺 Santé
def sante():
    import Resume as R
    s = _sur(R.sante, (0, 0, 0, "😐")) or (0, 0, 0, "😐")
    sess = _sur(lambda: subprocess.run(["python3", os.path.join(U, "Session.py"), "etat"], capture_output=True, text=True, timeout=5).stdout.strip(), "")
    bats = []
    for b in ("BAT0", "BAT1"):
        try: bats.append((b, int(open(f"/sys/class/power_supply/{b}/capacity").read())))
        except OSError: pass
    return {"score": s[0], "humeur": s[3], "maj": s[2], "session": sess == "oui", "bats": bats, "bat_txt": _sur(lambda: __import__("Batteries").resume(), "")}


def duree(s):
    s = int(s); h, m = divmod(s // 60, 60)
    return f"{h} h {m:02d}" if h else f"{m} min"
