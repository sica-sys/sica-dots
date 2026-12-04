#!/usr/bin/env python3
"""🔐 Atelier crypto / encodage : base64, hexadécimal, César, XOR, hachage, mots de passe (fenêtre GTK3, 100 % sur le PC)
   Crypto.py            → ouvre l'atelier
   Crypto.py examen     → ouvre directement le mode examen (10 questions chronométrées)
Les exercices (messages à décoder, décalages, XOR, empreintes) sont tirés AU HASARD et corrigés par le programme, qui recalcule tout.
Tu apprends surtout la différence entre ENCODER (se défait sans clé), CHIFFRER (il faut une clé) et HACHER (à sens unique).
Ta progression : ~/.local/share/atelier-code/crypto.json · « Expliquer avec mon IA locale » : ton Ollama, comme l'Atelier de code."""
import os, sys, re, json, time, random, base64, binascii, hashlib, threading, subprocess, importlib.util
from urllib.parse import quote

ICI = os.path.dirname(os.path.abspath(__file__))
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "crypto.json")
THEMES = ["Encodages (base64, hex, binaire)", "César et Vigenère", "XOR et binaire", "Hachage et mots de passe", "Encoder, chiffrer, hacher (cours)"]
NB_EXAMEN = 10
MOTS = ["linux", "bonjour", "pirate", "reseau", "secret", "hyprland", "cyber", "kali", "sica", "pentest", "serveur", "matrix", "clavier", "ecureuil", "noyau", "terminal"]
MOTS_COURTS = ["root", "kali", "ssh", "tcp", "flag", "nmap", "sudo", "ping"]


def norm(s):
    return re.sub(r"\s+", "", str(s).lower()).lstrip("/")


def verifier(q, rep):
    r = norm(rep)
    return bool(r) and any(r == norm(a) for a in q["answers"])


def Q(theme, prompt, answers, explain, hint, type_="text", options=None, bloc=None, placeholder="", meta=None):
    q = {"theme": theme, "prompt": prompt, "type": type_, "answers": list(answers) if isinstance(answers, (list, tuple)) else [str(answers)],
         "explain": explain, "hint": hint, "placeholder": placeholder}
    if options: q["options"] = options
    if bloc: q["bloc"] = bloc
    if meta: q["meta"] = meta
    return q


def choix(theme, prompt, bonne, mauvaises, explain, hint, rng, bloc=None, meta=None):
    opts = [bonne] + [m for m in dict.fromkeys(mauvaises) if m != bonne][:3]
    rng.shuffle(opts)
    return Q(theme, prompt, [bonne], explain, hint, "choice", opts, bloc, meta=meta)


def banque(theme, liste):
    def g(rng):
        pr, bonne, mauv, ex = rng.choice(liste)
        return choix(theme, pr, bonne, mauv, ex, "Élimine d'abord les réponses qui ne parlent pas du bon sujet.", rng)
    return g


def cle(q):
    return q["prompt"] + "|" + q.get("bloc", "")


# ═══════════════════════════ outils de calcul ═══════════════════════════
def b64(s): return base64.b64encode(s.encode()).decode()
def hexa(s): return s.encode().hex()
def binaire(s): return " ".join(f"{b:08b}" for b in s.encode())


def cesar(texte, k):
    out = ""
    for c in texte:
        if "a" <= c <= "z": out += chr((ord(c) - 97 + k) % 26 + 97)
        elif "A" <= c <= "Z": out += chr((ord(c) - 65 + k) % 26 + 65)
        else: out += c
    return out


def atbash(texte):
    return "".join(chr(219 - ord(c)) if "a" <= c <= "z" else c for c in texte)


def vigenere(texte, cle_, sens=1):
    out, i = "", 0
    for c in texte:
        if "a" <= c <= "z":
            out += chr((ord(c) - 97 + sens * (ord(cle_[i % len(cle_)]) - 97)) % 26 + 97); i += 1
        else: out += c
    return out


def mot_b64_lisible(rng):
    for _ in range(50):
        m = rng.choice(MOTS)
        if re.search(r"[A-Z]", b64(m)): return m
    return "linux"


# ═══════════════════════════ 1. encodages ═══════════════════════════
def g_enc(rng):
    T = THEMES[0]; k = rng.choice(["b64d", "b64d", "b64e", "hexd", "hexe", "bin", "ident", "url", "ascii"])
    if k == "b64d":
        m = mot_b64_lisible(rng)
        return Q(T, "Décode ce base64 : quel est le texte ?", [m], f"base64 transforme 3 octets en 4 caractères. « {b64(m)} » se décode en « {m} » (commande : echo '{b64(m)}' | base64 -d).",
                 "Sous Linux : echo 'texte' | base64 -d", bloc=b64(m), placeholder="le mot caché", meta={"m": m})
    if k == "b64e":
        m = rng.choice(MOTS); bonne = b64(m); i = rng.randrange(len(m)); alt = m[:i] + ("z" if m[i] != "z" else "a") + m[i + 1:]
        return choix(T, f"Quel est le base64 de « {m} » ?", bonne, [b64(alt), b64(m[::-1]), hexa(m)],
                     f"echo -n '{m}' | base64 donne {bonne}. Attention à -n : sans lui, le retour à la ligne est encodé aussi.", "Sous Linux : echo -n 'texte' | base64", rng, meta={"m": m})
    if k == "hexd":
        m = rng.choice(MOTS)
        return Q(T, "Décode cet hexadécimal (chaque paire = un caractère ASCII) :", [m], f"{hexa(m)} → {' '.join(hexa(m)[i:i + 2] for i in range(0, len(hexa(m)), 2))} → « {m} ». Commande : echo '{hexa(m)}' | xxd -r -p",
                 "6c = l, 69 = i, 6e = n… : les lettres minuscules vont de 61 (a) à 7a (z).", bloc=hexa(m), placeholder="le mot caché", meta={"m": m})
    if k == "hexe":
        c = rng.choice("abcdefghijklmnopqrstuvwxyz")
        return Q(T, f"Quel est le code hexadécimal ASCII de la lettre « {c} » ?", [f"{ord(c):02x}"], f"« a » vaut 0x61 ; « {c} » est la {ord(c) - 96}e lettre, donc 0x61 + {ord(c) - 97} = 0x{ord(c):02x}.",
                 "a = 61, b = 62, c = 63… en hexadécimal (61 + rang de la lettre).", placeholder="2 caractères hexa", meta={"c": c})
    if k == "bin":
        n = rng.randint(3, 255)
        if rng.random() < 0.5:
            return Q(T, "Convertis ce nombre binaire en décimal :", [str(n)], f"On additionne les puissances de 2 des bits à 1 : {n} = {n:b} en binaire.", "Poids des bits : 128, 64, 32, 16, 8, 4, 2, 1.", bloc=f"{n:08b}", placeholder="un nombre", meta={"n": n})
        return Q(T, f"Écris {n} en binaire sur 8 bits :", [f"{n:08b}"], f"{n} = {n:08b} : on place un 1 sous chaque poids (128, 64, 32…) utilisé.", "Soustrais 128, 64, 32… quand ça rentre.", placeholder="8 chiffres 0 ou 1", meta={"n": n})
    if k == "ascii":
        n = rng.randint(65, 90)
        return Q(T, f"Quelle lettre a le code ASCII décimal {n} ?", [chr(n)], f"65 = A, 66 = B… donc {n} = {chr(n)} (les majuscules vont de 65 à 90 ; les minuscules ajoutent 32).", "65 est la lettre A.", placeholder="une lettre", meta={"n": n})
    if k == "url":
        m = rng.choice(["mot de passe", "a&b=c", "cafe noir", "x/y/z", "50% off", "hello world"])
        return choix(T, "Quel est cet texte une fois encodé pour une URL (pourcentage) ?", quote(m, safe=""), [quote(m, safe="").replace("%", "%%"), m.replace(" ", "+").replace("&", "%26"), hexa(m)],
                     f"L'encodage URL remplace les caractères spéciaux par % + code hexadécimal (espace = %20, & = %26, / = %2F). Résultat : {quote(m, safe='')}.", "Espace = %20, & = %26, / = %2F, % = %25.", rng, bloc=m, meta={"m": m}) if len({quote(m, safe=""), quote(m, safe="").replace("%", "%%"), m.replace(" ", "+").replace("&", "%26"), hexa(m)}) == 4 else g_enc(rng)
    m = mot_b64_lisible(rng); choixe = rng.choice(["Base64", "Hexadécimal", "Binaire (ASCII)", "Encodage URL (%)"])
    s = {"Base64": b64(m), "Hexadécimal": hexa(m), "Binaire (ASCII)": binaire(m), "Encodage URL (%)": "".join(f"%{b:02x}" for b in m.encode())}[choixe]
    return choix(T, "Cette chaîne se décode en un mot lisible. Quel est son encodage ?", choixe, [x for x in ["Base64", "Hexadécimal", "Binaire (ASCII)", "Encodage URL (%)"] if x != choixe],
                 {"Base64": "Majuscules, minuscules, chiffres, souvent un = à la fin : c'est du base64.", "Hexadécimal": "Seulement 0-9 et a-f, par paires : de l'hexadécimal.",
                  "Binaire (ASCII)": "Des groupes de 8 chiffres 0/1 : du binaire (un octet par lettre).", "Encodage URL (%)": "Des % suivis de deux chiffres hexa : encodage URL."}[choixe],
                 "Regarde les caractères utilisés : % ? 0 et 1 ? seulement 0-9 a-f ? un = à la fin ?", rng, bloc=s, meta={"s": s, "enc": choixe})


# ═══════════════════════════ 2. César et Vigenère ═══════════════════════════
def g_cesar(rng):
    T = THEMES[1]; k = rng.choice(["decale", "decale", "trouve", "rot13", "atbash", "vig", "enc"])
    m = rng.choice(MOTS)
    if k == "decale":
        s = rng.randint(1, 25)
        return Q(T, f"Message chiffré avec un chiffre de César de décalage {s}. Quel est le texte clair ?", [m], f"Pour déchiffrer on RECULE de {s} lettres : « {cesar(m, s)} » → « {m} ».", f"Recule de {s} lettres dans l'alphabet (a est après z).",
                 bloc=cesar(m, s), placeholder="le mot caché", meta={"m": m, "s": s})
    if k == "enc":
        s = rng.randint(1, 25)
        return Q(T, f"Chiffre « {m} » avec un César de décalage {s} :", [cesar(m, s)], f"On AVANCE de {s} lettres : {m} → {cesar(m, s)} (après z on reprend à a).", f"Avance de {s} lettres dans l'alphabet.", placeholder="le mot chiffré", meta={"m": m, "s": s})
    if k == "trouve":
        s = rng.randint(1, 25)
        return Q(T, "Quel est le décalage du César qui transforme le premier mot en le second ?", [str(s)], f"{m[0]} → {cesar(m, s)[0]} : il y a {s} lettres d'écart (modulo 26).", "Compte de combien de lettres tu avances de la 1re lettre à la 1re lettre chiffrée.",
                 bloc=f"{m}  →  {cesar(m, s)}", placeholder="un nombre de 1 à 25", meta={"m": m, "s": s})
    if k == "rot13":
        return Q(T, "Ce texte est en ROT13 (César de 13). Quel est le texte clair ?", [m], "ROT13 est son propre inverse : l'appliquer deux fois redonne le texte (13 + 13 = 26). Commande : echo '…' | tr 'A-Za-z' 'N-ZA-Mn-za-m'",
                 "Avance (ou recule) de 13 lettres : a ↔ n, b ↔ o…", bloc=cesar(m, 13), placeholder="le mot caché", meta={"m": m})
    if k == "atbash":
        return Q(T, "Ce texte est chiffré avec Atbash (a ↔ z, b ↔ y, c ↔ x…). Quel est le texte clair ?", [m], f"Atbash inverse l'alphabet : « {atbash(m)} » → « {m} ». C'est aussi son propre inverse.", "a devient z, b devient y, c devient x…", bloc=atbash(m), placeholder="le mot caché", meta={"m": m})
    cl = rng.choice(["abc", "cle", "sica", "xyz", "key"]); m = rng.choice([x for x in MOTS if len(x) >= 5])
    if rng.random() < 0.5:
        return Q(T, f"Texte chiffré avec Vigenère, clé « {cl} ». Quel est le texte clair ?", [m], f"Chaque lettre est décalée selon la lettre de la clé répétée ({cl} = " + ", ".join(str(ord(c) - 97) for c in cl) + f"). Pour déchiffrer on recule : {vigenere(m, cl)} → {m}.",
                 "Clé : a = 0, b = 1, c = 2… ; on recule chaque lettre du décalage de la lettre de clé correspondante.", bloc=vigenere(m, cl), placeholder="le mot caché", meta={"m": m, "k": cl})
    return Q(T, f"Chiffre « {m} » avec Vigenère, clé « {cl} » :", [vigenere(m, cl)], f"Lettre par lettre : on avance de a=0, b=1, c=2… selon la clé répétée ({cl}). Résultat : {vigenere(m, cl)}.", "Clé : a = 0, b = 1, c = 2… ; la clé se répète sur tout le mot.", placeholder="le mot chiffré", meta={"m": m, "k": cl})


# ═══════════════════════════ 3. XOR et binaire ═══════════════════════════
XORB = [
    ("Que vaut A XOR A (la même valeur deux fois) ?", "0", ["A", "1", "2A"], "x XOR x = 0 : les bits identiques s'annulent."),
    ("Que vaut A XOR 0 ?", "A", ["0", "1", "255"], "XOR avec 0 ne change rien : les bits restent les mêmes."),
    ("Comment retrouve-t-on le message après un chiffrement XOR avec une clé ?", "On refait le même XOR avec la même clé", ["On inverse tous les bits", "On ajoute la clé", "C'est impossible"], "(M XOR K) XOR K = M : XOR est son propre inverse. C'est pour ça qu'il est utilisé partout (et facile à casser si la clé est courte)."),
    ("Pourquoi un XOR avec une clé d'UN octet est-il trivial à casser ?", "Il n'y a que 256 clés possibles : on les essaie toutes", ["Parce que XOR est lent", "Parce que la clé est publique", "Parce qu'on ne peut pas lire l'hexadécimal"], "Avec 256 clés, une force brute est instantanée. Le « one-time pad » (clé aussi longue que le message, jamais réutilisée) est le seul XOR incassable."),
    ("Un « one-time pad » est incassable à condition que la clé soit…", "Vraiment aléatoire, aussi longue que le message et utilisée une seule fois", ["Courte et facile à retenir", "Réutilisée pour chaque message", "Écrite dans le message"], "Réutiliser la clé (« two-time pad ») permet de retrouver les messages."),
]


def g_xor(rng):
    T = THEMES[2]; k = rng.choice(["hexxor", "hexxor", "binxor", "dechiffre", "dechiffre", "bank"])
    if k == "bank": return banque(T, XORB)(rng)
    if k == "hexxor":
        a, b = rng.randint(1, 255), rng.randint(1, 255)
        return Q(T, "Calcule ce XOR (réponse en hexadécimal, 2 caractères) :", [f"{a ^ b:02x}"], f"En binaire : {a:08b} XOR {b:08b} = {a ^ b:08b} = 0x{a ^ b:02x}. XOR donne 1 quand les deux bits sont DIFFÉRENTS.",
                 "Passe en binaire, bit par bit : 0/0 → 0, 1/1 → 0, 0/1 → 1.", bloc=f"0x{a:02X} XOR 0x{b:02X}", placeholder="ex : 3f", meta={"a": a, "b": b})
    if k == "binxor":
        a, b = rng.randint(1, 255), rng.randint(1, 255)
        return Q(T, "Calcule ce XOR bit par bit (réponse sur 8 bits) :", [f"{a ^ b:08b}"], f"Bits différents → 1, identiques → 0 : {a:08b} XOR {b:08b} = {a ^ b:08b}.", "0/0 → 0 · 1/1 → 0 · 0/1 et 1/0 → 1", bloc=f"{a:08b}\n{b:08b}", placeholder="8 chiffres 0 ou 1", meta={"a": a, "b": b})
    m = rng.choice(MOTS_COURTS); kb = rng.randint(1, 255); c = bytes(x ^ kb for x in m.encode()).hex()
    return Q(T, f"Ce texte a été chiffré par XOR avec la clé 0x{kb:02x} (un octet). Quel est le texte clair ?", [m], f"On refait le XOR de chaque octet avec 0x{kb:02x} : {c} → « {m} » (XOR est son propre inverse).",
             "Pour chaque octet : octet XOR clé donne la lettre ASCII (a = 0x61…).", bloc=c, placeholder="le mot caché", meta={"m": m, "k": kb, "c": c})


# ═══════════════════════════ 4. hachage et mots de passe ═══════════════════════════
ALGOS = [("md5", "MD5 (32 caractères)"), ("sha1", "SHA-1 (40 caractères)"), ("sha256", "SHA-256 (64 caractères)"), ("sha512", "SHA-512 (128 caractères)")]
PREFIXES = {"$1$": "MD5-crypt (ancien, faible)", "$5$": "SHA-256 crypt", "$6$": "SHA-512 crypt (classique sous Linux)", "$2b$": "bcrypt", "$y$": "yescrypt (Debian / Ubuntu récents)"}
HASH = [
    ("Un hachage est…", "À sens unique : on ne peut pas retrouver le texte à partir de l'empreinte", ["Réversible avec la clé", "Toujours de longueur variable", "Un simple encodage"], "Un hash (empreinte) se calcule dans un seul sens ; on retrouve un mot de passe en essayant des candidats (dictionnaire, force brute)."),
    ("Que se passe-t-il si on change UNE lettre du texte avant le hachage ?", "L'empreinte change complètement", ["L'empreinte change d'un seul caractère", "L'empreinte reste identique", "Le calcul échoue"], "C'est l'effet d'avalanche : un petit changement donne une empreinte totalement différente."),
    ("À quoi sert un « sel » (salt) dans le stockage des mots de passe ?", "Deux mots de passe identiques n'ont pas la même empreinte, ce qui rend les tables pré-calculées inutiles", ["À chiffrer le disque", "À raccourcir l'empreinte", "À cacher le nom d'utilisateur"], "Un sel aléatoire unique par utilisateur est ajouté avant le hachage."),
    ("Pourquoi MD5 et SHA-1 sont-ils déconseillés pour des mots de passe ?", "Trop rapides à calculer (on teste des milliards d'essais par seconde) et des collisions connues", ["Ils sont trop lents", "Ils chiffrent le mot de passe", "Ils n'existent plus"], "Pour les mots de passe on veut un algorithme exprès LENT : bcrypt, scrypt, argon2, yescrypt."),
    ("Quelle commande Linux calcule le SHA-256 d'un fichier ?", "sha256sum fichier", ["base64 fichier", "xxd -r fichier", "tr a-z n-za-m fichier"], "sha256sum fichier ; pour vérifier un téléchargement : sha256sum -c SHA256SUMS."),
    ("À quoi sert de comparer le sha256 d'un fichier téléchargé avec celui du site ?", "Vérifier que le fichier n'a pas été corrompu ni modifié", ["Le déchiffrer", "Le décompresser", "Le rendre plus rapide"], "Si une seule différence existe dans le fichier, l'empreinte est totalement différente."),
    ("Qu'est-ce qu'une collision de hachage ?", "Deux textes différents qui donnent la même empreinte", ["Un mot de passe oublié", "Un fichier trop gros", "Une clé volée"], "Les collisions sont inévitables en théorie, mais ne doivent pas être faciles à trouver (MD5 et SHA-1 ont perdu cette propriété)."),
    ("Où Linux stocke-t-il les empreintes des mots de passe ?", "/etc/shadow (lisible seulement par root)", ["/etc/passwd (lisible par tous)", "/var/log/auth.log", "~/.bashrc"], "/etc/passwd est lisible par tous et ne contient plus les empreintes ; /etc/shadow, réservé à root, les contient."),
    ("Qu'est-ce que « hashcat » ou « john » ?", "Des outils qui testent des mots de passe candidats contre des empreintes", ["Des antivirus", "Des pare-feu", "Des navigateurs"], "Ils calculent l'empreinte de chaque candidat d'un dictionnaire et la comparent. Un sel et un algorithme lent les ralentissent énormément."),
]


def g_hash(rng):
    T = THEMES[3]; k = rng.choice(["ident", "ident", "prefixe", "bank", "bank"])
    if k == "bank": return banque(T, HASH)(rng)
    if k == "prefixe":
        p = rng.choice(list(PREFIXES)); alpha = "./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        sel = "".join(rng.choice(alpha) for _ in range(8)); h = "".join(rng.choice(alpha) for _ in range(40))
        ligne = f"root:{p}12${sel}${h}:19800:0:99999:7:::" if p == "$2b$" else f"root:{p}{sel}${h}:19800:0:99999:7:::"
        return choix(T, "Dans cette ligne de /etc/shadow, que montre le préfixe du hash (entre les premiers « : » et le suivant) ?", PREFIXES[p], [v for x, v in PREFIXES.items() if x != p],
                     f"Le préfixe {p} indique l'algorithme : " + ", ".join(f"{a} = {b}" for a, b in PREFIXES.items()) + ".", "$1$ MD5 · $5$ SHA-256 · $6$ SHA-512 · $2b$ bcrypt · $y$ yescrypt", rng, ligne, meta={"p": p})
    alg, nom = rng.choice(ALGOS); m = rng.choice(MOTS); h = hashlib.new(alg, m.encode()).hexdigest()
    return choix(T, "Quel algorithme a produit cette empreinte ? (devine grâce à la longueur)", nom, [n for a, n in ALGOS if a != alg],
                 f"{len(h)} caractères hexadécimaux : c'est {nom.split(' (')[0]}. MD5 = 32, SHA-1 = 40, SHA-256 = 64, SHA-512 = 128.", "Compte les caractères : 32, 40, 64 ou 128.", rng, h, meta={"alg": alg, "m": m, "h": h})


# ═══════════════════════════ 5. encoder, chiffrer, hacher (cours) ═══════════════════════════
COURS = [
    ("Le base64 est…", "Un encodage : il se défait sans aucune clé", ["Un chiffrement fort", "Un hachage", "Une signature"], "Base64 ne protège rien : il sert à transporter des octets en texte (mails, JWT, pièces jointes)."),
    ("Un mot de passe « chiffré » en base64 est-il protégé ?", "Non : n'importe qui le décode en une seconde", ["Oui, c'est de la cryptographie", "Oui, avec le sel", "Seulement en HTTPS"], "Encoder n'est pas chiffrer. Ne mets jamais un secret en simple base64."),
    ("Quelle est la différence entre chiffrer et hacher ?", "Chiffrer se défait avec la clé ; hacher ne se défait pas", ["Aucune", "Hacher se défait avec la clé", "Chiffrer produit toujours 32 caractères"], "Chiffrement = réversible avec la bonne clé. Hachage = à sens unique."),
    ("AES est…", "Un chiffrement symétrique (même clé pour chiffrer et déchiffrer)", ["Un hachage", "Un chiffrement asymétrique", "Un encodage"], "AES (128 ou 256 bits) est la référence du chiffrement symétrique."),
    ("RSA est…", "Un chiffrement asymétrique (clé publique + clé privée)", ["Un chiffrement symétrique", "Un hachage", "Un encodage"], "Avec RSA on chiffre avec la clé PUBLIQUE et seul le détenteur de la clé PRIVÉE déchiffre."),
    ("Avec une paire de clés publique / privée, qui doit rester secrète ?", "La clé privée", ["La clé publique", "Les deux", "Aucune"], "La clé publique se partage (c'est son but) ; la privée ne quitte jamais son propriétaire."),
    ("Pourquoi utilise-t-on souvent RSA pour échanger une clé AES ?", "Le chiffrement asymétrique résout l'échange de clé, le symétrique est bien plus rapide pour les données", ["AES est cassé", "RSA est plus rapide", "On n'a pas le choix"], "C'est le principe de TLS : on s'entend sur une clé de session avec de l'asymétrique, puis on chiffre tout en symétrique."),
    ("À quoi sert une signature numérique ?", "Prouver l'auteur d'un message et qu'il n'a pas été modifié", ["Cacher le message", "Compresser le message", "Remplacer le mot de passe"], "On signe avec sa clé PRIVÉE, tout le monde vérifie avec la clé PUBLIQUE."),
    ("Que protège HTTPS (TLS) ?", "La confidentialité et l'intégrité de l'échange, et l'identité du serveur", ["Le serveur contre les injections SQL", "Le mot de passe stocké en base", "Le PC contre les virus"], "TLS protège le trajet ; l'application derrière doit rester sécurisée séparément."),
    ("Quel chiffre est cassé en quelques secondes à la main ou par ordinateur ?", "César (26 décalages possibles)", ["AES-256", "RSA-4096", "ChaCha20"], "Avec 26 clés possibles, on essaie tout. L'analyse de fréquence casse aussi les substitutions simples."),
    ("Qu'est-ce que l'analyse de fréquence ?", "Compter les lettres : dans un texte français, le « e » domine", ["Mesurer la vitesse du réseau", "Compter les mots de passe", "Tester les ports"], "Dans un chiffre par substitution, la lettre la plus fréquente est probablement un « e »."),
    ("Que veut dire « ne jamais inventer son propre chiffrement » ?", "Utiliser des algorithmes publics, éprouvés et relus par des experts", ["Écrire ses propres algorithmes secrets", "Ne rien chiffrer", "Utiliser uniquement XOR"], "Principe de Kerckhoffs : la sécurité repose sur la clé, pas sur le secret de l'algorithme."),
    ("Quelle commande chiffre un fichier avec une phrase de passe (GnuPG, symétrique) ?", "gpg -c fichier", ["sha256sum fichier", "base64 fichier", "tr a-z n-za-m < fichier"], "gpg -c fichier crée fichier.gpg ; gpg fichier.gpg le déchiffre."),
]
g_cours = banque(THEMES[4], COURS)

GENERATEURS = {THEMES[0]: g_enc, THEMES[1]: g_cesar, THEMES[2]: g_xor, THEMES[3]: g_hash, THEMES[4]: g_cours}


def question(theme, rng=None, evite=""):
    rng = rng or random
    for _ in range(12):
        q = GENERATEURS[theme](rng)
        if cle(q) != evite: return q
    return q


def examen(rng=None, n=NB_EXAMEN):
    rng = rng or random
    vus, out = set(), []
    for i in range(n * 6):
        q = GENERATEURS[THEMES[i % len(THEMES)] if i < len(THEMES) else rng.choice(THEMES)](rng)
        if cle(q) not in vus: vus.add(cle(q)); out.append(q)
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
    t = f"Exercice de cryptographie / encodage : {q['prompt']}\n"
    if q.get("bloc"): t += f"Données :\n{q['bloc']}\n"
    t += f"Bonne réponse : {q['answers'][0]}\n"
    if reponse_donnee: t += f"Mon essai : {reponse_donnee}\n"
    return t + "Explique-moi pas à pas, simplement et en français, comment trouver cette réponse, avec la méthode (et la commande Linux si elle existe). Maximum 8 lignes."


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
    GLib.set_prgname("atelier-crypto")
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
            self.win = Gtk.Window(title="Atelier crypto"); self.win.set_default_size(1100, 760)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Atelier crypto Sica")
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
                self.q = question(self.theme, evite=cle(self.q) if self.q else ""); self.entete.set_text(self.theme.upper())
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
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Atelier crypto")
            d.format_secondary_text("Choisis un thème à gauche : un message, un nombre ou une empreinte tiré au hasard apparaît avec une question. Réponds (clic ou saisie + Entrée).\n"
                                    "• Le programme recalcule tout : tu peux t'entraîner à l'infini avec des exemples toujours différents.\n"
                                    "• Au 1er échec : un indice (souvent la commande Linux). Au 2e : la réponse expliquée. 💡 / 👁 pour les demander toi-même.\n"
                                    "• Retiens : ENCODER se défait sans clé · CHIFFRER demande une clé · HACHER est à sens unique.\n"
                                    "• 🎯 Mode examen : 10 questions mélangées, chronométrées, avec la liste de ce qu'il faut revoir.\n"
                                    "• 🧠 Expliquer avec mon IA locale : ton Ollama détaille la méthode (rien ne quitte ton PC).\n"
                                    "• Progression : ~/.local/share/atelier-code/crypto.json")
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
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Crypto.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-crypto)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre(arg)
