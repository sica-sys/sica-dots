#!/usr/bin/env python3
"""🔤 Texte stylé : ton texte transformé en lettres Unicode spéciales (gothique, manuscrit,
pleine largeur, petites capitales, style japonais, ornements…) et dans toutes tes polices
ASCII toilet/figlet installées — un bouton 📋 à côté de chaque rendu pour le copier.
  TexteStyle.py              → fenêtre (texte de départ : SICA ROOT)
  TexteStyle.py "mon texte"  → fenêtre avec ce texte déjà rempli"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import CouleurCava

# ───────────── styles Unicode (texte → texte, aucune connexion requise) ─────────────

def _maj_min(ch, base_maj, base_min):
    if 'A' <= ch <= 'Z': return chr(base_maj + (ord(ch) - ord('A')))
    if 'a' <= ch <= 'z': return chr(base_min + (ord(ch) - ord('a')))
    return ch

def _bloc(base_maj, base_min, exc_maj=None, exc_min=None, base_chiffre=None):
    """Fabrique un convertisseur pour un bloc Unicode « maths » régulier (lettres suivies dans l'ordre),
    avec des exceptions ponctuelles (certaines lettres de certains styles pointent vers d'anciens symboles)."""
    exc_maj = exc_maj or {}; exc_min = exc_min or {}
    def f(t):
        r = []
        for c in t:
            if 'A' <= c <= 'Z': r.append(exc_maj.get(c, chr(base_maj + ord(c) - ord('A'))))
            elif 'a' <= c <= 'z': r.append(exc_min.get(c, chr(base_min + ord(c) - ord('a'))))
            elif base_chiffre and '0' <= c <= '9': r.append(chr(base_chiffre + ord(c) - ord('0')))
            else: r.append(c)
        return "".join(r)
    return f

gothique_gras   = _bloc(0x1D56C, 0x1D586)                                                                    # 𝕾𝕴𝕮𝕬
manuscrit_gras  = _bloc(0x1D4D0, 0x1D4EA)                                                                     # 𝓢𝓘𝓒𝓐
gras            = _bloc(0x1D400, 0x1D41A, base_chiffre=0x1D7CE)                                               # 𝐒𝐈𝐂𝐀
italique        = _bloc(0x1D434, 0x1D44E, exc_min={'h': 'ℎ'})                                                 # 𝑆𝐼𝐶𝐴
gras_italique   = _bloc(0x1D468, 0x1D482)                                                                     # 𝑺𝑰𝑪𝑨
manuscrit_fin   = _bloc(0x1D49C, 0x1D4B6, exc_maj={'B': 'ℬ', 'E': 'ℰ', 'F': 'ℱ', 'H': 'ℋ', 'I': 'ℐ', 'L': 'ℒ', 'M': 'ℳ', 'R': 'ℛ'},
                                           exc_min={'e': 'ℯ', 'g': 'ℊ', 'o': 'ℴ'})                             # 𝒮ℐ𝒞𝒜
double_contour  = _bloc(0x1D538, 0x1D552, exc_maj={'C': 'ℂ', 'H': 'ℍ', 'N': 'ℕ', 'P': 'ℙ', 'Q': 'ℚ', 'R': 'ℝ', 'Z': 'ℤ'},
                                           base_chiffre=0x1D7D8)                                               # 𝕊𝕀ℂ𝔸
gothique        = _bloc(0x1D504, 0x1D51E, exc_maj={'C': 'ℭ', 'H': 'ℌ', 'I': 'ℑ', 'R': 'ℜ', 'Z': 'ℨ'})         # 𝔖𝔦...
sans            = _bloc(0x1D5A0, 0x1D5BA, base_chiffre=0x1D7E2)                                               # 𝖲𝖨𝖢𝖠
sans_gras       = _bloc(0x1D5D4, 0x1D5EE, base_chiffre=0x1D7EC)                                               # 𝗦𝗜𝗖𝗔
sans_italique   = _bloc(0x1D608, 0x1D622)                                                                     # 𝘚𝘐𝘊𝘈
monospace       = _bloc(0x1D670, 0x1D68A, base_chiffre=0x1D7F6)                                               # 𝚂𝙸𝙲𝙰

def pleine_largeur(t):   # ＳＩＣＡ
    r = []
    for c in t:
        if 'A' <= c <= 'Z': r.append(chr(0xFF21 + ord(c) - ord('A')))
        elif 'a' <= c <= 'z': r.append(chr(0xFF41 + ord(c) - ord('a')))
        elif '0' <= c <= '9': r.append(chr(0xFF10 + ord(c) - ord('0')))
        elif c == ' ': r.append('　')
        else: r.append(c)
    return "".join(r)

_PETITES_CAPS = {'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ','j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ',
                  'n':'ɴ','o':'ᴏ','p':'ᴘ','q':'Q','r':'ʀ','s':'ꜱ','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'X','y':'ʏ','z':'ᴢ'}
def petites_capitales(t): return "".join(_PETITES_CAPS.get(c.lower(), c) for c in t)   # Sɪᴄᴀ ʀᴏᴏᴛ

_JAPONAIS = {'a':'卂','b':'乃','c':'匚','d':'刀','e':'乇','f':'千','g':'厶','h':'卄','i':'丨','j':'ﾌ','k':'长','l':'乚',
             'm':'从','n':'几','o':'ㄖ','p':'卩','q':'Q','r':'尺','s':'丂','t':'ㄒ','u':'凵','v':'リ','w':'山','x':'乂','y':'ㄚ','z':'乙'}
def style_japonais(t): return "".join(_JAPONAIS.get(c.lower(), c) for c in t)          # 丂丨匚卂

_CERCLE_CHIFFRES = {'0': '⓪', '1': '①', '2': '②', '3': '③', '4': '④',
                     '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'}
def encercle(t):   # Ⓢⓘⓒⓐ
    r = []
    for c in t:
        if 'A' <= c <= 'Z': r.append(chr(0x24B6 + ord(c) - ord('A')))
        elif 'a' <= c <= 'z': r.append(chr(0x24D0 + ord(c) - ord('a')))
        else: r.append(_CERCLE_CHIFFRES.get(c, c))
    return "".join(r)

_ENVERS = {'a': 'ɐ', 'b': 'q', 'c': 'ɔ', 'd': 'p', 'e': 'ǝ', 'f': 'ɟ', 'g': 'ƃ', 'h': 'ɥ', 'i': 'ᴉ', 'j': 'ɾ', 'k': 'ʞ', 'l': 'l',
           'm': 'ɯ', 'n': 'u', 'o': 'o', 'p': 'd', 'q': 'b', 'r': 'ɹ', 's': 's', 't': 'ʇ', 'u': 'n', 'v': 'ʌ', 'w': 'ʍ', 'x': 'x', 'y': 'ʎ', 'z': 'z',
           '0': '0', '1': 'Ɩ', '2': 'ᄅ', '3': 'Ɛ', '4': 'ㄣ', '5': 'ϛ', '6': '9', '7': 'ㄥ', '8': '8', '9': '6',
           '.': '˙', ',': "'", "'": ',', '!': '¡', '?': '¿', '(': ')', ')': '(', '[': ']', ']': '[', '{': '}', '}': '{'}
def envers(t): return "".join(_ENVERS.get(c.lower(), c) for c in reversed(t))   # ʇooɹ ɐɔᴉS

def barre(t):    return "".join(c + "̶" for c in t)   # S̶I̶C̶A̶   (barré)
def souligne(t): return "".join(c + "̲" for c in t)   # S̲I̲C̲A̲   (souligné)

def ornement(t):     return f"꧁༒ {t.upper()} ༒꧂"
def encadre(t):      return f"『 {t} 』"
def double_cadre(t): return f"⟦ {t} ⟧"

# ── ajoutés le 18/11 ──
def _lettres(t, base, majuscule=True):
    return "".join(chr(base + ord(c) - 65) if "A" <= c <= "Z" else c for c in (t.upper() if majuscule else t))
def carre(t):          return _lettres(t, 0x1F130)          # 🅂🄸🄲🄰
def carre_noir(t):     return _lettres(t, 0x1F170)          # 🆂🅸🅲🅰
def encercle_noir(t):  return _lettres(t, 0x1F150)          # 🅢🅘🅒🅐
def parentheses(t):    return "".join(chr(0x249C + ord(c) - 97) if "a" <= c <= "z" else c for c in t.lower())   # ⒮⒤⒞⒜
_EXPOSANT = dict(zip("abcdefghijklmnoprstuvwxyz0123456789", "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ⁰¹²³⁴⁵⁶⁷⁸⁹"))
def exposant(t):       return "".join(_EXPOSANT.get(c, c) for c in t.lower())   # ˢⁱᶜᵃ
def _sur(t, marques):  return "".join(c + marques if c != " " else c for c in t)
def glitch(t):         return _sur(t, "̷̤̓͂")
def vagues(t):         return _sur(t, "̴")
def pointille(t):      return _sur(t, "̤")
def espace(t):         return " ".join(t.upper())
def leet(t):           return t.upper().translate(str.maketrans("AEIOST", "431057"))          # 51C4 R007
def faux_cyrillique(t): return t.upper().translate(str.maketrans("ABCEHIKMOPRSTXY", "АВСЕНІКМΘРЯЅТХУ"))
_RUNES = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ᚨᛒᚲᛞᛖᚠᚷᚺᛁᛃᚲᛚᛗᚾᛟᛈᚲᚱᛊᛏᚢᚡᚹᛉᛇᛉ"))
def runes(t):          return "".join(_RUNES.get(c, c) for c in t.upper())
_BRAILLE = dict(zip("abcdefghijklmnopqrstuvwxyz", "⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵"))
def braille(t):        return "".join(_BRAILLE.get(c, c) for c in t.lower())
def etoiles(t):        return "★".join(t.upper().replace(" ", "☆"))
_MORSE = {'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-',
          'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-', 'U': '..-', 'V': '...-',
          'W': '.--', 'X': '-..-', 'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
          '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.'}
def morse(t):          return " ".join(_MORSE.get(c, "/" if c == " " else c) for c in t.upper())
def binaire(t):        return " ".join(format(b, "08b") for b in t.encode())
def hexadecimal(t):    return " ".join(format(b, "02x") for b in t.encode())

STYLES_UNICODE = [
    ("Gras",                gras),
    ("Italique",            italique),
    ("Gras italique",       gras_italique),
    ("Gothique",            gothique),
    ("Gothique gras",       gothique_gras),
    ("Manuscrit gras",      manuscrit_gras),
    ("Manuscrit fin",       manuscrit_fin),
    ("Double contour",      double_contour),
    ("Sans-serif",          sans),
    ("Sans-serif gras",     sans_gras),
    ("Sans-serif italique", sans_italique),
    ("Monospace",           monospace),
    ("Pleine largeur",      pleine_largeur),
    ("Petites capitales",   petites_capitales),
    ("Style japonais",      style_japonais),
    ("Encerclé",            encercle),
    ("À l'envers",          envers),
    ("Barré",               barre),
    ("Souligné",            souligne),
    ("Ornement",            ornement),
    ("Encadré",             encadre),
    ("Double cadre",        double_cadre),
    ("Carré",               carre),
    ("Carré noir",          carre_noir),
    ("Encerclé noir",       encercle_noir),
    ("Entre parenthèses",   parentheses),
    ("Exposant",            exposant),
    ("Glitch",              glitch),
    ("Vagues",              vagues),
    ("Pointillé dessous",   pointille),
    ("Espacé",              espace),
    ("Étoiles",             etoiles),
    ("Faux cyrillique",     faux_cyrillique),
    ("Runes",               runes),
    ("Braille",             braille),
    ("Leet (hacker)",       leet),
    ("Morse",               morse),
    ("Binaire",             binaire),
    ("Hexadécimal",         hexadecimal),
]

# ───────────── polices ASCII (toilet / figlet déjà installées) ─────────────

POLICES_PAR_DEFAUT = ["standard", "big", "banner", "block", "bubble", "mini", "pagga", "term"]

COLLECTION = os.path.expanduser("~/.local/share/figlet")   # 376 polices xero/figlet-fonts (18/11)
DOSSIER_POLICE = {}

def polices_collection():
    try: noms = sorted({f.rsplit(".", 1)[0] for f in os.listdir(COLLECTION) if f.endswith((".flf", ".tlf"))}, key=str.lower)
    except Exception: return []
    for n in noms: DOSSIER_POLICE.setdefault(n, COLLECTION)
    return noms

def polices_disponibles():
    trouvees = set()
    for d in ("/usr/share/figlet", "/usr/share/toilet"):
        try:
            for f in os.listdir(d):
                if f.endswith((".flf", ".tlf")): trouvees.add(f.rsplit(".", 1)[0]); DOSSIER_POLICE[f.rsplit(".", 1)[0]] = d
        except Exception: pass
    if not trouvees: return []
    ordre = [p for p in POLICES_PAR_DEFAUT if p in trouvees]   # les plus lisibles d'abord
    reste = sorted(trouvees - set(ordre))
    return ordre + reste   # toutes les polices trouvées (.flf/.tlf ; les .flc sont des tables de caractères, pas des polices)

# TAILLE-DEBUT
import json
PREFS = os.path.join(HERE, "texte-style.json")
TAILLES = ["×0,5", "×1", "×2", "×3", "×4"]
FACTEURS = [0.5, 1, 2, 3, 4]
LARGEURS = [0, 10, 20, 40, 60, 80, 120]   # 0 = aucune limite

def prefs_lire():
    try:
        d = json.load(open(PREFS))
        return (d.get("taille", "×1") if d.get("taille") in TAILLES else "×1",
                d.get("largeur", 0) if d.get("largeur") in LARGEURS else 0)
    except Exception: return ("×1", 0)

def prefs_ecrire(taille, largeur):
    try: json.dump({"taille": taille, "largeur": largeur}, open(PREFS, "w"))
    except Exception: pass

def agrandir(art, n):   # chaque lettre répétée n fois, chaque ligne n fois : rendu n fois plus grand
    if n <= 1: return art
    out = []
    for l in art.split("\n"):
        d = "".join(c * n for c in l); out += [d] * n
    return "\n".join(out)

_QUART = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"   # 16 combinaisons de quarts de case (haut-gauche, haut-droit, bas-gauche, bas-droit)

def moitie(art):
    """Rendu deux fois plus petit : chaque bloc de 2×2 caractères devient UN caractère « quart de case » (la forme est gardée)."""
    L = art.split("\n"); w = max(len(x) for x in L); w += w % 2
    if len(L) % 2: L.append("")
    L = [x.ljust(w) for x in L]; out = []
    for r in range(0, len(L), 2):
        ligne = ""
        for c in range(0, w, 2):
            m = 0
            for bit, (dr, dc) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
                if L[r + dr][c + dc] != " ": m |= 1 << bit
            ligne += _QUART[m]
        out.append(ligne.rstrip())
    return "\n".join(out)

def rendre(art, i):   # i = position dans FACTEURS
    return moitie(art) if FACTEURS[i] == 0.5 else agrandir(art, int(FACTEURS[i]))
# TAILLE-FIN

def rendu_toilet(police, texte):
    try:
        d = DOSSIER_POLICE.get(police)
        r = subprocess.run(["toilet", "-w", "300"] + (["-d", d] if d else []) + ["-f", police, texte[:24]], capture_output=True, text=True, timeout=3)
        return r.stdout.rstrip("\n") if r.returncode == 0 else ""
    except Exception:
        return ""

# ───────────── fenêtre GTK ─────────────

CSS = b"""
window { background-color: rgba(23, 21, 34, 0.96); }
entry { background-color: alpha(white, 0.08); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.5); border-radius: 8px; padding: 8px 10px; font-size: 15px; }
label.titre-section { color: #c678dd; font-weight: bold; font-size: 13px; }
label.nom-style { color: #b8b3c9; font-size: 11px; }
label.rendu { color: #e8e6f0; font-size: 17px; }
label.rendu-ascii { color: #e8e6f0; font-family: monospace; font-size: 11px; }
button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
button:hover { background-color: alpha(#c678dd, 0.22); }
button:checked, button:checked:hover { background-color: #c678dd; color: #15131c; font-weight: bold; border-color: #c678dd; }
separator { background-color: alpha(white, 0.08); }
"""

def copier_texte(txt):
    try: subprocess.run(["wl-copy"], input=txt, text=True, timeout=3)
    except Exception: pass

def fenetre(texte_init):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("texte-style")
    w = Gtk.Window(title="🔤 Texte stylé"); w.set_default_size(880, 700); w.set_border_width(14)
    p = Gtk.CssProvider(); p.load_from_data(CouleurCava.teinter(CSS))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    w.connect("destroy", Gtk.main_quit)
    w.connect("key-press-event", lambda _w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else None)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); w.add(box)
    entry = Gtk.Entry(); entry.set_text(texte_init); box.pack_start(entry, False, False, 0)

    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    contenu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    sc.add(contenu); box.pack_start(sc, True, True, 0)

    mes_polices = polices_disponibles(); collection = [p for p in polices_collection() if p not in mes_polices]
    polices = list(mes_polices)
    etat = {"timer": None}
    cache = {}
    taille0, larg0 = prefs_lire()
    etat["taille"], etat["largeur"] = taille0, larg0

    barre = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    ligne_t = Gtk.Box(spacing=6); ligne_l = Gtk.Box(spacing=6)
    barre.pack_start(ligne_t, False, False, 0); barre.pack_start(ligne_l, False, False, 0)
    ligne_t.pack_start(Gtk.Label(label="Taille de l'ASCII"), False, False, 4)
    btn_t = {}
    for nom_t in TAILLES:
        b = Gtk.ToggleButton(label=nom_t); btn_t[nom_t] = b
        b.set_active(nom_t == etat["taille"]); ligne_t.pack_start(b, False, False, 0)
    ligne_l.pack_start(Gtk.Label(label="Largeur max"), False, False, 4)
    btn_l = {}
    for v in LARGEURS:
        b = Gtk.ToggleButton(label=str(v) if v else "Aucune"); btn_l[v] = b
        b.set_active(v == etat["largeur"]); ligne_l.pack_start(b, False, False, 0)
    ligne_p = Gtk.Box(spacing=6); barre.pack_start(ligne_p, False, False, 0)
    ligne_p.pack_start(Gtk.Label(label="Polices ASCII"), False, False, 4)
    b_mes = Gtk.ToggleButton(label=f"Mes polices ({len(mes_polices)})"); b_mes.set_active(True)
    b_col = Gtk.ToggleButton(label=f"Collection ({len(collection)})"); b_col.set_tooltip_text("376 polices de plus (~/.local/share/figlet) · plus lent à afficher")
    for b in (b_mes, b_col): ligne_p.pack_start(b, False, False, 0)
    def choisir_p(col):
        polices[:] = (collection if col else mes_polices)
        for b, on in ((b_mes, not col), (b_col, col)):
            b.handler_block_by_func(on_p); b.set_active(on); b.handler_unblock_by_func(on_p)
        reconstruire()
    def on_p(b): choisir_p(b is b_col if b.get_active() else b is not b_col)
    for b in (b_mes, b_col): b.connect("toggled", on_p)
    box.pack_start(barre, False, False, 0)
    box.reorder_child(barre, 1)

    def choisir_t(nom_t):
        etat["taille"] = nom_t
        for k, b in btn_t.items(): b.handler_block_by_func(on_t); b.set_active(k == nom_t); b.handler_unblock_by_func(on_t)
        prefs_ecrire(etat["taille"], etat["largeur"]); reconstruire()
    def choisir_l(v):
        etat["largeur"] = v
        for k, b in btn_l.items(): b.handler_block_by_func(on_l); b.set_active(k == v); b.handler_unblock_by_func(on_l)
        prefs_ecrire(etat["taille"], etat["largeur"]); reconstruire()
    def on_t(b):
        if b.get_active(): choisir_t(b.get_label())
        else: choisir_t(etat["taille"])
    def on_l(b):
        if b.get_active(): choisir_l(next(k for k, x in btn_l.items() if x is b))
        else: choisir_l(etat["largeur"])
    for b in btn_t.values(): b.connect("toggled", on_t)
    for b in btn_l.values(): b.connect("toggled", on_l)

    def ligne(nom, rendu, ascii_art=False):
        l = Gtk.Box(spacing=10)
        nl = Gtk.Label(label=nom, xalign=0); nl.get_style_context().add_class("nom-style"); nl.set_size_request(150, -1)
        rl = Gtk.Label(label=rendu, xalign=0); rl.set_selectable(True)
        rl.set_line_wrap(not ascii_art); rl.get_style_context().add_class("rendu-ascii" if ascii_art else "rendu")
        bt = Gtk.Button(label="📋"); bt.connect("clicked", lambda _b, t=rendu: copier_texte(t))
        l.pack_start(nl, False, False, 0); l.pack_start(rl, True, True, 0); l.pack_end(bt, False, False, 0)
        return l

    def reconstruire():
        pos = sc.get_vadjustment().get_value()
        for enfant in contenu.get_children(): contenu.remove(enfant)
        t = entry.get_text() or "SICA ROOT"
        titre = Gtk.Label(label="✨ Unicode", xalign=0); titre.get_style_context().add_class("titre-section")
        contenu.pack_start(titre, False, False, 4)
        for nom, fn in STYLES_UNICODE:
            contenu.pack_start(ligne(nom, fn(t)), False, False, 0)
        contenu.pack_start(Gtk.Separator(), False, False, 8)
        titre2 = Gtk.Label(label="🔠 ASCII (polices toilet)", xalign=0); titre2.get_style_context().add_class("titre-section")
        contenu.pack_start(titre2, False, False, 4)
        if not polices:
            contenu.pack_start(Gtk.Label(label="toilet n'a pas de polices installées (sudo apt install toilet-fonts)", xalign=0), False, False, 0)
        n = 0
        voulu = TAILLES.index(etat["taille"])
        for pol in polices:
            cle = (pol, t)
            if cle not in cache: cache[cle] = rendu_toilet(pol, t)
            base = cache[cle]
            if not base: continue
            i = voulu
            while True:
                r = rendre(base, i); lignes = r.split("\n"); cols = max(len(x) for x in lignes)
                if i == 0 or not etat["largeur"] or cols <= etat["largeur"]: break
                i -= 1
            note = f"  (réduit à {TAILLES[i]})" if i < voulu else ""
            if etat["largeur"] and cols > etat["largeur"]: note += "  ⚠ trop large"
            nom = f"{pol}\n{len(lignes)} l., {cols} col.{note}"
            contenu.pack_start(ligne(nom, r, ascii_art=True), False, False, 0); n += 1
        contenu.show_all()
        GLib.idle_add(lambda: sc.get_vadjustment().set_value(pos) and False)
        return False

    def on_changed(_e):
        if etat["timer"]: GLib.source_remove(etat["timer"])
        etat["timer"] = GLib.timeout_add(250, reconstruire)

    entry.connect("changed", on_changed)
    reconstruire()
    w.show_all(); entry.grab_focus()
    Gtk.main()

if __name__ == "__main__":
    fenetre(" ".join(sys.argv[1:]) or "SICA ROOT")
