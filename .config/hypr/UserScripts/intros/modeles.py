#!/usr/bin/env python3
"""🎞️ Les modèles de départ des intros SICA : chacun est une « scène » (fond + éléments + effets) que le Studio te laisse modifier.
Dans les textes : {titre} et {sous} sont remplacés par tes textes (Studio, ou ✏️ Textes dans le menu). {date} = la date du jour.
Positions = fractions de l'image (0 à 1). Les clés « paysage » / « portrait » d'un élément changent ses réglages selon le format (PC / mobile)."""
import copy, datetime

TITRE_DEFAUT = "SICA"


def _tableau():
    """les éléments du modèle « Tableau de bord cyber » (trois panneaux + alertes qui défilent, puis le titre)"""
    els = [{"type": "texte", "texte": "SOC  //  SURVEILLANCE EN DIRECT", "taille": 30, "police": "mono", "couleur": "principale", "y": .1, "debut": .3, "fin": 7.0, "sortie": .6,
            "anim": "fondu", "portrait": {"y": .09, "taille": 52}}]
    pans = [("TRAFIC RÉSEAU", "1,2 Gb/s", .8), ("ALERTES ACTIVES", "37 en cours", .55), ("HÔTES SURVEILLÉS", "248 en ligne", .92)]
    for k, (lab, val, rempli) in enumerate(pans):
        x = [.2, .5, .8][k]; yp = [.2, .36, .52][k]; d = .5 + k * .35
        els += [
            {"type": "forme", "forme": "cadre", "x": x, "y": .34, "w": .27, "h": .28, "debut": d, "fin": 7.0, "sortie": .6, "anim": "fondu", "couleur": "principale",
             "portrait": {"x": .5, "y": yp, "w": .84, "h": .13}},
            {"type": "texte", "texte": lab, "taille": 22, "police": "mono", "couleur": "#c8d2f0", "x": x, "y": .25, "debut": d + .2, "fin": 7.0, "sortie": .6, "anim": "fondu", "glow": False,
             "portrait": {"x": .5, "y": yp - .038, "taille": 46}},
            {"type": "forme", "forme": "barre", "x": x, "y": .34, "w": .21, "h": .035, "debut": d + .3, "fin": d + .3 + 2.6 * rempli, "anim": "fondu", "couleur": "principale",
             "portrait": {"x": .5, "y": yp + .005, "w": .72, "h": .02}},
            {"type": "texte", "texte": val, "taille": 30, "police": "mono", "gras": True, "couleur": "#78e6a0", "x": x, "y": .44, "debut": d + 2.6, "fin": 7.0, "sortie": .6, "anim": "fondu", "glow": False,
             "portrait": {"x": .5, "y": yp + .045, "taille": 54}}]
    els.append({"type": "terminal", "taille": 24, "x": .08, "y": .62, "debut": 3.6, "fin": 7.0, "sortie": .6, "pas": .75, "ok": True, "curseur": True, "couleur": "#8cb4ff",
                "portrait": {"x": .05, "y": .72, "taille": 33},
                "lignes": ["[ALERTE] scan de ports détecté · 10.0.0.23", "[ALERTE] échecs ssh répétés · adresse bloquée", "[ INFO ] règle pare-feu appliquée  ..", "[ INFO ] surveillance rétablie  .."]})
    els += [{"type": "texte", "texte": "{titre}", "taille": 220, "degrade": True, "y": .45, "debut": 7.4, "anim": "fondu", "duree_anim": 1.2},
            {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#c8d2f0", "y": .63, "debut": 8.6, "anim": "fondu", "glow": False}]
    return els


MODELES = {
    "vide": {
        "nom": "Scène vide", "emoji": "⬜", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Un fond d'étoiles et un seul texte : tu ajoutes le reste.",
        "scene": {"duree": 10, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 7, "n": 200},
                  "effets": ["neon", "scanlines"],
                  "elements": [{"type": "texte", "texte": "{titre}", "taille": 200, "degrade": True, "y": .5, "debut": .6, "anim": "fondu"}]},
    },
    "glitch": {
        "nom": "Glitch", "emoji": "⚡", "sous": "> whoami: sica",
        "description": "Titre néon dégradé, décalage RGB, scanlines.",
        "scene": {"duree": 11, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 3, "n": 180},
                  "effets": ["neon", "scanlines", "glitch"],
                  "elements": [
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .44, "debut": .6, "anim": "glitch", "duree_anim": 1.8},
                      {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#00e6a0", "y": .66, "debut": 2.6, "anim": "fondu", "glow": False},
                      {"type": "texte", "texte": "LINUX   //   PENTEST   //   FOSS", "taille": 22, "police": "mono", "couleur": "#96a0c8", "y": .73, "debut": 3.6, "anim": "fondu", "glow": False}]},
    },
    "matrix": {
        "nom": "Matrix", "emoji": "🟢", "sous": "root@sica  #  accès autorisé",
        "description": "Pluie de code qui se condense en titre.",
        "scene": {"duree": 11, "palette": "vert", "fond": {"type": "matrix", "baisse": [3.0, 5.2]},
                  "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .46, "debut": 3.0, "anim": "fondu", "duree_anim": 2.2},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#3ce678", "y": .66, "debut": 5.2, "anim": "fondu", "glow": False}]},
    },
    "boot": {
        "nom": "Boot cyber", "emoji": "🖥️", "sous": "Linux   ·   Cybersécurité   ·   FOSS",
        "description": "Démarrage pentest qui défile, puis le badge.",
        "scene": {"duree": 12, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 9, "n": 140},
                  "effets": ["scanlines"],
                  "elements": [
                      {"type": "terminal", "taille": 24, "x": .09, "y": .2, "debut": .3, "fin": 5.4, "sortie": .5, "pas": .6, "ok": True, "curseur": True,
                       "couleur": "#78c896",
                       "portrait": {"x": .06, "y": .3, "taille": 27},
                       "lignes": ["[ BOOT ] noyau linux 6.18  ................", "[ NET  ] interface eth0 câblée  ...........",
                                  "[ VPN  ] tunnel TryHackMe  ................", "[ TOOL ] nmap · ffuf · hydra  .............",
                                  "[ ENV  ] hyprland · waybar · kitty  .......", "[ VAULT] coffre chiffré monté  ............",
                                  "[ SELF ] identité : {titre_min}  ..........", "", "système prêt, lancement du profil"]},
                      {"type": "texte", "texte": "{titre}", "taille": 170, "degrade": True, "y": .46, "debut": 5.0, "anim": "fondu", "duree_anim": 1.1},
                      {"type": "forme", "forme": "ligne", "x": .5, "y": .62, "w": .3, "debut": 5.7, "anim": "grandit", "couleur": "#5a6ea0"},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#c8d2f0", "y": .67, "debut": 5.8, "anim": "fondu", "glow": False}]},
    },
    "scan": {
        "nom": "Scan réseau", "emoji": "📡", "sous": "Linux  ·  Réseau  ·  Cybersécurité",
        "description": "Radar, ports qui s'ouvrent, cible verrouillée.",
        "scene": {"duree": 12, "palette": "vert", "fond": {"type": "etoiles", "seed": 4, "n": 160, "couleur": "#05090a"},
                  "effets": ["scanlines", "neon"],
                  "elements": [
                      {"type": "radar", "x": .5, "y": .4, "rayon": .28, "debut": 0, "fin": 7.0, "sortie": 1.2, "anim": "aucune",
                       "paysage": {"x": .7, "y": .47, "rayon": .4}},
                      {"type": "terminal", "taille": 30, "x": .08, "y": .62, "debut": .6, "fin": 12, "pas": .8, "curseur": True, "couleur": "#50c8ff",
                       "paysage": {"x": .06, "y": .2, "fin": 7.4, "taille": 28},
                       "lignes": ["nmap -sV 10.10.14.7", "PORT     ETAT    SERVICE", "22/tcp   OPEN    ssh", "80/tcp   OPEN    http",
                                  "443/tcp  OPEN    https", "445/tcp  OPEN    smb", "8080/tcp OPEN    http-proxy", "cible verrouillée ✓"]},
                      {"type": "texte", "texte": "{titre}", "taille": 200, "degrade": True, "y": .43, "debut": 7.2, "anim": "fondu", "duree_anim": 1.1},
                      {"type": "texte", "texte": "{sous}", "taille": 34, "police": "mono", "couleur": "#c8dcf0", "y": .55, "debut": 8.1, "anim": "fondu", "glow": False,
                       "paysage": {"taille": 30, "y": .62}},
                      {"type": "texte", "texte": "// cible verrouillée", "taille": 26, "police": "mono", "couleur": "#5adc96", "y": .6, "debut": 8.1, "anim": "fondu", "glow": False,
                       "paysage": {"y": .69}}]},
    },
    "hacker": {
        "nom": "Terminal hacker", "emoji": "💻", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Commandes tapées lettre par lettre, puis « ACCESS GRANTED ».",
        "scene": {"duree": 12, "palette": "vert", "fond": {"type": "etoiles", "seed": 11, "n": 120, "couleur": "#030806"},
                  "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "terminal", "taille": 26, "x": .07, "y": .12, "debut": .8, "fin": 7.0, "sortie": .6, "tape": True, "cps": 26, "curseur": True, "couleur": "#78e6a0",
                       "portrait": {"x": .06, "y": .2, "taille": 30},
                       "lignes": ["$ nmap -sV -p- 10.10.14.7", "22/tcp   open  ssh", "80/tcp   open  http", "445/tcp  open  smb",
                                  "$ hydra -l admin -P rockyou.txt ssh://10.10.14.7", "[22][ssh] login: admin   password: ********", "$ whoami", "root"]},
                      {"type": "texte", "texte": "ACCESS GRANTED", "taille": 100, "police": "mono", "gras": True, "couleur": "principale", "y": .46, "debut": 7.2, "anim": "neon",
                       "portrait": {"taille": 84}},
                      {"type": "texte", "texte": "{titre}", "style": "ascii", "largeur": .42, "couleur": "principale", "y": .7, "debut": 8.8, "anim": "fondu"},
                      {"type": "texte", "texte": "{sous}", "taille": 26, "police": "mono", "couleur": "#a0b4c8", "y": .86, "debut": 9.6, "anim": "fondu", "glow": False}]},
    },
    "neon": {
        "nom": "Néon qui clignote", "emoji": "🔆", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Un panneau néon qui s'allume en clignotant.",
        "scene": {"duree": 10, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#080610"},
                  "effets": ["neon", "vignette"],
                  "elements": [
                      {"type": "forme", "forme": "cadre", "x": .5, "y": .5, "w": .8, "h": .62, "debut": 2.4, "anim": "fondu", "couleur": "principale",
                       "portrait": {"w": .86, "h": .3}},
                      {"type": "texte", "texte": "{titre}", "taille": 260, "couleur": "principale", "y": .48, "debut": .6, "anim": "neon"},
                      {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#c8d2f0", "y": .72, "debut": 3.2, "anim": "fondu", "glow": False}]},
    },
    "synthwave": {
        "nom": "Synthwave", "emoji": "🌇", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Grille en perspective et soleil au bord de l'horizon.",
        "scene": {"duree": 11, "palette": "cyan-magenta", "fond": {"type": "grille"},
                  "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "texte", "texte": "{titre}", "taille": 170, "degrade": True, "y": .19, "debut": .8, "anim": "zoom", "duree_anim": 1.2},
                      {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#f0e6ff", "y": .31, "debut": 2.2, "anim": "fondu", "glow": False}]},
    },
    "vhs": {
        "nom": "VHS / vieille télé", "emoji": "📼", "sous": "REC  ●  {date}",
        "description": "Image abîmée de cassette vidéo avec la date.",
        "scene": {"duree": 10, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#121218"},
                  "effets": ["vhs", "bruit", "scanlines"],
                  "elements": [
                      {"type": "texte", "texte": "{titre}", "taille": 210, "couleur": "#ece8f4", "y": .46, "debut": .5, "anim": "fondu", "glow": False},
                      {"type": "texte", "texte": "{sous}", "taille": 32, "police": "mono", "couleur": "#e8e6f0", "y": .68, "debut": 1.6, "anim": "fondu", "glow": False}]},
    },
    "cadenas": {
        "nom": "Cadenas", "emoji": "🔐", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Un cadenas rouge tremble, s'ouvre : accès autorisé.",
        "scene": {"duree": 11, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 5, "n": 150, "couleur": "#06060e"},
                  "effets": ["neon", "scanlines", "glitch"],
                  "elements": [
                      {"type": "cadenas", "x": .5, "y": .4, "taille": .46, "debut": .3, "fin": 5.6, "sortie": .5, "ouvre": 3.0,
                       "portrait": {"taille": .3, "y": .38}},
                      {"type": "texte", "texte": "ACCÈS VERROUILLÉ", "taille": 40, "police": "mono", "couleur": "#ff6a6a", "y": .8, "debut": .5, "fin": 3.0, "sortie": .2, "anim": "fondu", "glow": False,
                       "portrait": {"y": .66, "taille": 66}},
                      {"type": "texte", "texte": "ACCÈS AUTORISÉ", "taille": 46, "police": "mono", "gras": True, "couleur": "#78e6a0", "y": .8, "debut": 3.2, "fin": 5.6, "sortie": .4, "anim": "neon",
                       "portrait": {"y": .66, "taille": 74}},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .46, "debut": 5.9, "anim": "fondu", "duree_anim": 1.2},
                      {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#c8d2f0", "y": .66, "debut": 7.0, "anim": "fondu", "glow": False}]},
    },
    "tableau": {
        "nom": "Tableau de bord cyber", "emoji": "📊", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Un centre de surveillance (SOC) qui s'anime, puis le titre.",
        "scene": {"duree": 12, "palette": "bleu-violet", "fond": {"type": "uni", "couleur": "#05070f"},
                  "effets": ["scanlines", "neon", "vignette"],
                  "elements": _tableau()},
    },
    "bandeau": {
        "nom": "Barre de nom", "emoji": "🏷️", "sous": "Linux · Cybersécurité · FOSS",
        "description": "Un bandeau avec ton nom qui glisse, comme à la télé.",
        "scene": {"duree": 8, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#07080f"},
                  "effets": ["vignette", "scanlines"],
                  "elements": [
                      {"type": "bandeau", "texte": "{titre}", "sous": "{sous}", "x": .5, "y": .5, "w": .74, "h": .24, "debut": .6, "fin": 7.2,
                       "portrait": {"w": .9, "h": .12}},
                      {"type": "forme", "forme": "ligne", "x": .5, "y": .66, "w": .4, "debut": 1.6, "fin": 7.0, "anim": "grandit", "couleur": "#5a6ea0",
                       "portrait": {"y": .57, "w": .6}}]},
    },
    "fin": {
        "nom": "Fin de vidéo", "emoji": "👋", "sous": "Suis-moi : @sica",
        "description": "Carte de fin avec ton pseudo.",
        "scene": {"duree": 8, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 21, "n": 200},
                  "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "texte", "texte": "Merci d'avoir regardé", "taille": 84, "degrade": True, "y": .42, "debut": .6, "anim": "glisse"},
                      {"type": "texte", "texte": "{sous}", "taille": 38, "police": "mono", "couleur": "#e6ebff", "y": .58, "debut": 1.8, "anim": "fondu", "glow": False}]},
    },
    "code": {
        "nom": "Code qui s'écrit", "emoji": "👨‍💻", "sous": "python3 sica.py  ·  OK",
        "description": "Des lignes de Python tapées à la main, puis le titre.",
        "scene": {"duree": 11, "palette": "vert", "fond": {"type": "uni", "couleur": "#06090b"}, "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "terminal", "taille": 26, "x": .07, "y": .1, "debut": .4, "fin": 6.6, "sortie": .6, "tape": True, "tape_tout": True, "cps": 42, "curseur": True, "couleur": "#7ee0a0",
                       "portrait": {"x": .05, "y": .12, "taille": 36},
                       "lignes": ["import socket, sys", "", "def scan(hote, ports):", "    ouverts = []", "    for p in ports:", "        s = socket.socket()", "        if s.connect_ex((hote, p)) == 0:", "            ouverts.append(p)", "    return ouverts", "", "print(scan('127.0.0.1', [22, 80, 443]))"]},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .46, "debut": 6.9, "anim": "fondu", "duree_anim": 1.2},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#7ee0a0", "y": .66, "debut": 8.1, "anim": "machine", "cps": 22, "glow": False}]},
    },
    "compte": {
        "nom": "Compte à rebours", "emoji": "⏱️", "sous": "SYSTÈME EN LIGNE",
        "description": "3 – 2 – 1 en gros chiffres néon, puis le titre.",
        "scene": {"duree": 9, "palette": "orange", "fond": {"type": "grille"}, "effets": ["neon", "scanlines", "glitch"],
                  "elements": [
                      {"type": "texte", "texte": "INITIALISATION", "taille": 28, "police": "mono", "couleur": "#c8d2f0", "y": .2, "debut": .2, "fin": 3.6, "sortie": .3, "anim": "fondu", "glow": False, "portrait": {"taille": 50, "y": .22}},
                      {"type": "forme", "forme": "cercle", "x": .5, "y": .5, "w": .3, "h": .53, "debut": .4, "fin": 3.6, "sortie": .3, "anim": "fondu", "couleur": "principale", "portrait": {"w": .78, "h": .4}},
                      {"type": "texte", "texte": "3", "taille": 330, "degrade": True, "y": .5, "debut": .6, "fin": 1.6, "sortie": .15, "anim": "zoom", "duree_anim": .35, "portrait": {"taille": 420}},
                      {"type": "texte", "texte": "2", "taille": 330, "degrade": True, "y": .5, "debut": 1.6, "fin": 2.6, "sortie": .15, "anim": "zoom", "duree_anim": .35, "portrait": {"taille": 420}},
                      {"type": "texte", "texte": "1", "taille": 330, "degrade": True, "y": .5, "debut": 2.6, "fin": 3.6, "sortie": .15, "anim": "zoom", "duree_anim": .35, "portrait": {"taille": 420}},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .45, "debut": 3.9, "anim": "glitch", "duree_anim": 1.4},
                      {"type": "texte", "texte": "{sous}", "taille": 30, "police": "mono", "couleur": "#c8d2f0", "y": .65, "debut": 5.2, "anim": "fondu", "glow": False}]},
    },
    "login": {
        "nom": "Faux écran de connexion", "emoji": "🔑", "sous": "session ouverte",
        "description": "Identifiant et mot de passe tapés, puis « ACCÈS AUTORISÉ ».",
        "scene": {"duree": 11, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#070a14"}, "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "texte", "texte": "CONNEXION SÉCURISÉE", "taille": 30, "police": "mono", "couleur": "principale", "y": .24, "debut": .3, "fin": 7.0, "sortie": .5, "anim": "fondu", "portrait": {"taille": 52, "y": .3}},
                      {"type": "forme", "forme": "cadre", "x": .5, "y": .47, "w": .5, "h": .26, "debut": .5, "fin": 7.0, "sortie": .5, "anim": "fondu", "couleur": "principale", "portrait": {"w": .88, "h": .17, "y": .46}},
                      {"type": "terminal", "taille": 34, "x": .28, "y": .4, "debut": 1.2, "fin": 7.0, "sortie": .5, "tape": True, "tape_tout": True, "cps": 12, "curseur": True, "couleur": "#c8d2f0",
                       "portrait": {"x": .1, "y": .43, "taille": 44},
                       "lignes": ["utilisateur : sica", "mot de passe : ••••••••••"]},
                      {"type": "texte", "texte": "ACCÈS AUTORISÉ", "taille": 56, "police": "mono", "gras": True, "couleur": "#78e6a0", "y": .71, "debut": 5.0, "fin": 7.0, "sortie": .5, "anim": "neon", "portrait": {"taille": 74, "y": .6}},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .45, "debut": 7.4, "anim": "fondu", "duree_anim": 1.2},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#78e6a0", "y": .64, "debut": 8.6, "anim": "fondu", "glow": False}]},
    },
    "carte": {
        "nom": "Carte des attaques", "emoji": "🌍", "sous": "menaces bloquées en direct",
        "description": "Carte du monde en points, attaques rouges qui visent une cible.",
        "scene": {"duree": 12, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#060914"}, "effets": ["neon", "scanlines"],
                  "elements": [
                      {"type": "carte", "x": .5, "y": .5, "w": .86, "debut": .2, "fin": 8.2, "sortie": .8, "portrait": {"w": .96, "y": .46}},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .46, "debut": 8.6, "anim": "fondu", "duree_anim": 1.3},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#c8d2f0", "y": .65, "debut": 9.8, "anim": "fondu", "glow": False}]},
    },
    "ondes": {
        "nom": "Ondes sonores", "emoji": "🔊", "sous": "signal reçu",
        "description": "Des barres façon Cava qui dansent puis dessinent ton titre.",
        "scene": {"duree": 10, "palette": "cyan-magenta", "fond": {"type": "etoiles", "seed": 11, "n": 140}, "effets": ["neon", "vignette"],
                  "elements": [
                      {"type": "ondes", "texte": "{titre}", "taille": 230, "x": .5, "y": .47, "barres": 54, "forme": 3.0, "debut": .3, "fin": 7.8, "sortie": .9, "portrait": {"barres": 40}},
                      {"type": "texte", "texte": "{titre}", "taille": 230, "degrade": True, "y": .47, "debut": 5.2, "anim": "fondu", "duree_anim": 1.4},
                      {"type": "texte", "texte": "{sous}", "taille": 28, "police": "mono", "couleur": "#c8d2f0", "y": .68, "debut": 6.4, "anim": "fondu", "glow": False}]},
    },
    "minimal": {
        "nom": "Minimaliste", "emoji": "➖", "sous": "{date}",
        "description": "Ton nom en grand, une ligne qui se trace. Rien d'autre.",
        "scene": {"duree": 7, "palette": "cyan-magenta", "fond": {"type": "uni", "couleur": "#08080b"}, "effets": [], "cava": False,
                  "elements": [
                      {"type": "texte", "texte": "{titre}", "taille": 250, "couleur": "#f2f2f8", "y": .45, "debut": .6, "anim": "fondu", "duree_anim": 1.6, "glow": False},
                      {"type": "forme", "forme": "ligne", "x": .5, "y": .64, "w": .34, "debut": 1.4, "anim": "grandit", "couleur": "#f2f2f8", "glow": False, "portrait": {"w": .6}},
                      {"type": "texte", "texte": "{sous}", "taille": 26, "police": "mono", "couleur": "#8a8a99", "y": .7, "debut": 2.8, "anim": "fondu", "glow": False}]},
    },
}

ORDRE = ["vide", "glitch", "matrix", "boot", "scan", "hacker", "cadenas", "tableau", "neon", "synthwave", "vhs", "bandeau", "code", "compte", "login", "carte", "ondes", "minimal", "fin"]


def _remplacer(o, rep):
    if isinstance(o, str):
        for k, v in rep.items(): o = o.replace("{" + k + "}", v)
        return o
    if isinstance(o, list): return [_remplacer(x, rep) for x in o]
    if isinstance(o, dict): return {k: _remplacer(v, rep) for k, v in o.items()}
    return o


def charger_modele(nom, titre=None, sous=None):
    """→ une scène toute prête (copie) : les {titre} / {sous} / {date} sont remplacés."""
    m = MODELES.get(nom) or MODELES["glitch"]
    titre = (titre or TITRE_DEFAUT).strip() or TITRE_DEFAUT
    sc = copy.deepcopy(m["scene"])
    sc["modele"] = nom
    rep = {"titre": titre, "titre_min": titre.lower(), "sous": (sous if sous else m["sous"]), "date": datetime.date.today().strftime("%d.%m.%Y")}
    # {sous} peut lui-même contenir {date}
    rep["sous"] = _remplacer(rep["sous"], rep)
    return _remplacer(sc, rep)


if __name__ == "__main__":
    for n in ORDRE: print(n, "·", MODELES[n]["nom"], "·", MODELES[n]["description"])
