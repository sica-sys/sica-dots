#!/usr/bin/env python3
"""📡 Portail téléphone : le wifi du PC partage la connexion du câble, uniquement pour ton téléphone.
   Rangé dans la pastille 📶 Signal (clic droit = menu, clic = ligne « 📡 Portail ouvert » + ✕). Pas de pastille à lui.
   Portail.py etat       → « ouvert N » ou « ferme »
   Portail.py infos      → JSON pour le menu déroulant (état, depuis, appareils + signal)
   Portail.py basculer   → ouvre / ferme
   Portail.py qr         → affiche le QR code à scanner avec le téléphone
   Portail.py telephone  → oublie le téléphone autorisé ; le prochain qui se connecte devient le seul autorisé
   Portail.py mdp        → nouveau mot de passe (+ QR code)
Verrou : /etc/NetworkManager/dispatcher.d/90-sica-portail (nftables) ne laisse passer que l'adresse lue dans
~/.local/share/sica-portail/telephone. Pendant le portail, le wifi du PC quitte la box ; il y revient à la fermeture."""
import os, re, sys, json, time, secrets, subprocess

NOM = "Sica-Portail"
DOSSIER = os.path.expanduser("~/.local/share/sica-portail")
TEL = os.path.join(DOSSIER, "telephone")
AVANT = os.path.join(DOSSIER, "wifi-avant")
DEPUIS = os.path.join(DOSSIER, "ouvert-depuis")
QR = os.path.join(DOSSIER, "qr.png")
MAC = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")


def sh(*c, t=20):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception: return ""


def notif(t, c=""): subprocess.Popen(["notify-send", "-a", "Portail", t, c])
def rafraichir(): subprocess.run(["pkill", "-RTMIN+18", "-x", "waybar"], stderr=subprocess.DEVNULL)


def carte():
    return next((l.split(":")[0] for l in sh("nmcli", "-t", "-f", "DEVICE,TYPE", "dev").splitlines() if l.endswith(":wifi")), "wlp3s0")


def ouvert():
    return NOM in sh("nmcli", "-t", "-f", "NAME", "con", "show", "--active").splitlines()


def appareils():
    return re.findall(r"Station ([0-9a-f:]{17})", sh("iw", "dev", carte(), "station", "dump"))


def lire(f):
    try: return open(f).read().strip()
    except OSError: return ""


def infos():
    """pour le menu déroulant de 📶 : état, heure d'ouverture, téléphone autorisé, appareils vus (avec force du signal)"""
    o = ouvert()
    st = re.findall(r"Station ([0-9a-f:]{17}).*?signal:\s*(-?\d+)", sh("iw", "dev", carte(), "station", "dump"), re.S) if o else []
    return {"ouvert": o, "depuis": lire(DEPUIS) if o else "", "telephone": lire(TEL).lower(), "avant": lire(AVANT),
            "appareils": [{"mac": m, "dbm": int(d)} for m, d in st]}


def etat():
    return f"ouvert {len(appareils())}" if ouvert() else "ferme"


def creer_profil():
    if NOM in sh("nmcli", "-t", "-f", "NAME", "con", "show").splitlines(): return
    sh("nmcli", "con", "add", "type", "wifi", "ifname", carte(), "con-name", NOM, "autoconnect", "no", "ssid", NOM,
       "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg", "ipv4.method", "shared", "ipv6.method", "ignore",
       "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.proto", "rsn", "wifi-sec.pairwise", "ccmp", "wifi-sec.group", "ccmp",
       "wifi-sec.psk", secrets.token_urlsafe(12))


def ouvrir():
    os.makedirs(DOSSIER, exist_ok=True); creer_profil()
    avant = next((l.rsplit(":", 1)[0] for l in sh("nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active").splitlines()
                  if l.endswith(":802-11-wireless") and not l.startswith(NOM + ":")), "")
    if avant: open(AVANT, "w").write(avant)
    if subprocess.run(["nmcli", "con", "up", NOM], capture_output=True, timeout=40).returncode:
        notif("📡 Portail", "Impossible d'ouvrir le portail"); return
    open(DEPUIS, "w").write(time.strftime("%H:%M")); rafraichir()
    if os.path.exists(TEL): notif("📡 Portail ouvert", "Ton téléphone peut s'y connecter (wifi « Sica-Portail »)")
    else: enregistrer()


def fermer():
    sh("nmcli", "con", "down", NOM)
    if os.path.exists(DEPUIS): os.remove(DEPUIS)
    avant = open(AVANT).read().strip() if os.path.exists(AVANT) else ""
    if avant: sh("nmcli", "con", "up", avant, t=40)
    rafraichir(); notif("📡 Portail fermé", f"Le wifi du PC revient sur « {avant} »" if avant else "")


def montrer_qr():
    psk = sh("nmcli", "-s", "-g", "802-11-wireless-security.psk", "con", "show", NOM)
    if not psk: notif("📡 Portail", "Ouvre d'abord le portail"); return
    esc = lambda s: re.sub(r'([\\;,:"])', r"\\\1", s)
    subprocess.run(["qrencode", "-s", "12", "-m", "3", "-o", QR, f"WIFI:T:WPA;S:{esc(NOM)};P:{esc(psk)};;"])
    subprocess.Popen(["loupe", QR], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def enregistrer():
    """le premier appareil qui se connecte devient le seul autorisé (2 minutes pour le faire)"""
    if os.path.exists(TEL): os.remove(TEL)
    sh("nmcli", "con", "up", NOM, t=40)                       # verrou retiré le temps de l'enregistrement
    montrer_qr(); notif("📱 Portail", "Connecte ton téléphone maintenant (scanne le QR code) : il deviendra le seul autorisé", )
    fin = time.time() + 120
    while time.time() < fin:
        a = appareils()
        if a:
            open(TEL, "w").write(a[0] + "\n"); sh("nmcli", "con", "up", NOM, t=40)   # verrou remis avec la nouvelle adresse
            notif("📱 Téléphone autorisé", "Il va se reconnecter tout seul dans quelques secondes. Les autres appareils sont bloqués."); rafraichir(); return
        time.sleep(2)
    notif("📱 Portail", "Aucun appareil vu en 2 minutes : pas de verrou, seul le mot de passe protège le portail")


def nouveau_mdp():
    creer_profil(); sh("nmcli", "con", "modify", NOM, "wifi-sec.psk", secrets.token_urlsafe(12))
    if ouvert(): sh("nmcli", "con", "up", NOM, t=40)
    montrer_qr(); notif("🔑 Portail", "Nouveau mot de passe : rescanne le QR code avec ton téléphone")


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "etat"
    if a == "etat": print(etat())
    elif a == "infos": print(json.dumps(infos(), ensure_ascii=False))
    elif a == "basculer": fermer() if ouvert() else ouvrir()
    elif a == "qr": montrer_qr()
    elif a == "telephone": enregistrer()
    elif a == "mdp": nouveau_mdp()
    else: print(__doc__)
