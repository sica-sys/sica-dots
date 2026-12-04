#!/usr/bin/env python3
"""🌐 Atelier réseau : s'entraîner au TCP/IP et au pentest avec des exercices corrigés (fenêtre GTK3, 100 % sur le PC)
   Reseau.py            → ouvre l'atelier
   Reseau.py examen     → ouvre directement le mode examen (10 questions chronométrées)
Les exercices de calcul (sous-réseaux, masques, binaire, nmap) sont tirés AU HASARD et corrigés par le programme.
Les questions de cours (ports, OSI, DNS/DHCP/ARP/NAT, nmap) sont fixes, avec des mauvaises réponses mélangées à chaque fois.
Ta progression : ~/.local/share/atelier-code/reseau.json · « Expliquer avec mon IA locale » : ton Ollama, comme l'Atelier de code."""
import os, sys, re, json, time, random, ipaddress, threading, subprocess, importlib.util

ICI = os.path.dirname(os.path.abspath(__file__))
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "reseau.json")
THEMES = ["Sous-réseaux (CIDR)", "Adresses IP et masques", "Ports et protocoles", "Modèle OSI et TCP/IP",
          "DNS, DHCP, ARP, NAT", "Pentest : nmap et TCP", "🪙 Le binaire avec des pièces (débutant)"]
NB_EXAMEN = 10


# ═══════════════════════════ outils de calcul ═══════════════════════════
def masque(p):
    return str(ipaddress.IPv4Network(f"0.0.0.0/{p}").netmask)


def ip_au_hasard(rng):
    t = rng.choice(["10", "172", "192"])
    if t == "10": return f"10.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    if t == "172": return f"172.{rng.randint(16, 31)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    return f"192.168.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


def norm(s):
    return re.sub(r"\s+", "", str(s).lower()).lstrip("/")


def verifier(q, rep):
    """vrai si la réponse est bonne (espaces, majuscules et « / » devant un préfixe ignorés)"""
    r = norm(rep)
    return bool(r) and any(r == norm(a) for a in q["answers"])


def Q(theme, prompt, answers, explain, hint, type_="text", options=None, bloc=None, placeholder=""):
    q = {"theme": theme, "prompt": prompt, "type": type_, "answers": list(answers) if isinstance(answers, (list, tuple)) else [str(answers)],
         "explain": explain, "hint": hint, "placeholder": placeholder}
    if options: q["options"] = options
    if bloc: q["bloc"] = bloc
    return q


def choix(theme, prompt, bonne, mauvaises, explain, hint, rng, bloc=None):
    opts = [bonne] + [m for m in mauvaises if m != bonne][:3]
    rng.shuffle(opts)
    return Q(theme, prompt, [bonne], explain, hint, "choice", opts, bloc)


# ═══════════════════════════ 1. sous-réseaux (CIDR) ═══════════════════════════
def _etapes_reseau(ip, p, net, bcast=False):
    m = masque(p)
    if p % 8 == 0:
        return f"Le masque /{p} = {m} : les {p // 8} premiers octets sont figés, les autres valent 0 (réseau) ou 255 (broadcast)."
    k, bits = p // 8, p % 8
    bloc = 2 ** (8 - bits)
    o = int(ip.split(".")[k]); debut = o // bloc * bloc
    fin = "les octets suivants passent à 255" if bcast else "les octets suivants passent à 0"
    return (f"Masque /{p} = {m}. L'octet n°{k + 1} change par blocs de {bloc} (256 − {256 - bloc}). "
            f"{o} est dans le bloc {debut} à {debut + bloc - 1}, {fin}.")


def g_cidr(rng):
    T = THEMES[0]
    genre = rng.choice(["reseau", "broadcast", "hotes", "masque", "prefixe", "premier", "dernier", "meme", "besoin"])
    p = rng.randint(17, 29); ip = ip_au_hasard(rng)
    net = ipaddress.IPv4Network(f"{ip}/{p}", strict=False)
    if genre == "reseau":
        return Q(T, f"Quelle est l'adresse du réseau de  {ip}/{p} ?", [str(net.network_address)],
                 _etapes_reseau(ip, p, net) + f" Réponse : {net.network_address}.",
                 "Trouve l'octet qui change (celui où le masque n'est ni 0 ni 255), puis arrondis vers le bas à un multiple de la taille de bloc.",
                 placeholder="ex. 192.168.1.0")
    if genre == "broadcast":
        return Q(T, f"Quelle est l'adresse de broadcast de  {ip}/{p} ?", [str(net.broadcast_address)],
                 _etapes_reseau(ip, p, net, True) + f" Réponse : {net.broadcast_address}.",
                 "Le broadcast est la DERNIÈRE adresse du réseau : tous les bits d'hôte à 1.", placeholder="ex. 192.168.1.255")
    if genre == "hotes":
        n = 2 ** (32 - p) - 2
        return Q(T, f"Combien d'hôtes utilisables dans un réseau /{p} ?", [str(n)],
                 f"/{p} laisse {32 - p} bits pour les hôtes : 2^{32 - p} = {2 ** (32 - p)} adresses, moins 2 (adresse du réseau et broadcast) = {n}.",
                 "Formule : 2^(32 − préfixe) − 2.", placeholder="un nombre")
    if genre == "masque":
        return Q(T, f"Quel est le masque décimal du préfixe /{p} ?", [masque(p)],
                 f"/{p} = {p} bits à 1 puis {32 - p} bits à 0 → {masque(p)}.",
                 "Chaque octet plein = 255 ; l'octet partiel vaut 256 − taille du bloc.", placeholder="ex. 255.255.255.0")
    if genre == "prefixe":
        return Q(T, f"Quel préfixe CIDR correspond au masque {masque(p)} ?", [str(p), f"/{p}"],
                 f"On compte les bits à 1 du masque {masque(p)} : {p}. Donc /{p}.",
                 "255 = 8 bits à 1 ; 254 = 7 ; 252 = 6 ; 248 = 5 ; 240 = 4 ; 224 = 3 ; 192 = 2 ; 128 = 1.", placeholder="ex. 24")
    if genre == "premier":
        return Q(T, f"Quelle est la première adresse utilisable (1er hôte) de  {ip}/{p} ?", [str(net.network_address + 1)],
                 _etapes_reseau(ip, p, net) + f" Le 1er hôte est l'adresse du réseau + 1 = {net.network_address + 1}.",
                 "Premier hôte = adresse du réseau + 1.", placeholder="ex. 192.168.1.1")
    if genre == "dernier":
        return Q(T, f"Quelle est la dernière adresse utilisable (dernier hôte) de  {ip}/{p} ?", [str(net.broadcast_address - 1)],
                 _etapes_reseau(ip, p, net, True) + f" Le dernier hôte est le broadcast − 1 = {net.broadcast_address - 1}.",
                 "Dernier hôte = broadcast − 1.", placeholder="ex. 192.168.1.254")
    if genre == "meme":
        autre = ipaddress.IPv4Address(int(net.network_address) + rng.randint(1, net.num_addresses - 2))
        if rng.random() < 0.5:
            autre = ipaddress.IPv4Address(int(net.broadcast_address) + rng.randint(1, 40)); oui = False
        else:
            oui = True
        oui = autre in net
        return choix(T, f"Avec le masque /{p}, {ip} et {autre} sont-elles dans le MÊME réseau ?", "Oui" if oui else "Non", ["Non" if oui else "Oui"],
                     f"Le réseau de {ip}/{p} est {net.network_address}/{p} ({net.network_address} à {net.broadcast_address}). "
                     f"{autre} est {'dedans' if oui else 'en dehors'}.", "Calcule l'adresse du réseau et le broadcast, puis regarde si la 2e IP est entre les deux.", rng)
    besoin = rng.choice([10, 25, 50, 100, 200, 500, 1000])
    pp = max(n for n in range(8, 31) if 2 ** (32 - n) - 2 >= besoin)
    return Q(T, f"Il faut un réseau pour {besoin} machines. Quel est le plus long préfixe (plus petit réseau) qui convient ?", [str(pp), f"/{pp}"],
             f"/{pp} offre {2 ** (32 - pp) - 2} hôtes (≥ {besoin}) ; /{pp + 1} n'en offrirait que {2 ** (31 - pp) - 2}.",
             "Cherche la plus petite puissance de 2 qui dépasse le nombre de machines + 2.", placeholder="ex. 24")


# ═══════════════════════════ 2. adresses IP et masques ═══════════════════════════
def g_ip(rng):
    T = THEMES[1]
    genre = rng.choice(["type", "type", "binaire", "decimal", "classe", "masquebin"])
    if genre == "type":
        cat = rng.choice(["Privée", "Publique", "Loopback", "Lien-local (APIPA)", "Multicast"])
        if cat == "Privée": ip = ip_au_hasard(rng)
        elif cat == "Loopback": ip = f"127.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
        elif cat == "Lien-local (APIPA)": ip = f"169.254.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
        elif cat == "Multicast": ip = f"{rng.randint(224, 239)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
        else:
            while True:
                ip = f"{rng.randint(1, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
                if ipaddress.ip_address(ip).is_global: break
        ex = {"Privée": "Plages privées : 10.0.0.0/8, 172.16.0.0/12 (172.16 à 172.31) et 192.168.0.0/16.",
              "Publique": "Elle n'est dans aucune plage spéciale : c'est une adresse routable sur Internet.",
              "Loopback": "127.0.0.0/8 désigne la machine elle-même (127.0.0.1 = localhost).",
              "Lien-local (APIPA)": "169.254.0.0/16 : adresse que la machine s'attribue quand elle ne trouve pas de serveur DHCP.",
              "Multicast": "224.0.0.0 à 239.255.255.255 : adresses de groupe (multicast)."}[cat]
        return choix(T, f"De quel type est l'adresse  {ip} ?", cat,
                     [c for c in ["Privée", "Publique", "Loopback", "Lien-local (APIPA)", "Multicast"] if c != cat], ex,
                     "Regarde le 1er octet : 10, 127, 169.254, 172.16-31, 192.168, 224-239…", rng)
    if genre == "binaire":
        n = rng.randint(1, 254); b = format(n, "08b")
        return Q(T, f"Convertis {n} en binaire (8 bits).", [b],
                 f"On décompose en puissances de 2 (128, 64, 32, 16, 8, 4, 2, 1) : {n} = {' + '.join(str(2 ** (7 - i)) for i, c in enumerate(b) if c == '1')} → {b}.",
                 "Pars de 128 : si ça rentre, écris 1 et retire ; sinon écris 0.", placeholder="8 chiffres 0/1")
    if genre == "decimal":
        n = rng.randint(1, 254); b = format(n, "08b")
        return Q(T, f"Convertis {b} (binaire) en décimal.", [str(n)],
                 f"{' + '.join(str(2 ** (7 - i)) for i, c in enumerate(b) if c == '1')} = {n}.",
                 "Additionne les puissances de 2 là où il y a un 1 (128, 64, 32, 16, 8, 4, 2, 1).", placeholder="un nombre")
    if genre == "classe":
        n = rng.randint(1, 223); cl = "A" if n < 128 else "B" if n < 192 else "C"
        ip = f"{n}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
        if n == 127: ip = ip.replace("127.", "126.", 1); cl = "A"
        return choix(T, f"Dans l'ancien adressage par classes, {ip} est de la classe…", cl, [c for c in "ABC" if c != cl],
                     "Classe A : 1 à 126 (/8) · Classe B : 128 à 191 (/16) · Classe C : 192 à 223 (/24).", "Regarde le 1er octet.", rng)
    p = rng.randint(9, 30); m = masque(p)
    return Q(T, f"Écris le masque /{p} en binaire (4 octets séparés par des points).", [".".join(format(int(o), "08b") for o in m.split("."))],
             f"/{p} = {p} bits à 1 puis des 0, par groupes de 8 : {'.'.join(format(int(o), '08b') for o in m.split('.'))} (= {m}).",
             "Écris p fois 1, puis complète avec des 0 jusqu'à 32, puis coupe tous les 8 bits.", placeholder="11111111.11111111.…")


# ═══════════════════════════ 3. ports et protocoles ═══════════════════════════
PORTS = [  # port, service, transport, chiffré par défaut ?
    (20, "FTP (données)", "TCP", False), (21, "FTP (commandes)", "TCP", False), (22, "SSH", "TCP", True), (23, "Telnet", "TCP", False),
    (25, "SMTP", "TCP", False), (53, "DNS", "UDP", False), (67, "DHCP (serveur)", "UDP", False), (69, "TFTP", "UDP", False),
    (80, "HTTP", "TCP", False), (110, "POP3", "TCP", False), (123, "NTP", "UDP", False), (135, "RPC (Windows)", "TCP", False),
    (139, "NetBIOS", "TCP", False), (143, "IMAP", "TCP", False), (161, "SNMP", "UDP", False), (389, "LDAP", "TCP", False),
    (443, "HTTPS", "TCP", True), (445, "SMB", "TCP", False), (465, "SMTPS", "TCP", True), (587, "SMTP (soumission)", "TCP", False),
    (636, "LDAPS", "TCP", True), (993, "IMAPS", "TCP", True), (995, "POP3S", "TCP", True), (1433, "MS SQL Server", "TCP", False),
    (3306, "MySQL", "TCP", False), (3389, "RDP", "TCP", False), (5432, "PostgreSQL", "TCP", False), (5900, "VNC", "TCP", False),
    (6379, "Redis", "TCP", False), (8080, "HTTP alternatif (proxy/dev)", "TCP", False), (27017, "MongoDB", "TCP", False),
]


def g_ports(rng):
    T = THEMES[2]
    genre = rng.choice(["port2service", "port2service", "service2port", "transport", "chiffre"])
    port, svc, tr, chif = rng.choice(PORTS)
    if genre == "port2service":
        autres = [s for _, s, _, _ in rng.sample(PORTS, 6) if s != svc]
        return choix(T, f"Quel service écoute habituellement sur le port {port} ?", svc, autres,
                     f"Le port {port} ({tr}) est celui de {svc}.", "Pense à un 'well-known port' (0 à 1023) ou à un service de base de données.", rng)
    if genre == "service2port":
        return Q(T, f"Quel est le numéro de port par défaut de {svc} ?", [str(port)], f"{svc} utilise le port {port}/{tr.lower()}.",
                 "Souviens-toi des classiques : SSH 22, HTTP 80, HTTPS 443, DNS 53, RDP 3389…", placeholder="un numéro de port")
    if genre == "transport":
        sub = [p for p in PORTS if p[2] == "UDP"] + rng.sample([p for p in PORTS if p[2] == "TCP"], 3)
        port, svc, tr, _ = rng.choice(sub)
        return choix(T, f"{svc} (port {port}) utilise surtout quel protocole de transport ?", tr, ["TCP" if tr == "UDP" else "UDP", "ICMP", "ARP"],
                     f"{svc} fonctionne en {tr}. " + ("UDP : rapide, sans connexion (DNS, DHCP, NTP, SNMP, TFTP)." if tr == "UDP" else "TCP : connexion fiable avec poignée de main."),
                     "UDP = sans connexion (DNS, DHCP, NTP, SNMP, TFTP) ; le reste, c'est surtout TCP.", rng)
    return choix(T, f"{svc} (port {port}) est-il chiffré par défaut ?", "Oui" if chif else "Non", ["Non" if chif else "Oui"],
                 f"{svc} est {'chiffré (TLS/SSH)' if chif else 'en clair par défaut : un pirate qui écoute le réseau peut lire les échanges'}.",
                 "Les versions en « S » (HTTPS, IMAPS, LDAPS…) et SSH sont chiffrées ; Telnet, FTP, HTTP, POP3 non.", rng)


# ═══════════════════════════ 4 et 5. questions de cours ═══════════════════════════
OSI = [
    ("Quelle couche du modèle OSI gère les adresses IP et le routage ?", "3 – Réseau", ["2 – Liaison", "4 – Transport", "7 – Application"], "Couche 3 : adressage logique (IP) et routage entre réseaux."),
    ("Un switch travaille surtout à quelle couche ?", "2 – Liaison (adresses MAC)", ["3 – Réseau (adresses IP)", "1 – Physique", "4 – Transport"], "Un switch commute les trames d'après les adresses MAC : couche 2."),
    ("Un routeur travaille à quelle couche ?", "3 – Réseau", ["1 – Physique", "2 – Liaison", "5 – Session"], "Un routeur lit l'adresse IP de destination pour choisir où envoyer le paquet : couche 3."),
    ("Un hub (répéteur) travaille à quelle couche ?", "1 – Physique", ["2 – Liaison", "3 – Réseau", "4 – Transport"], "Un hub répète bêtement les signaux électriques sur tous les ports : couche 1."),
    ("Comment s'appelle l'unité de données de la couche 4 (TCP) ?", "Segment", ["Trame", "Paquet", "Bit"], "Couche 4 : segment (TCP) ou datagramme (UDP). Couche 3 : paquet. Couche 2 : trame. Couche 1 : bits."),
    ("Comment s'appelle l'unité de données de la couche 3 ?", "Paquet", ["Trame", "Segment", "Message"], "Couche 3 (IP) : paquet."),
    ("Comment s'appelle l'unité de données de la couche 2 ?", "Trame", ["Paquet", "Segment", "Bit"], "Couche 2 (Ethernet) : trame."),
    ("TCP et UDP sont à quelle couche ?", "4 – Transport", ["3 – Réseau", "5 – Session", "7 – Application"], "La couche transport gère les ports et la fiabilité (TCP) ou la rapidité (UDP)."),
    ("HTTP, DNS et SSH sont à quelle couche OSI ?", "7 – Application", ["4 – Transport", "3 – Réseau", "2 – Liaison"], "Ce sont des protocoles applicatifs : couche 7."),
    ("Combien de couches a le modèle OSI ?", "7", ["4", "5", "6"], "Physique, Liaison, Réseau, Transport, Session, Présentation, Application."),
    ("Combien de couches a le modèle TCP/IP classique ?", "4", ["7", "5", "3"], "Accès réseau, Internet, Transport, Application."),
    ("Quelle couche OSI établit, gère et ferme les sessions de dialogue ?", "5 – Session", ["3 – Réseau", "4 – Transport", "2 – Liaison"], "Session = couche 5 (ouvrir, maintenir, fermer un dialogue)."),
    ("Dans quel ordre se fait l'encapsulation à l'envoi ?", "Données → segment → paquet → trame → bits",
     ["Données → trame → paquet → segment → bits", "Bits → trame → paquet → segment → données", "Données → paquet → segment → bits → trame"], "On descend les couches : chacune ajoute son en-tête (segment, paquet, trame) avant l'envoi en bits."),
    ("Une adresse MAC fait combien de bits ?", "48", ["32", "64", "128"], "MAC = 48 bits (6 octets) ; IPv4 = 32 bits ; IPv6 = 128 bits."),
    ("Une adresse IPv4 fait combien de bits ?", "32", ["48", "64", "128"], "IPv4 = 32 bits (4 octets) ; IPv6 = 128 bits."),
    ("Une adresse IPv6 fait combien de bits ?", "128", ["32", "48", "64"], "IPv6 = 128 bits, écrite en hexadécimal."),
    ("Quelle couche OSI correspond au câble, à la fibre et aux signaux ?", "1 – Physique", ["2 – Liaison", "3 – Réseau", "6 – Présentation"], "Couche 1 : le support physique et les signaux."),
]
RESEAU = [
    ("À quoi sert le DNS ?", "Traduire un nom de domaine en adresse IP", ["Attribuer des adresses IP automatiquement", "Chiffrer les connexions web", "Retrouver une adresse MAC"], "Le DNS est l'annuaire d'Internet : nom → IP (et inversement avec PTR)."),
    ("À quoi sert le DHCP ?", "Donner automatiquement IP, masque, passerelle et DNS", ["Traduire les noms en adresses IP", "Cacher les adresses privées", "Filtrer les paquets"], "Le serveur DHCP distribue la configuration réseau aux machines qui se connectent."),
    ("Quelles sont les 4 étapes du DHCP ?", "Discover → Offer → Request → Acknowledge", ["Request → Offer → Discover → Acknowledge", "Offer → Discover → Acknowledge → Request", "Hello → Offer → Accept → Close"], "DORA : Discover (le client cherche), Offer (le serveur propose), Request (le client demande), Acknowledge (le serveur confirme)."),
    ("À quoi sert le protocole ARP ?", "Retrouver l'adresse MAC d'une machine à partir de son IP", ["Retrouver une IP à partir d'un nom", "Chiffrer les trames", "Attribuer des IP"], "ARP : « Qui a l'IP 192.168.1.10 ? » → la machine répond avec sa MAC."),
    ("À quoi sert le NAT ?", "Faire partager une IP publique à plusieurs machines privées", ["Traduire un nom en IP", "Chiffrer le trafic", "Attribuer des IP automatiquement"], "Le routeur remplace l'IP privée source par son IP publique (et garde une table pour les réponses)."),
    ("Quel enregistrement DNS donne l'adresse IPv4 d'un nom ?", "A", ["AAAA", "MX", "CNAME"], "A = IPv4 · AAAA = IPv6 · MX = serveur de mail · CNAME = alias · NS = serveur de noms · TXT = texte (SPF…)."),
    ("Quel enregistrement DNS donne l'adresse IPv6 d'un nom ?", "AAAA", ["A", "MX", "NS"], "AAAA (« quad A ») = IPv6."),
    ("Quel enregistrement DNS désigne le serveur de messagerie d'un domaine ?", "MX", ["A", "NS", "PTR"], "MX = Mail eXchanger."),
    ("Quel enregistrement DNS fait correspondre un nom à un autre nom (alias) ?", "CNAME", ["A", "MX", "PTR"], "CNAME = nom canonique : un alias vers un autre nom."),
    ("Quelle commande Linux interroge un serveur DNS en détail ?", "dig", ["ping", "traceroute", "ss"], "dig (ou nslookup) affiche la réponse DNS complète."),
    ("Quelle commande Linux affiche la table ARP (voisins) ?", "ip neigh (ou arp -a)", ["ip route", "ss -tulpn", "dig"], "ip neigh montre les voisins connus : IP ↔ MAC."),
    ("Quelle est la passerelle par défaut ?", "Le routeur vers lequel partent les paquets destinés à un autre réseau", ["Le serveur DNS du réseau", "Le serveur DHCP", "L'adresse de broadcast"], "Si la destination n'est pas dans le réseau local, la machine envoie le paquet à la passerelle."),
    ("Que fait une attaque d'ARP spoofing ?", "Associe la MAC de l'attaquant à l'IP d'une autre machine", ["Remplit un serveur de requêtes", "Devine un mot de passe", "Vole un cookie de session"], "L'attaquant envoie de fausses réponses ARP pour se placer au milieu (homme du milieu)."),
    ("Que fait un empoisonnement de cache DNS ?", "Renvoie une fausse IP pour un nom de domaine", ["Coupe la connexion Wi-Fi", "Chiffre les disques", "Change l'adresse MAC"], "La victime croit aller sur le bon site mais arrive sur celui de l'attaquant."),
    ("L'adresse de broadcast sert à…", "Envoyer un message à toutes les machines du réseau", ["Désigner le routeur", "Identifier le réseau", "Chiffrer un message"], "Broadcast = dernière adresse du réseau : tout le monde reçoit."),
    ("Quelle commande teste si une machine répond (ICMP) ?", "ping", ["dig", "nmap -sV", "ssh"], "ping envoie des requêtes ICMP echo."),
]
NMAP = [
    ("-sS", "scan SYN (discret, par défaut avec les droits root)"), ("-sV", "détecter la version des services"), ("-p-", "scanner les 65535 ports"),
    ("-sU", "scanner les ports UDP"), ("-O", "deviner le système d'exploitation"), ("-Pn", "ne pas faire de ping avant (hôte qui bloque ICMP)"),
    ("-A", "scan agressif (OS, versions, scripts, traceroute)"), ("-oN fichier", "enregistrer le résultat dans un fichier texte"),
]


def banque(theme, liste):
    def g(rng):
        pr, bonne, mauv, ex = rng.choice(liste)
        return choix(theme, pr, bonne, mauv, ex, "Élimine d'abord les réponses qui ne parlent pas du bon sujet.", rng)
    return g


g_osi = banque(THEMES[3], OSI)
g_reseau = banque(THEMES[4], RESEAU)


# ═══════════════════════════ 6. pentest : nmap et TCP ═══════════════════════════
NMAP_SVC = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 80: "http", 110: "pop3", 135: "msrpc", 139: "netbios-ssn", 143: "imap", 389: "ldap",
            443: "https", 445: "microsoft-ds", 465: "smtps", 587: "submission", 636: "ldapssl", 993: "imaps", 995: "pop3s", 1433: "ms-sql-s",
            3306: "mysql", 3389: "ms-wbt-server", 5432: "postgresql", 5900: "vnc", 6379: "redis", 8080: "http-proxy", 27017: "mongod"}
def g_nmap(rng):
    T = THEMES[5]
    genre = rng.choice(["lire", "lire", "option", "role", "poignee", "reponse"])
    if genre == "lire":
        ports = sorted(rng.sample([x for x in PORTS if x[0] in NMAP_SVC], rng.randint(4, 6)), key=lambda x: x[0])
        etats = ["open"] * len(ports)
        for i in rng.sample(range(len(ports)), rng.randint(1, 2)): etats[i] = rng.choice(["closed", "filtered"])
        ip = f"10.10.{rng.randint(0, 255)}.{rng.randint(2, 254)}"
        lignes = [f"{str(p) + '/tcp':<9} {e:<9} {NMAP_SVC[p]}" for (p, s, t, _), e in zip(ports, etats)]
        bloc = f"Nmap scan report for {ip}\nPORT      STATE     SERVICE\n" + "\n".join(lignes)
        sous = rng.choice(["combien", "port", "filtre"])
        ouverts = [(p, s) for (p, s, _, _), e in zip(ports, etats) if e == "open"]
        if sous == "combien":
            return Q(T, "Combien de ports sont OUVERTS (state = open) ?", [str(len(ouverts))],
                     f"Les lignes « open » : {', '.join(str(p) for p, _ in ouverts)} → {len(ouverts)}. « closed » = fermé (la machine répond RST), « filtered » = un pare-feu bloque.",
                     "Compte seulement les lignes dont l'état est exactement « open ».", bloc=bloc, placeholder="un nombre")
        if sous == "port":
            p, s = rng.choice(ouverts)
            return Q(T, f"Sur quel port ouvert tourne le service « {NMAP_SVC[p]} » ?", [str(p)],
                     f"La ligne « {p}/tcp open {NMAP_SVC[p]} » donne le port {p}.", "Cherche le nom du service dans la colonne SERVICE.", bloc=bloc, placeholder="un numéro de port")
        fil = [p for (p, _, _, _), e in zip(ports, etats) if e != "open"]
        return Q(T, f"Quel port N'est PAS ouvert ({'/'.join(sorted(set(e for e in etats if e != 'open')))}) ?" if len(fil) == 1 else "Combien de ports ne sont PAS ouverts (closed ou filtered) ?",
                 [str(fil[0])] if len(fil) == 1 else [str(len(fil))],
                 f"Ports non ouverts : {', '.join(str(p) for p in fil)}. « closed » : la machine répond RST ; « filtered » : un pare-feu laisse sans réponse.",
                 "Repère les lignes dont l'état est closed ou filtered.", bloc=bloc, placeholder="un nombre ou un port")
    if genre == "option":
        o, d = rng.choice(NMAP)
        return choix(T, f"Que fait l'option nmap  {o}  ?", d, [x[1] for x in NMAP if x[0] != o][:3] or [], f"{o} : {d}.", "Retiens les plus utiles : -sS, -sV, -p-, -sU, -O, -Pn, -A.", rng)
    if genre == "role":
        o, d = rng.choice(NMAP)
        return choix(T, f"Quelle option nmap permet de : {d} ?", o, [x[0] for x in NMAP if x[0] != o], f"{o} : {d}.", "Retiens les plus utiles : -sS, -sV, -p-, -sU, -O, -Pn, -A.", rng)
    if genre == "poignee":
        return choix(T, "Dans quel ordre se fait la poignée de main TCP (3-way handshake) ?", "SYN → SYN/ACK → ACK",
                     ["SYN → ACK → SYN/ACK", "ACK → SYN → SYN/ACK", "SYN/ACK → SYN → ACK"], "Le client envoie SYN, le serveur répond SYN/ACK, le client confirme avec ACK. Un scan SYN s'arrête après le SYN/ACK.",
                     "Le client ouvre (SYN), le serveur accepte (SYN/ACK), le client confirme (ACK).", rng)
    rep, etat, ex = rng.choice([("SYN/ACK", "ouvert", "Un SYN/ACK montre qu'un service écoute : le port est ouvert."),
                                ("RST", "fermé", "Un RST dit « personne n'écoute ici » : le port est fermé."),
                                ("aucune réponse", "filtré", "Le silence (ou un message ICMP « interdit ») indique qu'un pare-feu filtre.")])
    return choix(T, f"Lors d'un scan SYN, une machine répond « {rep} ». Le port est considéré comme…", etat, [x for x in ["ouvert", "fermé", "filtré"] if x != etat] + ["chiffré"],
                 ex, "SYN/ACK = ça écoute ; RST = personne ; rien = pare-feu.", rng)


# ═══════════════════════════ 7. le binaire avec des pièces (débutant) ═══════════════════════════
PIECES = "128 · 64 · 32 · 16 · 8 · 4 · 2 · 1"


def _pieces_prises(b):
    return [2 ** (7 - i) for i, c in enumerate(b) if c == "1"]


def g_binaire(rng):
    T = THEMES[6]
    genre = rng.choice(["lire", "lire", "ecrire", "ecrire", "piece", "limite"])
    # niveau : petits nombres d'abord (peu de pièces), puis plus grands
    n = rng.choice([rng.randint(1, 15), rng.randint(1, 63), rng.randint(1, 255)])
    b = format(n, "08b"); pr = _pieces_prises(b)
    somme = " + ".join(str(p) for p in pr)
    if genre == "lire":
        return Q(T, f"Imagine 8 pièces, de la plus grosse à la plus petite : {PIECES}.\nUn 1 = « je prends la pièce », un 0 = « je la laisse ».\nQuelle somme représente  {b[:4]} {b[4:]}  ?",
                 [str(n)], f"Les 1 sont sous les pièces {', '.join(str(p) for p in pr)}. On les additionne : {somme} = {n}. Les 0 ne comptent pas.",
                 "Repère où sont les 1, note la valeur de chaque pièce au-dessus, et additionne.", placeholder="un nombre")
    if genre == "ecrire":
        reste = n; etapes = []
        for p in (128, 64, 32, 16, 8, 4, 2, 1):
            if p <= reste: etapes.append(f"{p} rentre (il reste {reste - p}) → 1"); reste -= p
            else: etapes.append(f"{p} ne rentre pas → 0")
        return Q(T, f"Pièces : {PIECES}.\nÉcris {n} en binaire sur 8 chiffres (un 1 sous chaque pièce prise, un 0 sinon).",
                 [b, b.lstrip("0")], "On parcourt les pièces de la plus grosse à la plus petite :\n" + "\n".join(etapes) + f"\nRésultat : {b} (vérif : {somme} = {n}).",
                 "Commence par 128 : s'il rentre dans ton nombre, écris 1 et retire-le ; sinon écris 0. Puis passe à 64, etc.", placeholder="8 chiffres 0/1")
    if genre == "piece":
        k = rng.randint(1, 8); v = 2 ** (k - 1)
        return Q(T, f"Les pièces sont {PIECES} (de gauche à droite).\nQuelle est la valeur de la pièce n°{k} en partant de la DROITE ?",
                 [str(v)], f"En partant de la droite : 1, 2, 4, 8, 16, 32, 64, 128 : chaque pièce vaut le double de celle de droite. La n°{k} vaut {v}.",
                 "La 1re (tout à droite) vaut 1 ; chaque pièce vaut 2 fois sa voisine de droite.", placeholder="un nombre")
    qs = [("Sur 8 bits, avec toutes les pièces prises (11111111), quel nombre obtient-on ?", "255", "128+64+32+16+8+4+2+1 = 255 : c'est le maximum sur un octet (donc les IP vont jusqu'à 255)."),
          ("Combien de valeurs différentes peut-on écrire avec 8 bits (de 00000000 à 11111111) ?", "256", "De 0 à 255 : 256 valeurs (2 puissance 8). C'est pour ça qu'un réseau /24 a 256 adresses."),
          ("Un octet, c'est combien de bits ?", "8", "1 octet = 8 bits : une IPv4 a 4 octets, donc 32 bits."),
          ("Combien de bits y a-t-il dans une adresse IPv4 (4 octets) ?", "32", "4 octets × 8 bits = 32 bits (d'où les masques /8, /16, /24…).")]
    q, a, ex = rng.choice(qs)
    return Q(T, q, [a], ex, "Pense aux 8 pièces d'un octet.", placeholder="un nombre")


GENERATEURS = {THEMES[0]: g_cidr, THEMES[1]: g_ip, THEMES[2]: g_ports, THEMES[3]: g_osi, THEMES[4]: g_reseau, THEMES[5]: g_nmap, THEMES[6]: g_binaire}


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
    t = f"Question de réseau : {q['prompt']}\n"
    if q.get("bloc"): t += f"Sortie :\n{q['bloc']}\n"
    t += f"Bonne réponse : {q['answers'][0]}\n"
    if reponse_donnee: t += f"Mon essai : {reponse_donnee}\n"
    return t + "Explique-moi pas à pas, simplement et en français, comment arriver à cette réponse, avec un petit exemple. Maximum 8 lignes."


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
    GLib.set_prgname("atelier-reseau")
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
            self.win = Gtk.Window(title="Atelier réseau"); self.win.set_default_size(1040, 740)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Atelier réseau Sica")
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
            self.qbloc = self.cls(Gtk.Label(label=""), "qbloc"); self.qbloc.set_xalign(0); self.qbloc.set_selectable(True); carte.pack_start(self.qbloc, False, False, 0)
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
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Atelier réseau")
            d.format_secondary_text("Choisis un thème à gauche : une question apparaît. Réponds (clic sur un choix, ou saisie + Entrée).\n"
                                    "• Au 1er échec : un indice. Au 2e : la réponse expliquée pas à pas. 💡 / 👁 pour les demander toi-même.\n"
                                    "• Les calculs (sous-réseaux, masques, binaire, nmap) sont tirés au hasard : tu peux en faire à l'infini.\n"
                                    "• 🎯 Mode examen : 10 questions mélangées, chronométrées, avec la liste de ce qu'il faut revoir.\n"
                                    "• 🧠 Expliquer avec mon IA locale : ton Ollama détaille la réponse (rien ne quitte ton PC).\n"
                                    "• Progression : ~/.local/share/atelier-code/reseau.json")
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
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Reseau.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-reseau)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre(arg)
