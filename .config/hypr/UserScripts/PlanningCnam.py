#!/usr/bin/env python3
"""📅 Planning du Cnam (NetYParéo) → ton agenda (khal, calendrier « formation »).

Pourquoi ce script : le fichier iCal de NetYParéo met un UID sur TOUT le calendrier (en plus de celui de chaque cours).
vdirsyncer se trompait à cause de ça et ne gardait qu'un seul cours (le dernier, le 30/11). Google Agenda l'ignore, d'où la différence.
Ici : on télécharge, on retire cet UID en trop, et on écrit UN fichier .ics par cours dans ~/.local/share/khal/formation/.
Les cours qui ne sont plus dans le planning (annulés, déplacés) sont retirés de ce dossier (c'est une copie du planning, rien d'autre).

  PlanningCnam.py          → met à jour (silencieux si tout va bien)
  PlanningCnam.py essai    → montre ce qui serait fait, sans rien écrire
L'adresse privée du planning est lue dans ~/.config/planning-cnam/url (jamais affichée).
"""
import os, re, sys, hashlib, urllib.request, tempfile

URL_F = os.path.expanduser("~/.config/planning-cnam/url")
DOSSIER = os.path.expanduser("~/.local/share/khal/formation")
ESSAI = len(sys.argv) > 1 and sys.argv[1] == "essai"


def telecharger():
    url = open(URL_F, encoding="utf-8").read().strip()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "planning-sica"}), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def decouper(texte):
    """→ (en-tête VCALENDAR sans UID, [VTIMEZONE…], {uid: bloc VEVENT})"""
    t = texte.replace("\r\n", "\n")
    debut = t.split("BEGIN:VTIMEZONE")[0].split("BEGIN:VEVENT")[0]
    entete = [l for l in debut.splitlines() if l and not l.startswith(("UID", "BEGIN:VCALENDAR", "END:VCALENDAR"))]
    fuseaux = re.findall(r"BEGIN:VTIMEZONE.*?END:VTIMEZONE", t, re.S)
    cours = {}
    for bloc in re.findall(r"BEGIN:VEVENT.*?END:VEVENT", t, re.S):
        m = re.search(r"^UID[^:]*:(.+)$", bloc, re.M)
        uid = m.group(1).strip() if m else hashlib.sha1(bloc.encode()).hexdigest()
        cours[uid] = bloc
    return entete, fuseaux, cours


def nom_fichier(uid):
    return re.sub(r"[^\w.-]", "_", uid) + ".ics"


def main():
    try:
        entete, fuseaux, cours = decouper(telecharger())
    except Exception as e:
        print(f"⚠️ planning pas mis à jour (pas d'internet ?) : {type(e).__name__}"); return 1
    if not cours:
        print("⚠️ planning vide reçu : rien n'est changé"); return 1           # on ne vide jamais l'agenda sur une réponse vide
    voulus = {}
    for uid, bloc in cours.items():
        contenu = "\r\n".join(["BEGIN:VCALENDAR"] + entete + fuseaux + [bloc, "END:VCALENDAR"]) + "\r\n"
        voulus[nom_fichier(uid)] = contenu.replace("\n", "\r\n").replace("\r\r\n", "\r\n")
    os.makedirs(DOSSIER, exist_ok=True)
    presents = {f for f in os.listdir(DOSSIER) if f.endswith(".ics")}
    nouveaux = [f for f in voulus if f not in presents]
    changes = [f for f in voulus if f in presents and open(os.path.join(DOSSIER, f), encoding="utf-8", newline="").read() != voulus[f]]
    retires = sorted(presents - set(voulus))
    if ESSAI:
        print(f"{len(voulus)} cours dans le planning · {len(nouveaux)} nouveaux · {len(changes)} modifiés · {len(retires)} à retirer. Rien n'a été écrit."); return 0
    for f in nouveaux + changes:
        fd, tmp = tempfile.mkstemp(dir=DOSSIER, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as h: h.write(voulus[f])
        os.chmod(tmp, 0o600); os.replace(tmp, os.path.join(DOSSIER, f))
    for f in retires: os.remove(os.path.join(DOSSIER, f))
    if nouveaux or changes or retires:
        print(f"📅 planning Cnam : {len(voulus)} cours · {len(nouveaux)} nouveaux · {len(changes)} modifiés · {len(retires)} retirés")
    return 0


if __name__ == "__main__":
    sys.exit(main())
