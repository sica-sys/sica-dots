#!/usr/bin/env python3
"""🏴 CTF maison : des défis « trouve le flag » générés sur ton PC, comme sur TryHackMe (fenêtre GTK3, 100 % hors ligne)
   CTF.py            → ouvre le CTF
Chaque défi crée de VRAIS fichiers dans ~/CTF/<défi>/ : tu les explores avec ton terminal (cat, grep, base64, find, strings, tar…).
Les défis web tournent sur un mini-serveur qui n'écoute QUE sur 127.0.0.1 (ton PC) et s'arrête quand tu fermes la fenêtre.
Le flag (FLAG{...}) est tiré au hasard à chaque version : impossible de le trouver sur internet. « 🔄 Nouvelle version » en génère un autre.
Points : 10 à 40 selon le niveau, − 5 par indice (jamais moins de la moitié). Progression : ~/.local/share/atelier-code/ctf.json"""
import os, sys, re, io, json, time, random, base64, hashlib, shutil, sqlite3, tarfile, zipfile, posixpath, threading, subprocess, importlib.util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, unquote_plus

ICI = os.path.dirname(os.path.abspath(__file__))
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "ctf.json")
RACINE = os.path.expanduser("~/CTF")
PORT_DEBUT = 8137
COUT_INDICE = 5
CATS = [("crypto", "🔐 Crypto"), ("logs", "🔍 Logs"), ("web", "🕸️ Web"), ("linux", "🐧 Linux"), ("mix", "🧩 Mélange")]
POINTS = {1: 10, 2: 20, 3: 30, 4: 40}

MOTS = ["tigre", "orage", "falcon", "marmotte", "volcan", "cactus", "dragon", "lagune", "rubis", "ecureuil", "tonnerre", "panda", "glacier",
        "comete", "banjo", "citron", "loup", "saphir", "foret", "phare", "ours", "nuage", "fusee", "corail", "violon", "meteore", "chouette",
        "pirate", "azur", "bambou", "lynx", "ocean", "sable", "tulipe", "jaguar", "mirage", "cerf", "plume", "totem", "aurore", "cobalt",
        "dauphin", "ebene", "flamme", "granit", "hibou", "iceberg", "jungle", "koala", "lotus", "mangue", "nectar", "opale", "prisme", "quartz",
        "renard", "sirop", "turbine", "umbre", "vortex"]
USERS = ["alice", "bob", "carol", "dave", "erin", "frank", "deploy", "backup", "webmaster", "guest", "admin", "root"]
PRENOMS = ["alice", "bob", "carol", "dave", "erin"]
UA = ["Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/118.0 Safari/537.36",
      "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148", "curl/8.4.0", "Googlebot/2.1 (+http://www.google.com/bot.html)"]
CHEMINS = ["/", "/index.html", "/about", "/contact", "/products?id=3", "/products?id=7", "/blog/post-12", "/blog/post-3", "/css/style.css", "/js/app.js",
           "/images/logo.png", "/login", "/panier", "/faq", "/search?q=linux", "/search?q=chaussures"]


# ═══════════════════════════ petits outils ═══════════════════════════
def faire_flag(rng):
    return "FLAG{%s_%s_%04x}" % (rng.choice(MOTS), rng.choice(MOTS), rng.randrange(65536))


def tirets(ip):
    return ip.replace(".", "-")


def ip_ext(rng):
    return "%d.%d.%d.%d" % (rng.choice([45, 91, 103, 128, 185, 193, 203, 212]), rng.randint(1, 254), rng.randint(1, 254), rng.randint(1, 254))


def ip_int(rng):
    return "10.0.%d.%d" % (rng.randint(0, 3), rng.randint(2, 250))


def cesar(t, k):
    out = []
    for c in t:
        if "a" <= c <= "z": out.append(chr((ord(c) - 97 + k) % 26 + 97))
        elif "A" <= c <= "Z": out.append(chr((ord(c) - 65 + k) % 26 + 65))
        else: out.append(c)
    return "".join(out)


def xor_hex(t, k):
    return bytes(b ^ k for b in t.encode()).hex()


def b64(t):
    return base64.b64encode(t.encode()).decode()


def tgz(fichiers):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for nom, data in fichiers.items():
            data = data if isinstance(data, bytes) else data.encode()
            ti = tarfile.TarInfo(nom); ti.size = len(data); ti.mtime = 1700000000; t.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def zipb(fichiers):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, data in fichiers.items(): z.writestr(nom, data)
    return buf.getvalue()


class Chantier:
    """écrit les fichiers d'un défi dans ~/CTF/<défi>/ (ou ne fait que compter si ecrire=False : on retrouve alors le flag sans toucher aux fichiers)"""
    def __init__(self, base, ecrire=True):
        self.base, self.ecrire, self.nb = base, ecrire, 0

    def ecrit(self, rel, contenu, mode=0o644):
        self.nb += 1
        if not self.ecrire: return
        p = os.path.join(self.base, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        data = contenu if isinstance(contenu, (bytes, bytearray)) else contenu.encode("utf-8")
        with open(p, "wb") as f: f.write(data)
        os.chmod(p, mode)


# ═══════════════════════════ faux journaux ═══════════════════════════
def horo(base_s, i_s):
    s = base_s + i_s
    return "Oct 27 %02d:%02d:%02d" % (s // 3600 % 24, s // 60 % 60, s % 60)


def auth_log(rng, attaquant=None, nb_att=0, accepte=None, bruit=300):
    """auth.log : bruit normal + (optionnel) un attaquant qui fait beaucoup d'échecs + (optionnel) une connexion acceptée par mot de passe depuis l'extérieur"""
    ev = []
    autres = [ip_ext(rng) for _ in range(14)]
    while attaquant in autres: autres = [ip_ext(rng) for _ in range(14)]
    for ip in autres:
        for _ in range(rng.randint(1, 6)):
            ev.append("sshd[%d]: Failed password for %s from %s port %d ssh2" % (rng.randint(1000, 9999), rng.choice(USERS), ip, rng.randint(30000, 65000)))
    for _ in range(nb_att):
        ev.append("sshd[%d]: Failed password for %s from %s port %d ssh2" % (rng.randint(1000, 9999), rng.choice(USERS), attaquant, rng.randint(30000, 65000)))
    for _ in range(bruit):
        k = rng.random()
        if k < 0.3: ev.append("sshd[%d]: Accepted publickey for %s from %s port %d ssh2" % (rng.randint(1000, 9999), rng.choice(PRENOMS), ip_int(rng), rng.randint(30000, 65000)))
        elif k < 0.6: ev.append("sshd[%d]: Connection closed by %s port %d [preauth]" % (rng.randint(1000, 9999), ip_int(rng), rng.randint(30000, 65000)))
        elif k < 0.8: ev.append("CRON[%d]: pam_unix(cron:session): session opened for user root by (uid=0)" % rng.randint(1000, 9999))
        else: ev.append("systemd-logind[%d]: New session %d of user %s." % (rng.randint(300, 900), rng.randint(1, 400), rng.choice(PRENOMS)))
    if accepte:
        ev.append("sshd[%d]: Accepted password for %s from %s port %d ssh2" % (rng.randint(1000, 9999), accepte[0], accepte[1], rng.randint(30000, 65000)))
    rng.shuffle(ev)
    t, out = rng.randint(0, 3000), []
    for e in ev:
        t += rng.randint(1, 25); out.append("%s srv %s" % (horo(0, t), e))
    return "\n".join(out) + "\n"


def access_log(rng, sqlmap_ip=None, exfil=None, n=1500):
    ips = [ip_ext(rng) for _ in range(20)] + [ip_int(rng) for _ in range(6)]
    while sqlmap_ip in ips: ips = [ip_ext(rng) for _ in range(20)] + [ip_int(rng) for _ in range(6)]
    lignes = []
    for _ in range(n):
        lignes.append((rng.choice(ips), "GET", rng.choice(CHEMINS), rng.choice([200] * 8 + [304, 404, 301]), rng.randint(200, 9000), rng.choice(UA)))
    if sqlmap_ip:
        for _ in range(40):
            lignes.append((sqlmap_ip, "GET", "/products?id=1" + rng.choice(["'", "' OR '1'='1", "' UNION SELECT user,pwd FROM users--", "' AND SLEEP(5)--", "%27%20OR%201=1--"]),
                           rng.choice([200, 200, 500]), rng.randint(200, 6000), "sqlmap/1.7.8#stable (https://sqlmap.org)"))
    if exfil:
        lignes.append((exfil[0], "GET", "/exfil.php?d=" + exfil[1], 200, 12, "curl/8.4.0"))
    rng.shuffle(lignes)
    t, out = rng.randint(0, 3000), []
    for ip, m, c, code, taille, ua in lignes:
        t += rng.randint(1, 30)
        out.append('%s - - [27/Oct/2026:%02d:%02d:%02d +0100] "%s %s HTTP/1.1" %d %d "-" "%s"' % (ip, t // 3600 % 24, t // 60 % 60, t % 60, m, c, code, taille, ua))
    return "\n".join(out) + "\n"


def top_ip(texte):
    """l'adresse la plus fréquente dans un journal (sert aux tests)"""
    from collections import Counter
    return Counter(re.findall(r"from (\d+\.\d+\.\d+\.\d+)", texte)).most_common(1)[0][0]


# ═══════════════════════════ catalogue des défis ═══════════════════════════
DEFIS = []


def defi(cid, cat, niv, titre):
    def d(f):
        DEFIS.append({"id": cid, "cat": cat, "niv": niv, "titre": titre, "gen": f}); return f
    return d


def trouver(cid):
    return next(d for d in DEFIS if d["id"] == cid)


# ───── 🔐 Crypto ─────
@defi("crypto-1", "crypto", 1, "Un message encodé")
def _(rng, ch):
    flag = faire_flag(rng)
    ch.ecrit("message.txt", "Message reçu de l'agent X :\n" + b64("Rendez-vous confirmé. Le flag est " + flag) + "\n")
    return {"flag": flag, "histoire": "Un agent t'a envoyé un message qui ressemble à du charabia. Il se termine parfois par « = ». Lis-le.",
            "indices": ["Ce n'est pas chiffré, juste encodé : aucune clé n'est nécessaire.", "Ce genre de texte (lettres, chiffres, + / =) s'appelle du base64.", "Commande : base64 -d message.txt (enlève d'abord la 1re ligne avec tail -n 1)."],
            "methode": "Le texte est en base64 (encodage, pas chiffrement). On le décode avec : tail -n 1 message.txt | base64 -d"}


@defi("crypto-2", "crypto", 2, "Deux couches")
def _(rng, ch):
    flag = faire_flag(rng)
    ch.ecrit("capture.txt", bytes(b64("Premier niveau passé. Flag : " + flag), "ascii").hex() + "\n")
    return {"flag": flag, "histoire": "Le fichier a été encodé deux fois. Il faut défaire les couches dans le bon ordre.",
            "indices": ["Regarde les caractères : que des 0-9 et a-f. Quel encodage est-ce ?", "C'est de l'hexadécimal. Une fois décodé, tu obtiens encore un texte étrange.", "Commande : xxd -r -p capture.txt | base64 -d"],
            "methode": "D'abord l'hexadécimal (xxd -r -p), puis le base64 : xxd -r -p capture.txt | base64 -d"}


@defi("crypto-3", "crypto", 2, "César en vacances")
def _(rng, ch):
    flag = faire_flag(rng); k = rng.randint(3, 23)
    ch.ecrit("billet.txt", cesar("Bravo agent, tu as intercepte le billet. Voici le flag : " + flag, k) + "\n")
    return {"flag": flag, "histoire": "Chaque lettre du billet a été décalée du même nombre de positions dans l'alphabet. Les chiffres et les symboles n'ont pas bougé.",
            "indices": ["C'est le chiffrement de César. Il n'y a que 25 décalages possibles.", "Le mot « FLAG » est chiffré aussi : cherche un décalage qui redonne des mots français.",
                        "Commande : essaie tr 'A-Za-z' 'D-ZA-Cd-za-c' < billet.txt (décalage 3), puis change la lettre de départ."],
            "methode": f"César avec décalage {k}. On teste les 25 décalages avec tr, ou un petit script Python, jusqu'à lire du français."}


@defi("crypto-4", "crypto", 3, "XOR à clé unique")
def _(rng, ch):
    flag = faire_flag(rng); k = rng.randint(1, 255)
    ch.ecrit("secret.hex", xor_hex(flag, k) + "\n")
    return {"flag": flag, "histoire": "Le flag a été chiffré avec un XOR : chaque octet est combiné avec la même clé d'un seul octet. Le fichier est en hexadécimal.",
            "indices": ["On sait que le flag commence par « FLAG{ ». Compare avec le 1er octet du fichier.", "Clé = 1er octet du fichier XOR le code de la lettre F (0x46).",
                        "En Python : k = int(open('secret.hex').read()[:2],16) ^ ord('F') puis bytes(b^k for b in bytes.fromhex(...))."],
            "methode": f"Le XOR est réversible : clé = 1er octet XOR 'F'. Ici la clé vaut {k}. On l'applique ensuite à tous les octets."}


@defi("crypto-5", "crypto", 3, "Un hash à casser")
def _(rng, ch):
    liste = list(MOTS)
    while len(liste) < 300: liste.append(rng.choice(MOTS) + str(rng.randint(1, 99)))
    rng.shuffle(liste); mdp = rng.choice(liste); flag = "FLAG{" + mdp + "}"
    ch.ecrit("hash.txt", "Empreinte SHA-256 du mot de passe de l'administrateur :\n" + hashlib.sha256(mdp.encode()).hexdigest() + "\n")
    ch.ecrit("mots.txt", "\n".join(liste) + "\n")
    return {"flag": flag, "histoire": "On a volé l'empreinte (SHA-256) du mot de passe de l'admin, et une petite liste de mots probables. Le flag est FLAG{mot_de_passe}.",
            "indices": ["Un hash ne se « décode » pas : on hache chaque mot de la liste et on compare.", "Commande de base : echo -n mot | sha256sum (le -n est important !).",
                        "Boucle : while read m; do echo \"$(echo -n $m | sha256sum | cut -d' ' -f1) $m\"; done < mots.txt | grep <empreinte>"],
            "methode": "On hache chaque mot (echo -n mot | sha256sum) et on cherche l'empreinte du fichier : c'est une attaque par dictionnaire."}


# ───── 🔍 Logs ─────
@defi("logs-1", "logs", 1, "Une aiguille dans le syslog")
def _(rng, ch):
    flag = faire_flag(rng); l = []
    for i in range(4000):
        l.append("Oct 27 %02d:%02d:%02d srv %s[%d]: %s" % (i // 170, i % 60, (i * 7) % 60, rng.choice(["systemd", "kernel", "NetworkManager", "dbus-daemon", "cron"]), rng.randint(100, 9999),
                                                            rng.choice(["Started session", "link becomes ready", "Reloading configuration", "Successfully activated service", "nothing to do"])))
    l.insert(rng.randint(500, 3500), "Oct 27 14:02:11 srv debugd[4242]: token de maintenance oublie : " + flag)
    ch.ecrit("syslog", "\n".join(l) + "\n")
    return {"flag": flag, "histoire": "Un développeur a laissé un secret dans le journal système (4 000 lignes). Retrouve-le sans tout lire.",
            "indices": ["Tu peux chercher un mot précis dans un fichier avec grep.", "Le format d'un flag est toujours FLAG{...}.", "Commande : grep FLAG syslog"],
            "methode": "grep FLAG syslog : grep affiche seulement les lignes qui contiennent le mot cherché."}


@defi("logs-2", "logs", 2, "Qui attaque en force brute ?")
def _(rng, ch):
    att = ip_ext(rng); flag = "FLAG{" + tirets(att) + "}"
    ch.ecrit("auth.log", auth_log(rng, att, rng.randint(70, 160)))
    return {"flag": flag, "histoire": "Ce auth.log contient des centaines d'échecs de connexion SSH. Une seule adresse IP en a fait beaucoup plus que les autres. Le flag est FLAG{ip} avec des tirets à la place des points (ex. 1.2.3.4 → FLAG{1-2-3-4}).",
            "indices": ["Filtre les lignes « Failed password ».", "Extrais seulement l'adresse IP (le champ après « from »), puis compte les doublons.",
                        "grep 'Failed password' auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -3"],
            "methode": "Pipeline classique : filtrer (grep), isoler l'IP (awk), compter (sort | uniq -c), classer (sort -rn). Le premier est l'attaquant."}


@defi("logs-3", "logs", 2, "La connexion qui a réussi")
def _(rng, ch):
    att = ip_ext(rng); u = rng.choice(["deploy", "backup", "webmaster", "guest"]); flag = "FLAG{%s_%s}" % (u, tirets(att))
    ch.ecrit("auth.log", auth_log(rng, att, rng.randint(40, 90), (u, att)))
    return {"flag": flag, "histoire": "L'attaquant a fini par trouver un mot de passe. Retrouve la seule connexion acceptée PAR MOT DE PASSE (les connexions par clé sont normales). Le flag est FLAG{compte_ip} avec des tirets dans l'IP.",
            "indices": ["Cherche les lignes « Accepted ».", "Il y a aussi des « Accepted publickey » : écarte-les.", "grep Accepted auth.log | grep -v publickey"],
            "methode": "grep Accepted auth.log | grep -v publickey : on garde les connexions par mot de passe. C'est l'événement qui transforme une alerte en incident."}


@defi("logs-4", "logs", 3, "L'outil d'injection SQL")
def _(rng, ch):
    att = ip_ext(rng); flag = "FLAG{" + tirets(att) + "}"
    ch.ecrit("access.log", access_log(rng, sqlmap_ip=att))
    return {"flag": flag, "histoire": "Le site web est attaqué par un outil automatique d'injection SQL. Retrouve l'adresse IP qui l'utilise (le flag est FLAG{ip} avec des tirets).",
            "indices": ["Les outils automatiques se présentent dans le champ User-Agent (dernier champ entre guillemets).", "Le plus connu pour l'injection SQL s'appelle sqlmap.", "grep sqlmap access.log | cut -d' ' -f1 | sort -u"],
            "methode": "grep sqlmap access.log | cut -d' ' -f1 | sort -u : le User-Agent trahit l'outil, la 1re colonne donne l'IP."}


@defi("logs-5", "logs", 3, "Données exfiltrées")
def _(rng, ch):
    flag = faire_flag(rng); ip = ip_ext(rng)
    ch.ecrit("access.log", access_log(rng, exfil=(ip, b64("donnees clients : " + flag).replace("=", ""))))
    return {"flag": flag, "histoire": "Quelqu'un a envoyé des données volées à travers une requête web très particulière, cachée parmi 1 500 lignes normales. Trouve-la et lis son contenu.",
            "indices": ["Cherche une page qui ne devrait pas exister sur ce site : un nom comme « exfil ».", "Le paramètre d est encodé (base64 sans les « = » finaux).", "grep exfil access.log puis echo '<valeur>' | base64 -d (ajoute des = si besoin)."],
            "methode": "grep exfil access.log donne la requête ; la valeur de d= est du base64 à décoder avec base64 -d."}


# ───── 🕸️ Web (serveur local 127.0.0.1) ─────
def page(titre, corps):
    return ("<!doctype html><html lang=fr><meta charset=utf-8><title>%s</title><body style='font-family:sans-serif;max-width:640px;margin:40px auto;line-height:1.5'>%s</body></html>" % (titre, corps))


def rep(code, corps, entetes=None, ctype="text/html; charset=utf-8"):
    return {"code": code, "corps": corps, "entetes": entetes or [], "ctype": ctype}


def non_trouve():
    return rep(404, page("404", "<h1>404</h1><p>Page introuvable.</p>"))


@defi("web-1", "web", 1, "Le commentaire oublié")
def _(rng, ch):
    flag = faire_flag(rng)
    def site(r):
        if r["chemin"] != "/": return non_trouve()
        return rep(200, page("Café du coin", "<h1>☕ Café du coin</h1><p>Bienvenue ! Ouvert tous les jours.</p>\n<!-- TODO retirer avant la mise en ligne : mot de passe de test = %s -->" % flag))
    return {"flag": flag, "histoire": "Un petit site de café a été mis en ligne un peu vite. La page d'accueil cache quelque chose qu'on ne voit pas à l'écran.",
            "indices": ["Un navigateur affiche le résultat, pas le code source complet.", "Dans Firefox : Ctrl+U affiche le code de la page.", "En terminal : curl <adresse> | grep -i flag"],
            "methode": "Le code HTML peut contenir des commentaires <!-- ... --> invisibles à l'écran. curl ou Ctrl+U les révèle.", "site": site}


@defi("web-2", "web", 2, "Ce que robots.txt ne cache pas")
def _(rng, ch):
    flag = faire_flag(rng); sec = "admin-%04x" % rng.randrange(65536)
    def site(r):
        if r["chemin"] == "/": return rep(200, page("Boutique", "<h1>🛒 Boutique</h1><p>Catalogue en cours de mise à jour.</p>"))
        if r["chemin"] == "/robots.txt": return rep(200, "User-agent: *\nDisallow: /%s/\n" % sec, ctype="text/plain")
        if r["chemin"].rstrip("/") == "/" + sec: return rep(200, page("Admin", "<h1>Zone d'administration</h1><p>Clé : %s</p>" % flag))
        return non_trouve()
    return {"flag": flag, "histoire": "Le site d'une boutique a un espace d'administration qu'on ne voit nulle part. Les moteurs de recherche ont reçu l'ordre de l'ignorer… mais comment ?",
            "indices": ["Les sites ont un fichier standard qui parle aux robots des moteurs de recherche.", "Ouvre /robots.txt à la suite de l'adresse du site.", "Le fichier liste des chemins « interdits » : va voir celui qui a un nom d'admin."],
            "methode": "robots.txt indique aux robots ce qu'il ne faut pas indexer, mais il est public : il révèle donc les zones sensibles. Ce n'est pas une protection.", "site": site}


@defi("web-3", "web", 2, "Le cookie du visiteur")
def _(rng, ch):
    flag = faire_flag(rng)
    def site(r):
        if r["chemin"] != "/": return non_trouve()
        role = r["cookies"].get("role")
        ent = [] if role else [("Set-Cookie", "role=visiteur; Path=/")]
        if role == "admin": return rep(200, page("Intranet", "<h1>Bienvenue, administrateur</h1><p>Code secret : %s</p>" % flag))
        return rep(200, page("Intranet", "<h1>Intranet</h1><p>Vous êtes connecté en tant que <b>%s</b>.</p><p>Cette page est réservée aux administrateurs.</p>" % (role or "visiteur")), ent)
    return {"flag": flag, "histoire": "L'intranet te considère comme simple visiteur. Mais c'est ton navigateur qui lui dit qui tu es…",
            "indices": ["Regarde les cookies que le site t'envoie (F12 → Stockage, ou curl -i).", "Un cookie « role » vaut visiteur. Et si tu l'envoyais avec une autre valeur ?", "curl -b 'role=admin' <adresse>"],
            "methode": "Le cookie est contrôlé par le client : on peut le modifier. Un site ne doit jamais se fier à un rôle écrit dans un cookie. curl -b 'role=admin' <url>", "site": site}


@defi("web-4", "web", 3, "Se connecter sans mot de passe")
def _(rng, ch):
    flag = faire_flag(rng); mdp = "%s-%d" % (rng.choice(MOTS), rng.randint(1000, 9999))
    def site(r):
        if r["chemin"] != "/": return non_trouve()
        form = ("<form method=post><p>Identifiant : <input name=u></p><p>Mot de passe : <input name=p type=password></p><button>Connexion</button></form>")
        if r["methode"] != "POST": return rep(200, page("Connexion", "<h1>Espace membres</h1>" + form))
        u, p = r["form"].get("u", ""), r["form"].get("p", "")
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE users(nom TEXT, mdp TEXT)"); db.execute("INSERT INTO users VALUES('admin', ?)", (mdp,)); db.execute("INSERT INTO users VALUES('alice', 'azerty1')")
        requete = "SELECT nom FROM users WHERE nom='%s' AND mdp='%s'" % (u, p)      # volontairement vulnérable (défi, 127.0.0.1 seulement)
        try: ligne = db.execute(requete).fetchone()
        except Exception as ex: return rep(200, page("Erreur", "<h1>Erreur SQL</h1><pre>%s</pre><pre>%s</pre>" % (requete, ex)))
        if ligne and ligne[0] == "admin": return rep(200, page("Admin", "<h1>Bonjour admin</h1><p>Flag : %s</p>" % flag))
        if ligne: return rep(200, page("Membre", "<h1>Bonjour %s</h1><p>Rien de secret ici.</p>" % ligne[0]))
        return rep(200, page("Connexion", "<h1>Échec</h1><p>Identifiant ou mot de passe incorrect.</p>" + form))
    return {"flag": flag, "histoire": "Un formulaire de connexion colle ce que tu tapes directement dans une requête SQL. Connecte-toi en tant qu'admin sans connaître son mot de passe.",
            "indices": ["La requête ressemble à : SELECT ... WHERE nom='TON_TEXTE' AND mdp='...'.", "Une apostrophe ferme le texte. Deux tirets -- transforment la suite en commentaire.",
                        "Identifiant : admin'--   (mot de passe : ce que tu veux). Autre piste : ' OR 1=1--"],
            "methode": "Injection SQL : avec admin'-- la requête devient WHERE nom='admin'--' AND ... et la vérification du mot de passe est mise en commentaire. Le correctif : requêtes préparées.", "site": site}


@defi("web-5", "web", 3, "Remonter les dossiers")
def _(rng, ch):
    flag = faire_flag(rng)
    fs = {"pages/bienvenue.txt": "Bienvenue sur notre bibliothèque de notes.", "pages/notes.txt": "Réunion lundi 10h.", "pages/menu.txt": "Pizza, salade, tiramisu.",
          "secret/flag.txt": "Document confidentiel : " + flag, "etc/hostname": "serveur-notes"}
    def site(r):
        if r["chemin"] == "/": return rep(200, page("Notes", "<h1>📄 Bibliothèque de notes</h1><ul><li><a href='voir?fichier=bienvenue.txt'>bienvenue</a></li><li><a href='voir?fichier=notes.txt'>notes</a></li><li><a href='voir?fichier=menu.txt'>menu</a></li></ul>"))
        if r["chemin"] == "/voir":
            chemin = posixpath.normpath("pages/" + r["query"].get("fichier", ""))      # fichiers fictifs en mémoire : le vrai disque n'est JAMAIS lu
            if chemin in fs: return rep(200, fs[chemin], ctype="text/plain; charset=utf-8")
            return rep(404, "Fichier introuvable.", ctype="text/plain; charset=utf-8")
        return non_trouve()
    return {"flag": flag, "histoire": "Le site affiche des fichiers du dossier « pages ». Mais un autre dossier voisin, « secret », contient un document confidentiel. (Les fichiers sont fictifs : ton vrai disque n'est jamais lu.)",
            "indices": ["Regarde l'adresse quand tu cliques sur une note : un paramètre fichier= apparaît.", "« .. » veut dire « dossier parent ».", "…/voir?fichier=../secret/flag.txt"],
            "methode": "Traversée de chemins : fichier=../secret/flag.txt sort du dossier pages. Le correctif : ne jamais utiliser un nom de fichier fourni par l'utilisateur sans le contrôler.", "site": site}


# ───── 🐧 Linux ─────
@defi("linux-1", "linux", 1, "Le fichier caché")
def _(rng, ch):
    flag = faire_flag(rng)
    dossiers = ["documents", "photos", "musique", "projets", "archives", "telechargements"]
    for i in range(60):
        ch.ecrit("%s/%s/fichier_%02d.txt" % (rng.choice(dossiers), rng.choice(["2023", "2024", "2025", "divers"]), i), "Rien d'intéressant ici (%d).\n" % i)
    ch.ecrit("%s/%s/.note_privee" % (rng.choice(dossiers), "divers"), "Ne montre ça à personne : " + flag + "\n")
    return {"flag": flag, "histoire": "Quelqu'un a caché un fichier dans cette arborescence de 60 fichiers. Il est invisible avec un simple ls.",
            "indices": ["Sous Linux, un nom qui commence par un point est caché.", "ls -a montre les fichiers cachés, mais il faut fouiller tous les dossiers.", "find . -name '.*' -type f"],
            "methode": "find . -name '.*' -type f liste tous les fichiers cachés de l'arborescence ; cat affiche celui qui contient le flag."}


@defi("linux-2", "linux", 2, "Permissions imprudentes")
def _(rng, ch):
    flag = faire_flag(rng); n = 250; secret = rng.randrange(n)
    for i in range(n):
        d = "srv%d/conf" % (i % 5)
        ch.ecrit("%s/service_%03d.conf" % (d, i), ("flag_ici = " + flag + "\n") if i == secret else "parametre = %d\n" % rng.randint(0, 999), 0o777 if i == secret else rng.choice([0o644, 0o600, 0o755, 0o640]))
    return {"flag": flag, "histoire": "250 fichiers de configuration. Un seul a des permissions dangereuses : lisible, modifiable et exécutable par tout le monde. C'est lui qui contient le flag.",
            "indices": ["Les permissions s'affichent avec ls -l. Un fichier ouvert à tous : rwxrwxrwx.", "En octal, ce sont les droits 777.", "find . -type f -perm 0777"],
            "methode": "find . -type f -perm 0777 trouve le fichier qui a les droits rwxrwxrwx. Cherche toujours ce genre d'écart dans un audit."}


@defi("linux-3", "linux", 2, "Poupées russes")
def _(rng, ch):
    flag = faire_flag(rng)
    z = zipb({"flag.txt": "Bravo, dernière couche : " + flag + "\n"})
    t2 = tgz({"couche3.zip": z, "inutile.txt": "rien ici\n"})
    ch.ecrit("couche1.tar.gz", tgz({"couche2.tar.gz": t2, "lisezmoi.txt": "Continue à creuser.\n"}))
    return {"flag": flag, "histoire": "Une archive dans une archive dans une archive… Le flag est tout au fond.",
            "indices": ["tar xzf archive.tar.gz extrait une archive .tar.gz.", "Il y a deux .tar.gz puis un .zip (unzip).", "tar xzf couche1.tar.gz && tar xzf couche2.tar.gz && unzip couche3.zip"],
            "methode": "tar xzf pour les .tar.gz, unzip pour le .zip, en répétant jusqu'au fichier flag.txt."}


@defi("linux-4", "linux", 3, "Dans les entrailles d'un binaire")
def _(rng, ch):
    flag = faire_flag(rng); a = bytes(rng.randrange(256) for _ in range(60000)); b = bytes(rng.randrange(256) for _ in range(60000))
    a = a.replace(b"FLAG{", b"FLAG|"); b = b.replace(b"FLAG{", b"FLAG|")
    ch.ecrit("programme.bin", a + b"\x00\x00\x00" + flag.encode() + b"\x00\x00\x00" + b, 0o755)
    return {"flag": flag, "histoire": "Un programme compilé (illisible avec cat) contient un texte en clair quelque part. Retrouve-le sans l'exécuter.",
            "indices": ["Un binaire est surtout du charabia, mais il contient parfois des chaînes lisibles.", "La commande strings extrait les textes lisibles d'un fichier.", "strings programme.bin | grep FLAG"],
            "methode": "strings programme.bin | grep FLAG : strings affiche les suites de caractères imprimables, grep garde la bonne."}


@defi("linux-5", "linux", 3, "Le flag en morceaux")
def _(rng, ch):
    flag = faire_flag(rng); k = len(flag) // 3; morceaux = [flag[:k], flag[k:2 * k], flag[2 * k:]]
    lettres = ["a", "b", "c"]; rng.shuffle(lettres)
    for lt, m in zip(lettres, morceaux): ch.ecrit("dossier_%s/partie.txt" % lt, m)
    ordre = list(zip(lettres, range(3))); ordre.sort(key=lambda x: x[1])
    ch.ecrit("ordre.txt", "Assemble les parties dans cet ordre : " + ", ".join(lt for lt, _ in ordre) + "\n(écris-les à la suite, sans espace ni retour à la ligne)\n")
    return {"flag": flag, "histoire": "Le flag a été coupé en trois morceaux rangés dans trois dossiers. Un fichier explique dans quel ordre les recoller.",
            "indices": ["Commence par lire ordre.txt.", "Chaque dossier_x contient partie.txt : ouvre-les avec cat.", "cat accepte plusieurs fichiers à la suite : cat dossier_b/partie.txt dossier_a/partie.txt …"],
            "methode": "Lire ordre.txt, puis afficher les trois parties dans cet ordre : cat dossier_?/partie.txt dans le bon ordre, et les coller (sans espaces)."}


# ───── 🧩 Mélange ─────
@defi("mix-1", "mix", 2, "Archive piégée")
def _(rng, ch):
    flag = faire_flag(rng); bruit = ["note %d : rien a signaler" % i for i in range(120)]
    bruit.insert(rng.randint(10, 100), "transfert: " + b64("acces valide : " + flag))
    ch.ecrit("envoi.tar.gz", tgz({"rapports/semaine42.txt": "\n".join(bruit) + "\n", "rapports/vide.txt": ""}))
    return {"flag": flag, "histoire": "Une archive contient un rapport. Dans ce rapport, une ligne « transfert » cache un message encodé.",
            "indices": ["Commence par extraire l'archive (tar).", "Cherche la ligne « transfert » avec grep.", "Le message est en base64 : tar xzf envoi.tar.gz && grep transfert rapports/semaine42.txt (puis base64 -d)."],
            "methode": "Extraction (tar xzf), recherche (grep transfert), décodage (base64 -d) : trois outils enchaînés."}


@defi("mix-2", "mix", 3, "Hexadécimal et décalage")
def _(rng, ch):
    flag = faire_flag(rng); k = rng.randint(2, 20); l = []
    for i in range(800): l.append("Oct 27 %02d:%02d:00 srv app[%d]: tache %d terminee" % (i // 60 % 24, i % 60, rng.randint(100, 999), i))
    l.insert(rng.randint(100, 700), "Oct 27 09:15:00 srv app[512]: payload=" + cesar("Le flag est " + flag, k).encode().hex())
    l.insert(rng.randint(100, 700), "Oct 27 09:16:00 srv app[512]: note : decalage utilise = %d" % k)
    ch.ecrit("app.log", "\n".join(l) + "\n")
    return {"flag": flag, "histoire": "Dans ce journal, une ligne « payload » contient un message : il a été chiffré avec un décalage de César puis écrit en hexadécimal. Une autre ligne donne le décalage.",
            "indices": ["Cherche « payload » et « decalage » avec grep.", "Défais d'abord l'hexadécimal (xxd -r -p), puis le décalage de César.", "Pour défaire un décalage de k, décale de 26 − k dans l'autre sens (ou écris 3 lignes de Python)."],
            "methode": f"Dans l'ordre inverse du chiffrement : hex → texte (xxd -r -p), puis César avec un décalage de −{k} (tr ou Python)."}


@defi("mix-3", "mix", 3, "Cookie encodé")
def _(rng, ch):
    flag = faire_flag(rng)
    def site(r):
        if r["chemin"] != "/": return non_trouve()
        c = r["cookies"].get("session")
        ent = [] if c else [("Set-Cookie", "session=%s; Path=/" % b64("role=user"))]
        try: val = base64.b64decode(c + "=" * (-len(c or "") % 4)).decode() if c else "role=user"
        except Exception: val = "role=user"
        if val == "role=admin": return rep(200, page("Console", "<h1>Console d'administration</h1><p>Code (hexadécimal) : <code>%s</code></p>" % flag.encode().hex()))
        return rep(200, page("Console", "<h1>Console</h1><p>Session : <code>%s</code></p><p>Accès administrateur requis.</p>" % (c or "(nouvelle)")), ent)
    return {"flag": flag, "histoire": "Le site te donne un cookie de session qui a l'air de charabia. Comprends-le, change ton rôle, puis décode le code que la console t'affiche.",
            "indices": ["Récupère le cookie : curl -i <adresse>. Son contenu est du base64.", "Décode-le avec base64 -d : tu verras role=user. Recode « role=admin » avec echo -n role=admin | base64.", "Envoie-le avec curl -b 'session=...' ; le code reçu est de l'hexadécimal : xxd -r -p."],
            "methode": "Le cookie est du base64 de role=user. On encode role=admin, on l'envoie avec curl -b, puis on décode le code hexadécimal reçu avec xxd -r -p.", "site": site}


@defi("mix-4", "mix", 4, "La clé est dans le journal")
def _(rng, ch):
    flag = faire_flag(rng); n = rng.randint(120, 250)
    ch.ecrit("journal.log", "".join("ligne %d : tout va bien\n" % i for i in range(n)))
    ch.ecrit("message.hex", xor_hex(flag, n) + "\n")
    ch.ecrit("clef.txt", "La clé de chiffrement XOR est le nombre de lignes du fichier journal.log.\n")
    return {"flag": flag, "histoire": "Un message a été chiffré en XOR avec une clé d'un octet. L'indice sur la clé est dans un autre fichier du dossier.",
            "indices": ["Lis clef.txt avec cat.", "wc -l journal.log compte les lignes : c'est la clé (un nombre entre 120 et 250).", "En Python : bytes(b ^ n for b in bytes.fromhex(open('message.hex').read().strip()))"],
            "methode": "La clé est wc -l journal.log (un nombre). Le XOR est réversible : on applique la même clé à chaque octet du message hexadécimal."}


@defi("mix-5", "mix", 4, "L'attaquant donne la clé")
def _(rng, ch):
    flag = faire_flag(rng); att = ip_ext(rng); k = int(att.split(".")[-1]) % 24 + 1
    ch.ecrit("auth.log", auth_log(rng, att, rng.randint(70, 150)))
    ch.ecrit("chiffre.txt", cesar("Dossier clos. Le flag final est " + flag, k) + "\n")
    ch.ecrit("consigne.txt", "Le décalage César du fichier chiffre.txt est (dernier nombre de l'IP de l'attaquant) modulo 24, plus 1.\nL'attaquant est l'IP avec le plus d'échecs « Failed password » dans auth.log.\n")
    return {"flag": flag, "histoire": "Trois fichiers : une consigne, un journal d'attaque et un message chiffré. Il faut trouver l'attaquant, en déduire la clé, puis déchiffrer.",
            "indices": ["Lis consigne.txt. Étape 1 : trouver l'IP qui fait le plus d'échecs.", "Étape 2 : dernier nombre de l'IP, modulo 24, plus 1 (ex. 203 → 203 % 24 + 1).", "Étape 3 : décale les lettres de chiffre.txt dans l'autre sens de cette valeur."],
            "methode": f"IP attaquante (sort | uniq -c) → dernier octet {att.split('.')[-1]} → décalage {k} → déchiffrer le César de chiffre.txt."}


# ═══════════════════════════ préparer un défi ═══════════════════════════
def graine_neuve():
    return random.SystemRandom().randrange(1, 2 ** 31)


def preparer(cid, graine, racine=RACINE, ecrire=True):
    """génère (ou seulement recalcule) un défi : renvoie le dossier, le nombre de fichiers et la description (flag, indices…)"""
    d = trouver(cid); base = os.path.join(racine, cid)
    if ecrire:
        if os.path.isdir(base): shutil.rmtree(base, ignore_errors=True)
        os.makedirs(racine, exist_ok=True)
    ch = Chantier(base, ecrire)
    spec = d["gen"](random.Random(graine), ch)
    spec = dict(spec); spec.update({"id": cid, "dossier": base, "nb_fichiers": ch.nb, "niv": d["niv"], "titre": d["titre"], "cat": d["cat"], "points": POINTS[d["niv"]]})
    return spec


def points_gagnes(base, indices):
    return max(base - COUT_INDICE * indices, base // 2)


def norme_flag(t):
    t = str(t).strip()
    if t and not t.lower().startswith("flag{"): t = "FLAG{" + t.strip("{}") + "}"
    return t


def flag_ok(spec, saisie):
    return bool(saisie.strip()) and norme_flag(saisie) == spec["flag"]


def defi_du_jour(resolus, jour):
    """un défi par jour (le même toute la journée) : on préfère ceux que tu n'as pas encore réussis"""
    non = [d for d in DEFIS if d["id"] not in resolus] or list(DEFIS)
    return non[jour % len(non)]


# ═══════════════════════════ serveur local (127.0.0.1 uniquement) ═══════════════════════════
class Serveur:
    def __init__(self):
        self.sites, self.httpd, self.port, self.verrou = {}, None, None, threading.Lock()

    def enregistrer(self, cid, site):
        self.sites[cid] = site

    def url(self, cid):
        return "http://127.0.0.1:%d/%s/" % (self.port, cid) if self.port else ""

    def demarrer(self):
        with self.verrou:
            if self.httpd: return True
            sites = self.sites

            class H(BaseHTTPRequestHandler):
                def log_message(self, *a): pass

                def _servir(self, methode):
                    u = urlsplit(self.path); morceaux = u.path.lstrip("/").split("/", 1); cid = morceaux[0]
                    if cid not in sites:
                        self.send_response(404); self.send_header("Content-Type", "text/plain; charset=utf-8"); self.end_headers()
                        self.wfile.write("Aucun défi ici. Ouvre l'adresse affichée dans la fenêtre du CTF.".encode()); return
                    cookies = {}
                    for part in self.headers.get("Cookie", "").split(";"):
                        k, _, v = part.strip().partition("=")
                        if k: cookies[k] = v
                    form = {}
                    if methode == "POST":
                        n = min(int(self.headers.get("Content-Length", 0) or 0), 20000)
                        form = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8", "replace"), keep_blank_values=True).items()}
                    req = {"chemin": "/" + (morceaux[1] if len(morceaux) > 1 else ""), "query": {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()},
                           "cookies": cookies, "methode": methode, "form": form}
                    try: r = sites[cid](req)
                    except Exception as ex: r = rep(500, "Erreur du défi : %s" % ex, ctype="text/plain; charset=utf-8")
                    corps = r["corps"].encode("utf-8")
                    self.send_response(r["code"]); self.send_header("Content-Type", r["ctype"]); self.send_header("Content-Length", str(len(corps)))
                    for k, v in r["entetes"]: self.send_header(k, v)
                    self.end_headers(); self.wfile.write(corps)

                def do_GET(self): self._servir("GET")
                def do_POST(self): self._servir("POST")

            for p in range(PORT_DEBUT, PORT_DEBUT + 20):
                try: self.httpd = ThreadingHTTPServer(("127.0.0.1", p), H); self.port = p; break
                except OSError: continue
            if not self.httpd: return False
            threading.Thread(target=self.httpd.serve_forever, daemon=True).start(); return True

    def arreter(self):
        if self.httpd:
            try: self.httpd.shutdown(); self.httpd.server_close()
            except Exception: pass
            self.httpd, self.port = None, None


# ═══════════════════════════ mémoire ═══════════════════════════
class Memoire:
    def __init__(self, chemin=None):
        self.chemin = chemin or MEM
        self.d = {"graines": {}, "ecrits": {}, "resolus": {}, "indices": {}, "essais": {}}
        try:
            with open(self.chemin, encoding="utf-8") as f: lu = json.load(f)
            if isinstance(lu, dict):
                for k in self.d:
                    if isinstance(lu.get(k), dict): self.d[k] = lu[k]
        except (OSError, ValueError):
            pass

    def sauver(self):
        try:
            os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
            tmp = self.chemin + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.chemin)
        except OSError:
            pass

    def graine(self, cid):
        if cid not in self.d["graines"]: self.d["graines"][cid] = graine_neuve(); self.sauver()
        return int(self.d["graines"][cid])

    def nouvelle_version(self, cid):
        self.d["graines"][cid] = graine_neuve(); self.d["indices"][cid] = 0; self.d["essais"][cid] = 0; self.d["ecrits"].pop(cid, None); self.sauver()

    def score(self):
        return sum(int(v.get("pts", 0)) for v in self.d["resolus"].values())

    def resoudre(self, cid, base):
        """enregistre la réussite (une seule fois) ; renvoie les points gagnés (0 si déjà réussi)"""
        if cid in self.d["resolus"]: return 0
        k = int(self.d["indices"].get(cid, 0)); pts = points_gagnes(base, k)
        self.d["resolus"][cid] = {"pts": pts, "indices": k, "essais": int(self.d["essais"].get(cid, 0)) + 1, "t": int(time.time())}
        self.sauver(); return pts


# ═══════════════════════════ IA locale (même moteur que l'Atelier de code) ═══════════════════════════
def charger_atelier():
    spec = importlib.util.spec_from_file_location("atelier_code", os.path.join(ICI, "Atelier.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def prompt_ia(spec, indices_vus):
    """le flag n'est JAMAIS envoyé au modèle : il ne peut donc pas le révéler"""
    t = "Tu aides un débutant sur un défi de CTF (capture du drapeau) fait chez lui, sur son propre PC.\n"
    t += f"Défi : {spec['titre']}\nÉnoncé : {spec['histoire']}\n"
    if indices_vus: t += "Indices déjà donnés : " + " | ".join(spec["indices"][:indices_vus]) + "\n"
    t += f"Piste de résolution (pour toi seulement, ne la recopie pas en entier) : {spec['methode']}\n"
    return t + ("Donne UN seul coup de pouce en français : la prochaine commande Linux à essayer et pourquoi, sans résoudre le défi à sa place "
                "et sans écrire de flag. Maximum 5 lignes.")


# ═══════════════════════════ fenêtre ═══════════════════════════
EXTRA_CSS = """
.qtexte { font-size: 17px; font-weight: 800; }
.chemin { font-family: monospace; font-size: 13px; background-color: #101119; border: 1px solid #2a2d3e; border-radius: 8px; padding: 8px 12px; }
.bon { color: #a6e3a1; font-weight: 700; } .mauvais { color: #f38ba8; font-weight: 700; } .indice { color: #f9e2af; }
.cote { background-color: alpha(white, 0.03); border-right: 1px solid alpha(white, 0.06); }
.c-lab { color: #a29cb8; font-size: 11.5px; font-weight: 800; letter-spacing: 1px; }
.c-sous { color: #a29cb8; font-size: 12px; }
.c-cat { color: #e5b8f2; font-size: 12px; font-weight: 800; letter-spacing: 1px; }
.c-jour { background-image: linear-gradient(135deg, alpha(#f9e2af, 0.18), alpha(#f9e2af, 0.05)); border: 1px solid alpha(#f9e2af, 0.45); border-radius: 12px; }
.c-jour label { color: #f9e2af; font-weight: bold; }
.c-etoiles { color: #f9e2af; font-size: 11px; }
.c-fait { color: #a6e3a1; } .c-afaire { color: #5f5878; }
progressbar.c-mini trough, progressbar.c-mini progress { min-height: 4px; border-radius: 3px; }
progressbar.c-mini progress { background-color: #a6e3a1; }
.c-score { background-color: alpha(white, 0.08); border-radius: 12px; }
.c-chip { border-radius: 8px; padding: 2px 9px; font-size: 12px; font-weight: bold; }
.c-chip.cat { background-color: alpha(#c678dd, 0.25); color: #e5b8f2; } .c-chip.niv { background-color: alpha(#f9e2af, 0.15); color: #f9e2af; }
.c-chip.pts { background-color: alpha(#a6e3a1, 0.15); color: #a6e3a1; } .c-chip.ok { background-color: alpha(#a6e3a1, 0.25); color: #a6e3a1; }
.fc { background-image: linear-gradient(160deg, alpha(#c678dd, 0.10), alpha(white, 0.03)); border: 1px solid alpha(#c678dd, 0.25); border-radius: 18px; }
.qtexte { font-size: 22px; }
.chemin { background-color: alpha(black, 0.35); border: 1px solid alpha(white, 0.08); border-radius: 10px; padding: 10px 12px; color: #cdd6f4; }
button.go { background-color: #c678dd; border-color: #c678dd; border-radius: 12px; padding: 8px 16px; }
button.go label { color: #1b1029; font-weight: bold; }
entry.flag { font-family: monospace; font-size: 15px; border-radius: 12px; padding: 8px 12px; }
.retour { background-color: alpha(white, 0.05); border-radius: 12px; }
"""


def etoiles(n):
    return "⭐" * n


def fenetre(demarrage=""):
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("atelier-ctf")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    at = charger_atelier()
    mem = Memoire()
    serveur = Serveur()

    class App:
        def __init__(self):
            self.cid = None; self.spec = None; self.flux = None; self.lignes = []
            css = at.teinter_css(at.CSS + EXTRA_CSS)
            p = Gtk.CssProvider()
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
            self.win = Gtk.Window(title="CTF maison"); self.win.set_default_size(1100, 780)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("CTF maison Sica")
            b = Gtk.Button(label="❓"); b.connect("clicked", self.aide); hb.pack_start(b); self.win.set_titlebar(hb)
            racine = Gtk.Box(orientation=V); self.win.add(racine)
            corps = Gtk.Box(orientation=H); racine.pack_start(corps, True, True, 0)
            corps.pack_start(self.cote(), False, False, 0); corps.pack_start(self.centre(), True, True, 0)
            self.barre = self.cls(Gtk.Label(label=""), "muted", "barre"); self.barre.set_xalign(0); self.barre.set_margin_start(12); self.barre.set_margin_top(6); self.barre.set_margin_bottom(6)
            racine.pack_start(self.barre, False, False, 0)

        def cls(self, w, *n):
            for x in n: w.get_style_context().add_class(x)
            return w

        def lbl(self, t="", *n, wrap=True):
            l = Gtk.Label(label=t); l.set_xalign(0); l.set_line_wrap(wrap); return self.cls(l, *n)

        def cote(self):
            c = self.cls(Gtk.Box(orientation=V, spacing=8), "cote"); c.set_size_request(310, -1); c.set_border_width(12)
            c.pack_start(self.lbl("ÉPREUVES", "c-lab"), False, False, 0)
            self.liste = Gtk.ListBox()
            self.liste.connect("row-selected", self.ligne_choisie)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste); c.pack_start(sc, True, True, 0)
            sc_ = self.cls(Gtk.EventBox(), "c-score"); sb = Gtk.Box(spacing=10); sb.set_border_width(10); sc_.add(sb)
            import math
            self.z_ring = Gtk.DrawingArea(); self.z_ring.set_size_request(54, 54); self.ring = (0, 1)
            def dessin(_w, cr):
                f, n = self.ring; r, cc = 22, 27
                cr.set_line_width(7); cr.set_source_rgba(1, 1, 1, 0.1); cr.arc(cc, cc, r, 0, 2 * math.pi); cr.stroke()
                if f: cr.new_path(); cr.set_source_rgb(0.65, 0.89, 0.63); cr.arc(cc, cc, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * f / n); cr.stroke()
                s = f"{f}/{n}"; cr.new_path(); cr.set_source_rgb(0.93, 0.91, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(12)
                e = cr.text_extents(s); cr.move_to(cc - e.width / 2 - e.x_bearing, cc + e.height / 2); cr.show_text(s)
            self.z_ring.connect("draw", dessin); sb.pack_start(self.z_ring, False, False, 0)
            self.prog = self.lbl("", "c-sous"); self.prog.set_use_markup(True); sb.pack_start(self.prog, True, True, 0)
            c.pack_start(sc_, False, False, 0)
            return c

        def construire_liste(self):
            for ch in self.liste.get_children(): self.liste.remove(ch)
            self.lignes = []; res = mem.d["resolus"]
            jour = defi_du_jour(res, int(time.time() // 86400))
            def ligne(widget, cid, selectable=True):
                row = Gtk.ListBoxRow(); row.add(widget); row.set_selectable(selectable); self.liste.add(row); self.lignes.append(cid)
            ev = self.cls(Gtk.EventBox(), "c-jour"); bj = Gtk.Box(orientation=V, spacing=2); bj.set_border_width(10); ev.add(bj)
            bj.pack_start(self.lbl("🎲  DÉFI DU JOUR", "c-lab"), False, False, 0)
            lj = self.lbl(("✅ " if jour["id"] in res else "") + jour["titre"]); bj.pack_start(lj, False, False, 0)
            ev.set_margin_bottom(6); ligne(ev, "jour:" + jour["id"])
            for cat, nom in CATS:
                ds = [d for d in DEFIS if d["cat"] == cat]; f = sum(1 for d in ds if d["id"] in res)
                hb = Gtk.Box(orientation=V, spacing=3); hb.set_margin_top(8); hb.set_margin_start(4); hb.set_margin_end(4)
                hh = Gtk.Box(); hh.pack_start(self.lbl(nom.upper(), "c-cat"), True, True, 0); hh.pack_end(self.lbl(f"{f}/{len(ds)}", "c-sous", wrap=False), False, False, 0)
                pb = self.cls(Gtk.ProgressBar(), "c-mini"); pb.set_fraction(f / len(ds) if ds else 0)
                hb.pack_start(hh, False, False, 0); hb.pack_start(pb, False, False, 0); ligne(hb, None, False)
                for i, d in enumerate(ds, 1):
                    fait = d["id"] in res
                    r = Gtk.Box(spacing=8); r.set_border_width(5)
                    r.pack_start(self.cls(Gtk.Label(label="●" if fait else "○"), "c-fait" if fait else "c-afaire"), False, False, 0)
                    lt = Gtk.Label(label=f"{i}. {d['titre']}"); lt.set_xalign(0); lt.set_ellipsize(3); r.pack_start(lt, True, True, 0)
                    r.pack_end(self.cls(Gtk.Label(label="★" * d["niv"]), "c-etoiles"), False, False, 0)
                    ligne(r, d["id"])
            self.liste.show_all()

        def centre(self):
            c = Gtk.Box(orientation=V, spacing=10); c.set_border_width(16)
            self.entete = Gtk.Label(); self.entete.set_xalign(0); c.pack_start(self.entete, False, False, 0)
            ev = self.cls(Gtk.EventBox(), "fc"); carte = Gtk.Box(orientation=V, spacing=12); carte.set_border_width(20); ev.add(carte)
            self.titre = self.lbl("", "qtexte"); carte.pack_start(self.titre, False, False, 0)
            self.histoire = self.lbl(""); self.histoire.set_selectable(True); carte.pack_start(self.histoire, False, False, 0)
            self.chemin = self.cls(Gtk.Label(label=""), "chemin"); self.chemin.set_xalign(0); self.chemin.set_line_wrap(True); self.chemin.set_selectable(True); carte.pack_start(self.chemin, False, False, 0)
            ligne = Gtk.Box(spacing=8)
            self.b_dossier = Gtk.Button(label="📂 Ouvrir le dossier"); self.b_dossier.connect("clicked", self.ouvrir_dossier)
            self.b_term = Gtk.Button(label="🖥️ Terminal ici"); self.b_term.connect("clicked", self.ouvrir_terminal)
            self.b_nav = Gtk.Button(label="🌐 Ouvrir dans le navigateur"); self.b_nav.connect("clicked", self.ouvrir_navigateur)
            for b in (self.b_dossier, self.b_term, self.b_nav): ligne.pack_start(b, False, False, 0)
            carte.pack_start(ligne, False, False, 0)
            saisie = Gtk.Box(spacing=8)
            self.entree = self.cls(Gtk.Entry(), "flag"); self.entree.set_placeholder_text("FLAG{...}"); self.entree.connect("activate", self.valider)
            self.b_verif = self.cls(Gtk.Button(label="🏁 Valider ⏎"), "go"); self.b_verif.connect("clicked", self.valider)
            saisie.pack_start(self.entree, True, True, 0); saisie.pack_start(self.b_verif, False, False, 0); carte.pack_start(saisie, False, False, 0)
            c.pack_start(ev, False, False, 0)
            self.retour = self.lbl("", wrap=True); self.retour.set_selectable(True); self.retour.set_margin_top(12); self.retour.set_margin_bottom(12); self.retour.set_margin_start(14); self.retour.set_margin_end(14)
            er = self.cls(Gtk.EventBox(), "retour"); er.add(self.retour)
            sr = Gtk.ScrolledWindow(); sr.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sr.set_min_content_height(200); sr.add(er)
            c.pack_start(sr, True, True, 0)
            act = Gtk.Box(spacing=8)
            self.b_indice = Gtk.Button(label="💡 Indice"); self.b_indice.connect("clicked", self.indice)
            self.b_ia = self.cls(Gtk.Button(label="🧠 Coup de pouce de mon IA"), "ia"); self.b_ia.connect("clicked", self.ia)
            self.b_methode = Gtk.Button(label="📖 Voir la méthode"); self.b_methode.connect("clicked", self.methode)
            self.b_neuf = Gtk.Button(label="🔄 Nouvelle version"); self.b_neuf.connect("clicked", self.nouvelle_version)
            for b in (self.b_indice, self.b_ia, self.b_methode): act.pack_start(b, False, False, 0)
            act.pack_end(self.b_neuf, False, False, 0); c.pack_start(act, False, False, 0)
            return c

        # ───── navigation ─────
        def demarrer(self):
            self.construire_liste(); self.win.show_all(); self.maj()
            res = mem.d["resolus"]
            if demarrage == "jour": cid = defi_du_jour(res, int(time.time() // 86400))["id"]
            else: cid = next((d["id"] for d in DEFIS if d["id"] not in res), DEFIS[0]["id"])
            self.charger(cid)
            Gtk.main()

        def ligne_choisie(self, _lb, row):
            if row is None: return
            cid = self.lignes[row.get_index()]
            if cid is None: return
            if cid.startswith("jour:"): cid = cid[5:]
            self.charger(cid)

        def maj(self):
            ds = len(mem.d["resolus"])
            self.prog.set_markup(f"<b><span foreground='#ece9f5'>{mem.score()} points</span></b>\n{ds} défi(s) réussi(s) sur {len(DEFIS)}")
            self.ring = (ds, len(DEFIS)); self.z_ring.queue_draw()
            self.barre.set_text(f"Score : {mem.score()} pts  ·  {ds}/{len(DEFIS)} défis  ·  Entrée = valider le flag  ·  Échap = quitter")

        def charger(self, cid):
            if self.flux: self.flux["stop"] = True
            graine = mem.graine(cid); base = os.path.join(RACINE, cid)
            ecrire = not (mem.d["ecrits"].get(cid) == graine and os.path.isdir(base))
            spec = preparer(cid, graine, RACINE, ecrire)
            if ecrire: mem.d["ecrits"][cid] = graine; mem.sauver()
            self.cid, self.spec = cid, spec
            ok = cid in mem.d["resolus"]
            puce = lambda txt, fond, coul: f"<span background='{fond}' foreground='{coul}' weight='bold'>  {txt}  </span>"
            self.entete.set_markup("   ".join([puce(dict(CATS)[spec['cat']], "#3a2a48", "#e5b8f2"), puce("★" * spec["niv"] + "☆" * (4 - spec["niv"]), "#3a3528", "#f9e2af"),
                                                puce(f"{spec['points']} pts", "#25362a", "#a6e3a1")] + ([puce("✅ réussi", "#25362a", "#a6e3a1")] if ok else [])))
            self.titre.set_text(spec["titre"]); self.histoire.set_text(spec["histoire"])
            web = bool(spec.get("site"))
            if web:
                serveur.enregistrer(cid, spec["site"])
                if not serveur.demarrer(): self.retour.set_text("⚠️ Impossible de démarrer le mini-serveur local (ports 8137 à 8156 occupés ?)."); 
            fichiers = spec["nb_fichiers"] > 0
            self.chemin.set_text(("🌐 Adresse du site (ton PC seulement) :\n" + serveur.url(cid)) if web else "📁 Fichiers du défi :\n" + spec["dossier"])
            self.b_dossier.set_visible(fichiers); self.b_term.set_visible(fichiers); self.b_nav.set_visible(web)
            self.entree.set_text(""); self.b_verif.set_sensitive(True)
            self.retour.set_text(self.etat_texte()); self.maj_boutons()
            self.entree.grab_focus()

        def etat_texte(self):
            k = int(mem.d["indices"].get(self.cid, 0)); t = ""
            if self.cid in mem.d["resolus"]: t += f"✅ Déjà réussi (+{mem.d['resolus'][self.cid]['pts']} pts). Tu peux le refaire avec 🔄 Nouvelle version.\n"
            if k: t += "".join(f"💡 Indice {i + 1} : {self.spec['indices'][i]}\n" for i in range(k))
            return t or "Explore, trouve le flag, puis écris-le ci-dessus."

        def maj_boutons(self):
            k = int(mem.d["indices"].get(self.cid, 0)); fini = self.cid in mem.d["resolus"]
            self.b_indice.set_label(f"💡 Indice ({k}/3)" + ("" if fini or k >= 3 else f"  −{COUT_INDICE} pts")); self.b_indice.set_sensitive(k < 3)
            self.b_methode.set_visible(fini or int(mem.d["essais"].get(self.cid, 0)) >= 3)
            self.maj()

        # ───── actions ─────
        def valider(self, *_):
            if not self.spec: return
            saisie = self.entree.get_text()
            if not saisie.strip(): return
            if flag_ok(self.spec, saisie):
                gagne = mem.resoudre(self.cid, self.spec["points"])
                t = f"🏁 Flag correct ! +{gagne} points.\n" if gagne else "🏁 Flag correct (déjà réussi : pas de nouveaux points).\n"
                self.finir(t + "\n📖 Méthode :\n" + self.spec["methode"], "bon"); self.construire_liste()
            else:
                mem.d["essais"][self.cid] = int(mem.d["essais"].get(self.cid, 0)) + 1; mem.sauver(); n = mem.d["essais"][self.cid]
                t = f"❌ Ce n'est pas le bon flag ({n} essai(s)). Vérifie la forme exacte : FLAG{{...}}."
                if n >= 3: t += "\n📖 Après 3 essais, tu peux ouvrir « Voir la méthode » (sans le flag)."
                self.finir(t, "mauvais")

        def finir(self, texte, style):
            self.retour.set_text(texte)
            ctx = self.retour.get_style_context()
            for s in ("bon", "mauvais", "indice"): ctx.remove_class(s)
            ctx.add_class(style); self.maj_boutons()

        def indice(self, *_):
            if not self.spec: return
            k = int(mem.d["indices"].get(self.cid, 0))
            if k >= 3: return
            mem.d["indices"][self.cid] = k + 1; mem.sauver()
            self.finir(self.etat_texte(), "indice")

        def methode(self, *_):
            if self.spec: self.finir("📖 Méthode :\n" + self.spec["methode"], "indice")

        def nouvelle_version(self, *_):
            if not self.cid: return
            mem.nouvelle_version(self.cid); self.charger(self.cid)
            self.retour.set_text("🔄 Nouvelle version générée : les fichiers de ce défi ont été remplacés et le flag a changé.")

        def ouvrir_dossier(self, *_):
            if self.spec: subprocess.Popen(["xdg-open", self.spec["dossier"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def ouvrir_terminal(self, *_):
            if not self.spec: return
            kit = os.path.expanduser("~/.local/kitty.app/bin/kitty")
            if not os.path.exists(kit): kit = "kitty"
            subprocess.Popen(["setsid", "-f", kit, "--directory", self.spec["dossier"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def ouvrir_navigateur(self, *_):
            if self.cid and serveur.port: subprocess.Popen(["xdg-open", serveur.url(self.cid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def aide(self, *_):
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="CTF maison")
            d.format_secondary_text("Un CTF = trouver un « flag » caché (FLAG{...}) et le taper en haut à droite.\n"
                                    "• Chaque défi crée de vrais fichiers dans ~/CTF/<défi>/ : explore-les avec ton terminal (cat, grep, find, strings, base64, tar…).\n"
                                    "• Les défis 🕸️ Web ouvrent un mini-site sur 127.0.0.1 : il n'est visible que depuis ton PC et s'éteint quand tu fermes la fenêtre.\n"
                                    "• Le flag change à chaque version : rien à chercher sur internet. 🔄 Nouvelle version en génère un autre.\n"
                                    "• Points : 10 à 40 selon le niveau, −5 par indice (jamais moins de la moitié). 3 mauvais essais débloquent la méthode.\n"
                                    "• 🧠 L'IA locale te donne un coup de pouce sans jamais connaître le flag.\n"
                                    "• Progression : ~/.local/share/atelier-code/ctf.json")
            d.run(); d.destroy()

        # ───── IA locale ─────
        def ia(self, *_):
            if self.flux: self.flux["stop"] = True; return
            if not self.spec: return
            self.flux = {"stop": False}; f = self.flux; spec = self.spec; k = int(mem.d["indices"].get(self.cid, 0))
            self.b_ia.set_label("⏹ Arrêter"); self.retour.set_text("🧠 L'IA réfléchit… (quelques secondes sur le processeur)")
            threading.Thread(target=self.ia_travail, args=(f, spec, k), daemon=True).start()

        def ia_travail(self, f, spec, k):
            if not at.ollama_pret(): GLib.idle_add(self.ia_fin, f, "", "Ollama ne répond pas. Lance-le avec :  ollama serve"); return
            try:
                t = at.discuter([{"role": "user", "content": prompt_ia(spec, k)}], at.modele_ia(), lambda x: GLib.idle_add(self.ia_morceau, f, x), lambda: f["stop"])
                GLib.idle_add(self.ia_fin, f, t, "")
            except Exception as ex:
                GLib.idle_add(self.ia_fin, f, "", str(ex))

        def ia_morceau(self, f, t):
            if self.flux is f: self.retour.set_text("🧠 " + t)
            return False

        def ia_fin(self, f, t, err):
            if self.flux is not f: return False
            self.flux = None; self.b_ia.set_label("🧠 Coup de pouce de mon IA")
            if err: self.retour.set_text("⚠️ " + err)
            elif t: self.retour.set_text("🧠 " + t.strip())
            return False

        def touche(self, _w, ev):
            if ev.keyval == Gdk.KEY_Escape: self.win.destroy(); return True
            return False

        def quitter(self, *_):
            if self.flux: self.flux["stop"] = True
            serveur.arreter(); mem.sauver(); Gtk.main_quit()

    app = App(); app.demarrer(); return app


def une_seule_fenetre():
    moi = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/CTF.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-ctf)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre(arg)
