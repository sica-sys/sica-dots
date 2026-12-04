#!/usr/bin/env python3
"""🔳 Créer un QR code (Super+Z → 🧰 Outils) : tu colles ou tapes un lien / un texte (106 caractères max),
le QR code est enregistré dans ~/Images/QR, copié dans le presse-papier, puis affiché.
   QrCode.py              → demande le texte (le lien déjà copié est proposé en premier)
   QrCode.py "https://…"  → crée directement (bouton 🔳 Mon QR de la fiche perso)"""
import os, sys, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import QrMini
from PIL import Image, ImageDraw

DOSSIER = os.path.expanduser("~/Images/QR")


def notifier(titre, texte):
    subprocess.run(["notify-send", "-a", "QR code", titre, texte])


def demander():
    try: copie = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True, timeout=2).stdout.strip().splitlines()
    except Exception: copie = []
    lignes = [copie[0][:200]] if copie and copie[0].strip() else []
    r = subprocess.run(["rofi", "-dmenu", "-i", "-p", "🔳 QR code", "-mesg", "Colle ou tape un lien, puis Entrée (le lien déjà copié est en haut)"],
                       input="\n".join(lignes), capture_output=True, text=True)
    return r.stdout.strip()


def creer(texte):
    if len(texte.encode()) > 106:
        notifier("🔳 Trop long", "106 caractères au maximum (le tien en fait %d)." % len(texte.encode())); return None
    M = QrMini.matrice(texte); n = len(M); px = 14; marge = 4
    im = Image.new("RGB", ((n + 2 * marge) * px,) * 2, "white"); d = ImageDraw.Draw(im)
    for y, l in enumerate(M):
        for x, b in enumerate(l):
            if b: d.rectangle([(x + marge) * px, (y + marge) * px, (x + marge + 1) * px - 1, (y + marge + 1) * px - 1], fill="black")
    os.makedirs(DOSSIER, exist_ok=True)
    f = os.path.join(DOSSIER, time.strftime("qr-%Y%m%d-%H%M%S.png")); im.save(f)
    with open(f, "rb") as e: subprocess.run(["wl-copy", "--type", "image/png"], stdin=e)
    return f


if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else demander()
    if not t: sys.exit(0)
    f = creer(t)
    if f:
        notifier("🔳 QR code créé", "%s\nEnregistré dans ~/Images/QR et copié (Ctrl+V pour le coller)." % t)
        subprocess.Popen(["xdg-open", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
