#!/usr/bin/env python3
"""🧑‍💻 Atelier de code : apprendre Python, JavaScript, Bash et Rust (fenêtre GTK3, 100 % sur le PC)
   Atelier.py               → ouvre l'atelier (reprend là où tu t'étais arrêté)
   Atelier.py reprendre     → idem
   Atelier.py defi          → le défi du jour
   Atelier.py historique    → ouvre avec la liste de tes dernières demandes
   Atelier.py favoris       → ouvre avec la liste de tes favoris
   Atelier.py aide          → ouvre avec « Comment ça marche ? »
Les recettes sont dans AtelierData/recettes.json (112 recettes + 28 défis, 4 langages) + 20 recettes 🌐 Web (HTML/CSS, ids rw…).
Web : « ▶ Lancer » fait une image de la page avec Firefox en arrière-plan (AtelierData/web = images d'exemple photo.jpg, fond.jpg).
Ta mémoire (historique, favoris, « compris », défis réussis) : ~/.local/share/atelier-code/memoire.json
Le code se lance avec python3 / node / bash / rustc dans un dossier temporaire (10 s maximum).
« Demander à mon IA locale » parle à ton Ollama (gemma3:4b ou qwen2.5-coder:7b), comme IA.py."""
import os, sys, re, json, time, subprocess, threading, tempfile, shutil, signal, unicodedata
import urllib.request, importlib.util, datetime as dt
from itertools import zip_longest

U = os.path.expanduser("~/.config/hypr/UserScripts")
DATA = os.path.join(U, "AtelierData")
RECETTES = os.path.join(DATA, "recettes.json")
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "memoire.json")
API = "http://127.0.0.1:11434"
CONF_IA = os.path.expanduser("~/.config/ia-locale")          # le même réglage que IA.py (modèle, démarrage instantané)
MODELES = ["gemma3:4b", "qwen2.5-coder:7b"]
NOMS = {"gemma3:4b": "🧠 gemma3:4b · rapide", "qwen2.5-coder:7b": "💻 qwen2.5-coder:7b · code"}
# + modèles ajoutés avec le Hub des modèles (ModelesIA.sh) : un nom par ligne dans ~/.config/ia-locale/modeles_extra
class _Noms(dict):
    def __missing__(self, k): return "🤖 " + k
try:
    for _l in open(os.path.join(CONF_IA, "modeles_extra"), encoding="utf-8").read().split():
        if _l not in MODELES and "embed" not in _l: MODELES.append(_l)
except OSError: pass
NOMS = _Noms(NOMS)
LANGS = ["python", "javascript", "bash", "rust", "web"]          # web = HTML/CSS (recettes rw…, aperçu image)
NOM_L = {"python": "Python", "javascript": "JavaScript", "bash": "Bash", "rust": "Rust", "web": "🌐 HTML/CSS"}
EXT = {"python": "py", "javascript": "js", "bash": "sh", "rust": "rs", "web": "html"}
OUTIL = {"python": "python3", "javascript": "node", "bash": "bash", "rust": "rustc", "web": "firefox"}
INSTALLER = {"python": "sudo apt install python3", "javascript": "sudo apt install nodejs",
             "bash": "sudo apt install bash", "rust": "sudo apt install rustc", "web": "sudo apt install firefox"}
LIMITE_SORTIE = 200_000
DELAI = 10
SYSTEME = ("Tu es un professeur de programmation patient. Tu réponds TOUJOURS en français. "
           "Tu écris du code court, simple et correct pour un débutant, avec quelques commentaires en français.")

# Code qui mérite une confirmation avant de se lancer (suppression, sudo, disque, réseau vers un shell…)
SENSIBLE = re.compile(
    r"\brm\s+-[a-zA-Z]*[rf]|\bsudo\b|\bdd\s+if=|\bmkfs|\bshred\b|>\s*/dev/sd|\bchmod\s+-R\b|:\(\)\s*\{|"
    r"\b(curl|wget)\b.*\|\s*(ba|z)?sh|rmtree\(|os\.remove\(|os\.unlink\(|os\.system\(|subprocess\.|"
    r"rmSync\(|unlinkSync\(|child_process|remove_dir_all|remove_file\(|Command::new\(\s*\"(rm|sudo|dd|mkfs|shutdown|reboot)",
)


# ═══════════════════════════ données ═══════════════════════════
def lire_donnees(chemin=None):
    with open(chemin or RECETTES, encoding="utf-8") as f:
        d = json.load(f)
    d["par_id"] = {x["id"]: x for x in d["recettes"] + d["defis"]}
    return d


def normaliser(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


MOTS_VIDES = set("le la les l de du des d un une et en a au aux pour avec sur dans qui que je veux voudrais comment faire "
                 "moi mon ma mes programme code ecrire est ce ca cette il y ou".split())


def chercher(demande, donnees, n=6):
    """recettes qui ressemblent à la demande (mots de la phrase comparés aux mots-clés de chaque recette)"""
    jetons = [t for t in re.findall(r"[a-z0-9]+", normaliser(demande)) if t not in MOTS_VIDES and (len(t) > 1 or t.isdigit())]
    if not jetons: return []
    notes = []
    for r in donnees["recettes"]:
        bac = normaliser(r["titre"] + " " + r["mots"] + " " + r["theme"])
        mots = set(re.findall(r"[a-z0-9]+", bac))
        note = 0
        for t in jetons:
            if t in mots: note += 3
            elif len(t) >= 4 and any(m.startswith(t) or t.startswith(m) for m in mots if len(m) >= 4): note += 2
            elif len(t) >= 4 and t in bac: note += 1
        if note: notes.append((note, r))
    notes.sort(key=lambda x: -x[0])
    if not notes or notes[0][0] < 2: return []
    return [r for _, r in notes[:n]]


def comparer(sortie, attendu):
    """→ (ok, message) : compare ligne à ligne (espaces de fin ignorés)"""
    a = [l.rstrip() for l in sortie.rstrip().split("\n")] if sortie.strip() else []
    b = [l.rstrip() for l in attendu.rstrip().split("\n")] if attendu.strip() else []
    if a == b: return True, ""
    if not a: return False, "Ton programme n'affiche rien pour l'instant."
    for i, (x, y) in enumerate(zip_longest(a, b), 1):
        if x != y:
            if x is None: return False, f"Il manque la ligne {i} : « {y} »."
            if y is None: return False, f"La ligne {i} est en trop : « {x} »."
            return False, f"Ligne {i} : tu affiches « {x} », on attend « {y} »."
    return False, "La sortie n'est pas celle attendue."


def code_sensible(code):
    return bool(SENSIBLE.search(code))


def besoin_saisie(code):
    return bool(re.search(r"input\(|readFileSync\(0|readline|\bread\s+-?r?\b|\bread\b\s+\w|stdin|process\.stdin", code))


# ═══════════════════════════ mémoire ═══════════════════════════
class Memoire:
    """historique, favoris, « compris », défis réussis : un petit fichier JSON, écrit d'un coup (jamais à moitié)"""

    def __init__(self, chemin=None):
        chemin = chemin or MEM
        self.chemin = chemin
        self.d = {"historique": [], "favoris": [], "compris": [], "defis": [], "derniere": {}, "parcours": {}}
        try:
            with open(chemin, encoding="utf-8") as f:
                lu = json.load(f)
            if isinstance(lu, dict):
                for k in self.d:
                    if k in lu and isinstance(lu[k], type(self.d[k])): self.d[k] = lu[k]
        except (OSError, ValueError):
            pass

    def sauver(self):
        try:
            os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
            tmp = self.chemin + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.chemin)
        except OSError:
            pass

    @staticmethod
    def cle(entree):
        return entree["id"] if entree["id"] != "ia" else f"ia:{entree.get('q', '')}:{entree.get('lang', '')}"

    def historique(self, entree):
        h = [e for e in self.d["historique"] if self.cle(e) != self.cle(entree)]
        entree = dict(entree, t=int(time.time()))
        self.d["historique"] = ([entree] + h)[:60]
        self.sauver()

    def est_favori(self, entree):
        return any(self.cle(e) == self.cle(entree) for e in self.d["favoris"])

    def basculer_favori(self, entree):
        if self.est_favori(entree):
            self.d["favoris"] = [e for e in self.d["favoris"] if self.cle(e) != self.cle(entree)]
        else:
            self.d["favoris"] = [dict(entree, t=int(time.time()))] + self.d["favoris"]
        self.sauver()
        return self.est_favori(entree)

    def est_compris(self, rid): return rid in self.d["compris"]

    def basculer_compris(self, rid):
        if rid in self.d["compris"]: self.d["compris"].remove(rid)
        else: self.d["compris"].append(rid)
        self.sauver()
        return rid in self.d["compris"]

    def defi_reussi(self, did): return did in self.d["defis"]

    def reussir_defi(self, did):
        if did not in self.d["defis"]: self.d["defis"].append(did); self.sauver()


# ═══════════════════════════ exécution du code ═══════════════════════════
def _lire_flux(flux, tampon, proc, drapeau):
    total = 0
    try:
        while True:
            morceau = flux.read(4096)
            if not morceau: break
            total += len(morceau)
            if total > LIMITE_SORTIE:
                drapeau["trop"] = True
                try: os.killpg(proc.pid, signal.SIGKILL)
                except OSError: pass
                break
            tampon.append(morceau)
    except (OSError, ValueError):
        pass


def executer(lang, code, saisie="", delai=DELAI):
    """lance le code dans un dossier temporaire → {rc, out, err, temps, delai, absent, compilation, trop}"""
    res = {"rc": 0, "out": "", "err": "", "temps": 0.0, "delai": False, "absent": "", "compilation": False, "trop": False}
    t0 = time.time()
    d = tempfile.mkdtemp(prefix="atelier_")
    try:
        f = os.path.join(d, "programme." + EXT[lang])
        with open(f, "w", encoding="utf-8") as fh: fh.write(code)
        env = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        if lang == "python": cmd = ["python3", "-u", f]
        elif lang == "javascript": cmd = ["node", f]
        elif lang == "bash": cmd = ["bash", f]
        else:
            try:
                c = subprocess.run(["rustc", "--edition", "2021", "-o", os.path.join(d, "programme"), f],
                                   capture_output=True, text=True, cwd=d, timeout=90, env=env)
            except FileNotFoundError:
                res.update(absent="rustc", rc=127); return res
            except subprocess.TimeoutExpired:
                res.update(err="La compilation prend trop de temps.", rc=124, compilation=True); return res
            if c.returncode != 0:
                res.update(rc=c.returncode, err=c.stderr, compilation=True, temps=time.time() - t0); return res
            cmd = [os.path.join(d, "programme")]
        try:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 cwd=d, env=env, start_new_session=True)
        except FileNotFoundError:
            res.update(absent=OUTIL[lang], rc=127); return res
        so, se, drapeau = [], [], {"trop": False}
        ts = [threading.Thread(target=_lire_flux, args=(p.stdout, so, p, drapeau), daemon=True),
              threading.Thread(target=_lire_flux, args=(p.stderr, se, p, drapeau), daemon=True)]
        for t in ts: t.start()
        try:
            p.stdin.write(saisie.encode("utf-8")); p.stdin.close()
        except (OSError, ValueError):
            pass
        try:
            p.wait(timeout=delai)
        except subprocess.TimeoutExpired:
            res["delai"] = True
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
            p.wait()
        for t in ts: t.join(timeout=2)
        res.update(rc=p.returncode, out=b"".join(so).decode("utf-8", "replace"), err=b"".join(se).decode("utf-8", "replace"),
                   trop=drapeau["trop"], temps=time.time() - t0)
        return res
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ═══════════════════════════ IA locale (Ollama), comme IA.py ═══════════════════════════
def lire_conf_ia(nom, defaut=""):
    try:
        with open(os.path.join(CONF_IA, nom)) as f: return f.read().strip()
    except OSError:
        return defaut


def ecrire_conf_ia(nom, v):
    try:
        os.makedirs(CONF_IA, exist_ok=True)
        with open(os.path.join(CONF_IA, nom), "w") as f: f.write(v)
    except OSError:
        pass


def modele_ia():
    m = lire_conf_ia("modele"); return m if m in MODELES else MODELES[0]


def ollama_repond(attendre=2):
    try: urllib.request.urlopen(API + "/api/tags", timeout=attendre).read(); return True
    except Exception: return False


def ollama_pret():
    """vrai si Ollama répond ; sinon essaie de le lancer (8 s max)"""
    if ollama_repond(): return True
    try: subprocess.Popen(["ollama", "serve"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError: return False
    for _ in range(16):
        time.sleep(0.5)
        if ollama_repond(): return True
    return False


def discuter(messages, modele, morceau, stop=lambda: False):
    garder = -1 if lire_conf_ia("instantane", "non") == "oui" else "5m"
    corps = {"model": modele, "stream": True, "keep_alive": garder, "options": {"temperature": 0.2},
             "messages": [{"role": "system", "content": SYSTEME}] + messages}
    req = urllib.request.Request(API + "/api/chat", data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    tout = ""
    with urllib.request.urlopen(req, timeout=600) as rep:
        for ligne in rep:
            if stop(): break
            if not ligne.strip(): continue
            d = json.loads(ligne)
            if d.get("error"): raise RuntimeError(d["error"])
            t = d.get("message", {}).get("content", "")
            if t: tout += t; morceau(tout)
            if d.get("done"): break
    return tout


def question_ia(demande, lang):
    if lang == "web":
        return (f"Écris une page web qui répond à cette demande : « {demande} ».\n"
                "Réponds avec UN SEUL bloc de code ```html``` : une page HTML complète, avec son CSS dans une balise <style> dans le <head>. "
                "Mets un commentaire court en français à côté de chaque propriété CSS importante (/* … */) et de chaque balise importante (<!-- … -->). "
                "Pas de JavaScript sauf si la demande en parle. Pour les images, utilise photo.jpg ou fond.jpg. "
                "Après le bloc, ajoute deux phrases d'explication en français.")
    return (f"Écris un programme {NOM_L[lang]} qui répond à cette demande : « {demande} ».\n"
            f"Réponds avec UN SEUL bloc de code ```{lang}``` complet, que je peux lancer tel quel, avec quelques commentaires courts en français. "
            "Le programme doit afficher son résultat (print, console.log, echo ou println!). "
            "N'utilise pas de saisie clavier sauf si la demande en parle. Après le bloc, ajoute deux phrases d'explication en français.")


def extraire_code(texte):
    """texte reçu au fil de l'eau → (code, explication, bloc_fini)"""
    m = re.search(r"```[A-Za-z0-9_+#-]*[ \t]*\r?\n", texte)
    if not m: return "", "", False
    reste = texte[m.end():]
    f = reste.find("```")
    if f == -1: return reste, "", False
    return reste[:f].rstrip("\n") + "\n", reste[f + 3:].strip(), True


# ═══════════════════════════ aperçu Web (HTML/CSS) ═══════════════════════════
WEB_DIR = os.path.join(os.path.expanduser("~/.cache"), "atelier-code", "web")


def page_web(code):
    """écrit la page (+ les images d'exemple photo.jpg / fond.jpg à côté) → chemin du fichier .html"""
    os.makedirs(WEB_DIR, exist_ok=True)
    for f in ("photo.jpg", "fond.jpg"):
        src, dst = os.path.join(DATA, "web", f), os.path.join(WEB_DIR, f)
        if os.path.exists(src) and not os.path.exists(dst): shutil.copy(src, dst)
    page = os.path.join(WEB_DIR, "page.html")
    with open(page, "w", encoding="utf-8") as fp: fp.write(code)
    return page


def apercu_web(code, largeur=1280, hauteur=900):
    """image PNG de la page, faite par Firefox sans fenêtre (profil temporaire) → dict comme executer()"""
    res = {"png": "", "temps": 0.0, "absent": "", "err": "", "largeur": largeur}
    if not shutil.which("firefox"): res["absent"] = "firefox"; return res
    page = page_web(code); png = os.path.join(WEB_DIR, f"apercu-{largeur}.png")
    try: os.remove(png)
    except OSError: pass
    prof = tempfile.mkdtemp(prefix="atelier-ff-"); t0 = time.time()
    try:
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile", prof, f"--window-size={largeur},{hauteur}",
                        "--screenshot", png, "file://" + page], capture_output=True, timeout=45)
    except subprocess.TimeoutExpired: res["err"] = "Firefox n'a pas répondu (45 s)."
    finally: shutil.rmtree(prof, ignore_errors=True)
    res["temps"] = time.time() - t0
    if os.path.exists(png): res["png"] = png
    elif not res["err"]: res["err"] = "Firefox n'a pas fait l'image de la page."
    return res


# ═══════════════════════════ coloration du code ═══════════════════════════
MOTS = {
    "python": "and as assert break class continue def del elif else except finally for from global if import in is lambda "
              "None nonlocal not or pass raise return try while with yield True False match case",
    "javascript": "async await break case catch class const continue default do else export extends false finally for function if "
                  "import in instanceof let new null of return static super switch this throw true try typeof undefined var while yield",
    "bash": "if then else elif fi for while until do done case esac in function return local declare export break continue",
    "rust": "as break const continue else enum false fn for if impl in let loop match mod mut pub ref return self Self static "
            "struct trait true type use where while",
}


MOTIF_WEB = re.compile(r"(?P<com_0><!--[\s\S]*?-->|/\*[\s\S]*?\*/)|(?P<str_1>\"[^\"\n]*\"|'[^'\n]*')"
                       r"|(?P<kw_2></?[A-Za-z][A-Za-z0-9]*|/?>)|(?P<var_3>(?<![\w-])[a-z-]+(?=\s*:[^:]))|(?P<num_4>#[0-9a-fA-F]{3,8}\b|\b\d+(?:\.\d+)?(?:px|%|em|rem|vh|vw|s)?\b)")


def motif_couleurs(lang):
    if lang == "web": return MOTIF_WEB
    kws = "|".join(sorted(MOTS[lang].split(), key=len, reverse=True))
    chaines = r'"(?:\\.|[^"\\\n])*"'
    chaines += r"|'(?:\\.|[^'\\\n]){1,2}'" if lang == "rust" else r"|'(?:\\.|[^'\\\n])*'"
    if lang == "javascript": chaines += r"|`(?:\\.|[^`\\])*`"
    parts = []
    if lang == "python": parts.append(("str", r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''))
    parts.append(("str", chaines))
    if lang == "bash": parts.append(("var", r"\$\{[^}\n]*\}|\$[A-Za-z_]\w*|\$[#?@*0-9]"))
    parts.append(("com", r"#[^\n]*" if lang in ("python", "bash") else r"//[^\n]*"))
    parts.append(("num", r"\b\d+(?:\.\d+)?\b"))
    parts.append(("kw", r"\b(?:" + kws + r")\b"))
    return re.compile("|".join(f"(?P<{n}_{i}>{p})" for i, (n, p) in enumerate(parts)))


def jetons_couleur(code, lang):
    """→ [(type, début, fin)] avec des positions en caractères"""
    out = []
    for m in motif_couleurs(lang).finditer(code):
        out.append((m.lastgroup.split("_")[0], m.start(), m.end()))
    return out


# ═══════════════════════════ aide ═══════════════════════════
AIDE = """Comment ça marche ?

• À gauche, les THÈMES (14). Clique un thème : ses recettes apparaissent en haut sous forme de boutons.
• Une recette = un petit programme prêt à lancer, écrit dans les 4 langages. Change de langage avec les boutons Python / JavaScript / Bash / Rust : c'est la MÊME idée écrite autrement.
• Le code est dans une case MODIFIABLE. Change-le, puis « ▶ Lancer » (ou Ctrl+Entrée) : le résultat s'affiche à droite. « ↺ Remettre l'original » annule tes changements.
• « Ta demande » : écris une idée en français (ex. « compter de 1 à 5 »), « Chercher » trouve la recette la plus proche.
• 🌐 WEB (HTML/CSS) : les 4 thèmes « 🌐 Web » en bas de la liste. Une recette Web = une page complète (HTML + son CSS dans <style>). « ▶ Lancer » montre une IMAGE de la page dans RÉSULTAT (Firefox la fabrique en arrière-plan, quelques secondes). « 🌐 Ouvrir dans le navigateur » pour cliquer dedans, « 📱 Téléphone » pour la voir en petit. Pour une page à toi : choisis 🌐 HTML/CSS puis 🤖.
• Si aucune recette ne convient : « 🤖 Demander à mon IA locale ». Ton Ollama écrit le code (en direct) dans la case, tu peux le modifier et le lancer. Rien ne quitte ton PC.
• Quand un programme demande une saisie (input, read…), une case « Saisie » apparaît sous le résultat : une ligne par réponse.
• 🏆 DÉFIS : un code de départ incomplet et un énoncé. Complète-le, lance : l'atelier compare ta sortie à la bonne réponse (✅ ou ❌ avec la ligne qui ne va pas). Après 2 essais ratés, « Voir la solution » apparaît.
• ☆ Favori, ✓ Compris, 🕘 Historique : ta mémoire est gardée dans ~/.local/share/atelier-code/memoire.json.
• Par sécurité, si ton code contient une commande sensible (rm -r, sudo, os.system…), l'atelier te demande confirmation avant de le lancer. Le code tourne dans un dossier temporaire, 10 secondes au maximum.

Raccourcis : Ctrl+Entrée lancer · Ctrl+Maj+I demander à l'IA · Échap quitter."""


# ═══════════════════════════ fenêtre ═══════════════════════════
def teinter_css(css):
    """remplace le violet / bleu fixes par la couleur Cava du moment (comme les autres fenêtres)"""
    try:
        spec = importlib.util.spec_from_file_location("couleurcava", os.path.join(U, "CouleurCava.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m.teinter(css)
    except Exception:
        return css


CSS = """
window { background-color: #12131a; color: #e9e7f4; }
headerbar { background-image: none; background-color: #191b26; color: #e9e7f4; border-bottom: 1px solid #2a2d3e; box-shadow: none; }
headerbar button { background-image: none; background-color: #1b1d29; color: #e9e7f4; border: 1px solid #2a2d3e; border-radius: 999px; box-shadow: none; text-shadow: none; padding: 2px 12px; }
headerbar button:hover { border-color: #c678dd; }
label { color: #e9e7f4; }
.titre { font-size: 17px; font-weight: 800; }
.muted { color: #9b98ad; font-size: 12px; }
.section { color: #9b98ad; font-size: 10px; font-weight: 700; }
.cote { background-color: #151721; border-right: 1px solid #2a2d3e; }
.carte { background-color: #1b1d29; border: 1px solid #2a2d3e; border-radius: 10px; }
.defi { background-color: #2b2412; border: 1px solid #f2c06b; border-radius: 10px; }
.defi label { color: #f6e3b4; }
list, row { background-color: transparent; color: #e9e7f4; }
row { border-radius: 6px; padding: 1px 4px; }
row:hover { background-color: #1b1d29; }
row:selected { background-color: alpha(#c678dd, 0.28); color: #ffffff; }
row:selected label { color: #ffffff; }
entry { background-color: #1b1d29; color: #e9e7f4; border: 1px solid #2a2d3e; border-radius: 8px; padding: 7px 10px; box-shadow: none; caret-color: #c678dd; }
entry:focus { border-color: #c678dd; }
button { background-image: none; background-color: #222534; color: #e9e7f4; border: 1px solid #2a2d3e; border-radius: 7px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
button:hover { border-color: #c678dd; }
button:disabled { opacity: 0.45; }
button.chip { border-radius: 999px; padding: 2px 11px; font-size: 12px; background-color: #1b1d29; }
button.chip.actif { background-color: alpha(#c678dd, 0.28); border-color: #c678dd; color: #ffffff; }
button.mode:checked, button.langue:checked { background-color: alpha(#c678dd, 0.28); border-color: #c678dd; color: #ffffff; }
button.lancer { background-color: #ece9f7; color: #16151d; border-color: #ece9f7; font-weight: 700; }
button.lancer:disabled { opacity: 0.55; }
button.ia { background-color: alpha(#c678dd, 0.22); border-color: #c678dd; }
button.stop { background-color: #4a1f26; border-color: #f06a6a; color: #ffc9c9; }
button.fav-on { color: #f2c06b; border-color: #f2c06b; }
button.ok-on { color: #5dcaa5; border-color: #5dcaa5; }
textview, textview text { background-color: transparent; color: #e9e7f4; }
textview.code, textview.numeros, textview.sortie { font-family: monospace; font-size: 13px; }
textview.codefond text, .codefond { background-color: #14151e; }
textview.numeros text { color: #6c6f86; background-color: #14151e; }
textview.sortiefond text, .sortiefond { background-color: #101119; }
.enteteP { color: #9b98ad; font-size: 10px; font-weight: 700; padding: 6px 10px; border-bottom: 1px solid #2a2d3e; }
progressbar trough { background-color: #222534; min-height: 5px; border-radius: 3px; }
progressbar progress { background-color: #5dcaa5; min-height: 5px; border-radius: 3px; }
.barre { background-color: #191b26; border-top: 1px solid #2a2d3e; }
combobox button { padding: 2px 8px; }
popover, popover box { background-color: #1b1d29; color: #e9e7f4; }
paned > separator { background-color: #2a2d3e; min-width: 2px; }
scrollbar slider { background-color: #3a3d52; border-radius: 4px; }
"""


def fenetre(demarrage=""):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango, GdkPixbuf
    GLib.set_prgname("atelier-code")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL

    donnees = lire_donnees()
    mem = Memoire()
    spec = importlib.util.spec_from_file_location("atelier_parcours", os.path.join(U, "atelier_parcours.py"))
    PARC = importlib.util.module_from_spec(spec); spec.loader.exec_module(PARC)        # 🧭 le Parcours (leçons pas à pas)
    PD = PARC.charger()
    tout = {"par_id": donnees["par_id"]}

    class Atelier:
        # ───────── construction ─────────
        def __init__(self):
            self.mode = "recettes"          # recettes | defis
            self.theme = donnees["themes"][0]
            self.item = None                # recette ou défi courant ; None = code venu de l'IA
            self.lang = "python"
            self.lang_avant = "python"      # dernier langage « programme » (pour revenir après une recette Web)
            self.web_largeur = 1024         # 1024 = PC (texte encore lisible dans la case), 400 = téléphone
            self.ia_demande = ""
            self.ia_explication = ""
            self.edits = {}                 # (id, langue) -> code modifié
            self.chargement = False
            self.run_id = 0
            self.stream = None
            self.echecs = {}                # id défi -> nombre d'essais ratés
            self.chips_liste = []
            self.chips_titre = ""
            self.ollama_ok = False

            css = teinter_css(CSS + PARC.CSS)
            p = Gtk.CssProvider()
            try:
                p.load_from_data(css.encode())
            except Exception:                 # une règle refusée par ce GTK : on charge règle par règle
                bon = ""
                for regle in re.findall(r"[^{}]+\{[^{}]*\}", css):
                    try: Gtk.CssProvider().load_from_data(regle.encode()); bon += regle
                    except Exception: pass
                p = Gtk.CssProvider()
                try: p.load_from_data(bon.encode())
                except Exception: pass
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)

            self.win = Gtk.Window(title="Atelier de code")
            self.win.set_default_size(1180, 800)
            v = self.win.get_screen().get_rgba_visual()
            if v: self.win.set_visual(v)
            self.win.connect("destroy", self.quitter)
            self.win.connect("key-press-event", self.touche)
            self.construire_entete()
            racine = Gtk.Box(orientation=V); self.win.add(racine)
            self.pile = Gtk.Stack(); self.pile.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            racine.pack_start(self.pile, True, True, 0)
            corps = Gtk.Box(orientation=H)
            corps.pack_start(self.construire_cote(), False, False, 0)
            corps.pack_start(self.construire_centre(), True, True, 0)
            self.page_parcours = PARC.construire_page(Gtk, GLib, self, mem, executer, rafraichir=self.maj_compteurs)
            self.pile.add_named(self.page_parcours, "parcours"); self.pile.add_named(corps, "atelier")
            racine.pack_start(self.construire_barre(), False, False, 0)
            self.surligner_tags()

        def cls(self, w, *noms):
            for n in noms: w.get_style_context().add_class(n)
            return w

        def etiquette(self, texte="", *noms, wrap=False):
            l = Gtk.Label(label=texte); l.set_xalign(0)
            if wrap: l.set_line_wrap(True)
            return self.cls(l, *noms)

        def construire_entete(self):
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True)
            hb.set_title("Atelier de code Sica")
            b_aide = Gtk.Button(label="❓"); b_aide.set_tooltip_text("Comment ça marche ?")
            b_aide.connect("clicked", self.montrer_aide); hb.pack_start(b_aide)
            onglets = Gtk.Box(spacing=0); onglets.get_style_context().add_class("linked")
            self.r_par = Gtk.RadioButton.new_with_label_from_widget(None, "🧭 Parcours")
            self.r_rec = Gtk.RadioButton.new_with_label_from_widget(self.r_par, "📚 Antisèche")
            self.r_def = Gtk.RadioButton.new_with_label_from_widget(self.r_par, "🏆 Défis")
            for r in (self.r_par, self.r_rec, self.r_def):
                r.set_mode(False); self.cls(r, "mode"); onglets.pack_start(r, False, False, 0)
            self.r_par.set_tooltip_text("Apprendre pas à pas : une notion à la fois")
            self.r_rec.set_tooltip_text(f"Tes {len(donnees['recettes'])} recettes (dont 🌐 Web), pour retrouver un code déjà vu")
            self.r_def.set_tooltip_text("Des exercices libres : mieux après les leçons du Parcours")
            self.r_par.connect("toggled", lambda b: b.get_active() and self.pile.set_visible_child_name("parcours"))
            self.r_rec.connect("toggled", lambda b: b.get_active() and (self.pile.set_visible_child_name("atelier"), self.changer_mode("recettes")))
            self.r_def.connect("toggled", lambda b: b.get_active() and (self.pile.set_visible_child_name("atelier"), self.changer_mode("defis")))
            hb.pack_start(onglets)
            self.b_compris = Gtk.Button(label="✓ Compris 0"); self.b_compris.set_tooltip_text("Recettes que tu as marquées comme comprises")
            self.b_compris.set_sensitive(False)
            self.m_favoris = Gtk.MenuButton(label="★ Favoris"); self.pop_favoris = Gtk.Popover(); self.m_favoris.set_popover(self.pop_favoris)
            self.m_histo = Gtk.MenuButton(label="🕘 Historique"); self.pop_histo = Gtk.Popover(); self.m_histo.set_popover(self.pop_histo)
            self.m_favoris.connect("toggled", lambda b: b.get_active() and self.remplir_liste(self.pop_favoris, mem.d["favoris"], "Aucun favori : clique ☆ Favori sur une recette."))
            self.m_histo.connect("toggled", lambda b: b.get_active() and self.remplir_liste(self.pop_histo, mem.d["historique"], "Ton historique est vide."))
            for w in (self.b_compris, self.m_favoris, self.m_histo): hb.pack_end(w)
            self.win.set_titlebar(hb)

        def construire_cote(self):
            cote = self.cls(Gtk.Box(orientation=V, spacing=4), "cote"); cote.set_size_request(230, -1)
            cote.set_border_width(10)
            cote.pack_start(self.etiquette("THÈMES", "section"), False, False, 6)
            self.liste_themes = Gtk.ListBox(); self.liste_themes.set_selection_mode(Gtk.SelectionMode.SINGLE)
            self.rows_themes = []
            for t in donnees["themes"]:
                row = Gtk.ListBoxRow(); bx = Gtk.Box(spacing=6); bx.set_border_width(3)
                nom = Gtk.Label(label=t); nom.set_xalign(0)
                cpt = self.cls(Gtk.Label(label=""), "muted")
                bx.pack_start(nom, True, True, 0); bx.pack_end(cpt, False, False, 0)
                row.add(bx); self.liste_themes.add(row); self.rows_themes.append(cpt)
            self.liste_themes.connect("row-selected", self.theme_choisi)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste_themes)
            cote.pack_start(sc, True, True, 0)
            self.prog_txt = self.etiquette("", "muted", wrap=True)
            self.prog = Gtk.ProgressBar()
            cote.pack_start(self.prog_txt, False, False, 4); cote.pack_start(self.prog, False, False, 2)
            return cote

        def construire_centre(self):
            c = Gtk.Box(orientation=V, spacing=8); c.set_border_width(14)
            q = Gtk.Box(spacing=8)
            self.demande = Gtk.Entry(); self.demande.set_placeholder_text("Ta demande en français… (ex. compter de 1 à 5)")
            self.demande.connect("activate", self.chercher_clic)
            b_ch = Gtk.Button(label="Chercher"); b_ch.connect("clicked", self.chercher_clic)
            q.pack_start(self.demande, True, True, 0); q.pack_start(b_ch, False, False, 0); c.pack_start(q, False, False, 0)

            self.chips_titre_lbl = self.etiquette("", "muted"); c.pack_start(self.chips_titre_lbl, False, False, 0)
            self.chips = Gtk.FlowBox(); self.chips.set_selection_mode(Gtk.SelectionMode.NONE); self.chips.set_homogeneous(False)
            self.chips.set_max_children_per_line(10); self.chips.set_valign(Gtk.Align.START); self.chips.set_column_spacing(6); self.chips.set_row_spacing(6)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.set_min_content_height(70)
            sc.set_max_content_height(70); sc.add(self.chips); c.pack_start(sc, False, False, 0)

            lg = Gtk.Box(spacing=6); self.radios = {}; groupe = None
            for l in LANGS:
                r = Gtk.RadioButton.new_with_label_from_widget(groupe, NOM_L[l]); groupe = groupe or r
                r.set_mode(False); self.cls(r, "langue"); lg.pack_start(r, False, False, 0)
                r.connect("toggled", self.langue_toggled, l); self.radios[l] = r
            self.runtime = self.etiquette("", "muted"); lg.pack_end(self.runtime, False, False, 0)
            c.pack_start(lg, False, False, 0)

            self.def_boite = self.cls(Gtk.Box(), "defi"); self.def_boite.set_border_width(0)
            self.def_txt = self.etiquette("", wrap=True); self.def_txt.set_margin_start(12); self.def_txt.set_margin_end(12)
            self.def_txt.set_margin_top(8); self.def_txt.set_margin_bottom(8); self.def_txt.set_selectable(True)
            self.def_boite.pack_start(self.def_txt, True, True, 0); c.pack_start(self.def_boite, False, False, 0)

            self.paned = Gtk.Paned(orientation=H); c.pack_start(self.paned, True, True, 0)
            self.paned.pack1(self.construire_code(), True, False); self.paned.pack2(self.construire_sortie(), True, False)
            self.paned.set_position(640)

            act = Gtk.Box(spacing=6)
            self.b_lancer = self.cls(Gtk.Button(label="▶ Lancer"), "lancer"); self.b_lancer.connect("clicked", self.lancer)
            self.b_expl = Gtk.Button(label="ⓘ Expliquer"); self.b_expl.connect("clicked", self.expliquer)
            self.b_fav = Gtk.Button(label="☆ Favori"); self.b_fav.connect("clicked", self.favori)
            self.b_ok = Gtk.Button(label="✓ Compris"); self.b_ok.connect("clicked", self.compris)
            self.b_orig = Gtk.Button(label="↺ Remettre l'original"); self.b_orig.connect("clicked", self.remettre)
            self.b_sol = Gtk.Button(label="💡 Voir la solution"); self.b_sol.connect("clicked", self.solution)
            for b in (self.b_lancer, self.b_expl, self.b_fav, self.b_ok, self.b_orig, self.b_sol): act.pack_start(b, False, False, 0)
            self.combo = Gtk.ComboBoxText()
            for m in MODELES: self.combo.append_text(NOMS[m])
            self.combo.set_active(MODELES.index(modele_ia())); self.combo.connect("changed", self.modele_change)
            self.b_ia = self.cls(Gtk.Button(label="🤖 Demander à mon IA locale"), "ia"); self.b_ia.connect("clicked", self.ia_clic)
            act.pack_end(self.b_ia, False, False, 0); act.pack_end(self.combo, False, False, 0)
            c.pack_start(act, False, False, 0)

            self.info_boite = self.cls(Gtk.Box(), "carte")
            self.info = self.etiquette("", wrap=True); self.info.set_selectable(True)
            for m in ("top", "bottom"): getattr(self.info, "set_margin_" + m)(8)
            for m in ("start", "end"): getattr(self.info, "set_margin_" + m)(12)
            self.info_boite.pack_start(self.info, True, True, 0); c.pack_start(self.info_boite, False, False, 0)
            return c

        def construire_code(self):
            b = self.cls(Gtk.Box(orientation=V), "carte")
            tete = Gtk.Box(); self.code_titre = self.etiquette("CODE", "enteteP")
            self.b_copier = Gtk.Button(label="Copier"); self.b_copier.set_relief(Gtk.ReliefStyle.NONE); self.b_copier.connect("clicked", self.copier)
            tete.pack_start(self.code_titre, True, True, 0); tete.pack_end(self.b_copier, False, False, 4); b.pack_start(tete, False, False, 0)
            self.buf = Gtk.TextBuffer()
            self.vue = Gtk.TextView(buffer=self.buf); self.cls(self.vue, "code", "codefond")
            self.vue.set_wrap_mode(Gtk.WrapMode.NONE); self.vue.set_monospace(True)
            self.vue.set_left_margin(8); self.vue.set_top_margin(8); self.vue.set_bottom_margin(8); self.vue.set_right_margin(8)
            self.nbuf = Gtk.TextBuffer(); self.nums = Gtk.TextView(buffer=self.nbuf); self.cls(self.nums, "numeros")
            self.nums.set_editable(False); self.nums.set_cursor_visible(False); self.nums.set_can_focus(False)
            self.nums.set_justification(Gtk.Justification.RIGHT); self.nums.set_left_margin(6); self.nums.set_right_margin(8)
            self.nums.set_top_margin(8); self.nums.set_bottom_margin(8); self.nums.set_monospace(True); self.nums.set_size_request(46, -1)
            ed = Gtk.Box(); ed.pack_start(self.nums, False, False, 0); ed.pack_start(self.vue, True, True, 0)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC); sc.set_min_content_height(220); sc.add(ed)
            b.pack_start(sc, True, True, 0)
            self.buf.connect("changed", self.code_modifie)
            self.vue.connect("key-press-event", self.touche_code)
            return b

        def construire_sortie(self):
            b = self.cls(Gtk.Box(orientation=V), "carte")
            tete = Gtk.Box(); tete.pack_start(self.etiquette("RÉSULTAT", "enteteP"), True, True, 0)
            self.chrono = self.cls(Gtk.Label(label=""), "muted"); self.chrono.set_margin_end(10); tete.pack_end(self.chrono, False, False, 0)
            # 🌐 Web : ouvrir la page dans le navigateur / voir en taille téléphone (visibles seulement en HTML/CSS)
            self.b_web_tel = Gtk.ToggleButton(label="📱 Téléphone"); self.b_web_tel.set_relief(Gtk.ReliefStyle.NONE)
            self.b_web_tel.set_tooltip_text("Voir la page en largeur téléphone (400 px)"); self.b_web_tel.connect("toggled", self.web_taille)
            self.b_web_nav = Gtk.Button(label="🌐 Ouvrir dans le navigateur"); self.b_web_nav.set_relief(Gtk.ReliefStyle.NONE)
            self.b_web_nav.set_tooltip_text("Ouvre la page dans ton navigateur, pour cliquer dedans"); self.b_web_nav.connect("clicked", self.web_navigateur)
            tete.pack_end(self.b_web_nav, False, False, 0); tete.pack_end(self.b_web_tel, False, False, 0)
            b.pack_start(tete, False, False, 0)
            self.obuf = Gtk.TextBuffer(); self.obuf.create_tag("err", foreground="#f06a6a"); self.obuf.create_tag("dim", foreground="#9b98ad")
            self.obuf.create_tag("ok", foreground="#5dcaa5")
            ov = Gtk.TextView(buffer=self.obuf); self.cls(ov, "sortie", "sortiefond"); self.ov = ov; ov.set_editable(False); ov.set_cursor_visible(False)
            ov.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); ov.set_monospace(True)
            for m in ("left", "right", "top", "bottom"): getattr(ov, "set_" + m + "_margin")(8)
            sc = Gtk.ScrolledWindow(); sc.set_min_content_height(120); sc.add(ov); b.pack_start(sc, True, True, 0)
            # sortie attendue (défis)
            self.att_boite = Gtk.Box(orientation=V)
            self.att_boite.pack_start(self.etiquette("SORTIE ATTENDUE", "enteteP"), False, False, 0)
            self.abuf = Gtk.TextBuffer(); av = Gtk.TextView(buffer=self.abuf); self.cls(av, "sortie", "sortiefond")
            av.set_editable(False); av.set_cursor_visible(False); av.set_monospace(True)
            for m in ("left", "right", "top", "bottom"): getattr(av, "set_" + m + "_margin")(8)
            sca = Gtk.ScrolledWindow(); sca.set_min_content_height(60); sca.set_max_content_height(100); sca.add(av)
            self.att_boite.pack_start(sca, False, False, 0); b.pack_start(self.att_boite, False, False, 0)
            # saisie
            self.sai_boite = Gtk.Box(orientation=V)
            self.sai_boite.pack_start(self.etiquette("SAISIE (une ligne par réponse)", "enteteP"), False, False, 0)
            self.sbuf = Gtk.TextBuffer(); sv = Gtk.TextView(buffer=self.sbuf); self.cls(sv, "sortie", "codefond"); sv.set_monospace(True)
            for m in ("left", "right", "top", "bottom"): getattr(sv, "set_" + m + "_margin")(8)
            scs = Gtk.ScrolledWindow(); scs.set_min_content_height(56); scs.set_max_content_height(90); scs.add(sv)
            self.sai_boite.pack_start(scs, False, False, 0); b.pack_start(self.sai_boite, False, False, 0)
            return b

        def construire_barre(self):
            b = self.cls(Gtk.Box(spacing=8), "barre"); b.set_border_width(6)
            self.point = Gtk.Label(label="●"); self.statut = self.cls(Gtk.Label(label="Ollama : je regarde…"), "muted")
            b.pack_start(self.point, False, False, 6); b.pack_start(self.statut, False, False, 0)
            b.pack_end(self.cls(Gtk.Label(label="Ctrl+Entrée lancer · Ctrl+Maj+I IA · Échap quitter"), "muted"), False, False, 8)
            return b

        # ───────── démarrage ─────────
        def demarrer(self):
            self.win.show_all()
            self.restaurer(demarrage)
            if demarrage not in ("defi", "historique", "favoris"): self.r_par.set_active(True); self.pile.set_visible_child_name("parcours")
            else: self.pile.set_visible_child_name("atelier")
            self.verifier_ollama(); GLib.timeout_add_seconds(20, self.verifier_ollama)
            if demarrage == "aide": GLib.idle_add(self.montrer_aide)
            elif demarrage == "historique": GLib.idle_add(self.m_histo.set_active, True)
            elif demarrage == "favoris": GLib.idle_add(self.m_favoris.set_active, True)
            Gtk.main()

        def restaurer(self, arg):
            if arg == "defi":
                self.r_def.set_active(True); d = self.defi_du_jour(); self.theme = d["theme"]; self.selectionner_theme(d["theme"])
                self.charger(d); return
            dern = mem.d.get("derniere") or {}
            item = donnees["par_id"].get(dern.get("id", ""))
            if dern.get("mode") == "defis": self.r_def.set_active(True)
            if item:
                if dern.get("lang") in LANGS: self.radios[dern["lang"]].set_active(True)
                self.selectionner_theme(item["theme"]); self.charger(item)
            else:
                self.selectionner_theme(self.theme)
                premier = [r for r in donnees["recettes"] if r["theme"] == self.theme][0]; self.charger(premier)
            self.maj_compteurs()

        def defi_du_jour(self):
            ds = donnees["defis"]; non = [d for d in ds if not mem.defi_reussi(d["id"])] or ds
            return non[dt.date.today().toordinal() % len(non)]

        # ───────── affichage ─────────
        def selectionner_theme(self, t):
            self.theme = t
            self.liste_themes.select_row(self.liste_themes.get_row_at_index(donnees["themes"].index(t)))

        def theme_choisi(self, _lb, row):
            if row is None: return
            self.theme = donnees["themes"][row.get_index()]
            liste = [x for x in (donnees["defis"] if self.mode == "defis" else donnees["recettes"]) if x["theme"] == self.theme]
            self.afficher_chips(liste, "")
            if liste and (self.item is None or self.item["theme"] != self.theme): self.charger(liste[0])

        def afficher_chips(self, liste, titre):
            self.chips_liste = liste
            for ch in self.chips.get_children(): self.chips.remove(ch)
            self.chips_titre_lbl.set_text(titre)
            self.boutons_chips = {}
            for x in liste:
                verrou = ""
                if x["id"].startswith("d") and not mem.defi_reussi(x["id"]):
                    lec = PARC.lecon_pour_theme(PD, x["theme"])
                    if not lec or lec["id"] not in PARC.etat(mem)["faites"]: verrou = "🔒 "
                b = self.cls(Gtk.Button(label=verrou + x["titre"]), "chip"); b.connect("clicked", lambda _b, x=x: self.charger(x))
                self.chips.add(b); self.boutons_chips[x["id"]] = b
            self.chips.show_all(); self.marquer_chip()

        def marquer_chip(self):
            for rid, b in getattr(self, "boutons_chips", {}).items():
                ctx = b.get_style_context()
                if self.item and rid == self.item["id"]: ctx.add_class("actif")
                else: ctx.remove_class("actif")

        def changer_mode(self, mode):
            if mode == self.mode: return
            self.mode = mode
            self.item = None; self.maj_compteurs()
            self.theme_choisi(self.liste_themes, self.liste_themes.get_selected_row())
            if mode == "defis" and self.lang == "web": self.radios[self.lang_avant].set_active(True)
            self.maj_langues()

        def texte_info(self, t):
            self.info.set_text(t)

        def sortie_set(self, morceaux):
            self.obuf.set_text("", -1)
            for texte, tag in morceaux:
                if tag: self.obuf.insert_with_tags_by_name(self.obuf.get_end_iter(), texte, tag)
                else: self.obuf.insert(self.obuf.get_end_iter(), texte)

        def charger(self, item, langue=None, code=None):
            """affiche une recette ou un défi dans la langue courante"""
            if self.stream: self.stream["stop"] = True
            cible = langue if langue in LANGS else self.lang
            if "web" in (item.get("code") or {}): cible = "web"                 # recette Web → HTML/CSS
            elif cible == "web": cible = self.lang_avant                         # recette « programme » → retour au langage d'avant
            self.item = item
            if cible != self.lang: self.radios[cible].set_active(True)
            self.item = item; self.run_id += 1
            if item["id"] in donnees["par_id"] and item["id"].startswith("d") != (self.mode == "defis"):
                self.mode = "defis" if item["id"].startswith("d") else "recettes"
                (self.r_def if self.mode == "defis" else self.r_rec).set_active(True)
            if self.theme != item["theme"]: self.selectionner_theme(item["theme"])
            if not any(x["id"] == item["id"] for x in self.chips_liste):
                src = donnees["defis"] if item["id"].startswith("d") else donnees["recettes"]
                self.afficher_chips([x for x in src if x["theme"] == item["theme"]], "")
            self.marquer_chip()
            self.demande.set_text(item["titre"].lower() if item["id"].startswith("r") else "")
            self.sbuf.set_text(item.get("stdin", ""), -1)
            self.def_boite.set_visible(item["id"].startswith("d")); self.att_boite.set_visible(item["id"].startswith("d"))
            if item["id"].startswith("d"):
                lec = PARC.lecon_pour_theme(PD, item["theme"]); p = PARC.etat(mem)
                conseil = ""
                if not mem.defi_reussi(item["id"]):
                    if lec and lec["id"] not in p["faites"]: conseil = f"🔒 Conseil : fais d'abord la leçon « {lec['titre']} » dans 🧭 Parcours (tu peux essayer quand même).\n"
                    elif not lec: conseil = "🔒 Ce thème arrive au niveau 2 du Parcours : défi pour les curieux.\n"
                self.def_txt.set_text(conseil + "🏆 Défi · " + item["theme"] + " : " + item["titre"] + "\n" + item["explain"])
                self.abuf.set_text(item["sortie"] + "\n", -1)
                self.b_sol.set_visible(self.echecs.get(item["id"], 0) >= 2)
                self.b_ok.set_visible(False)
                self.texte_info("Complète le code (la ligne « ✏️ à toi d'écrire ici »), puis ▶ Lancer. Besoin d'aide ? « ⓘ Expliquer » donne l'indice.")
            else:
                self.b_sol.set_visible(False); self.b_ok.set_visible(True)
                self.texte_info(item["explain"])
            self.afficher_code(code)
            self.sortie_set([("Clique « ▶ Lancer » (Ctrl+Entrée).", "dim")]); self.chrono.set_text("")
            mem.d["derniere"] = {"mode": self.mode, "id": item["id"], "lang": self.lang}
            if item["id"].startswith("r") or True:
                mem.historique({"id": item["id"], "q": item["titre"], "lang": self.lang})
            self.maj_boutons()

        def code_de(self, item, lang):
            if item["id"].startswith("d"): return item["depart"][lang]
            return item["code"][lang]

        def afficher_code(self, force=None):
            self.chargement = True
            if force is not None: code = force
            elif self.item is None: code = self.edits.get(("ia", self.lang), "")
            else: code = self.edits.get((self.item["id"], self.lang), self.code_de(self.item, self.lang))
            self.buf.set_text(code, -1)
            self.chargement = False
            self.code_titre.set_text(f"CODE · {NOM_L[self.lang].upper()} · MODIFIABLE")
            self.runtime.set_text("aperçu fait par Firefox (en arrière-plan)" if self.lang == "web" else
                                  ("compile avec rustc puis lance" if self.lang == "rust" else "lancé avec " + OUTIL[self.lang]))
            for w in (self.b_web_tel, self.b_web_nav): w.set_visible(self.lang == "web")
            self.surligner(); self.numeroter(); self.maj_saisie(); self.maj_langues()

        def maj_langues(self):
            """recette Web → seuls HTML/CSS ; recette « programme » ou défi → pas HTML/CSS ; code de l'IA → tout"""
            web = self.item is not None and "web" in (self.item.get("code") or {})
            for l, r in self.radios.items():
                if l == "web": r.set_sensitive(self.mode != "defis" and (self.item is None or web))
                else: r.set_sensitive(not web)

        def code_actuel(self):
            return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), False)

        def code_modifie(self, *_):
            self.numeroter(); self.surligner(); self.maj_saisie()
            if self.chargement: return
            cle = ("ia", self.lang) if self.item is None else (self.item["id"], self.lang)
            self.edits[cle] = self.code_actuel()

        def numeroter(self):
            n = self.buf.get_line_count()
            self.nbuf.set_text("\n".join(str(i) for i in range(1, n + 1)), -1)

        def surligner_tags(self):
            for nom, kw in (("kw", dict(foreground="#c8a6ff", weight=Pango.Weight.BOLD)), ("str", dict(foreground="#8fd8a8")),
                            ("num", dict(foreground="#f2b36b")), ("var", dict(foreground="#7fc4ff")),
                            ("com", dict(foreground="#6c6f86", style=Pango.Style.ITALIC))):
                self.buf.create_tag(nom, **kw)

        def surligner(self):
            code = self.code_actuel()
            self.buf.remove_all_tags(self.buf.get_start_iter(), self.buf.get_end_iter())
            for typ, a, b in jetons_couleur(code, self.lang):
                self.buf.apply_tag_by_name(typ, self.buf.get_iter_at_offset(a), self.buf.get_iter_at_offset(b))

        def maj_saisie(self):
            self.sai_boite.set_visible(self.lang != "web" and besoin_saisie(self.code_actuel()))

        def maj_boutons(self):
            ia = self.item is None
            cle = self.cle_courante()
            fav = bool(cle and mem.est_favori(cle))
            self.b_fav.set_label("★ Favori" if fav else "☆ Favori")
            (self.b_fav.get_style_context().add_class if fav else self.b_fav.get_style_context().remove_class)("fav-on")
            ok = bool(self.item and mem.est_compris(self.item["id"]))
            self.b_ok.set_label("✓ Compris" if ok else "○ Pas encore compris")
            (self.b_ok.get_style_context().add_class if ok else self.b_ok.get_style_context().remove_class)("ok-on")
            self.b_expl.set_sensitive(self.item is not None or bool(self.ia_explication))
            self.b_orig.set_sensitive(not ia)
            self.maj_compteurs()

        def maj_compteurs(self):
            nb = len(mem.d["compris"]); self.b_compris.set_label(f"✓ Compris {nb}")
            tot_r = len(donnees["recettes"]); tot_d = len(donnees["defis"])
            self.prog.set_fraction(min(1.0, nb / max(1, tot_r)))
            self.prog_txt.set_text(f"Progression · {nb} recettes comprises sur {tot_r}\n🏆 {len(mem.d['defis'])} défis réussis sur {tot_d}")
            for i, t in enumerate(donnees["themes"]):
                if self.mode == "defis":
                    ids = [d["id"] for d in donnees["defis"] if d["theme"] == t]; ok = sum(1 for x in ids if mem.defi_reussi(x))
                else:
                    ids = [r["id"] for r in donnees["recettes"] if r["theme"] == t]; ok = sum(1 for x in ids if mem.est_compris(x))
                self.rows_themes[i].set_text(f"{ok}/{len(ids)}")

        def cle_courante(self):
            if self.item is not None: return {"id": self.item["id"], "q": self.item["titre"], "lang": self.lang}
            if self.ia_demande: return {"id": "ia", "q": self.ia_demande, "lang": self.lang, "code": self.edits.get(("ia", self.lang), "")}
            return None

        # ───────── actions ─────────
        def langue_toggled(self, bouton, l):
            if not bouton.get_active() or l == self.lang: return
            self.lang = l; self.run_id += 1
            if l != "web": self.lang_avant = l
            self.afficher_code(); self.sortie_set([("Clique « ▶ Lancer » (Ctrl+Entrée).", "dim")]); self.chrono.set_text("")
            if self.item is not None: mem.d["derniere"] = {"mode": self.mode, "id": self.item["id"], "lang": l}
            self.maj_boutons()

        def chercher_clic(self, *_):
            q = self.demande.get_text().strip()
            if not q: return
            if self.mode == "defis": self.r_rec.set_active(True)
            res = chercher(q, donnees)
            if not res:
                self.texte_info("Aucune recette ne correspond à « " + q + " ». Essaie d'autres mots, ou clique « 🤖 Demander à mon IA locale » : ton Ollama écrira le code.")
                return
            self.afficher_chips(res, f"Résultats pour « {q} »")
            self.charger(res[0])
            self.demande.set_text(q)

        def expliquer(self, *_):
            if self.item is None: self.texte_info(self.ia_explication or "Pas d'explication pour l'instant."); return
            if self.item["id"].startswith("d"):
                self.texte_info("💡 Indice : " + self.item["indice"]); return
            self.texte_info(self.item["explain"])

        def remettre(self, *_):
            if self.item is None: return
            self.edits.pop((self.item["id"], self.lang), None); self.afficher_code()
            self.sortie_set([("Code d'origine remis.", "dim")]); self.chrono.set_text("")

        def solution(self, *_):
            if not self.item or not self.item["id"].startswith("d"): return
            code = self.item["solution"][self.lang]; self.edits[(self.item["id"], self.lang)] = code; self.afficher_code(code)
            self.texte_info("Voici une solution. Lance-la, puis essaie de la réécrire à ta façon.")

        def copier(self, *_):
            Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.code_actuel(), -1)
            self.b_copier.set_label("Copié ✓"); GLib.timeout_add(1200, lambda: (self.b_copier.set_label("Copier"), False)[1])

        def favori(self, *_):
            cle = self.cle_courante()
            if not cle:
                self.texte_info("Rien à mettre en favori pour l'instant."); return
            mem.basculer_favori(cle); self.maj_boutons()

        def compris(self, *_):
            if self.item and self.item["id"].startswith("r"): mem.basculer_compris(self.item["id"]); self.maj_boutons()

        def montrer_aide(self, *_):
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Atelier de code")
            d.format_secondary_text(AIDE); d.run(); d.destroy(); return False

        def confirmer(self, texte):
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.NONE,
                                  text="Ce code contient une commande sensible")
            d.format_secondary_text(texte)
            d.add_button("Annuler", Gtk.ResponseType.CANCEL); d.add_button("Lancer quand même", Gtk.ResponseType.OK)
            r = d.run(); d.destroy(); return r == Gtk.ResponseType.OK

        def lancer(self, *_):
            if self.stream: return
            code = self.code_actuel()
            if not code.strip(): self.sortie_set([("Le code est vide.", "dim")]); return
            if self.lang == "web": self.lancer_web(code); return
            if code_sensible(code) and not self.confirmer("Le code supprime des fichiers, utilise sudo, lance un autre programme ou touche au système. "
                                                          "Il tourne avec tes droits, sur ton vrai PC. Ne le lance que si tu comprends ce qu'il fait."):
                return
            saisie = self.sbuf.get_text(self.sbuf.get_start_iter(), self.sbuf.get_end_iter(), False)
            if saisie and not saisie.endswith("\n"): saisie += "\n"
            self.run_id += 1; rid = self.run_id; lang = self.lang
            self.b_lancer.set_sensitive(False); self.b_lancer.set_label("⏳ Exécution…")
            self.sortie_set([("Exécution…" + (" (compilation en cours)" if lang == "rust" else ""), "dim")])
            threading.Thread(target=lambda: GLib.idle_add(self.fin_lancer, rid, lang, executer(lang, code, saisie)), daemon=True).start()

        def fin_lancer(self, rid, lang, r):
            self.b_lancer.set_sensitive(True); self.b_lancer.set_label("▶ Lancer")
            if rid != self.run_id: return False
            morceaux = []
            if r["absent"]:
                morceaux.append((f"{r['absent']} n'est pas installé sur ce PC.\nInstalle-le avec :  {INSTALLER[lang]}", "err"))
            else:
                if r["out"]: morceaux.append((r["out"], None))
                if r["compilation"]: morceaux.append(("❌ Le programme ne compile pas :\n" + r["err"][-2500:], "err"))
                elif r["err"]: morceaux.append((("\n" if r["out"] and not r["out"].endswith("\n") else "") + r["err"][-2500:], "err"))
                if r["delai"]: morceaux.append((f"\n⏱️ Arrêté après {DELAI} s (boucle sans fin ?).", "err"))
                if r["trop"]: morceaux.append(("\n✂️ Trop de texte affiché : arrêté.", "err"))
                if not morceaux: morceaux.append(("(le programme n'affiche rien)", "dim"))
            self.sortie_set(morceaux)
            self.chrono.set_text(f"{r['temps']:.2f} s · code retour {r['rc']}" if not r["absent"] else "")
            if self.item is not None and self.item["id"].startswith("d") and not r["absent"]: self.evaluer_defi(r)
            return False

        # ───────── 🌐 Web : aperçu de la page ─────────
        def lancer_web(self, code):
            self.run_id += 1; rid = self.run_id; larg = self.web_largeur
            self.b_lancer.set_sensitive(False); self.b_lancer.set_label("⏳ Aperçu…")
            self.sortie_set([("Firefox fabrique l'image de la page… (quelques secondes)", "dim")]); self.chrono.set_text("")
            threading.Thread(target=lambda: GLib.idle_add(self.fin_web, rid, apercu_web(code, larg, 1400 if larg < 600 else 900)), daemon=True).start()

        def fin_web(self, rid, r):
            self.b_lancer.set_sensitive(True); self.b_lancer.set_label("▶ Lancer")
            if rid != self.run_id: return False
            if r["absent"]: self.sortie_set([("Firefox n'est pas installé sur ce PC.\nInstalle-le avec :  " + INSTALLER["web"], "err")]); return False
            if not r["png"]: self.sortie_set([("❌ " + r["err"], "err")]); return False
            try:
                larg = max(200, self.ov.get_allocated_width() - 24)
                pb = GdkPixbuf.Pixbuf.new_from_file(r["png"])
                if pb.get_width() > larg: pb = pb.scale_simple(larg, int(pb.get_height() * larg / pb.get_width()), GdkPixbuf.InterpType.BILINEAR)
            except Exception as ex:
                self.sortie_set([("❌ Image illisible : " + str(ex), "err")]); return False
            self.obuf.set_text("", -1)
            self.obuf.insert_pixbuf(self.obuf.get_end_iter(), pb)
            self.obuf.insert_with_tags_by_name(self.obuf.get_end_iter(),
                "\nAperçu " + (f"téléphone ({r['largeur']} px)" if r["largeur"] < 600 else f"PC ({r['largeur']} px)") + " · 🌐 Ouvrir dans le navigateur pour cliquer dedans.", "dim")
            self.chrono.set_text(f"{r['temps']:.1f} s")
            return False

        def web_taille(self, b):
            self.web_largeur = 400 if b.get_active() else 1024
            if self.lang == "web" and self.code_actuel().strip(): self.lancer()

        def web_navigateur(self, *_):
            code = self.code_actuel()
            if not code.strip(): return
            subprocess.Popen(["xdg-open", page_web(code)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def evaluer_defi(self, r):
            d = self.item
            ok, msg = comparer(r["out"], d["sortie"])
            if r["rc"] != 0 or r["delai"] or r["compilation"]: ok, msg = False, "Le programme s'est arrêté sur une erreur : lis le message à droite."
            if ok:
                mem.reussir_defi(d["id"]); self.texte_info("✅ Bravo, c'est la bonne sortie ! Défi réussi."); self.b_sol.set_visible(False)
                self.obuf.insert_with_tags_by_name(self.obuf.get_end_iter(), "\n✅ Défi réussi", "ok")
            else:
                n = self.echecs.get(d["id"], 0) + 1; self.echecs[d["id"]] = n
                txt = "❌ " + msg
                if n >= 1: txt += "\n💡 Indice : " + d["indice"]
                if n >= 2: txt += "\n(Le bouton « 💡 Voir la solution » est apparu.)"; self.b_sol.set_visible(True)
                self.texte_info(txt)
            self.maj_compteurs()

        # ───────── IA locale ─────────
        def modele_change(self, combo):
            i = combo.get_active()
            if i >= 0: ecrire_conf_ia("modele", MODELES[i])

        def ia_clic(self, *_):
            if self.stream: self.stream["stop"] = True; return
            q = self.demande.get_text().strip()
            if not q: self.texte_info("Écris d'abord ce que tu veux dans « Ta demande », puis clique 🤖."); return
            if self.mode == "defis": self.r_rec.set_active(True)
            self.item = None; self.marquer_chip(); self.def_boite.hide(); self.att_boite.hide(); self.b_sol.hide(); self.b_ok.show(); self.maj_langues()
            self.ia_demande = q; self.ia_explication = ""; self.run_id += 1
            self.chargement = True; self.buf.set_text("", -1); self.chargement = False
            self.edits[("ia", self.lang)] = ""; self.numeroter(); self.surligner()
            self.sortie_set([("L'IA écrit le code… quand elle a fini, clique « ▶ Lancer ».", "dim")])
            modele = MODELES[max(0, self.combo.get_active())]; lang = self.lang
            self.stream = {"stop": False}; flux = self.stream
            self.b_ia.set_label("⏹ Arrêter"); self.cls(self.b_ia, "stop"); self.b_ia.get_style_context().remove_class("ia")
            self.b_lancer.set_sensitive(False)
            self.point.set_markup('<span foreground="#f2c06b">●</span>'); self.statut.set_text(f"{modele} écrit… (sur le processeur : 10 à 30 s avant les premiers mots)")
            self.texte_info("L'IA locale réfléchit. Le code apparaît mot à mot dans la case.")
            threading.Thread(target=self.ia_travail, args=(flux, q, lang, modele), daemon=True).start()

        def ia_travail(self, flux, q, lang, modele):
            if not ollama_pret():
                GLib.idle_add(self.ia_fin, flux, q, lang, "", "Ollama ne répond pas. Lance-le avec :  ollama serve"); return
            total = ""
            try:
                total = discuter([{"role": "user", "content": question_ia(q, lang)}], modele,
                                 lambda t: GLib.idle_add(self.ia_morceau, flux, t), lambda: flux["stop"])
                GLib.idle_add(self.ia_fin, flux, q, lang, total, "")
            except Exception as ex:
                GLib.idle_add(self.ia_fin, flux, q, lang, total, str(ex))

        def ia_morceau(self, flux, total):
            if self.stream is not flux: return False
            code, _expl, _fini = extraire_code(total)
            if code:
                self.chargement = True; self.buf.set_text(code, -1); self.chargement = False
                self.numeroter(); self.surligner()
            return False

        def ia_fin(self, flux, q, lang, total, erreur):
            if self.stream is not flux: return False
            self.stream = None
            self.b_ia.set_label("🤖 Demander à mon IA locale"); self.b_ia.get_style_context().remove_class("stop"); self.b_ia.get_style_context().add_class("ia")
            self.b_lancer.set_sensitive(True)
            self.point.set_markup('<span foreground="#5dcaa5">●</span>' if not erreur else '<span foreground="#f06a6a">●</span>')
            self.statut.set_text("Ollama prêt · localhost:11434" if not erreur else "Ollama : erreur")
            code, expl, fini = extraire_code(total)
            if erreur and not code:
                self.texte_info("⚠️ " + erreur); return False
            if not code:
                self.texte_info("L'IA n'a pas renvoyé de bloc de code. Voici sa réponse :\n" + total.strip()[:1500]); return False
            self.chargement = True; self.buf.set_text(code, -1); self.chargement = False
            self.edits[("ia", self.lang)] = code
            self.ia_explication = expl or "L'IA n'a pas ajouté d'explication."
            self.texte_info(("⏹ Arrêté. " if flux["stop"] else "") + (("⚠️ " + erreur + "\n") if erreur else "") + "🤖 " + self.ia_explication)
            self.numeroter(); self.surligner(); self.maj_saisie()
            if not flux["stop"] and not erreur:
                mem.historique({"id": "ia", "q": q, "lang": lang, "code": code})
            self.maj_boutons()
            return False

        def verifier_ollama(self):
            def travail():
                ok = ollama_repond(1)
                GLib.idle_add(self.statut_ollama, ok)
            if not self.stream: threading.Thread(target=travail, daemon=True).start()
            return True

        def statut_ollama(self, ok):
            if self.stream: return False
            self.ollama_ok = ok
            self.point.set_markup('<span foreground="%s">●</span>' % ("#5dcaa5" if ok else "#f06a6a"))
            self.statut.set_text("Ollama prêt · localhost:11434" if ok else "Ollama éteint : il démarrera tout seul quand tu cliqueras 🤖")
            return False

        # ───────── listes (historique, favoris) ─────────
        def remplir_liste(self, pop, entrees, vide):
            ancien = pop.get_child()
            if ancien: pop.remove(ancien)
            bx = Gtk.Box(orientation=V, spacing=2); bx.set_border_width(8)
            if not entrees: bx.pack_start(self.cls(Gtk.Label(label=vide), "muted"), False, False, 4)
            for e in entrees[:25]:
                if e["id"] == "ia": nom = "🤖 " + e.get("q", "")
                else:
                    x = donnees["par_id"].get(e["id"]); nom = ("🏆 " if e["id"].startswith("d") else "") + (x["titre"] if x else e.get("q", e["id"]))
                b = Gtk.Button(label=f"{nom}  ·  {NOM_L.get(e.get('lang', ''), '')}"); b.set_relief(Gtk.ReliefStyle.NONE)
                b.get_child().set_xalign(0); b.get_child().set_max_width_chars(48); b.get_child().set_ellipsize(Pango.EllipsizeMode.END)
                b.connect("clicked", lambda _b, e=e, pop=pop: (pop.popdown(), self.ouvrir_entree(e)))
                bx.pack_start(b, False, False, 0)
            sc = Gtk.ScrolledWindow(); sc.set_min_content_height(min(360, 34 * max(1, len(entrees[:25])) + 20)); sc.set_min_content_width(380)
            sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(bx); sc.show_all(); pop.add(sc)

        def ouvrir_entree(self, e):
            lang = e.get("lang") if e.get("lang") in LANGS else self.lang
            if e["id"] == "ia":
                if self.mode == "defis": self.r_rec.set_active(True)
                if lang != self.lang: self.radios[lang].set_active(True)
                self.item = None; self.ia_demande = e.get("q", ""); self.marquer_chip(); self.def_boite.hide(); self.att_boite.hide(); self.b_sol.hide(); self.b_ok.show()
                self.demande.set_text(self.ia_demande); self.edits[("ia", lang)] = e.get("code", "")
                self.afficher_code(e.get("code", "")); self.texte_info("Code écrit par ton IA locale pour cette demande : modifie-le, puis ▶ Lancer.")
                self.sortie_set([("Clique « ▶ Lancer ».", "dim")]); self.maj_boutons(); return
            x = donnees["par_id"].get(e["id"])
            if x: self.charger(x, langue=lang)

        # ───────── clavier ─────────
        def touche(self, _w, ev):
            ctrl = ev.state & Gdk.ModifierType.CONTROL_MASK; maj = ev.state & Gdk.ModifierType.SHIFT_MASK
            if ctrl and ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.lancer(); return True
            if ctrl and maj and ev.keyval in (Gdk.KEY_I, Gdk.KEY_i): self.ia_clic(); return True
            if ev.keyval == Gdk.KEY_Escape and not self.vue.is_focus(): self.win.destroy(); return True
            return False

        def touche_code(self, _v, ev):
            if ev.state & Gdk.ModifierType.CONTROL_MASK: return False
            if ev.keyval == Gdk.KEY_Tab:
                self.buf.insert_at_cursor("    ", -1); return True
            if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                it = self.buf.get_iter_at_mark(self.buf.get_insert()); debut = it.copy(); debut.set_line_offset(0)
                ligne = self.buf.get_text(debut, it, False); indent = re.match(r"[ \t]*", ligne).group(0)
                if ligne.rstrip().endswith((":", "{", "(")) or (self.lang == "bash" and re.search(r"\b(then|do)$", ligne.rstrip())): indent += "    "
                self.buf.insert_at_cursor("\n" + indent, -1); return True
            return False

        def quitter(self, *_):
            if self.stream: self.stream["stop"] = True
            mem.sauver(); Gtk.main_quit()

    app = Atelier(); app.demarrer()
    return app


def une_seule_fenetre():
    """si l'atelier est déjà ouvert : on le ramène devant au lieu d'en ouvrir un deuxième"""
    moi = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Atelier.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-code)$' })"], capture_output=True)
            return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if not os.path.exists(RECETTES): sys.exit(f"📂 Fichier de recettes introuvable : {RECETTES}")
    if une_seule_fenetre(): sys.exit(0)
    fenetre("" if arg in ("reprendre", "ouvrir") else arg)
