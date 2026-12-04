#!/usr/bin/env python3
"""🎯 Notes cyber : modèles de notes (machine, salle THM), cartes « question ; réponse » vers les Révisions, IP du VPN.
Utilisé par Notes.py · vérifié par tests/test_notes.py"""
import os, re, subprocess
from notes_syntaxe import COMMENT_RE, lire

D = os.path.expanduser("~/Notes")
CY = os.path.join(D, "cyber"); MODELES = os.path.join(CY, ".modeles")                      # 🎯 notes cyber : ~/Notes/cyber/<source>/ · modèles dans .modeles/
SOURCES_NOMS = {"thm": "TryHackMe", "htb": "HackTheBox", "labo": "Labo"}
MODELE_DEPART = """# 🎯 {{nom}}      #{{source}} #pentest

:::bleu Infos
IP : {{ip}}     OS :     Difficulté :     Date : {{date}}
:::

## 🔍 Reconnaissance
- [ ] nmap (ports et services)
- [ ] noter les ports ouverts

## 🌐 Énumération web
- [ ] technos (whatweb)
- [ ] dossiers cachés (gobuster / feroxbuster)

## 🚪 Accès initial
- [ ] trouver une faille / un exploit
- [ ] flag user.txt

## ⬆️ Élévation de privilèges
- [ ] énumération locale (sudo -l, SUID…)
- [ ] flag root.txt

## 🔑 Mots de passe · flags


## 💻 Commandes utiles


## 🃏 Cartes à retenir
<!-- une carte par ligne : question ; réponse   puis bouton 🃏 = envoyé dans tes Révisions -->

## 📝 Leçons apprises

"""

# ── 🃏 cartes + 📚 salles THM (début) ──
MODELE_SALLE = """# 📚 {{nom}}      #{{source}} #salle

:::bleu Infos
Salle : {{nom}}     Date : {{date}}     IP cible : {{ip}}     Mon IP VPN : {{monip}}
:::

## ✅ Tâches
- [ ] Tâche 1
- [ ] Tâche 2

## ❓ Questions et réponses
<!-- une ligne par question : question ; réponse -->

## 💻 Commandes essayées


## 🔑 Flags


## 🃏 Cartes à retenir
<!-- une carte par ligne : question ; réponse   puis bouton 🃏 = envoyé dans tes Révisions -->

## 📝 Leçons apprises

"""
CARTE_SEP = re.compile(r"\s*(?:;|→|=>|::)\s*")
CARTE_TITRE = re.compile(r"^#{1,6}\s.*(le[cç]on|carte|retenir)", re.I)
CARTE_PAQUET = "cybersecurite"            # le paquet « 🛡️ Cybersécurité » de tes Révisions

def cartes_de_note(txt):
    """cartes (question, réponse) écrites « question ; réponse » (ou → , => , ::) sous un titre « Cartes à retenir » / « Leçons apprises »"""
    out, actif = [], False
    for l in txt.splitlines():
        s = l.strip()
        if re.match(r"^#{1,6}\s", s): actif = bool(CARTE_TITRE.match(s)); continue
        if not actif or not s or s.startswith(("<!--", ":::", "---")): continue
        s = COMMENT_RE.sub("", s).strip()
        s = re.sub(r"^(?:[-*+]\s+(?:\[[ xX]\]\s*)?|\d+[.)]\s+)", "", s)
        p = CARTE_SEP.split(s, 1)
        if len(p) == 2:
            q, a = p[0].strip(" *"), p[1].strip(" *")
            if len(q) >= 3 and a: out.append((q, a))
    return out

def envoyer_cartes(cartes, paquet=CARTE_PAQUET):
    """ajoute les cartes aux Révisions (sans doublon) → (nouvelles, déjà là)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("revisions_mod", os.path.join(os.path.dirname(os.path.abspath(__file__)), "Revisions.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    etat = m.Etat(); nv = 0
    for q, a in cartes:
        if etat.ajouter(paquet, q, a): nv += 1
    return nv, len(cartes) - nv

def ip_vpn():
    """ton adresse sur le VPN TryHackMe (interface tun0) ou « » si le VPN est coupé"""
    try: r = subprocess.run(["ip", "-4", "-o", "addr", "show", "tun0"], capture_output=True, text=True, timeout=3).stdout
    except Exception: return ""
    m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", r)
    return m.group(1) if m else ""
# ── 🃏 cartes + 📚 salles THM (fin) ──

def slug(nom):
    return re.sub(r"[^\w-]+", "-", nom.strip().lower()).strip("-") or "machine"

def remplir_modele(txt, nom, ip, source, date, monip=""):
    return (txt.replace("{{nom}}", nom.strip()).replace("{{ip}}", ip.strip() or "à remplir").replace("{{monip}}", monip or "VPN coupé")
               .replace("{{source}}", source).replace("{{date}}", date))

def sources_cyber():
    for x in ("thm", "htb", "labo"): os.makedirs(os.path.join(CY, x), exist_ok=True)
    return sorted((x for x in os.listdir(CY) if not x.startswith(".") and os.path.isdir(os.path.join(CY, x))),
                  key=lambda x: (["thm", "htb", "labo"].index(x) if x in ("thm", "htb", "labo") else 9, x))

def modeles_cyber():
    """noms (sans .md) des modèles · le modèle de départ est créé une seule fois, ensuite tu peux le retirer"""
    os.makedirs(MODELES, exist_ok=True); init = os.path.join(MODELES, ".init")
    if not os.path.exists(init):
        if not any(f.endswith(".md") for f in os.listdir(MODELES)): open(os.path.join(MODELES, "machine.md"), "w", encoding="utf-8").write(MODELE_DEPART)
        open(init, "w").write("1")
    init2 = os.path.join(MODELES, ".init-salle")
    if not os.path.exists(init2):
        if not os.path.exists(os.path.join(MODELES, "salle-thm.md")): open(os.path.join(MODELES, "salle-thm.md"), "w", encoding="utf-8").write(MODELE_SALLE)
        open(init2, "w").write("1")
    return sorted(f[:-3] for f in os.listdir(MODELES) if f.endswith(".md") and not f.startswith("."))

def modele_defaut():
    ms = modeles_cyber(); d = lire(os.path.join(MODELES, ".defaut")).strip()
    return d if d in ms else (ms[0] if ms else "")
