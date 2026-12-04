#!/usr/bin/env python3
"""🔑 KeePassXC dans Rofi (Super+Ctrl+P) — chercher un mot de passe sans ouvrir la fenêtre KeePassXC.
Passe par l'« intégration Secret Service » de KeePassXC (il doit être lancé ; s'il est verrouillé, il demande le mot de passe maître).
Le mot de passe copié est effacé du presse-papier ET de l'historique (Super+Alt+V) après 90 s · « ↻ Recopier » relance 90 s.
Besoin : python3-secretstorage, wl-clipboard, rofi · KeePassXC : Outils → Paramètres → Intégration Secret Service → activer,
puis Base de données → Paramètres → Intégration Secret Service → exposer le groupe Racine."""
import os, re, subprocess, sys, time
from urllib.parse import urlparse

DELAI = 90
THEME = (__import__("subprocess").run(["bash", __import__("os").path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip() or os.path.expanduser("~/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi"))
LOG = os.path.expanduser("~/.cache/keepass-rofi.log")

def notif(titre, corps="", *extra):
    return subprocess.run(["notify-send", "-a", "KeePassXC", *extra, titre, corps], capture_output=True, text=True).stdout.strip()

def rofi(prompt, lignes, mesg=None, largeur=760, n=12):
    cmd = ["rofi", "-dmenu", "-i", "-no-custom", "-format", "i", "-p", prompt,
           "-theme-str", f"window {{ width: {largeur}px; }} listview {{ lines: {n}; }} element-icon {{ enabled: false; }}"]
    if os.path.exists(THEME): cmd[1:1] = ["-theme", THEME]
    if mesg: cmd += ["-mesg", mesg]
    r = subprocess.run(cmd, input="\n".join(lignes), capture_output=True, text=True)
    return int(r.stdout.strip()) if r.stdout.strip().isdigit() else None

def proprietaire():
    """Qui tient le « coffre » du système : keepassxc, gnome-keyring… ou personne."""
    r = subprocess.run(["busctl", "--user", "status", "org.freedesktop.secrets"], capture_output=True, text=True)
    m = re.search(r"^Comm=(.*)$", r.stdout, re.M)
    return m.group(1).strip() if m else ""

def keepass_lance():
    return subprocess.run(["pgrep", "-if", "keepassxc"], capture_output=True).returncode == 0

def lancer_keepass():
    for c in (["keepassxc"], ["flatpak", "run", "org.keepassxc.KeePassXC"]):
        try: subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); return
        except FileNotFoundError: pass

# ---------- presse-papier ----------
def copier(secret: bytes, sensible=True):
    cmd = ["wl-copy"]
    if sensible and "sensitive" in subprocess.run(["wl-copy", "--help"], capture_output=True, text=True).stdout: cmd.append("--sensitive")
    subprocess.run(cmd, input=secret)

def effacer_historique(secret: bytes):
    """Retire le mot de passe de l'historique cliphist (Super+Alt+V)."""
    try: liste = subprocess.run(["cliphist", "list"], capture_output=True).stdout
    except FileNotFoundError: return
    s = secret.decode(errors="ignore")
    a_effacer = [l for l in liste.split(b"\n") if b"\t" in l and l.split(b"\t", 1)[1].decode(errors="ignore") in (s, s[:100])]
    if a_effacer: subprocess.run(["cliphist", "delete"], input=b"\n".join(a_effacer) + b"\n")

def vider_si_toujours(secret: bytes):
    actuel = subprocess.run(["wl-paste", "-n"], capture_output=True).stdout
    if actuel.rstrip(b"\n") == secret.rstrip(b"\n"): subprocess.run(["wl-copy", "--clear"])

def garder_puis_effacer(secret: bytes, titre: str):
    """Copie, puis efface après DELAI s. La notification propose « ↻ Recopier » (et relance le compte)."""
    if os.fork(): return                          # la fenêtre Rofi peut se fermer, le minuteur tourne à part
    os.setsid()
    while True:
        copier(secret); time.sleep(1.2); effacer_historique(secret)
        try:
            a = subprocess.run(["notify-send", "-a", "KeePassXC", "-t", str(DELAI * 1000), "-A", "recopier=↻ Recopier", "-A", "vider=🧹 Effacer maintenant",
                                f"🔑 Mot de passe copié · {titre}", f"Colle-le avec Ctrl+V · effacé dans {DELAI} s (presse-papier + historique)"],
                               capture_output=True, text=True, timeout=DELAI).stdout.strip()
        except subprocess.TimeoutExpired: a = ""
        if a != "recopier": break
    vider_si_toujours(secret); effacer_historique(secret)
    notif("🧹 Mot de passe effacé", titre, "-t", "2500")
    os._exit(0)

# ---------- KeePassXC ----------
def entrees():
    try: import secretstorage
    except ImportError:
        notif("❌ python3-secretstorage manquant", "À installer : sudo apt install python3-secretstorage")
        subprocess.run(["wl-copy"], input=b"sudo apt install python3-secretstorage"); sys.exit(1)
    qui = proprietaire()
    if "keepassxc" not in qui.lower():
        if not keepass_lance():
            lancer_keepass(); notif("🔑 KeePassXC se lance", "Déverrouille-le, puis refais Super+Ctrl+P"); sys.exit(0)
        notif("⚠️ KeePassXC n'est pas branché au coffre du système",
              ("Le coffre est tenu par « %s » (souvent gnome-keyring). " % qui if qui else "") +
              "Dans KeePassXC : Outils → Paramètres → Intégration Secret Service → activer, puis redémarre KeePassXC.", "-t", "15000")
        sys.exit(1)
    bus = secretstorage.dbus_init()
    out = []
    for c in secretstorage.get_all_collections(bus):
        if c.is_locked():
            c.unlock()                               # KeePassXC affiche sa fenêtre de déverrouillage
            for _ in range(60):
                if not c.is_locked(): break
                time.sleep(1)
            if c.is_locked(): continue
        for it in c.get_all_items():
            at = it.get_attributes()
            out.append((it.get_label() or at.get("Title", "?"), at.get("UserName", ""), at.get("URL", ""), at.get("Path", ""), it))
    if not out:
        notif("🔑 Aucun mot de passe visible", "Base de données → Paramètres → Intégration Secret Service → exposer le groupe Racine", "-t", "12000")
        sys.exit(1)
    return sorted(out, key=lambda e: e[0].lower())

def hote(url):
    if not url: return ""
    try: return urlparse(url if "://" in url else "https://" + url).hostname or url
    except Exception: return url

def main():
    if subprocess.run(["pkill", "-x", "rofi"]).returncode == 0: return
    E = entrees()
    lignes = [f"🔑  {t}" + (f"   · {u}" if u else "") + (f"   · {hote(url)}" if url else "") for t, u, url, p, it in E]
    i = rofi("🔑 Mots de passe", lignes, f"{len(E)} entrées · Entrée = choisir · le mot de passe copié s'efface après {DELAI} s")
    if i is None: return
    t, u, url, p, it = E[i]
    actions = [("pw", f"🔒  Copier le mot de passe   · effacé dans {DELAI} s")]
    if u: actions.append(("user", f"👤  Copier l'identifiant   · {u}"))
    if url: actions.append(("url", f"🌐  Ouvrir le site   · {hote(url)}"))
    if u: actions.append(("tout", "⌨️  Identifiant copié maintenant, puis le mot de passe 10 s après"))
    j = rofi(t, [a[1] for a in actions], p.replace("/", " › ") if p else None, 640, len(actions))
    if j is None: return
    k = actions[j][0]
    if k == "pw": garder_puis_effacer(it.get_secret(), t)
    elif k == "user": copier(u.encode(), sensible=False); notif(f"👤 Identifiant copié · {t}", u, "-t", "2500")
    elif k == "url":
        subprocess.Popen(["xdg-open", url if "://" in url else "https://" + url], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif k == "tout":
        secret = it.get_secret()
        copier(u.encode(), sensible=False); notif(f"👤 Identifiant copié · {t}", "Colle-le · le mot de passe arrive dans 10 s", "-t", "9000")
        time.sleep(10); garder_puis_effacer(secret, t)

if __name__ == "__main__":
    try: main()
    except Exception as e:
        with open(LOG, "a") as f: f.write(f"{time.strftime('%d/%m %H:%M:%S')}  {type(e).__name__}: {e}\n")
        notif("❌ KeePassXC dans Rofi : erreur", f"{e} · détails : ~/.cache/keepass-rofi.log")
