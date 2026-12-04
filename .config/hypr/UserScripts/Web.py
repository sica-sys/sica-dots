#!/usr/bin/env python3
"""🕸️ Atelier web (OWASP) : comprendre les failles web classiques avec des exercices corrigés (fenêtre GTK3, 100 % sur le PC)
   Web.py            → ouvre l'atelier
   Web.py examen     → ouvre directement le mode examen (10 questions chronométrées)
Rien n'attaque quoi que ce soit : ce sont des morceaux de code, de requêtes et d'en-têtes FABRIQUÉS par le programme.
Tu dois reconnaître la faille, dire quel texte (payload) fonctionne, lire un cookie ou des en-têtes, et choisir la bonne correction.
Pour t'exercer en vrai, utilise des salles prévues pour ça (TryHackMe, labs locaux). Ne teste jamais un site qui n'est pas à toi.
Ta progression : ~/.local/share/atelier-code/web.json · « Expliquer avec mon IA locale » : ton Ollama, comme l'Atelier de code."""
import os, sys, re, json, time, random, threading, subprocess, importlib.util

ICI = os.path.dirname(os.path.abspath(__file__))
MEM_DIR = os.path.expanduser("~/.local/share/atelier-code")
MEM = os.path.join(MEM_DIR, "web.json")
THEMES = ["Injection SQL", "XSS (script injecté)", "Traversée de chemins", "Sessions et cookies", "En-têtes HTTP", "Top 10 OWASP (cours)"]
NB_EXAMEN = 10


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


# ═══════════════════════════ 1. injection SQL ═══════════════════════════
TABLES = ["users", "clients", "membres", "comptes"]
COLS = ["name", "login", "email"]
SQL_FAUX = ["<script>alert(1)</script>", "../../etc/passwd"]


def sql_gabarit(rng):
    return rng.choice(TABLES), rng.choice(COLS)


def g_sql(rng):
    T = THEMES[0]; table, col = sql_gabarit(rng)
    k = rng.choice(["tous", "tous", "login", "requete", "requete", "correction", "commentaire"])
    if k == "tous":
        if rng.random() < 0.55:
            pre, post, bonne = f"SELECT * FROM {table} WHERE {col} = '", "'", "' OR '1'='1"
            faux = ["1 OR 1=1"] + SQL_FAUX
            bloc = f"$q = \"SELECT * FROM {table} WHERE {col} = '\" . $_GET['{col}'] . \"'\";\n$res = $db->query($q);"
            ex = "Le champ est entre guillemets : il faut d'abord FERMER le guillemet (') puis ajouter une condition toujours vraie ('1'='1'). « 1 OR 1=1 » resterait du simple texte dans les guillemets."
        else:
            pre, post, bonne = f"SELECT * FROM {table} WHERE id = ", "", "1 OR 1=1"
            faux = ["' OR '1'='1", "admin'--"] + SQL_FAUX[:1]
            bloc = f"$q = \"SELECT * FROM {table} WHERE id = \" . $_GET['id'];\n$res = $db->query($q);"
            ex = "Ici le nombre n'est PAS entre guillemets : « 1 OR 1=1 » ajoute directement une condition toujours vraie. Un guillemet provoquerait seulement une erreur de syntaxe."
        return choix(T, "Quelle valeur tapée dans le paramètre fait afficher TOUTES les lignes de la table ?", bonne, faux, ex,
                     "Regarde si la valeur est entourée de guillemets dans la requête.", rng, bloc, meta={"pre": pre, "post": post, "bonne": bonne, "faux": faux, "table": table, "col": col})
    if k == "login":
        bloc = (f"$q = \"SELECT * FROM {table} WHERE user = '\" . $_POST['user'] . \"' AND pwd = '\" . $_POST['pwd'] . \"'\";\n"
                "if ($db->query($q)->rowCount() > 0) { echo \"Bienvenue !\"; }")
        bonne, faux = "admin'--", ["admin", "administrator", "admin\"--"]
        return choix(T, "Tu connais l'identifiant « admin » mais pas son mot de passe. Que tapes-tu comme identifiant pour entrer quand même ?", bonne, faux,
                     "« admin'-- » ferme le guillemet après admin puis met en commentaire (--) tout le reste, donc le test du mot de passe disparaît. (Avec MySQL : un espace après -- ou le symbole #.)",
                     "Il faut fermer le guillemet et supprimer la suite de la requête.", rng, bloc, meta={"login": True, "table": table, "bonne": bonne, "faux": faux})
    if k == "requete":
        pre, post = f"SELECT * FROM {table} WHERE {col} = '", "'"
        inp = rng.choice(["' OR '1'='1", "admin'--", f"x' OR 1=1--"])
        bonne = pre + inp + post
        faux = [pre + inp.replace("'", "\\'") + post, pre + post, pre + inp.split("'")[0] + post, pre + inp[1:] + post]
        bloc = f"$q = \"{pre}\" . $_GET['{col}'] . \"{post}\";\n// l'utilisateur envoie : {col} = {inp}"
        return choix(T, "Quelle requête SQL est réellement envoyée à la base ?", bonne, faux,
                     "Le texte de l'utilisateur est collé tel quel dans la requête : le guillemet qu'il tape ferme celui du programmeur, et la suite est exécutée comme du SQL.",
                     "Remplace $_GET[...] par le texte envoyé, caractère par caractère, sans rien enlever.", rng, bloc, meta={"requete": True})
    if k == "correction":
        return choix(T, "Quelle est la VRAIE correction d'une injection SQL ?", "Requêtes préparées (paramètres liés) : les données ne sont jamais du SQL",
                     ["Interdire le mot SELECT dans les champs", "Cacher les messages d'erreur", "Passer le site en HTTPS", "Demander un mot de passe plus long"],
                     "Avec une requête préparée (WHERE name = ?), la base reçoit la requête et les valeurs séparément : un guillemet reste un simple caractère. Cacher les erreurs ou filtrer des mots n'empêche pas l'injection.",
                     "La bonne réponse sépare le code SQL des données.", rng, "$stmt = $db->prepare(\"SELECT * FROM users WHERE name = ?\");\n$stmt->execute([$_GET['name']]);")
    return choix(T, "Que fait « -- » dans « admin'-- » ?", "Met en commentaire tout le reste de la requête",
                 ["Soustrait deux valeurs", "Ferme la connexion à la base", "Chiffre le mot de passe"],
                 "En SQL, -- commence un commentaire : la base ignore la fin de la ligne (par exemple la vérification du mot de passe).", "Pense aux commentaires dans un langage de programmation.", rng)


# ═══════════════════════════ 2. XSS ═══════════════════════════
def g_xss(rng):
    T = THEMES[1]; k = rng.choice(["type", "type", "payload", "payload", "correction", "echappe"])
    if k == "type":
        cas = [("XSS réfléchi (reflected)", "// page de recherche\necho \"<p>Résultats pour : \" . $_GET['q'] . \"</p>\";",
                "Le texte envoyé dans l'URL est renvoyé tout de suite dans la page : c'est du XSS réfléchi (il faut faire cliquer la victime sur un lien piégé)."),
               ("XSS stocké (stored)", "// l'avis est enregistré en base, puis montré à TOUS les visiteurs\n$db->save($_POST['avis']);\n...\necho \"<div class='avis'>\" . $avis . \"</div>\";",
                "Le script est enregistré sur le serveur puis servi à chaque visiteur : c'est du XSS stocké, le plus dangereux."),
               ("XSS basé sur le DOM", "// le JavaScript de la page lit l'adresse après le #\ndocument.getElementById(\"msg\").innerHTML = location.hash.substring(1);",
                "Le serveur n'est même pas impliqué : le JavaScript de la page insère lui-même le texte de l'URL avec innerHTML. C'est du XSS basé sur le DOM.")]
        bonne, bloc, ex = rng.choice(cas)
        return choix(T, "Quel type de XSS ce code permet-il ?", bonne, [c[0] for c in cas if c[0] != bonne] + ["Injection SQL"], ex,
                     "Où le texte de l'attaquant est-il gardé : dans l'URL, sur le serveur, ou traité par le JavaScript ?", rng, bloc)
    if k == "payload":
        ctx = rng.choice(["corps", "attribut", "lien"])
        if ctx == "corps":
            bloc = "echo \"<p>Bonjour \" . $_GET['nom'] . \"</p>\";"
            bonne, faux = "<script>alert(1)</script>", ["\" onfocus=\"alert(1)\" autofocus=\"", "' OR '1'='1", "../../etc/passwd"]
            ex = "Le texte est inséré dans le corps de la page : une balise <script> y est exécutée."
        elif ctx == "attribut":
            bloc = "echo '<input type=\"text\" value=\"' . $_GET['nom'] . '\">';"
            bonne, faux = "\" onfocus=\"alert(1)\" autofocus=\"", ["<script>alert(1)</script>", "' OR '1'='1", "../../etc/passwd"]
            ex = "Le texte est DANS un attribut entre guillemets : il faut fermer le guillemet (\") puis ajouter un attribut d'événement (onfocus). Un <script> resterait du simple texte dans la valeur."
        else:
            bloc = "echo '<a href=\"' . $_GET['url'] . '\">Mon site</a>';"
            bonne, faux = "javascript:alert(1)", ["<script>alert(1)</script>", "' OR '1'='1", "../../etc/passwd"]
            ex = "Dans un href, une adresse « javascript: » exécute du code quand on clique. Il faut vérifier que l'adresse commence par http:// ou https://."
        return choix(T, "Quelle valeur du paramètre fait exécuter du JavaScript ?", bonne, faux, ex, "Regarde où le texte est inséré : corps de la page, attribut ou lien ?", rng, bloc)
    if k == "correction":
        return choix(T, "Quelle est la bonne protection contre le XSS ?", "Échapper le texte à l'affichage (< devient &lt;) et ajouter une politique CSP",
                     ["Supprimer seulement le mot « script »", "Passer le site en HTTPS", "Cacher le formulaire", "Mettre le texte en majuscules"],
                     "Il faut que le texte de l'utilisateur soit TOUJOURS affiché comme du texte, jamais comme du HTML. Filtrer un mot se contourne (<img onerror=…>) ; HTTPS protège le trajet, pas la page.",
                     "La bonne réponse transforme les caractères spéciaux avant l'affichage.", rng)
    return choix(T, "Que devient « <script> » une fois échappé pour du HTML ?", "&lt;script&gt;", ["&amp;script", "&quot;script&quot;", "\\<script\\>"],
                 "< devient &lt; et > devient &gt; : le navigateur affiche le texte « <script> » sans l'exécuter.", "lt = less than, gt = greater than.", rng)


# ═══════════════════════════ 3. traversée de chemins ═══════════════════════════
BASES = ["/var/www/uploads/", "/var/www/html/files/", "/srv/app/public/docs/", "/home/web/data/", "/var/www/site/images/photos/", "/opt/portail/static/"]


def g_trav(rng):
    T = THEMES[2]; k = rng.choice(["profondeur", "profondeur", "danger", "correction", "encode"])
    if k == "profondeur":
        base = rng.choice(BASES); depth = len([s for s in base.split("/") if s])
        rep = "../" * depth + "etc/passwd"; bloc = f"$f = \"{base}\" . $_GET['file'];\nreadfile($f);"
        return Q(T, "Quelle valeur du paramètre « file » affiche /etc/passwd ?", [rep] + ["../" * (depth + e) + "etc/passwd" for e in (1, 2, 3)],
                 f"Le dossier {base} a {depth} niveaux : il faut remonter {depth} fois avec ../ pour arriver à la racine /, puis descendre dans etc/passwd. Remonter trop ne gêne pas : à la racine, ../ reste sur la racine.",
                 "Compte les dossiers du chemin de base : chaque ../ remonte d'un niveau.", bloc=bloc, placeholder="ex : ../../etc/passwd", meta={"base": base, "depth": depth})
    if k == "danger":
        noms = ["rapport.pdf", "photo_2024.jpg", "cv-sica.docx", "notes.txt"]
        mauvais = rng.choice(["../../etc/passwd", "..%2f..%2fetc%2fpasswd", "....//....//etc/passwd", "%2e%2e/%2e%2e/etc/shadow"])
        bonne = f"file={mauvais}"; opts = [f"file={n}" for n in rng.sample(noms, 3)]
        return choix(T, "Laquelle de ces requêtes ressemble à une tentative de traversée de chemin ?", bonne, opts,
                     "Les ../ (ou leurs formes encodées %2f, %2e) servent à sortir du dossier prévu pour lire d'autres fichiers du serveur.", "Cherche les points et les barres obliques répétés.", rng)
    if k == "correction":
        return choix(T, "Quelle est la bonne correction d'une traversée de chemin ?", "Liste blanche de fichiers, ou résoudre le chemin réel et vérifier qu'il reste dans le dossier",
                     ["Supprimer une seule fois « ../ » dans la valeur", "Mettre le dossier en lecture seule pour tout le monde", "Passer le site en HTTPS", "Cacher le nom du paramètre"],
                     "Supprimer « ../ » une fois se contourne avec « ....// ». La bonne méthode : n'accepter que des noms connus, ou calculer le chemin réel (realpath) et vérifier qu'il commence bien par le dossier autorisé.",
                     "Il faut contrôler le chemin FINAL, pas essayer de nettoyer la saisie.", rng, "$f = realpath(\"/var/www/uploads/\" . $_GET['file']);\nif (strpos($f, \"/var/www/uploads/\") !== 0) { die(\"Interdit\"); }")
    return choix(T, "Que représente « %2e%2e%2f » dans une URL ?", "../ encodé : un moyen de contourner un filtre naïf", ["Un cookie de session", "Une adresse IPv6", "Un mot de passe haché"],
                 "%2e = point, %2f = barre oblique : %2e%2e%2f décodé donne ../. Les attaquants encodent pour passer les filtres qui cherchent seulement « ../ ».", "%2e et %2f sont des caractères encodés en pourcentage.", rng)


# ═══════════════════════════ 4. sessions et cookies ═══════════════════════════
FLAGS = {"HttpOnly": "que le JavaScript de la page ne puisse pas lire ce cookie (vol par XSS)",
         "Secure": "que le navigateur n'envoie ce cookie qu'en HTTPS",
         "SameSite": "de limiter les attaques CSRF (requêtes déclenchées depuis un autre site)"}
EXPL_FLAG = {"HttpOnly": "HttpOnly interdit à document.cookie de lire le cookie : un XSS ne peut plus voler la session.",
             "Secure": "Secure : le cookie ne voyage jamais en clair (HTTP), donc pas d'écoute sur le Wi-Fi.",
             "SameSite": "SameSite=Lax ou Strict : le navigateur n'envoie pas le cookie sur les requêtes venant d'un autre site (défense contre le CSRF)."}
SESS = [
    ("Pourquoi faut-il changer l'identifiant de session juste après la connexion ?", "Pour empêcher la fixation de session (un attaquant qui connaissait l'ancien identifiant)", ["Pour économiser de la mémoire", "Pour chiffrer le mot de passe", "Pour accélérer le site"], "Si l'identifiant reste le même, un attaquant qui l'a imposé avant la connexion est connecté en même temps que la victime."),
    ("Comment doit-on stocker les mots de passe d'utilisateurs ?", "Hachés avec un algorithme lent et salé (bcrypt, argon2)", ["En clair pour pouvoir les renvoyer par mail", "Chiffrés avec une clé écrite dans le code", "Hachés en MD5 sans sel"], "On ne stocke jamais le mot de passe : seulement son empreinte, calculée avec un algorithme exprès lent et un sel unique."),
    ("Qu'est-ce qu'une attaque CSRF ?", "Faire envoyer à la victime connectée une requête qu'elle n'a pas voulue", ["Deviner un mot de passe", "Lire la base de données", "Écouter le Wi-Fi"], "Le navigateur envoie automatiquement les cookies : un site piégé peut déclencher « virement » ou « changement d'email » à ta place. Défenses : jeton CSRF, SameSite."),
    ("Un site bloque le compte 15 minutes après 5 mots de passe faux. Contre quelle attaque protège-t-il ?", "La force brute sur les mots de passe", ["Le XSS", "L'injection SQL", "Le vol de cookie"], "Limiter les essais rend la force brute impraticable (avec les captchas et l'authentification à deux facteurs)."),
    ("À quoi sert l'authentification à deux facteurs (2FA) ?", "Un mot de passe volé ne suffit plus pour entrer", ["Chiffrer la base de données", "Cacher l'adresse IP", "Accélérer la connexion"], "Le deuxième facteur (application, clé physique, SMS) est quelque chose que l'attaquant n'a pas, même avec le mot de passe."),
    ("Que contient un jeton JWT signé, que tout le monde peut lire ?", "Des informations (claims) en base64, protégées contre la modification par la signature, pas cachées", ["Un mot de passe chiffré", "Une clé privée", "Rien de lisible"], "Un JWT est signé, pas chiffré : n'y mets jamais de secret. La signature empêche seulement de le modifier."),
]


def g_cookie(rng):
    T = THEMES[3]
    if rng.random() < 0.35: return banque(T, SESS)(rng)
    present = [f for f in FLAGS if rng.random() < 0.5]
    manque = [f for f in FLAGS if f not in present]
    if not manque: present.remove(rng.choice(present)); manque = [f for f in FLAGS if f not in present]
    cible = rng.choice(manque); jeton = "".join(rng.choice("0123456789abcdef") for _ in range(20))
    attrs = ["Path=/"] + [{"HttpOnly": "HttpOnly", "Secure": "Secure", "SameSite": "SameSite=Lax"}[f] for f in FLAGS if f in present]
    bloc = f"Set-Cookie: session={jeton}; " + "; ".join(attrs)
    return choix(T, f"Quel attribut manque à ce cookie pour {FLAGS[cible]} ?", cible, [f for f in FLAGS if f != cible] + ["Path"],
                 EXPL_FLAG[cible], "Chaque attribut a un rôle : lecture par JavaScript, HTTPS, autre site.", rng, bloc, meta={"present": present, "cible": cible})


# ═══════════════════════════ 5. en-têtes HTTP ═══════════════════════════
SECU = {"Strict-Transport-Security": ("Strict-Transport-Security: max-age=31536000", "forcer le navigateur à n'utiliser que HTTPS pour ce site"),
        "X-Content-Type-Options": ("X-Content-Type-Options: nosniff", "empêcher le navigateur de deviner le type d'un fichier (et d'exécuter un « .txt » comme du script)"),
        "Content-Security-Policy": ("Content-Security-Policy: default-src 'self'", "limiter les sources de scripts autorisées (réduit l'impact d'un XSS)"),
        "X-Frame-Options": ("X-Frame-Options: DENY", "interdire d'afficher le site dans une iframe d'un autre site (clickjacking)")}
HTTP = [
    ("Que signifie le code HTTP 401 ?", "Authentification requise", ["Page introuvable", "Accès interdit même connecté", "Erreur du serveur"], "401 = il faut s'authentifier ; 403 = tu es identifié mais n'as pas le droit."),
    ("Quelle méthode HTTP est faite pour envoyer des données dans le CORPS de la requête (formulaire) ?", "POST", ["GET", "HEAD", "TRACE"], "GET met les données dans l'URL (visible, gardée dans l'historique et les logs) ; POST les met dans le corps."),
    ("Pourquoi ne jamais envoyer un mot de passe avec GET ?", "Il apparaîtrait dans l'URL, l'historique et les journaux du serveur", ["GET est trop lent", "GET est chiffré", "GET ne marche qu'en HTTP"], "Les adresses sont enregistrées partout : historique, logs, proxys."),
    ("Que montre un code 302 ?", "Une redirection temporaire vers une autre adresse", ["Une erreur du serveur", "Un accès interdit", "Un fichier introuvable"], "302 = redirection (en-tête Location). Les redirections ouvertes sont utilisées dans le phishing."),
    ("À quoi sert HTTPS ?", "Chiffrer l'échange et vérifier l'identité du serveur", ["Rendre le site plus rapide", "Empêcher l'injection SQL", "Cacher le code source"], "HTTPS protège le trajet (écoute, modification), pas l'application elle-même."),
]


def g_head(rng):
    T = THEMES[4]; k = rng.choice(["manque", "manque", "manque", "fuite", "bank"])
    if k == "bank": return banque(T, HTTP)(rng)
    srv = rng.choice(["Server: nginx/1.14.0 (Ubuntu)", "Server: Apache/2.4.49 (Debian)"])
    base = ["HTTP/1.1 200 OK", srv, "Content-Type: text/html; charset=utf-8", f"Content-Length: {rng.randint(900, 9000)}"]
    if k == "fuite":
        lignes = base + ["X-Powered-By: PHP/7.4.3"]
        bonne = rng.choice([srv, "X-Powered-By: PHP/7.4.3"])
        opts = [l for l in lignes if l != bonne and not l.startswith(("Server", "X-Powered"))] + ["Date: Wed, 28 Oct 2026 02:00:00 GMT"]
        return choix(T, "Quelle ligne révèle un logiciel ET sa version, ce qui aide un attaquant à chercher des failles connues ?", bonne, opts,
                     "Un nom et un numéro de version (nginx/1.14.0, PHP/7.4.3) permettent de trouver les failles précises de cette version. On les masque (server_tokens off, expose_php = Off).",
                     "Cherche un nom de logiciel suivi d'un numéro de version.", rng, "\n".join(lignes))
    cible = rng.choice(list(SECU)); presents = [h for h in SECU if h != cible and rng.random() < 0.5]
    lignes = base + [SECU[h][0] for h in presents]
    return choix(T, f"Quel en-tête de sécurité manque pour {SECU[cible][1]} ?", cible, [h for h in SECU if h != cible],
                 f"{SECU[cible][0]} : {SECU[cible][1]}.", "Chaque en-tête a un rôle précis : HTTPS, type de fichier, scripts, iframe.", rng, "\n".join(lignes), meta={"cible": cible})


# ═══════════════════════════ 6. Top 10 OWASP (cours) ═══════════════════════════
CATS = ["Contrôle d'accès défaillant", "Défaillances cryptographiques", "Injection", "Mauvaise configuration de sécurité",
        "Composants vulnérables et obsolètes", "Défauts d'identification et d'authentification", "Journalisation et surveillance insuffisantes"]
CAS = [
    ("En changeant /compte?id=5 en /compte?id=6, tu vois les données d'un autre client. Quelle catégorie ?", CATS[0], "C'est un IDOR : le serveur ne vérifie pas que tu as le droit de voir cet objet."),
    ("Un utilisateur normal ouvre /admin et y accède. Quelle catégorie ?", CATS[0], "Le serveur ne contrôle pas les droits : contrôle d'accès défaillant."),
    ("Les mots de passe sont stockés en MD5 sans sel. Quelle catégorie ?", CATS[1], "Un chiffrement/hachage faible ou absent : défaillance cryptographique."),
    ("Un site envoie les cartes bancaires en HTTP simple. Quelle catégorie ?", CATS[1], "Les données sensibles ne sont pas protégées pendant le transport."),
    ("Un formulaire colle la saisie dans une requête SQL. Quelle catégorie ?", CATS[2], "Des données non fiables sont interprétées comme du code : injection."),
    ("Le mode debug est resté activé en production et le compte admin/admin existe. Quelle catégorie ?", CATS[3], "Réglages par défaut dangereux : mauvaise configuration de sécurité."),
    ("Le site utilise une bibliothèque jamais mise à jour, avec une faille publique connue. Quelle catégorie ?", CATS[4], "Composants vulnérables et obsolètes : on met à jour et on suit les alertes."),
    ("Un site accepte des milliers d'essais de mot de passe sans blocage ni 2FA. Quelle catégorie ?", CATS[5], "Authentification trop faible : pas de limite, pas de second facteur."),
    ("Une intrusion a duré 6 mois parce que personne ne regardait les journaux. Quelle catégorie ?", CATS[6], "Sans journalisation ni alertes, on ne voit pas l'attaque."),
]
OWASP = [(p, c, [x for x in CATS if x != c][:3], e) for p, c, e in CAS] + [
    ("Que veut dire OWASP ?", "Open Worldwide Application Security Project (communauté pour la sécurité des applications)", ["Une norme de chiffrement", "Un antivirus", "Un système d'exploitation"], "OWASP est une communauté ouverte ; son Top 10 liste les risques les plus courants des applications web."),
    ("Qu'est-ce que l'OWASP Top 10 ?", "La liste des risques de sécurité web les plus répandus", ["Les 10 meilleurs antivirus", "Les 10 plus gros pirates", "Un outil de scan"], "C'est une liste de sensibilisation, mise à jour régulièrement : un bon plan de révision pour le pentest web."),
    ("Que veut dire IDOR ?", "Insecure Direct Object Reference : accéder à un objet en changeant son identifiant", ["Une injection de code", "Un type de pare-feu", "Un protocole chiffré"], "Changer id=5 en id=6 et voir les données d'un autre : le serveur doit vérifier les droits à chaque requête."),
    ("Que veut dire « XSS » ?", "Cross-Site Scripting : faire exécuter du JavaScript dans le navigateur d'une victime", ["Cross-Server Sync", "Extended Secure Socket", "XML Security Standard"], "Un XSS permet de voler des cookies, de modifier la page, d'agir à la place de la victime."),
]
g_owasp = banque(THEMES[5], OWASP)

GENERATEURS = {THEMES[0]: g_sql, THEMES[1]: g_xss, THEMES[2]: g_trav, THEMES[3]: g_cookie, THEMES[4]: g_head, THEMES[5]: g_owasp}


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
    t = f"Exercice de sécurité web : {q['prompt']}\n"
    if q.get("bloc"): t += f"Code ou requête :\n{q['bloc']}\n"
    t += f"Bonne réponse : {q['answers'][0]}\n"
    if reponse_donnee: t += f"Mon essai : {reponse_donnee}\n"
    return t + "Explique-moi pas à pas, simplement et en français, pourquoi c'est la bonne réponse et comment la faille fonctionne (sans me demander d'attaquer un vrai site). Maximum 8 lignes."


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
    GLib.set_prgname("atelier-web")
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
            self.win = Gtk.Window(title="Atelier web"); self.win.set_default_size(1120, 780)
            self.win.connect("destroy", self.quitter); self.win.connect("key-press-event", self.touche)
            hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Atelier web Sica")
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
            d = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Atelier web")
            d.format_secondary_text("Choisis un thème à gauche : un morceau de code, de requête ou d'en-têtes FABRIQUÉ apparaît avec une question. Réponds (clic ou saisie + Entrée).\n"
                                    "• Rien n'attaque quoi que ce soit : ce sont des textes. Pour pratiquer en vrai, utilise TryHackMe ou des labs à toi.\n"
                                    "• Au 1er échec : un indice. Au 2e : la réponse expliquée. 💡 / 👁 pour les demander toi-même.\n"
                                    "• Tu apprends à reconnaître la faille, le texte qui marche (payload) et la bonne correction.\n"
                                    "• 🎯 Mode examen : 10 questions mélangées, chronométrées, avec la liste de ce qu'il faut revoir.\n"
                                    "• 🧠 Expliquer avec mon IA locale : ton Ollama détaille la faille (rien ne quitte ton PC).\n"
                                    "• Progression : ~/.local/share/atelier-code/web.json")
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
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Web.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-web)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre(arg)
