#!/usr/bin/env python3
"""✂️ Détourer : retire le fond d'images (rembg), en écrivant une ligne par étape pour que le menu affiche la progression.
Lancé par OutilsMedia.sh avec le python du .venv de l'éditeur Fastfetch (là où rembg est installé) :
    Detourer.py [--ffmpeg-progress FICHIER] DOSSIER_SORTIE IMAGE [IMAGE…]
(--ffmpeg-progress : écrit un fichier de suivi au format « -progress » de ffmpeg, pour la même fenêtre de progression que les outils vidéo (FfProgress.py).
 Le nom de l'option contient « ffmpeg-progress » exprès : c'est ce que la fenêtre cherche pour savoir que le travail tourne, et son bouton Annuler s'en sert.)
Sortie (champs séparés par une tabulation) : TOTAL n · MODELE · DEBUT i nom · OK i secondes fichier · ERR i message · FIN ok ko
Les images d'origine ne sont jamais modifiées ; les résultats sont des PNG transparents « nom-detoure.png » (jamais d'écrasement)."""
import os, sys, time, threading

UNITE = 40.0     # secondes « estimées » par image (une image prend 20 à 60 s sur un processeur seul) : sert uniquement à faire avancer la barre


def dire(*champs):
    print("\t".join(str(c) for c in champs), flush=True)


def nom_libre(dossier, base):
    dest = os.path.join(dossier, f"{base}-detoure.png"); n = 2
    while os.path.exists(dest):
        dest = os.path.join(dossier, f"{base}-detoure-{n}.png"); n += 1
    return dest


def suivi(chemin, etat, total):
    """réécrit le fichier de suivi toutes les 0,5 s : avancement = images finies + une part estimée de l'image en cours"""
    while not etat["fin"]:
        moy = (sum(etat["durees"]) / len(etat["durees"])) if etat["durees"] else UNITE
        part = min(0.9, (time.time() - etat["t0"]) / max(moy, 1.0))
        t = (len(etat["durees"]) + part) * UNITE
        try:
            tmp = chemin + ".tmp"
            with open(tmp, "w") as f: f.write(f"out_time_us={int(t * 1e6)}\nspeed=1.0x\nprogress=continue\n")
            os.replace(tmp, chemin)
        except OSError: pass
        time.sleep(0.5)
    try:
        with open(chemin, "w") as f: f.write(f"out_time_us={int(total * UNITE * 1e6)}\nspeed=1.0x\nprogress=end\n")
    except OSError: pass


def main(argv):
    args = argv[1:]; prog = None
    if len(args) >= 2 and args[0] == "--ffmpeg-progress": prog, args = args[1], args[2:]
    if len(args) < 2: print(__doc__); return 2
    sortie, fichiers = args[0], args[1:]
    os.makedirs(sortie, exist_ok=True)
    etat = {"fin": False, "durees": [], "t0": time.time()}
    if prog: threading.Thread(target=suivi, args=(prog, etat, len(fichiers)), daemon=True).start()
    dire("TOTAL", len(fichiers))
    if not os.path.exists(os.path.expanduser("~/.u2net/u2net.onnx")): dire("MODELE")   # le 1er lancement télécharge ~170 Mo
    from rembg import new_session, remove
    from PIL import Image, ImageOps
    session = new_session()
    ok = ko = 0
    for i, f in enumerate(fichiers, 1):
        t = time.time(); etat["t0"] = t; dire("DEBUT", i, os.path.basename(f))
        try:
            dest = nom_libre(sortie, os.path.splitext(os.path.basename(f))[0])
            img = ImageOps.exif_transpose(Image.open(f))
            remove(img, session=session).save(dest)
            etat["durees"].append(time.time() - t); dire("OK", i, int(time.time() - t), dest); ok += 1
        except Exception as e:
            etat["durees"].append(time.time() - t); dire("ERR", i, str(e)[:120]); ko += 1
    etat["fin"] = True; time.sleep(0.6)
    dire("FIN", ok, ko)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
