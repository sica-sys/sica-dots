#!/usr/bin/env python3
"""🃏 Révisions : tes cartes à répétition espacée, sans Anki (fenêtre GTK3, 100 % sur le PC)
   Revisions.py            → ouvre les révisions (cartes à revoir aujourd'hui)
Tes cartes viennent de ~/Documents/anki/<paquet>/<chapitre> (une carte par ligne : Question;Réponse). Elles sont LUES sans jamais être modifiées,
puis copiées dans la mémoire de l'appli : elles restent même si le dossier disparaît. Tes ajouts et corrections sont gardés à part.
Mémoire : ~/.local/share/atelier-code/revisions/etat.json · cartes ajoutées (texte, même format) : ~/.local/share/atelier-code/revisions/mes_cartes/
Réponses TOLÉRANTES : accents, majuscules, ponctuation, petites fautes et mots en plus ne te pénalisent pas ; c'est toi qui choisis la note à la fin."""
import os, sys, re, json, time, random, hashlib, difflib, unicodedata, threading, subprocess, importlib.util
import datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.expanduser("~/Documents/anki")
DATA = os.path.expanduser("~/.local/share/atelier-code/revisions")
ETAT = os.path.join(DATA, "etat.json")
NOMS_PAQUETS = {"cybersecurite": "🛡️ Cybersécurité", "resaux": "🌐 Réseaux", "reseaux": "🌐 Réseaux", "linux": "🐧 Linux",
                "developpement": "💻 Développement", "perso": "✏️ Mes cartes", "divers": "📚 Divers"}
EXT_OK = {"", ".txt", ".csv", ".tsv", ".md"}
GRADES = {1: "Raté", 2: "Difficile", 3: "Bien", 4: "Facile"}
NOUVELLES_CHOIX = [5, 10, 20, 30, 50, 80, 100]


# ═══════════════════════════ lecture des cartes ═══════════════════════════
def cle_naturelle(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s)]


def id_carte(paquet, question):
    return hashlib.sha1((paquet + "\x00" + question.strip()).encode("utf-8")).hexdigest()[:12]


def lire_fichier(chemin):
    """→ [(question, réponse)] : coupe au PREMIER « ; » (les réponses de code en contiennent), ignore titres, vides et commentaires"""
    try:
        with open(chemin, "rb") as f: brut = f.read(2_000_000)
    except OSError:
        return []
    texte = brut.decode("utf-8", "replace").lstrip("\ufeff")
    out = []
    for ligne in texte.replace("\r", "").split("\n"):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or ";" not in ligne: continue
        q, a = ligne.split(";", 1)
        q, a = q.strip(), a.strip()
        if q and a: out.append((q, a))
    return out


def importer(dossier=None):
    """→ liste de cartes {id, paquet, chap, q, a} : un paquet = le dossier de 1er niveau, un chapitre = le fichier"""
    dossier = dossier or SOURCE
    cartes, vus = [], set()
    if not os.path.isdir(dossier): return cartes
    for racine, sous, fichiers in os.walk(dossier):
        sous[:] = sorted((d for d in sous if not d.startswith(".")), key=cle_naturelle)
        rel = os.path.relpath(racine, dossier)
        paquet = "divers" if rel == "." else rel.split(os.sep)[0]
        for nom in sorted(fichiers, key=cle_naturelle):
            if nom.startswith(".") or os.path.splitext(nom)[1].lower() not in EXT_OK: continue
            for q, a in lire_fichier(os.path.join(racine, nom)):
                cid = id_carte(paquet, q)
                if cid in vus: continue
                vus.add(cid)
                cartes.append({"id": cid, "paquet": paquet, "chap": os.path.splitext(nom)[0], "q": q, "a": a})
    return cartes


def nom_paquet(p):
    return NOMS_PAQUETS.get(p.lower(), "📚 " + p.replace("_", " ").capitalize())


# ═══════════════════════════ correction tolérante ═══════════════════════════
VIDES = set("le la les l un une des du de d et ou en a au aux pour par sur dans avec sans qui que quoi est sont ce cet cette ces se sa son ses leur leurs "
            "il elle on ne pas plus comme entre vers sous chez the of and or is are to in y qu s c n t".split())


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def jetons(s):
    s = sans_accents(s.lower())
    return [t for t in re.findall(r"[a-z0-9]+", s) if t not in VIDES]


def _egaux(a, b):
    if a == b: return True
    if len(a) >= 6 and len(b) >= 6:                                    # petites fautes de frappe seulement sur les longs mots
        if difflib.SequenceMatcher(None, a, b).ratio() >= 0.86: return True
        if a.rstrip("sx") == b.rstrip("sx"): return True               # pluriel
    return False


def _compact(s):
    s = sans_accents(s.lower()).replace("'", '"').replace("`", '"')
    s = re.sub(r"\s+", "", s)
    return s.rstrip(";.")


def est_code(attendu):
    a = attendu.strip().rstrip(".;")
    return len(a.split()) <= 8 and bool(re.search(r"[#\[\]{}()=<>/\\*$@]|^\.\w|\s\.\w|\w\.\w|\w:\s?\S", a)) \
        and not re.search(r"[A-Za-zÀ-ÿ]{4,} [A-Za-zÀ-ÿ]{4,} [A-Za-zÀ-ÿ]{4,}", a)


def juger(saisie, attendu, question=""):
    """→ ("juste" | "presque" | "faux", score 0-1). Tolérante : accents, casse, ponctuation, mots en plus, petites fautes.
    Les mots de la question repris dans ta réponse (« le protocole http ») ne comptent pas comme des mots en trop."""
    if not saisie.strip(): return "faux", 0.0
    if _compact(saisie) == _compact(attendu): return "juste", 1.0
    if est_code(attendu):
        r = difflib.SequenceMatcher(None, _compact(saisie), _compact(attendu)).ratio()
        return ("juste" if r >= 0.93 else "presque" if r >= 0.8 else "faux"), r
    att, sai = jetons(attendu), jetons(saisie)
    deja = set(jetons(question)) - set(att)
    sai = [t for t in sai if t not in deja] or sai
    if not att or not sai: return "faux", 0.0
    restant = list(sai); trouves = 0
    for t in att:
        for u in restant:
            if _egaux(t, u): trouves += 1; restant.remove(u); break
    rappel = trouves / len(att)
    precision = trouves / len(sai)
    f = 0.0 if trouves == 0 else 2 * rappel * precision / (rappel + precision)
    if f >= 0.8: return "juste", f
    if f >= 0.5: return "presque", f
    return "faux", f


# ═══════════════════════════ planning (SM-2 simplifié, comme Anki) ═══════════════════════════
def aujourdhui():
    return dt.date.today().toordinal()


def nouvel_etat():
    return {"ef": 2.5, "iv": 0, "reps": 0, "due": 0, "lapses": 0, "vu": 0}


def calculer(e, grade, echoue_session=False, today=None):
    """→ nouvel état de la carte après la note (1 raté · 2 difficile · 3 bien · 4 facile)"""
    today = today or aujourdhui()
    n = dict(e)
    if not n.get("vu"): n["vu"] = today
    if grade == 1:
        n["lapses"] = n.get("lapses", 0) + 1; n["ef"] = max(1.3, n["ef"] - 0.2); n["reps"] = 0; n["iv"] = 0; n["due"] = today
        return n
    if echoue_session:                                   # revue après un « raté » le même jour : on repart à 1 jour
        n["iv"] = 2 if grade == 4 else 1; n["reps"] = 1
    else:
        iv, reps, ef = n["iv"], n["reps"], n["ef"]
        if grade == 2:
            n["iv"] = max(iv + 1, round(iv * 1.2)) if reps else 1; n["ef"] = max(1.3, ef - 0.15)   # au moins +1 jour (avant : bloqué à 1 jour)
        elif grade == 3:
            n["iv"] = 1 if reps == 0 else 3 if reps == 1 else max(iv + 1, round(iv * ef))
        else:
            n["iv"] = 4 if reps == 0 else max(iv + 2, round(iv * ef * 1.3)); n["ef"] = min(3.0, ef + 0.15)
        n["reps"] = reps + 1
    n["due"] = today + n["iv"]
    return n


def proposer(e, echoue_session=False):
    """libellés des 4 boutons : combien de temps avant de revoir la carte"""
    out = {1: "bientôt"}
    for g in (2, 3, 4):
        iv = calculer(e, g, echoue_session)["iv"]
        out[g] = "1 jour" if iv == 1 else f"{iv} jours" if iv < 60 else f"{round(iv / 30)} mois"
    return out


# ═══════════════════════════ mémoire ═══════════════════════════
def focus_etape():
    """🗺️ paquets de l'étape DevOps en cours (ParcoursDevops.py) → ensemble de noms en minuscules ; vide = pas de filtre"""
    if not os.path.exists(os.path.expanduser("~/.local/share/atelier-code/devops-etat.json")): return set()
    try:
        spec = importlib.util.spec_from_file_location("parcours_devops_rev", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ParcoursDevops.py"))
        PD = importlib.util.module_from_spec(spec); spec.loader.exec_module(PD)
        f = PD.focus(); return {x.strip().lower() for x in f["focus"] + [f["paquet"]]}
    except Exception:
        return set()


class Etat:
    def __init__(self, chemin=None, dossier_perso=None):
        self.chemin = chemin or ETAT
        self.dossier_perso = dossier_perso or os.path.join(os.path.dirname(self.chemin), "mes_cartes")
        self.d = {"cartes": {}, "import": {}, "perso": [], "mod": {}, "caches": [], "jours": {}, "reglages": {"nouvelles": 20}}
        try:
            with open(self.chemin, encoding="utf-8") as f: lu = json.load(f)
            if isinstance(lu, dict):
                for k in self.d:
                    if isinstance(lu.get(k), type(self.d[k])): self.d[k] = lu[k]
        except (OSError, ValueError):
            pass

    def sauver(self):
        try:
            os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
            tmp = self.chemin + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: json.dump(self.d, f, ensure_ascii=False)
            os.replace(tmp, self.chemin)
            os.makedirs(self.dossier_perso, exist_ok=True)               # copie lisible des cartes ajoutées (même format que tes fichiers)
            par = {}
            for c in self.d["perso"]: par.setdefault(c["paquet"], []).append(c)
            for p, cs in par.items():
                with open(os.path.join(self.dossier_perso, re.sub(r"[^\w-]+", "_", p) + ".txt"), "w", encoding="utf-8") as f:
                    f.write("".join(f"{c['q'].replace(';', ',')};{c['a']}\n" for c in cs))
        except OSError:
            pass

    # ----- cartes -----
    def fusionner(self, importees):
        """ajoute les nouvelles cartes du dossier ; celles déjà connues restent (même si le fichier disparaît) → nombre de nouvelles"""
        n = 0
        for c in importees:
            if c["id"] not in self.d["import"]: self.d["import"][c["id"]] = {k: c[k] for k in ("paquet", "chap", "q", "a")}; n += 1
        if n: self.sauver()
        return n

    def cartes(self):
        out = []
        for cid, c in self.d["import"].items():
            if cid in self.d["caches"]: continue
            m = self.d["mod"].get(cid, {})
            out.append({"id": cid, "paquet": c["paquet"], "chap": c["chap"], "q": m.get("q", c["q"]), "a": m.get("a", c["a"])})
        for c in self.d["perso"]:
            out.append({"id": c["id"], "paquet": c["paquet"], "chap": c.get("chap", "ajoutée"), "q": c["q"], "a": c["a"]})
        return out

    def ajouter(self, paquet, q, a):
        q, a = q.strip(), a.strip()
        if not q or not a: return None
        cid = "p" + id_carte(paquet, q)
        if any(c["id"] == cid for c in self.d["perso"]): return None
        self.d["perso"].append({"id": cid, "paquet": paquet.strip() or "perso", "chap": "ajoutée", "q": q, "a": a}); self.sauver(); return cid

    def modifier(self, cid, q, a):
        q, a = q.strip(), a.strip()
        if not q or not a: return False
        for c in self.d["perso"]:
            if c["id"] == cid: c["q"], c["a"] = q, a; self.sauver(); return True
        if cid in self.d["import"]: self.d["mod"][cid] = {"q": q, "a": a}; self.sauver(); return True
        return False

    def masquer(self, cid):
        if cid.startswith("p"): self.d["perso"] = [c for c in self.d["perso"] if c["id"] != cid]
        elif cid not in self.d["caches"]: self.d["caches"].append(cid)
        self.sauver()

    # ----- planning -----
    def etat_carte(self, cid): return self.d["cartes"].get(cid)

    def noter(self, cid, grade, echoue_session=False, today=None):
        today = today or aujourdhui()
        e = calculer(self.d["cartes"].get(cid) or nouvel_etat(), grade, echoue_session, today)
        self.d["cartes"][cid] = e
        j = self.d["jours"].setdefault(str(today), {"n": 0, "ok": 0})
        j["n"] += 1; j["ok"] += 1 if grade > 1 else 0
        self.sauver(); return e

    def nouvelles_vues_aujourdhui(self, paquet=None, cartes=None, today=None):
        today = today or aujourdhui(); ids = None
        if paquet is not None: ids = {c["id"] for c in (cartes or self.cartes()) if c["paquet"] == paquet}
        return sum(1 for cid, e in self.d["cartes"].items() if e.get("vu") == today and (ids is None or cid in ids))

    def limite(self): return int(self.d["reglages"].get("nouvelles", 20))

    def file(self, paquet=None, today=None, rng=None, cartes=None, focus=None):
        """→ (à revoir, nouvelles) pour aujourd'hui, listes de cartes.
        🗺️ mode étape : en session « tous les paquets », les NOUVELLES cartes ne viennent que des paquets de l'étape DevOps en cours ;
        les cartes à revoir viennent toujours de partout (on n'oublie rien). Un paquet choisi à la main n'est pas filtré."""
        today = today or aujourdhui(); rng = rng or random
        toutes = cartes if cartes is not None else self.cartes()
        if focus is None and not paquet: focus = focus_etape()
        revoir, nouvelles = [], {}
        for c in toutes:
            if paquet and c["paquet"] != paquet: continue
            e = self.d["cartes"].get(c["id"])
            if e is None:
                if focus and c["paquet"].strip().lower() not in focus: continue
                nouvelles.setdefault(c["paquet"], []).append(c)
            elif e["due"] <= today: revoir.append(c)
        rng.shuffle(revoir)
        nv = []
        for p, cs in nouvelles.items():                         # la limite de nouvelles s'applique par paquet
            reste = max(0, self.limite() - self.nouvelles_vues_aujourdhui(p, toutes, today)); nv += cs[:reste]
        return revoir, nv

    def serie(self, today=None):
        today = today or aujourdhui(); d = today if str(today) in self.d["jours"] else today - 1; n = 0
        while str(d) in self.d["jours"] and self.d["jours"][str(d)]["n"] > 0: n += 1; d -= 1
        return n

    def stats(self, today=None, cartes=None):
        today = today or aujourdhui(); toutes = cartes if cartes is not None else self.cartes()
        par = {}
        for c in toutes:
            s = par.setdefault(c["paquet"], {"total": 0, "nouvelles": 0, "apprentissage": 0, "jeunes": 0, "mures": 0, "dues": 0})
            s["total"] += 1; e = self.d["cartes"].get(c["id"])
            if e is None: s["nouvelles"] += 1
            else:
                s["mures" if e["iv"] >= 21 else "jeunes" if e["iv"] > 0 else "apprentissage"] += 1
                if e["due"] <= today: s["dues"] += 1
        j30 = [self.d["jours"].get(str(today - i), {"n": 0, "ok": 0}) for i in range(30)]
        n, ok = sum(x["n"] for x in j30), sum(x["ok"] for x in j30)
        return {"paquets": par, "reponses30": n, "reussite30": round(100 * ok / n) if n else 0, "serie": self.serie(today),
                "semaine": [self.d["jours"].get(str(today - i), {"n": 0})["n"] for i in range(6, -1, -1)]}

    def bilan_jours(self, n=7, today=None):
        """[(date, réussies, ratées)] des n derniers jours, du plus ancien au plus récent (ratée = note 1)"""
        today = today or aujourdhui(); out = []
        for i in range(n - 1, -1, -1):
            j = self.d["jours"].get(str(today - i), {"n": 0, "ok": 0}); out.append((today - i, j["ok"], j["n"] - j["ok"]))
        return out

    def prochaine(self, today=None):
        today = today or aujourdhui()
        futures = [e["due"] for e in self.d["cartes"].values() if e["due"] > today]
        if not futures: return None
        p = min(futures); return p - today, sum(1 for d in futures if d == p)


# ═══════════════════════════ IA locale (même moteur que l'Atelier de code) ═══════════════════════════
def charger_atelier():
    spec = importlib.util.spec_from_file_location("atelier_code", os.path.join(ICI, "Atelier.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


_sv = importlib.util.spec_from_file_location("suivi_ia", os.path.join(ICI, "SuiviIA.py")); SuiviIA = importlib.util.module_from_spec(_sv); _sv.loader.exec_module(SuiviIA)


def prompt_explication(c):
    return (f"Carte de révision.\nQuestion : {c['q']}\nBonne réponse : {c['a']}\n"
            "Explique-moi simplement, en français, pourquoi c'est la bonne réponse, avec un petit exemple concret. 6 lignes maximum.")


def prompt_juge(c, saisie):
    return (f"Carte de révision.\nQuestion : {c['q']}\nRéponse attendue : {c['a']}\nRéponse de l'élève : {saisie}\n"
            "L'élève a-t-il dit la même chose que la réponse attendue, même avec d'autres mots ou une phrase complète ? "
            "Commence ta réponse par UN seul mot : OUI (même sens), PRESQUE (sens proche mais incomplet) ou NON. "
            "Puis une seule phrase d'explication en français.")


def prompt_cartes(texte):
    return ("À partir du texte de cours ci-dessous, écris 8 à 12 cartes de révision en français, UNE PAR LIGNE, au format exact  Question;Réponse\n"
            "Règles : la réponse fait 1 à 6 mots (termes exacts du cours), pas de numérotation, pas de tiret, aucun texte avant ou après, pas de point-virgule dans la question.\n\n"
            f"Texte :\n{texte[:6000]}")


def extraire_cartes(sortie):
    out = []
    for l in sortie.replace("\r", "").split("\n"):
        l = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip()
        if ";" not in l: continue
        q, a = l.split(";", 1)
        if q.strip() and a.strip(): out.append((q.strip(), a.strip()))
    return out[:20]


# ═══════════════════════════ fenêtre ═══════════════════════════
EXTRA_CSS = """
.face { font-size: 20px; font-weight: 700; }
.reponse { font-size: 17px; color: #d7fff0; }
.chap { color: #9b98ad; font-size: 11px; }
.juste { color: #5dcaa5; font-weight: 700; } .presque { color: #f2c06b; font-weight: 700; } .faux { color: #f06a6a; font-weight: 700; }
button.note { padding: 8px 16px; font-weight: 700; }
button.note-1 { border-color: #f06a6a; } button.note-2 { border-color: #f2c06b; } button.note-3 { border-color: #5dcaa5; } button.note-4 { border-color: #4f9cf9; }
button.suggere { background-color: alpha(#c678dd, 0.32); }
.cote { background-color: alpha(white, 0.03); border-right: 1px solid alpha(white, 0.06); }
.r-lab { color: #a29cb8; font-size: 11.5px; font-weight: 800; letter-spacing: 1px; }
.r-sous { color: #a29cb8; font-size: 12px; }
.b-rev, .b-neu, .b-zero { font-family: monospace; font-size: 11px; font-weight: bold; border-radius: 6px; padding: 0 6px; }
.b-rev { background-color: alpha(#fab387, 0.18); color: #fab387; } .b-neu { background-color: alpha(#89b4fa, 0.18); color: #89b4fa; } .b-zero { color: #5f5878; }
progressbar.mini trough, progressbar.mini progress { min-height: 4px; border-radius: 3px; }
progressbar.mini progress { background-color: #a6e3a1; }
progressbar.sess trough, progressbar.sess progress { min-height: 8px; border-radius: 5px; }
progressbar.sess progress { background-color: #c678dd; }
.stat-carte { background-color: alpha(white, 0.08); border-radius: 12px; }
button.ou { border: none; background-color: transparent; padding: 5px 9px; }
button.ou:hover { background-color: alpha(white, 0.06); }
button.ou label { font-weight: normal; }
.fc { background-image: linear-gradient(160deg, alpha(#c678dd, 0.10), alpha(white, 0.03)); border: 1px solid alpha(#c678dd, 0.25); border-radius: 18px; }
.face { font-size: 24px; }
button.go { background-color: #c678dd; border-color: #c678dd; border-radius: 12px; padding: 8px 16px; }
button.go label { color: #1b1029; font-weight: bold; }
entry { border-radius: 12px; padding: 8px 12px; }
.juste, .presque, .faux { border-radius: 12px; padding: 8px 12px; }
.juste { background-color: alpha(#a6e3a1, 0.12); color: #a6e3a1; } .presque { background-color: alpha(#f9e2af, 0.12); color: #f9e2af; } .faux { background-color: alpha(#f38ba8, 0.12); color: #f38ba8; }
.reponse { border-left: 3px solid #a6e3a1; padding-left: 12px; font-size: 17px; }
button.note { border: none; border-radius: 12px; padding: 9px; }
button.note-1 { background-color: alpha(#f38ba8, 0.18); } button.note-1 label { color: #f38ba8; }
button.note-2 { background-color: alpha(#fab387, 0.18); } button.note-2 label { color: #fab387; }
button.note-3 { background-color: alpha(#a6e3a1, 0.16); } button.note-3 label { color: #a6e3a1; }
button.note-4 { background-color: alpha(#89b4fa, 0.18); } button.note-4 label { color: #89b4fa; }
button.note.suggere { border: 2px solid #ece9f5; }
.bil-case { background-color: alpha(white, 0.06); border: 1px solid alpha(white, 0.10); border-radius: 4px; padding: 10px; }
progressbar.bil-barre trough { background-color: alpha(#f38ba8, 0.55); }
"""


def fenetre():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("atelier-revisions")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    at = charger_atelier()
    etat = Etat()
    nouvelles_fichiers = etat.fusionner(importer())

    class App:
        def __init__(self):
            self.paquet = None; self.file = []; self.libre = False; self.carte = None; self.revele = False; self.echecs = set()
            self.verdict = ""; self.vues = 0; self.flux = None; self.boutons_note = {}; self.s_ok = self.s_ko = 0
            css = at.teinter_css(at.CSS + EXTRA_CSS); p = Gtk.CssProvider()
            try: p.load_from_data(css.encode())
            except Exception:
                bon = ""
                for regle in re.findall(r"[^{}]+\{[^{}]*\}", css):
                    try: Gtk.CssProvider().load_from_data(regle.encode()); bon += regle
                    except Exception: pass
                p = Gtk.CssProvider()
                try: p.load_from_data(bon.encode())
                except Exception: pass
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            self.win = Gtk.Window(title="Révisions"); self.win.set_default_size(1100, 760)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Révisions Sica")
            b = Gtk.Button(label="❓"); b.connect("clicked", self.aide); hb.pack_start(b); self.win.set_titlebar(hb)
            racine = Gtk.Box(orientation=V); self.win.add(racine)
            corps = Gtk.Box(orientation=H); racine.pack_start(corps, True, True, 0)
            corps.pack_start(self.cote(), False, False, 0)
            self.pile = Gtk.Stack(); self.pile.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.pile.add_named(self.centre(), "cartes"); corps.pack_start(self.pile, True, True, 0)
            self.barre = self.cls(Gtk.Label(label=""), "muted", "barre"); self.barre.set_xalign(0)
            for m in ("start",): self.barre.set_margin_start(12)
            self.barre.set_margin_top(6); self.barre.set_margin_bottom(6); racine.pack_start(self.barre, False, False, 0)

        def cls(self, w, *n):
            for x in n: w.get_style_context().add_class(x)
            return w

        def lbl(self, t="", *n, wrap=True):
            l = Gtk.Label(label=t); l.set_xalign(0); l.set_line_wrap(wrap); return self.cls(l, *n)

        def graphe(self, n, hauteur, legende=True):
            """barres empilées : vert = réussies, rouge = ratées ; n derniers jours"""
            z = Gtk.DrawingArea(); z.set_size_request(-1, hauteur + (16 if legende else 0))
            JOURS = "LMMJVSD"
            def dessin(w, cr):
                W = w.get_allocated_width(); d = etat.bilan_jours(n); mx = max([ok + ko for _, ok, ko in d] + [1])
                pas_ = W / n; lb = max(4, pas_ * 0.62)
                for i, (jour, ok, ko) in enumerate(d):
                    x = i * pas_ + (pas_ - lb) / 2; h_ok, h_ko = hauteur * ok / mx, hauteur * ko / mx
                    if ok + ko == 0:
                        cr.set_source_rgba(1, 1, 1, 0.08); cr.rectangle(x, hauteur - 2, lb, 2); cr.fill()
                    cr.set_source_rgb(0.65, 0.89, 0.63); cr.rectangle(x, hauteur - h_ok, lb, h_ok); cr.fill()
                    cr.set_source_rgb(0.95, 0.55, 0.66); cr.rectangle(x, hauteur - h_ok - h_ko, lb, h_ko); cr.fill()
                    if legende:
                        t = JOURS[dt.date.fromordinal(jour).weekday()] if n <= 7 else str(dt.date.fromordinal(jour).day)
                        cr.set_source_rgba(0.66, 0.64, 0.74, 1); cr.select_font_face("Sans", 0, 0); cr.set_font_size(10)
                        e = cr.text_extents(t); cr.move_to(x + lb / 2 - e.width / 2 - e.x_bearing, hauteur + 13); cr.show_text(t)
            z.connect("draw", dessin); return z

        def anneau(self, taille=54):
            import math
            z = Gtk.DrawingArea(); z.set_size_request(taille, taille); self.ring = {"pct": 0, "txt": ""}
            def dessin(_w, cr):
                r, c = taille / 2 - 5, taille / 2
                cr.set_line_width(7); cr.set_source_rgba(1, 1, 1, 0.1); cr.arc(c, c, r, 0, 2 * math.pi); cr.stroke()
                if self.ring["pct"] > 0:
                    cr.new_path(); cr.set_source_rgb(0.98, 0.70, 0.53)
                    cr.arc(c, c, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(self.ring["pct"], 100) / 100); cr.stroke()
                cr.new_path(); cr.set_source_rgb(0.93, 0.91, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(13)
                e = cr.text_extents(self.ring["txt"]); cr.move_to(c - e.width / 2 - e.x_bearing, c + e.height / 2); cr.show_text(self.ring["txt"])
            z.connect("draw", dessin); self.z_ring = z; return z

        def cote(self):
            c = self.cls(Gtk.Box(orientation=V, spacing=10), "cote"); c.set_size_request(260, -1); c.set_border_width(12)
            c.pack_start(self.lbl("PAQUETS", "r-lab"), False, False, 0)
            self.liste = Gtk.ListBox(); self.liste.connect("row-selected", self.paquet_choisi); self.rows = []
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste); c.pack_start(sc, True, True, 0)
            st = self.cls(Gtk.EventBox(), "stat-carte"); sb = Gtk.Box(spacing=10); sb.set_border_width(10); st.add(sb)
            sb.pack_start(self.anneau(), False, False, 0)
            self.stat = self.lbl("", "r-sous"); self.stat.set_use_markup(True); sb.pack_start(self.stat, True, True, 0)
            c.pack_start(st, False, False, 0)
            ev = Gtk.EventBox(); ev.set_tooltip_text("✅ réussies (vert) / ❌ ratées (rouge), 7 derniers jours · clic = 📊 Statistiques")
            ev.connect("button-press-event", lambda *_: self.stats()); self.mini = self.graphe(7, 48, legende=False); ev.add(self.mini)
            c.pack_start(ev, False, False, 0)
            c.pack_start(self.lbl("OUTILS", "r-lab"), False, False, 2)
            for texte, fn in (("➕  Ajouter une carte", self.ajouter), ("🧠  Créer des cartes avec l'IA", self.creer_ia), ("📊  Statistiques", self.stats),
                              ("🔄  Relire mes fichiers", self.relire), ("⚙️  Nouvelles par jour", self.reglage)):
                b = self.cls(Gtk.Button(label=texte), "ou"); b.get_child().set_xalign(0); b.connect("clicked", fn); c.pack_start(b, False, False, 0)
                if "Nouvelles" in texte: self.b_reglage = b
            self.b_reglage.set_label(f"⚙️  Nouvelles par jour : {etat.limite()} ▾"); self.b_reglage.get_child().set_xalign(0)
            return c

        def centre(self):
            c = Gtk.Box(orientation=V, spacing=12); c.set_border_width(18)
            self.entete = self.lbl("", "r-lab"); c.pack_start(self.entete, False, False, 0)
            self.sess = self.cls(Gtk.ProgressBar(), "sess"); c.pack_start(self.sess, False, False, 0)
            ev = self.cls(Gtk.EventBox(), "fc"); carte = Gtk.Box(orientation=V, spacing=14); carte.set_border_width(22); ev.add(carte)
            self.chap = self.lbl("", "chap"); carte.pack_start(self.chap, False, False, 0)
            self.face = self.lbl("", "face"); self.face.set_selectable(True); carte.pack_start(self.face, False, False, 0)
            self.saisie_box = Gtk.Box(spacing=8)
            self.entree = Gtk.Entry(); self.entree.set_placeholder_text("Ta réponse (Entrée) — ou laisse vide pour juste retourner la carte")
            self.entree.connect("activate", self.reveler)
            self.b_reveler = self.cls(Gtk.Button(label="Afficher ⏎"), "go"); self.b_reveler.connect("clicked", self.reveler)
            self.saisie_box.pack_start(self.entree, True, True, 0); self.saisie_box.pack_start(self.b_reveler, False, False, 0)
            carte.pack_start(self.saisie_box, False, False, 0)
            self.verdict_lbl = self.lbl(""); carte.pack_start(self.verdict_lbl, False, False, 0)
            self.rep = self.lbl("", "reponse"); self.rep.set_selectable(True); carte.pack_start(self.rep, False, False, 0)
            c.pack_start(ev, False, False, 0)
            self.bilan = Gtk.Box(orientation=V, spacing=8); duo = Gtk.Box(spacing=8, homogeneous=True); self.bilan.pack_start(duo, False, False, 0)
            self.b_ok, self.b_ko = Gtk.Label(), Gtk.Label()
            for l, cl in ((self.b_ok, "bil-ok"), (self.b_ko, "bil-ko")):
                l.set_use_markup(True); l.set_justify(Gtk.Justification.CENTER); e = self.cls(Gtk.EventBox(), "bil-case"); e.add(l); duo.pack_start(e, True, True, 0)
            self.b_cases = Gtk.Label(); self.b_cases.set_use_markup(True); self.b_cases.set_xalign(0); self.b_cases.set_line_wrap(True)
            self.bilan.pack_start(self.b_cases, False, False, 0); self.bilan.set_no_show_all(True)
            c.pack_start(self.bilan, False, False, 0)
            self.notes_box = Gtk.Box(spacing=8, homogeneous=True)
            for g in (1, 2, 3, 4):
                b = self.cls(Gtk.Button(label=""), "note", f"note-{g}"); b.connect("clicked", lambda _b, g=g: self.noter(g)); self.notes_box.pack_start(b, True, True, 0); self.boutons_note[g] = b
            c.pack_start(self.notes_box, False, False, 0)
            self.info = self.lbl("", wrap=True); self.info.set_selectable(True); c.pack_start(self.info, False, False, 0)
            act = Gtk.Box(spacing=8)
            self.b_mod = Gtk.Button(label="✏️ Modifier"); self.b_mod.connect("clicked", self.modifier)
            self.b_cache = Gtk.Button(label="🗑 Retirer"); self.b_cache.connect("clicked", self.retirer)
            self.b_ia = self.cls(Gtk.Button(label="🧠 Expliquer (IA)"), "ia"); self.b_ia.connect("clicked", self.ia)
            self.b_juge = self.cls(Gtk.Button(label="🧠 Même sens ? (IA)"), "ia"); self.b_juge.connect("clicked", self.juge)
            self.b_juge.set_tooltip_text("Le correcteur compare les mots ; ton IA locale compare le sens (phrases complètes, synonymes)")
            self.b_libre = Gtk.Button(label="🔁 Tout le paquet (libre)"); self.b_libre.connect("clicked", self.mode_libre)
            for b in (self.b_mod, self.b_cache, self.b_ia, self.b_juge): act.pack_start(b, False, False, 0)
            act.pack_end(self.b_libre, False, False, 0); c.pack_start(act, False, False, 0)
            self.suivi = SuiviIA.creer(at, Gtk, GLib, lambda: prompt_explication(self.carte) + (f"\nRéponse de l'élève : {self.saisie_cur}\n" if getattr(self, "saisie_cur", "") else ""),
                                       lambda: (lambda t: t[1:].strip() if t.startswith("🧠") else "")(self.info.get_text()), self.b_ia)
            c.pack_start(self.suivi, False, False, 0)
            return c

        # ───── démarrage ─────
        def demarrer(self):
            self.win.show_all(); self.remplir_paquets()
            self.liste.select_row(self.liste.get_row_at_index(0))
            if not self.file and self.carte is None: self.construire(None)
            if self.carte: self.entree.grab_focus()          # Entrée marche tout de suite (la liste prenait le clavier)
            Gtk.main()

        def remplir_paquets(self):
            for r in self.liste.get_children(): self.liste.remove(r)
            self.rows = []; paquets = []
            for c in etat.cartes():
                if c["paquet"] not in paquets: paquets.append(c["paquet"])
            self.noms = [None] + paquets
            for p in self.noms:
                row = Gtk.ListBoxRow(); vb = Gtk.Box(orientation=V, spacing=4); vb.set_border_width(5)
                bx = Gtk.Box(spacing=4); vb.pack_start(bx, False, False, 0)
                n = Gtk.Label(label="📚 Tous les paquets" if p is None else nom_paquet(p)); n.set_xalign(0); n.set_ellipsize(3)
                lr, ln = Gtk.Label(), Gtk.Label(); pb = self.cls(Gtk.ProgressBar(), "mini")
                bx.pack_start(n, True, True, 0); bx.pack_start(lr, False, False, 0); bx.pack_start(ln, False, False, 0); vb.pack_start(pb, False, False, 0)
                row.add(vb); self.liste.add(row); self.rows.append((lr, ln, pb))
            self.liste.show_all(); self.maj_stat()

        def maj_stat(self):
            s = etat.stats(); tot = sum(x["total"] for x in s["paquets"].values()); vues = tot - sum(x["nouvelles"] for x in s["paquets"].values())
            auj = etat.d["jours"].get(str(aujourdhui()), {"n": 0})["n"]
            ok = etat.d["jours"].get(str(aujourdhui()), {"ok": 0}).get("ok", 0); ko = auj - ok
            self.stat.set_markup(f"<b><span foreground='#ece9f5'>Série de {s['serie']} jour(s)</span></b>\naujourd'hui : {auj} réponse(s)\n"
                                 f"<span foreground='#a6e3a1'><b>✅ {ok} réussie{'s' if ok > 1 else ''}</b></span> · <span foreground='#f38ba8'><b>❌ {ko} ratée{'s' if ko > 1 else ''}</b></span>\n{vues} cartes vues sur {tot}")
            if hasattr(self, "mini"): self.mini.queue_draw()
            self.ring["pct"] = min(100, 100 * auj / max(1, etat.limite())); self.ring["txt"] = f"{s['serie']} j"; self.z_ring.queue_draw()
            self.barre.set_text("Entrée = afficher la réponse   ·   1 Raté  2 Difficile  3 Bien  4 Facile   ·   Échap = quitter")
            for i, p in enumerate(getattr(self, "noms", [])):
                revoir, nv = etat.file(p); lr, ln, pb = self.rows[i]
                lr.set_text(str(len(revoir))); ln.set_text(str(len(nv)))
                for w, cl in ((lr, "b-rev" if revoir else "b-zero"), (ln, "b-neu" if nv else "b-zero")):
                    ctx = w.get_style_context(); [ctx.remove_class(x) for x in ("b-rev", "b-neu", "b-zero")]; ctx.add_class(cl)
                pk = [x for k, x in s["paquets"].items() if p is None or k == p]
                t_, n_ = sum(x["total"] for x in pk), sum(x["nouvelles"] for x in pk)
                pb.set_fraction((t_ - n_) / t_ if t_ else 0); pb.set_tooltip_text(f"{t_ - n_} cartes vues sur {t_}")

        def paquet_choisi(self, _lb, row):
            if row is None: return
            self.libre = False; self.construire(self.noms[row.get_index()])

        def construire(self, paquet):
            self.paquet = paquet; self.echecs = set(); self.s_ok = self.s_ko = 0; self.bilan.set_visible(False)
            if hasattr(self, "pile"): self.pile.set_visible_child_name("cartes")
            if self.libre:
                tout = [c for c in etat.cartes() if paquet is None or c["paquet"] == paquet]; random.shuffle(tout); self.file = tout
            else:
                revoir, nv = etat.file(paquet); self.file = revoir + nv
            self.total_sess = max(1, len(self.file)); self.suivante()

        def compteurs(self):
            d = etat.d["cartes"]; today = aujourdhui()
            nb = sum(1 for c in self.file if c["id"] in d and d[c["id"]]["due"] <= today); return nb, len(self.file) - nb

        def suivante(self):
            if self.flux: self.flux["stop"] = True
            self.revele = False; self.verdict = ""
            self.entree.set_text(""); self.verdict_lbl.set_text(""); self.rep.set_text(""); self.info.set_text(""); self.rep.set_visible(False); self.verdict_lbl.set_visible(False)
            for b in self.boutons_note.values(): b.set_visible(False)
            if not self.file:
                self.carte = None; self.fin(); return
            self.carte = self.file.pop(0); c = self.carte
            nb, nn = self.compteurs()
            nom = "Tous les paquets" if self.paquet is None else nom_paquet(self.paquet)
            fait = max(0, getattr(self, "total_sess", 1) - len(self.file) - 1)
            self.entete.set_text(f"{nom.upper()}  ·  {'MODE LIBRE (le planning ne change pas)' if self.libre else f'à revoir {nb} · nouvelles {nn}'}  ·  {fait} / {getattr(self, 'total_sess', 1)}")
            self.sess.set_fraction(fait / getattr(self, "total_sess", 1))
            self.chap.set_text(f"{nom_paquet(c['paquet'])} › {c['chap']}")
            self.face.set_text(c["q"]); self.saisie_box.set_visible(True); self.b_reveler.set_sensitive(True); self.entree.set_sensitive(True)
            for w in (self.b_mod, self.b_cache): w.set_visible(True)
            self.b_ia.set_visible(False); self.b_juge.set_visible(False); self.b_libre.set_visible(False); self.entree.grab_focus()
            self.maj_stat()

        def fin(self):
            self.entete.set_text("🎉 TERMINÉ"); self.sess.set_fraction(1.0)
            self.chap.set_text(""); self.face.set_text("Plus rien à revoir pour le moment." if not self.libre else "Fin du tour de paquet.")
            self.saisie_box.set_visible(False); self.b_mod.set_visible(False); self.b_cache.set_visible(False); self.b_ia.set_visible(False); self.b_juge.set_visible(False)
            pr = etat.prochaine(); n_nv = len(etat.file(self.paquet)[1]) if not self.libre else 0
            txt = ""
            t = self.s_ok + self.s_ko
            if t:
                self.b_ok.set_markup(f"<span size='xx-large' weight='bold' foreground='#a6e3a1'>{self.s_ok}</span>\n<span foreground='#a9a3bd'>✅ réussie{'s' if self.s_ok > 1 else ''}</span>")
                self.b_ko.set_markup(f"<span size='xx-large' weight='bold' foreground='#f38ba8'>{self.s_ko}</span>\n<span foreground='#a9a3bd'>❌ ratée{'s' if self.s_ko > 1 else ''}</span>")
                self.b_cases.set_markup(f"<span font_family='monospace' size='large'><span foreground='#a6e3a1'>{'▰' * self.s_ok}</span><span foreground='#f38ba8'>{'▰' * self.s_ko}</span></span>"
                                        f"\n<span foreground='#a9a3bd'>{round(100 * self.s_ok / t)} % de réussite pendant cette séance</span>")
                for w in (self.bilan, *self.bilan.get_children(), *self.bilan.get_children()[0].get_children()): w.set_no_show_all(False)
                self.bilan.show_all()
            if pr: txt = f"Prochaine révision : {'demain' if pr[0] == 1 else f'dans {pr[0]} jours'} ({pr[1]} carte{'s' if pr[1] > 1 else ''})."
            self.info.set_text(txt + ("\nAstuce : « ⚙️ Nouvelles par jour » pour en voir plus, ou « 🔁 Réviser tout le paquet » pour t'entraîner librement." if not self.libre else ""))
            self.b_libre.set_visible(True); self.maj_stat()

        # ───── une carte ─────
        def reveler(self, *_):
            if not self.carte or self.revele: return
            self.revele = True; c = self.carte; saisie = self.entree.get_text().strip(); sug = None
            self.rep.set_text(c["a"]); self.rep.set_visible(True); self.saisie_box.set_visible(bool(False)); self.b_ia.set_visible(True)
            ctx = self.verdict_lbl.get_style_context()
            for s in ("juste", "presque", "faux"): ctx.remove_class(s)
            self.saisie_cur = saisie; self.b_juge.set_visible(False)
            if saisie:
                v, score = juger(saisie, c["a"], c["q"]); self.verdict = v; self.b_juge.set_visible(v != "juste")
                self.verdict_lbl.set_text({"juste": "✅ Juste", "presque": "≈ Presque : compare avec la réponse", "faux": "❌ Pas la bonne réponse"}[v] + f"   (ta réponse : {saisie})")
                ctx.add_class(v); sug = {"juste": 3, "presque": 2, "faux": 1}[v]; self.verdict_lbl.set_visible(True)
            e = etat.etat_carte(c["id"]) or nouvel_etat(); lab = proposer(e, c["id"] in self.echecs)
            for g, b in self.boutons_note.items():
                b.set_label(f"{g} · {GRADES[g]}\n{lab[g]}"); b.set_visible(True)
                bc = b.get_style_context(); (bc.add_class if g == sug else bc.remove_class)("suggere")
            self.boutons_note[sug or 3].grab_focus()

        def noter(self, g):
            if not self.carte or not self.revele: return
            c = self.carte
            if not self.libre: etat.noter(c["id"], g, c["id"] in self.echecs)
            if g == 1: self.s_ko += 1
            else: self.s_ok += 1
            if g == 1:
                self.echecs.add(c["id"]); pos = min(len(self.file), 3); self.file.insert(pos, c)      # la carte ratée revient dans quelques cartes
            else:
                self.echecs.discard(c["id"])
            self.suivante()

        # ───── actions ─────
        def mode_libre(self, *_):
            self.libre = True; self.construire(self.paquet)

        def reglage(self, *_):
            i = NOUVELLES_CHOIX.index(etat.limite()) if etat.limite() in NOUVELLES_CHOIX else 2
            etat.d["reglages"]["nouvelles"] = NOUVELLES_CHOIX[(i + 1) % len(NOUVELLES_CHOIX)]; etat.sauver()
            self.b_reglage.set_label(f"⚙️ Nouvelles par jour : {etat.limite()}"); self.libre = False; self.construire(self.paquet); self.maj_stat()

        def relire(self, *_):
            n = etat.fusionner(importer()); self.remplir_paquets(); self.construire(self.paquet)
            self.info.set_text(f"🔄 {n} nouvelle(s) carte(s) trouvée(s) dans {SOURCE}." if n else "🔄 Rien de nouveau dans tes fichiers.")

        def dialogue(self, titre, champs, grand=None):
            d = Gtk.Dialog(title=titre, transient_for=self.win, modal=True)
            d.add_button("Annuler", Gtk.ResponseType.CANCEL); d.add_button("OK", Gtk.ResponseType.OK)
            zone = d.get_content_area(); zone.set_spacing(8); zone.set_border_width(12); widgets = {}
            for nom, val in champs:
                zone.pack_start(self.lbl(nom, "muted"), False, False, 0)
                e = Gtk.Entry(); e.set_text(val); e.set_activates_default(True); e.set_size_request(520, -1); zone.pack_start(e, False, False, 0); widgets[nom] = e
            tv = None
            if grand:
                zone.pack_start(self.lbl(grand[0], "muted"), False, False, 0)
                tv = Gtk.TextView(); tv.set_wrap_mode(Gtk.WrapMode.WORD); tv.get_buffer().set_text(grand[1])
                sc = Gtk.ScrolledWindow(); sc.set_min_content_height(200); sc.add(tv); zone.pack_start(sc, True, True, 0)
            d.show_all(); rep = d.run()
            vals = {n: w.get_text() for n, w in widgets.items()}
            if tv: b = tv.get_buffer(); vals["_grand"] = b.get_text(b.get_start_iter(), b.get_end_iter(), False)
            d.destroy(); return (rep == Gtk.ResponseType.OK), vals

        def ajouter(self, *_):
            ok, v = self.dialogue("Ajouter une carte", [("Paquet", nom_paquet(self.paquet).split(" ", 1)[-1] if self.paquet else "Mes cartes"), ("Question", ""), ("Réponse", "")])
            if not ok: return
            paquet = next((p for p in [c["paquet"] for c in etat.cartes()] if nom_paquet(p).split(" ", 1)[-1].lower() == v["Paquet"].strip().lower()), v["Paquet"].strip().lower() or "perso")
            cid = etat.ajouter(paquet, v["Question"], v["Réponse"])
            self.info.set_text("➕ Carte ajoutée." if cid else "Carte non ajoutée (question ou réponse vide, ou carte déjà existante).")
            self.remplir_paquets(); self.maj_stat()

        def modifier(self, *_):
            if not self.carte: return
            c = self.carte; ok, v = self.dialogue("Modifier la carte", [("Question", c["q"]), ("Réponse", c["a"])])
            if ok and etat.modifier(c["id"], v["Question"], v["Réponse"]):
                c["q"], c["a"] = v["Question"].strip(), v["Réponse"].strip(); self.face.set_text(c["q"])
                if self.revele: self.rep.set_text("→ " + c["a"])
                self.info.set_text("✏️ Carte modifiée (tes fichiers d'origine ne sont pas touchés).")

        def retirer(self, *_):
            if not self.carte: return
            etat.masquer(self.carte["id"]); self.remplir_paquets(); self.suivante()
            self.info.set_text("🗑 Carte retirée de tes révisions (le fichier d'origine n'est pas touché).")

        def stats(self, *_):
            """📊 fenêtre Statistiques : chiffres clés, graphique 14 jours, 7 derniers jours en détail, paquets"""
            s = etat.stats(); d30 = etat.bilan_jours(30); ok30 = sum(x[1] for x in d30); ko30 = sum(x[2] for x in d30)
            vieux = self.pile.get_child_by_name("stats")
            if vieux: vieux.destroy()
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            box = Gtk.Box(orientation=V, spacing=14); box.set_border_width(18); sc.add(box)
            tete = Gtk.Box(spacing=8); box.pack_start(tete, False, False, 0)
            tete.pack_start(self.lbl("📊 STATISTIQUES", "r-lab"), True, True, 0)
            br = Gtk.Button(label="← Retour aux cartes"); br.connect("clicked", lambda *_: self.pile.set_visible_child_name("cartes")); tete.pack_end(br, False, False, 0)
            tuiles = Gtk.Box(spacing=8, homogeneous=True); box.pack_start(tuiles, False, False, 0)
            for val, nom, coul in ((f"{s['serie']} j", "série", "#ece9f5"), (str(ok30), "✅ réussies (30 j)", "#a6e3a1"),
                                   (str(ko30), "❌ ratées (30 j)", "#f38ba8"), (f"{round(100 * ok30 / (ok30 + ko30)) if ok30 + ko30 else 0} %", "réussite (30 j)", "#ece9f5")):
                l = Gtk.Label(); l.set_use_markup(True); l.set_justify(Gtk.Justification.CENTER)
                l.set_markup(f"<span size='x-large' weight='bold' foreground='{coul}'>{val}</span>\n<span size='small' foreground='#a9a3bd'>{nom}</span>")
                e = self.cls(Gtk.EventBox(), "bil-case"); e.add(l); tuiles.pack_start(e, True, True, 0)
            box.pack_start(self.lbl("14 DERNIERS JOURS  ·  vert = réussies · rouge = ratées", "r-lab"), False, False, 0)
            box.pack_start(self.graphe(14, 110), False, False, 0)
            box.pack_start(self.lbl("7 DERNIERS JOURS", "r-lab"), False, False, 0)
            g = Gtk.Grid(column_spacing=14, row_spacing=6); box.pack_start(g, False, False, 0)
            NOMS_J = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
            for i, (jour, ok, ko) in enumerate(reversed(etat.bilan_jours(7))):
                dd = dt.date.fromordinal(jour); t = ok + ko
                g.attach(self.lbl(f"{NOMS_J[dd.weekday()]} {dd:%d/%m}", "r-sous", wrap=False), 0, i, 1, 1)
                for col, (v, c) in enumerate(((ok, "#a6e3a1"), (ko, "#f38ba8")), 1):
                    l = Gtk.Label(); l.set_use_markup(True); l.set_xalign(1); l.set_markup(f"<span font_family='monospace' foreground='{c if t else '#5f5878'}'><b>{v if t else '—'}</b></span>"); g.attach(l, col, i, 1, 1)
                pb = self.cls(Gtk.ProgressBar(), "mini", *(("bil-barre",) if t else ())); pb.set_fraction(ok / t if t else 0); pb.set_valign(Gtk.Align.CENTER); pb.set_hexpand(True)
                g.attach(pb, 3, i, 1, 1)
                g.attach(self.lbl(f"{round(100 * ok / t)} %" if t else "", "r-sous", wrap=False), 4, i, 1, 1)
            box.pack_start(self.lbl("PAQUETS", "r-lab"), False, False, 0)
            gp = Gtk.Grid(column_spacing=14, row_spacing=4); box.pack_start(gp, False, False, 0)
            for i, (p, x) in enumerate(s["paquets"].items()):
                vues = x["total"] - x["nouvelles"]
                gp.attach(self.lbl(nom_paquet(p), wrap=False), 0, i, 1, 1)
                pb = self.cls(Gtk.ProgressBar(), "mini"); pb.set_fraction(vues / x["total"] if x["total"] else 0); pb.set_valign(Gtk.Align.CENTER); pb.set_hexpand(True)
                gp.attach(pb, 1, i, 1, 1)
                gp.attach(self.lbl(f"{vues}/{x['total']} vues · {x['mures']} mûres · {x['dues']} à revoir", "r-sous", wrap=False), 2, i, 1, 1)
            self.pile.add_named(sc, "stats"); sc.show_all(); self.pile.set_visible_child_name("stats")

        def aide(self, *_):
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Révisions")
            d.format_secondary_text("Tes cartes viennent de ~/Documents/anki (lues, jamais modifiées) et sont copiées ici.\n"
                                    "• Une carte : tu tapes ta réponse (ou tu retournes direct), la réponse s'affiche, puis tu choisis 1 Raté · 2 Difficile · 3 Bien · 4 Facile.\n"
                                    "• Plus tu réponds bien, plus la carte revient tard (1 j, 3 j, 1 semaine…). Une carte ratée revient dans quelques cartes.\n"
                                    "• La correction est TOLÉRANTE (accents, majuscules, petites fautes) : le bouton suggéré est un conseil, tu gardes le dernier mot.\n"
                                    "• ➕ Ajouter · ✏️ Modifier · 🗑 Retirer : tes changements sont gardés à part.\n"
                                    "• 🧠 Créer des cartes avec l'IA : colle un cours, ton Ollama propose des cartes.\n"
                                    "• Mémoire : ~/.local/share/atelier-code/revisions/ · cartes ajoutées en texte dans mes_cartes/.")
            d.run(); d.destroy()

        # ───── IA locale ─────
        def ia(self, *_):
            if self.flux: self.flux["stop"] = True; return
            if not self.carte: return
            self.flux = {"stop": False}; f = self.flux; c = self.carte
            self.b_ia.set_label("⏹ Arrêter"); self.info.set_text("🧠 L'IA réfléchit… (quelques secondes sur le processeur)")
            threading.Thread(target=self.ia_travail, args=(f, prompt_explication(c), False), daemon=True).start()

        def juge(self, *_):
            """l'IA locale compare le SENS de ta réponse (phrase complète, synonymes) à la bonne réponse"""
            if self.flux: self.flux["stop"] = True; return
            if not self.carte or not getattr(self, "saisie_cur", ""): return
            self.flux = {"stop": False}; f = self.flux
            self.b_juge.set_label("⏹ Arrêter"); self.info.set_text("🧠 L'IA compare le sens de ta réponse… (quelques secondes)")
            threading.Thread(target=self.ia_travail, args=(f, prompt_juge(self.carte, self.saisie_cur), "juge"), daemon=True).start()

        def juge_fin(self, t):
            t = (t or "").strip(); mot = re.sub(r"[^A-Za-zÉé]", "", t.split()[0]).upper() if t.split() else ""
            sug = {"OUI": 3, "PRESQUE": 2}.get(mot)
            reste = t[len(t.split()[0]):].strip(" :.-—") if t.split() else ""
            ctx = self.verdict_lbl.get_style_context()
            for x in ("juste", "presque", "faux"): ctx.remove_class(x)
            if sug == 3: self.verdict_lbl.set_text(f"✅ Même sens (d'après ton IA)   (ta réponse : {self.saisie_cur})"); ctx.add_class("juste")
            elif sug == 2: self.verdict_lbl.set_text(f"≈ Sens proche mais incomplet (d'après ton IA)   (ta réponse : {self.saisie_cur})"); ctx.add_class("presque")
            else: self.verdict_lbl.set_text(f"❌ Pas le même sens (d'après ton IA)   (ta réponse : {self.saisie_cur})"); ctx.add_class("faux"); sug = 1
            for g, b in self.boutons_note.items():
                bc = b.get_style_context(); (bc.add_class if g == sug else bc.remove_class)("suggere")
            self.boutons_note[sug].grab_focus()
            self.info.set_text("🧠 " + (reste or t) + "\n(avis d'une IA locale : ça peut se tromper, c'est toi qui notes)")

        def ia_travail(self, f, prompt, cartes):
            if not at.ollama_pret(): GLib.idle_add(self.ia_fin, f, "", "Ollama ne répond pas. Lance-le avec :  ollama serve", cartes); return
            try:
                t = at.discuter([{"role": "user", "content": prompt}], at.modele_ia(), lambda x: GLib.idle_add(self.ia_morceau, f, x, cartes), lambda: f["stop"])
                GLib.idle_add(self.ia_fin, f, t, "", cartes)
            except Exception as ex:
                GLib.idle_add(self.ia_fin, f, "", str(ex), cartes)

        def ia_morceau(self, f, t, cartes):
            if self.flux is f and not cartes: self.info.set_text("🧠 " + t)
            return False

        def ia_fin(self, f, t, err, cartes):
            if self.flux is not f: return False
            self.flux = None; self.b_ia.set_label("🧠 Expliquer avec mon IA locale"); self.b_juge.set_label("🧠 Ma réponse veut dire pareil ?")
            if err: self.info.set_text("⚠️ " + err); return False
            if cartes == "juge": self.juge_fin(t)
            elif cartes: self.proposer_cartes(t)
            elif t: self.info.set_text("🧠 " + t.strip())
            return False

        def creer_ia(self, *_):
            if self.flux: return
            ok, v = self.dialogue("Créer des cartes avec l'IA", [("Paquet", "Mes cartes")], grand=("Colle ici un passage de cours :", ""))
            if not ok or len(v["_grand"].strip()) < 40: self.info.set_text("Colle d'abord un passage de cours un peu plus long (40 caractères minimum)."); return
            self.paquet_ia = v["Paquet"].strip() or "Mes cartes"; self.flux = {"stop": False}; f = self.flux
            self.info.set_text("🧠 L'IA écrit des cartes… (10 à 40 s sur le processeur)")
            threading.Thread(target=self.ia_travail, args=(f, prompt_cartes(v["_grand"]), True), daemon=True).start()

        def proposer_cartes(self, sortie):
            cs = extraire_cartes(sortie)
            if not cs: self.info.set_text("L'IA n'a pas renvoyé de cartes exploitables. Réessaie avec un passage plus court."); return
            texte = "\n".join(f"{q};{a}" for q, a in cs)
            ok, v = self.dialogue("Vérifie les cartes proposées", [], grand=(f"{len(cs)} cartes (une par ligne, Question;Réponse). Corrige ou supprime des lignes avant d'ajouter :", texte))
            if not ok: self.info.set_text("Cartes de l'IA non ajoutées."); return
            paquet = next((p for p in [c["paquet"] for c in etat.cartes()] if nom_paquet(p).split(" ", 1)[-1].lower() == self.paquet_ia.lower()), self.paquet_ia.lower())
            n = sum(1 for q, a in extraire_cartes(v["_grand"]) if etat.ajouter(paquet, q, a))
            self.info.set_text(f"➕ {n} carte(s) ajoutée(s) dans « {self.paquet_ia} »."); self.remplir_paquets()

        def touche(self, _w, ev):
            if ev.keyval == Gdk.KEY_Escape: self.win.destroy(); return True
            if self.revele and not isinstance(self.win.get_focus(), Gtk.Entry):
                g = {Gdk.KEY_1: 1, Gdk.KEY_2: 2, Gdk.KEY_3: 3, Gdk.KEY_4: 4, Gdk.KEY_KP_1: 1, Gdk.KEY_KP_2: 2, Gdk.KEY_KP_3: 3, Gdk.KEY_KP_4: 4}.get(ev.keyval)
                if g: self.noter(g); return True
            if ev.keyval == Gdk.KEY_space and self.carte and not self.revele and not isinstance(self.win.get_focus(), Gtk.Entry): self.reveler(); return True
            return False

        def quitter(self, *_):
            if self.flux: self.flux["stop"] = True
            etat.sauver(); Gtk.main_quit()

    app = App()
    if nouvelles_fichiers: app.info.set_text(f"🔄 {nouvelles_fichiers} carte(s) importée(s) depuis {SOURCE}.")
    app.demarrer(); return app


def une_seule_fenetre():
    moi = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Revisions.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-revisions)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre()
