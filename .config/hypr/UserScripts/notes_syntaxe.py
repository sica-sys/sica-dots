#!/usr/bin/env python3
"""📝 Syntaxe des Notes, sans fenêtre : priorités 1!, cases - [ ], ~~barré~~, {rouge: mot}, :::blocs, ✏️ dessins (cadres, bulles, flèches),
@demain 14h · ^début · @@lieu · ~durée · rem:rappel · @chaque…
Utilisé par Notes.py · vérifié par tests/test_notes.py (lancer : bash ~/.config/hypr/UserScripts/tests/lancer.sh)"""
import re, unicodedata, datetime as dt

TAG_RE = re.compile(r"(?<![\w#&/])#([^\W\d_][\w-]*)")   # #cyber, #shopping, #idées-config (pas « # Titre »)
PRIO_RE = re.compile(r"(?:^|(?<=\s))([1-5])!\s*$")          # « … 1! » en fin de ligne
PRIOS = {"1": ("🟥", "Urgent", "#ff5c5c", "#3b1d27"), "2": ("🟧", "Important", "#ff9f43", "#3a2a1f"),
         "3": ("🟨", "Normal", "#f5c66d", "#36321f"), "4": ("🟩", "Plus tard", "#5fd7a0", "#1d3528"),
         "5": ("🟦", "Quand j'ai le temps", "#4f9cf9", "#1d2a3d")}
CASE_RE = re.compile(r"^(\s*)[-*+]\s\[([ xX])\]\s?(.*)$")
COMMENT_RE = re.compile(r"<!--.*?-->")                     # 💬 commentaire caché (gris, ignoré par SP/IA)

# ── échéance façon cfait : @date  ^début  @@lieu  ~durée  rem:rappel  @chaque… ──
RE_LIEU  = re.compile(r"(?<![\S@])@@([\w:.\-éèàâêûôîçÉÈÀ]+)")
RE_DUREE = re.compile(r"(?<!\S)~(\d+(?:[.,]\d+)?)(min|m|h|j|d|sem|w)(\d{1,2})?\b")
RE_RAPPEL= re.compile(r"(?<!\S)rem:((?:in\s+|dans\s+|\+)?[0-9a-zA-Z:hH/_.\-]+)")
RE_START = re.compile(r"(?<![\S@])\^(\S+)")
RE_RECUR = re.compile(r"(?<![\S@])@(?:chaque|every|tous\s+les|quotidien|journalier|hebdo\w*|mensuel|annuel|daily|weekly|monthly|yearly)(?:\s+[\wé,]+)?", re.I)
RE_DUE   = re.compile(r"(?<![\S@])@(?!@)(?!chaque\b|every\b|tous\b|quotidien|journalier|hebdo|mensuel|annuel|daily\b|weekly\b|monthly\b|yearly\b)([^\s@][\w'’/.\-]*)(?:\s+(\d{1,2}(?::\d{2}|[hH]\d{0,2})?(?:\s?[ap]m)?)(?![!\w]))?", re.I)
RE_PRIO2 = re.compile(r"(?<!\S)!([1-5])\b")               # on accepte aussi !1 (comme cfait), en plus de 1!
JOURS = {"lundi":0,"mardi":1,"mercredi":2,"jeudi":3,"vendredi":4,"samedi":5,"dimanche":6,
         "monday":0,"tuesday":1,"wednesday":2,"thursday":3,"friday":4,"saturday":5,"sunday":6,
         "lun":0,"mar":1,"mer":2,"jeu":3,"ven":4,"sam":5,"dim":6,"mon":0,"tue":1,"wed":2,"thu":3,"fri":4,"sat":5,"sun":6}

COULEUR_RE = re.compile(r"\{(rouge|vert|jaune|bleu): ?([^{}\n]+)\}")   # 🎨 {rouge: mot} · {vert: …} · {jaune: …} · {bleu: …}

WIKI_RE = re.compile(r"\[\[([^\[\]\n]+)\]\]")                  # 🔗 [[page]] : Ctrl+clic = ouvrir ou créer la page
BLOC_RE = re.compile(r"^:{3,}\s*(rouge|vert|jaune|bleu|violet|gris)?\s*(.*?)\s*$")   # ▭ :::bleu Titre … :::
BLOCS = {"rouge": ("#3b1d27", "#ff6b6b"), "vert": ("#1d3528", "#5fd7a0"), "jaune": ("#36321f", "#f5c66d"),
         "bleu": ("#1d2a3d", "#4f9cf9"), "violet": ("#2d2145", "#c678dd"), "gris": ("#262436", "#9a94b8")}

SEP_RE = re.compile(r"^\s*-{3,}\s*(rouge|vert|jaune|bleu|violet|gris)?\s*(.*?)\s*$")   # ➖ --- · ---rouge · --- Titre · ---vert Titre
SEPC = dict(BLOCS); SEPC[""] = ("#262b4a", "#7aa2f7")                                    # couleur de fond, couleur du trait / du titre
TERM_RE = re.compile(r"^---gris ✓ Terminé(?: \((\d+)\))?\s*$")                           # ligne qui range les tâches terminées
BARRE_RE = re.compile(r"~~([^~\n]+)~~")                                                  # ~~barré en rouge~~
RE_LIEU_TXT = r"[\w:.\-éèàâêûôîçÉÈÀ]"

def sans_comment(t): return BARRE_RE.sub(r"\1", COULEUR_RE.sub(r"\2", COMMENT_RE.sub("", t))).replace("🚩", "")

def _fait(l):
    m = CASE_RE.match(l); return bool(m and m.group(2) in "xX")

def fin_term(lignes, m):
    """index de la dernière tâche terminée rangée sous la ligne « Terminé » (index m)"""
    k = m
    while k + 1 < len(lignes) and _fait(lignes[k + 1]): k += 1
    return k

def terminer(lignes, i):
    """lignes[i] (une case de 1er niveau) vient d'être cochée : on la range sous « ✓ Terminé (n) » tout en bas (créée si besoin)"""
    L = list(lignes); l = L.pop(i)
    m = next((k for k, x in enumerate(L) if TERM_RE.match(x)), None)
    if m is None:
        while L and not L[-1].strip(): L.pop()
        return L + ["", "---gris ✓ Terminé (1)", l]
    k = fin_term(L, m); L.insert(k + 1, l)
    L[m] = "---gris ✓ Terminé (%d)" % (k + 1 - m)
    return L

def reactiver(lignes, i, orig=None):
    """lignes[i] (rangée sous « Terminé ») vient d'être décochée : retour à sa place d'avant si on la connaît, sinon juste au-dessus de « Terminé »"""
    L = list(lignes); l = L.pop(i)
    m = next(k for k, x in enumerate(L) if TERM_RE.match(x))
    n = fin_term(L, m) - m
    if n == 0:
        del L[m]
        if m > 0 and not L[m - 1].strip(): del L[m - 1]; m -= 1
    else: L[m] = "---gris ✓ Terminé (%d)" % n
    cible = orig if (orig is not None and 0 <= orig <= m) else m
    L.insert(min(cible, len(L)), l)
    return L

def progres(txt):
    """(cases cochées, cases en tout) de la note"""
    f = t = 0
    for l in txt.split("\n"):
        m = CASE_RE.match(l)
        if m: t += 1; f += 1 if m.group(2) in "xX" else 0
    return f, t

def barre_prog(f, t, n=5):
    k = round(n * f / t) if t else 0
    return "▰" * k + "▱" * (n - k)

def diff_texte(old, new):
    """(début, fin dans old, texte de remplacement) : on ne remplace que la partie qui change"""
    p = 0
    while p < len(old) and p < len(new) and old[p] == new[p]: p += 1
    q = 0
    while q < len(old) - p and q < len(new) - p and old[-1 - q] == new[-1 - q]: q += 1
    return p, len(old) - q, new[p:len(new) - q]

def parse_heure(s):
    if not s: return None
    s=s.strip().lower(); ap=""
    if s.endswith("am") or s.endswith("pm"): ap=s[-2:]; s=s[:-2].strip()
    m=re.match(r"^(\d{1,2})(?:[:h](\d{1,2})?)?$", s)
    if not m: return None
    h=int(m.group(1)); mi=int(m.group(2) or 0)
    if ap=="pm" and h<12: h+=12
    if ap=="am" and h==12: h=0
    return (h%24, mi%60)

def parse_jour(tok, base=None):
    base=base or dt.date.today(); t=tok.strip().lower().replace("’","").replace("'","").rstrip(".,")
    if t in ("aujourdhui","ajd","today","auj","now","maintenant"): return base
    if t in ("demain","tomorrow","dem"): return base+dt.timedelta(days=1)
    if t in ("apres-demain","après-demain","apresdemain","aprèsdemain","aprèsdemain","dayaftertomorrow"): return base+dt.timedelta(days=2)
    if t in JOURS:
        d=(JOURS[t]-base.weekday())%7; return base+dt.timedelta(days=d or 7)
    m=re.match(r"^(\d+)(j|jour|jours|d|sem|semaine|semaines|w|mois|mo|an|ans|y)$", t)
    if m:
        n=int(m.group(1)); u=m.group(2)
        if u.startswith(("j","d")): return base+dt.timedelta(days=n)
        if u.startswith(("sem","w")): return base+dt.timedelta(weeks=n)
        if u.startswith("mo") or u=="mois": return base+dt.timedelta(days=30*n)
        return base+dt.timedelta(days=365*n)
    try: return dt.date.fromisoformat(t)
    except ValueError: pass
    m=re.match(r"^(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?$", t)
    if m:
        d,mo=int(m.group(1)),int(m.group(2)); y=m.group(3)
        y=int(y)+(2000 if y and int(y)<100 else 0) if y else base.year
        try:
            r=dt.date(y,mo,d)
            if not m.group(3) and r<base: r=dt.date(y+1,mo,d)
            return r
        except ValueError: return None
    return None

def analyser(ligne):
    """une ligne -> (titre propre, infos). infos : date, heure, debut, lieu, duree_min, rappel, recur, prio"""
    flag="🚩" in ligne
    l=sans_comment(ligne); info={"flag":flag,"date":None,"heure":None,"debut":None,"lieu":None,"duree_min":None,"rappel":None,"recur":None,"prio":None}
    m=RE_LIEU.search(l)
    if m: info["lieu"]=m.group(1).replace("_"," "); l=l[:m.start()]+l[m.end():]
    m=RE_DUREE.search(l)
    if m:
        v=float(m.group(1).replace(",",".")); u=m.group(2)
        info["duree_min"]=int(v*{"min":1,"m":1,"h":60,"j":1440,"d":1440,"sem":10080,"w":10080}[u]) + (int(m.group(3)) if m.group(3) and u == "h" else 0)
        l=l[:m.start()]+l[m.end():]
    rs=[m.group(1) for m in RE_RAPPEL.finditer(l)][:3]      # jusqu'à 3 rappels sur la même ligne
    if rs: info["rappel"]=rs[0]; info["rappels"]=rs; l=RE_RAPPEL.sub("",l)
    m=RE_START.search(l)
    if m: info["debut"]=parse_jour(m.group(1)); l=l[:m.start()]+l[m.end():]
    m=RE_RECUR.search(l)
    if m: info["recur"]=m.group(0).lstrip("@").strip(); l=l[:m.start()]+l[m.end():]
    m=RE_DUE.search(l)
    if m:
        info["date"]=parse_jour(m.group(1)); 
        if m.group(2): info["heure"]=parse_heure(m.group(2))
        l=l[:m.start()]+l[m.end():]
    for rx in (PRIO_RE, RE_PRIO2):
        m=rx.search(l)
        if m: info["prio"]=m.group(1); l=l[:m.start()]+l[m.end():]
    titre=re.sub(r"^\s*(#{1,3}\s+|[-*+•]\s(\[[ xX]\]\s?)?|\d+[.)]\s|>\s?)","",l).strip()
    titre=re.sub(r"\s{2,}"," ",titre)
    return titre, info

REL_RE = re.compile(r"^(?:in\s*|dans\s*|\+)(\d+)\s*(m|min|h|j|d|sem|w)$", re.I)

def delta_de(n, u):
    u=u.lower(); n=int(n)
    return dt.timedelta(minutes=n) if u in("m","min") else dt.timedelta(hours=n) if u=="h" else dt.timedelta(days=n) if u in("j","d") else dt.timedelta(weeks=n)

def rappel_datetime(info, t0=None, r=None):
    """quand déclencher la notification : rem:1h = 1 h AVANT l'échéance · rem:8:00 = à 8h · rem:in 2m = 2 min après t0 (le moment où tu l'as écrit)"""
    r=r or info.get("rappel")
    if not r: return None
    mr=REL_RE.match(r.strip())
    if mr: return (t0 or dt.datetime.now()) + delta_de(mr.group(1), mr.group(2))
    if "_" in r:                                         # rem:29/10_14h = le 29/10 à 14h
        j,h=r.split("_",1); dj=parse_jour(j); hh=parse_heure(h)
        return dt.datetime.combine(dj, dt.time(hh[0],hh[1])) if dj and hh else None
    base_date=info.get("date") or dt.date.today()
    h,mi=info.get("heure") or (9,0); echeance=dt.datetime.combine(base_date, dt.time(h,mi))
    m=re.match(r"^(\d+)(m|min|h|j|d|sem|w)$", r)
    if m: return echeance-delta_de(m.group(1), m.group(2))
    he=parse_heure(r)
    if he: return dt.datetime.combine(base_date, dt.time(he[0],he[1]))
    d=parse_jour(r)
    if d: return dt.datetime.combine(d, dt.time(9,0))
    return None

def jolie_echeance(info):
    JM=["janv.","févr.","mars","avril","mai","juin","juil.","août","sept.","oct.","nov.","déc."]
    JS=["lun.","mar.","mer.","jeu.","ven.","sam.","dim."]
    out=[]
    if info.get("date"):
        d=info["date"]; s=f"📅 {JS[d.weekday()]} {d.day} {JM[d.month-1]}"
        if info.get("heure"): s+=f" {info['heure'][0]:02d}:{info['heure'][1]:02d}"
        out.append(s)
    if info.get("recur"): out.append("🔁 "+info["recur"])
    if info.get("lieu"): out.append("📍 "+info["lieu"])
    if info.get("duree_min"):
        d=info["duree_min"]; out.append("⏱ "+(f"{d//60}h{d%60:02d}" if d>=60 else f"{d} min"))
    for r in (info.get("rappels") or ([info["rappel"]] if info.get("rappel") else [])):
        mr=REL_RE.match(r.strip()); rd=rappel_datetime(info, None, r)
        out.append("⏰ "+(f"dans {mr.group(1)} {mr.group(2)}" if mr else rd.strftime("%d/%m %H:%M") if rd else r))
    return "  ·  ".join(out)

def lire(p):
    try: return open(p, encoding="utf-8").read()
    except OSError: return ""

def prio_de(txt):
    ps = [m.group(1) for l in txt.splitlines() if not re.match(r"\s*[-*+]\s\[[xX]\]", l) for m in [PRIO_RE.search(l)] if m]
    return min(ps) if ps else None

def sans_prio(t):
    return PRIO_RE.sub("", t).rstrip()

# ── ✏️ Dessiner (comme Espace d de Neovim, nvim/lua/formes.lua) : cadres, bulles, titre, lignes, flèches auto ──
CADRES = {"simple": "┌─┐│└┘", "arrondi": "╭─╮│╰╯", "double": "╔═╗║╚╝", "gras": "┏━┓┃┗┛"}
DESSIN_RE = re.compile(r"[─━═│┃║┌┐└┘╭╮╰╯╔╗╚╝┏┓┗┛┬┴├┤┼┄▸]|^\s*○\s*$")   # lignes affichées en police à chasse fixe
FLECHES_AUTO = {("-", ">"): "→", ("=", ">"): "⇒", ("<", "-"): "←", ("←", ">"): "↔"}   # « <-> » : « <- » devient ← puis « ←> » devient ↔

def largeur(t):
    """largeur à l'écran (un emoji ou un caractère chinois prend 2 cases)"""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 0 if unicodedata.combining(c) else 1 for c in t)

def _preparer(lignes):
    """enlève le retrait commun (remis après) et les espaces de fin → (textes, largeur max, retrait)"""
    pleines = [l for l in lignes if l.strip()]
    ret = min((len(l) - len(l.lstrip(" ")) for l in pleines), default=0)
    txt = [l[ret:].rstrip() for l in lignes]
    return txt, max([largeur(x) for x in txt] + [0]), " " * ret

def _bourrer(t, w): return t + " " * (w - largeur(t))

def dessin_cadre(lignes, style="simple"):
    c = CADRES[style]; txt, w, ret = _preparer(lignes); w = max(w, 6)
    return [ret + x for x in [c[0] + c[1] * (w + 2) + c[2]] + [f"{c[3]} {_bourrer(t, w)} {c[3]}" for t in txt] + [c[4] + c[1] * (w + 2) + c[5]]]

def dessin_bulle(lignes, parole=True):
    txt, w, ret = _preparer(lignes); w = max(w, 4)
    out = ["╭" + "─" * (w + 2) + "╮"] + [f"│ {_bourrer(t, w)} │" for t in txt]
    out += ["╰─┬" + "─" * w + "╯", "  ╰─▸"] if parole else ["╰─" + "─" * w + "─╯", "  ○", "   ○"]
    return [ret + x for x in out]

def dessin_titre(lignes):
    txt, _, ret = _preparer(lignes); t = " ".join(x for x in txt if x).upper() or "TITRE"; w = largeur(t) + 6
    return [ret + x for x in ("╔" + "═" * w + "╗", "║   " + t + "   ║", "╚" + "═" * w + "╝")]

def dessin_ligne(car="─", n=40): return car * n

def fleche_auto(avant, car):
    """on tape « car » après le texte « avant » (même ligne) → (nb de caractères à remplacer, flèche) ou None
    -> → · => ⇒ · <- ← · <-> ↔ · jamais dans du `code`"""
    if not avant or avant.count("`") % 2: return None
    f = FLECHES_AUTO.get((avant[-1], car))
    return (1, f) if f else None
