#!/usr/bin/env python3
"""🧮 Carnet de calcul (Super+Alt+C → 1re ligne) — façon NerdCalci / Numi, en français
À gauche on écrit, à droite les résultats se calculent pendant qu'on tape.
  loyer = 650              → une variable (en violet), réutilisable plus bas
  total * 12               → calcul avec les variables
  20 € en $ · 1,5 Go en Mo · 25 % de total · 2h30 en min   → comme la calculatrice rapide (moteur qalc)
  somme · moyenne          → des lignes au-dessus (jusqu'à la ligne vide)
  ans                      → le résultat de la ligne juste au-dessus
  # texte                  → commentaire
Carnets dans ~/Notes/Calculs/ (enregistrés tout seuls) · clic sur un résultat = copié · Échap = fermer"""
import os, re, ast, math, sys, subprocess, operator, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

DOSSIER = os.path.expanduser("~/Notes/Calculs"); os.makedirs(DOSSIER, exist_ok=True)
CONF = os.path.expanduser("~/.config/carnet-calcul"); os.makedirs(CONF, exist_ok=True)
GLib.set_prgname("carnet-calcul")
V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
EXEMPLE = """# 🧮 Exemple — tape à gauche, les résultats arrivent à droite
loyer = 650
courses = 280 + 45,50
abonnements = 12,99 + 9,99 + 5
total = loyer + courses + abonnements
total * 12

20 € en $
1,5 Go en Mo
25 % de total
2h30 en min

10
20
30
somme
moyenne
ans * 2
"""
AIDE = [
    ("Variables", [("loyer = 650", "crée la variable loyer (en violet)"), ("total = loyer + 300", "une variable peut utiliser les autres"),
                   ("total * 12", "si tu changes loyer, tout se recalcule")]),
    ("Calculs", [("12,5 + 3 × 2", "virgule ou point · × ÷ * / marchent"), ("2^10", "puissance"), ("sqrt(144)", "racine · aussi sin, cos, log, ln, abs, round, pi")]),
    ("Pourcentages", [("25 % de 1840", "25 % d'un nombre"), ("100 + 20 %", "ajouter 20 %"), ("80 - 15 %", "retirer 15 %")]),
    ("Conversions", [("20 € en $", "devises (taux du jour)"), ("5 km en miles", "distances"), ("1,5 Go en Mo", "tailles"),
                     ("72 °F en °C", "températures"), ("2h30 en min", "durées")]),
    ("Mots spéciaux", [("somme", "additionne les lignes au-dessus (jusqu'à une ligne vide)"), ("moyenne", "pareil, en moyenne"),
                       ("ans", "le résultat de la ligne juste au-dessus")]),
    ("Divers", [("# mon commentaire", "ligne ignorée (en gris)"), ("ligne vide", "sépare les blocs pour somme / moyenne"),
                ("clic sur un résultat", "copié dans le presse-papier")]),
]
VAR_RE = re.compile(r"^\s*([A-Za-zÀ-ÖØ-öø-ÿ_][\wÀ-ÖØ-öø-ÿ]*)\s*=(?!=)\s*(.+)$")
SPECIAUX = {"somme", "moyenne", "ans"}

CSS = b"""
window { background-color: rgba(23, 21, 34, 0.90); color: #e8e6f0; }
label { color: #e8e6f0; }
.titre { font-size: 17px; font-weight: 800; }
.muted { color: #9a94b8; font-size: 12px; }
.carte { background-color: alpha(white, 0.04); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
textview, textview text { background-color: transparent; color: #e8e6f0; font-family: monospace; font-size: 15px; caret-color: #c678dd; }
.resultats text { color: #5fd7a0; }
button, combobox button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
         border-radius: 8px; box-shadow: none; text-shadow: none; padding: 3px 10px; }
button:hover { background-color: alpha(#4f9cf9, 0.2); }
entry { background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#c678dd, 0.5); border-radius: 8px; }
popover, popover.background { background-color: rgba(30, 27, 45, 0.97); border: 1px solid alpha(#c678dd, 0.5); border-radius: 10px; }
.aide-titre { color: #c678dd; font-weight: bold; font-size: 13px; }
.aide-ex { font-family: monospace; color: #5fd7a0; }
.aide-txt { color: #b9b4d4; font-size: 12px; }
"""

# ───────────── calcul ─────────────
def vers_qalc(t):
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)
    t = re.sub(r"\s(en|vers|=>|->)\s", " to ", t)
    t = re.sub(r"%\s*(de|du|des|d’|d')\s*", "% * ", t)
    t = t.replace("€", "EUR").replace("$", "USD").replace("£", "GBP").replace("¥", "JPY").replace("×", "*").replace("÷", "/")
    t = re.sub(r"\b(\d+(?:\.\d+)?)\s*h\s*(\d+)\b", r"\1 h + \2 min", t)
    for a, b in (("To", "TB"), ("Go", "GB"), ("Mo", "MB"), ("Ko", "kB"), ("ko", "kB")): t = re.sub(rf"\b{a}\b", b, t)
    for a, b in ((r"jours?", "d"), (r"heures?", "h"), (r"semaines?", "week"), (r"ans?", "year")): t = re.sub(rf"\b{a}\b", b, t)
    return t

def en_francais(r):
    r = re.sub(r"^(≈|=)\s*", "", r.strip())
    r = re.sub(r" ?\bUSD\b", " $", r); r = re.sub(r" ?\bEUR\b", " €", r); r = re.sub(r" ?\bGBP\b", " £", r)
    for a, b in (("TB", "To"), ("GB", "Go"), ("MB", "Mo"), ("kB", "Ko")): r = re.sub(rf"\b{a}\b", b, r)
    return re.sub(r"(\d)\.(\d)", r"\1,\2", r)

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
       ast.USub: operator.neg, ast.UAdd: operator.pos}
FONCS = {"sqrt": math.sqrt, "racine": math.sqrt, "sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)),
         "tan": lambda x: math.tan(math.radians(x)), "log": math.log10, "ln": math.log, "abs": abs, "round": round, "arrondi": round}
CONSTS = {"pi": math.pi, "π": math.pi, "e": math.e}

def eval_simple(t):
    """calcul pur (rapide, sans qalc) · None si ce n'est pas un calcul simple"""
    t = re.sub(r"(\d),(\d)", r"\1.\2", t).replace("×", "*").replace("÷", "/").replace("^", "**")
    if not re.fullmatch(r"[\d\s.+\-*/()a-zπ,]*", t) or "%" in t: return None
    try: n = ast.parse(t, mode="eval")
    except SyntaxError: return None
    def ev(x):
        if isinstance(x, ast.Expression): return ev(x.body)
        if isinstance(x, ast.Constant) and isinstance(x.value, (int, float)): return x.value
        if isinstance(x, ast.BinOp) and type(x.op) in OPS: return OPS[type(x.op)](ev(x.left), ev(x.right))
        if isinstance(x, ast.UnaryOp) and type(x.op) in OPS: return OPS[type(x.op)](ev(x.operand))
        if isinstance(x, ast.Name) and x.id in CONSTS: return CONSTS[x.id]
        if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in FONCS and len(x.args) in (1, 2):
            return FONCS[x.func.id](*[ev(a) for a in x.args])
        raise ValueError
    try:
        v = ev(n)
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    except Exception: return None

CACHE = {}
def qalc(expr):
    if expr in CACHE: return CACHE[expr]
    try: out = subprocess.run(["qalc", "-t", "--", expr], capture_output=True, text=True, timeout=6,
                              env=dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")).stdout.strip().splitlines()
    except Exception: out = []
    r = out[-1] if out else ""
    r = None if (not r or re.search(r"error|erreur|warning|avertissement", r, re.I)) else re.sub(r"^(≈|=)\s*", "", r)
    CACHE[expr] = r; return r

def joli(v):
    """nombre → texte français : 12 041,76"""
    if abs(v) >= 1e15 or (v != 0 and abs(v) < 1e-6): return f"{v:.6g}".replace(".", ",")
    s = f"{v:,.10f}".rstrip("0").rstrip(".")
    return s.replace(",", " ").replace(".", ",")

def nombre_de(r):
    """valeur numérique d'un résultat qalc (sans unité) ou None"""
    try: return float(r.replace(" ", "").replace(",", ""))
    except Exception: return None

def calculer(lignes):
    """[(texte_affiché, type)] pour chaque ligne · type : val / var / err / '' · + noms des variables"""
    env, res, bloc, ans = {}, [], [], None
    for l in lignes:
        s = l.strip()
        if not s: res.append(("", "")); bloc = []; continue
        if s.startswith("#") or s.startswith("//"): res.append(("", "")); continue
        nom, expr = None, s
        m = VAR_RE.match(s)
        if m and m.group(1).lower() not in SPECIAUX: nom, expr = m.group(1), m.group(2)
        low = expr.strip().lower()
        val, txt = None, None
        if low in ("somme", "moyenne"):
            if bloc: val = sum(bloc) if low == "somme" else sum(bloc) / len(bloc)
        else:
            e = re.sub(r"\bans\b", f"({ans})" if ans is not None else "ans", expr)
            for k in sorted(env, key=len, reverse=True):
                e = re.sub(rf"(?<![\wÀ-ÿ]){re.escape(k)}(?![\wÀ-ÿ])", f"({env[k]})", e)
            val = eval_simple(e)
            if val is None:
                r = qalc(vers_qalc(e))
                if r is not None:
                    v = nombre_de(r)
                    if v is not None: val = v
                    else: txt = en_francais(r); env_val = r
        if val is not None:
            txt = joli(val); env_val = repr(val); ans = env_val
            if low not in ("somme", "moyenne"): bloc.append(val)
        elif txt is not None:
            ans = env_val
        if txt is None: res.append(("?", "err")); continue
        if nom: env[nom] = env_val
        res.append((txt, "var" if nom else "val"))
    return res, set(env)

# ───────────── fenêtre ─────────────
class Carnet:
    def __init__(self):
        p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(CSS))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.win = Gtk.Window(title="Carnet de calcul"); self.win.set_default_size(900, 620)
        v = self.win.get_screen().get_rgba_visual()
        if v: self.win.set_visual(v)
        self.win.connect("destroy", self.quitter)
        self.win.connect("key-press-event", lambda w, e: self.quitter() if e.keyval == Gdk.KEY_Escape else False)
        self.fichier = None; self.charge = False; self.att_calc = None; self.att_save = None
        box = Gtk.Box(orientation=V, spacing=10); box.set_border_width(16); self.win.add(box)

        haut = Gtk.Box(spacing=6)
        haut.pack_start(self.c(Gtk.Label(label="🧮  Carnet de calcul", xalign=0), "titre"), False, False, 0)
        self.choix = Gtk.ComboBoxText(); self.choix.connect("changed", self.change_carnet)
        haut.pack_start(self.choix, False, False, 8)
        nv = Gtk.MenuButton(label="➕  Nouveau"); nv.set_popover(self.pop_nouveau(nv)); haut.pack_start(nv, False, False, 0)
        nv.set_tooltip_text("Créer un nouveau carnet (Budget, Courses…)"); self.choix.set_tooltip_text("Changer de carnet")
        aide = Gtk.MenuButton(label="❓  Aide"); aide.set_popover(self.pop_aide(aide)); haut.pack_end(aide, False, False, 0)
        aide.set_tooltip_text("Tous les exemples de syntaxe (variables, %, conversions, somme…)")
        gd = Gtk.Button(label="📖"); gd.set_tooltip_text("La page du guide sur la calculatrice et le carnet")
        gd.connect("clicked", lambda *_: subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "Guide.py"), "calcul"], start_new_session=True))
        haut.pack_end(gd, False, False, 0)
        ds = Gtk.Button(label="📂"); ds.set_tooltip_text("Dossier des carnets (~/Notes/Calculs)")
        ds.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", DOSSIER])); haut.pack_end(ds, False, False, 0)
        if os.environ.get("MENU_RETOUR"):
            rt = Gtk.Button(label="↩️  Retour"); rt.connect("clicked", lambda *_: (subprocess.Popen(["setsid", "-f", "bash", "-c", os.environ["MENU_RETOUR"]]), self.quitter()))
            haut.pack_end(rt, False, False, 0)
        box.pack_start(haut, False, False, 0)

        # deux colonnes alignées ligne à ligne, dans un seul défilement
        self.ed = Gtk.TextView(); self.ed.set_wrap_mode(Gtk.WrapMode.NONE); self.ed.set_left_margin(10); self.ed.set_hexpand(True)
        self.buf = self.ed.get_buffer(); self.buf.connect("changed", self.modifie)
        self.res = self.c(Gtk.TextView(), "resultats"); self.res.set_editable(False); self.res.set_cursor_visible(False)
        self.res.set_justification(Gtk.Justification.RIGHT); self.res.set_right_margin(10); self.res.set_size_request(250, -1)
        self.res.connect("button-press-event", self.clic_resultat)
        self.rbuf = self.res.get_buffer()
        self.buf.create_tag("var", foreground="#c678dd", weight=700)
        self.buf.create_tag("varuse", foreground="#c678dd")
        self.buf.create_tag("com", foreground="#6e6888", style=Pango.Style.ITALIC)
        self.buf.create_tag("unite", foreground="#4f9cf9")
        self.buf.create_tag("mot", foreground="#56d6c0", weight=700)
        self.buf.create_tag("num", foreground="#f5c66d")
        self.rbuf.create_tag("var", foreground="#c678dd", weight=700)
        self.rbuf.create_tag("err", foreground="#f0997b")
        sep = Gtk.Separator(orientation=V)
        hb = Gtk.Box(spacing=0); hb.pack_start(self.ed, True, True, 0); hb.pack_start(sep, False, False, 0); hb.pack_start(self.res, False, False, 0)
        sc = Gtk.ScrolledWindow(); sc.add(hb); sc.set_vexpand(True); hb.set_focus_vadjustment(sc.get_vadjustment())
        e = self.c(Gtk.EventBox(), "carte"); bb = Gtk.Box(); bb.set_border_width(8); bb.pack_start(sc, True, True, 0); e.add(bb)
        box.pack_start(e, True, True, 0)
        self.etat = self.c(Gtk.Label(label="", xalign=0), "muted"); self.etat.set_ellipsize(Pango.EllipsizeMode.END)
        box.pack_start(self.etat, False, False, 0)

        self.remplir_choix()
        self.win.show_all(); self.ed.grab_focus()

    @staticmethod
    def c(w, *n):
        for x in n: w.get_style_context().add_class(x)
        return w

    # ── carnets ──
    def carnets(self):
        fs = sorted(f[:-4] for f in os.listdir(DOSSIER) if f.endswith(".txt"))
        if not fs:
            open(os.path.join(DOSSIER, "Exemple.txt"), "w").write(EXEMPLE); fs = ["Exemple"]
        return fs

    def remplir_choix(self, choisir=None):
        try: dernier = open(os.path.join(CONF, "dernier")).read().strip()
        except OSError: dernier = ""
        fs = self.carnets(); choisir = choisir or (dernier if dernier in fs else fs[0])
        self.charge = True; self.choix.remove_all()
        for f in fs: self.choix.append(f, "📒 " + f)
        self.charge = False; self.choix.set_active_id(choisir)

    def change_carnet(self, *_):
        if self.charge: return
        nom = self.choix.get_active_id()
        if not nom: return
        self.enregistrer()
        self.fichier = os.path.join(DOSSIER, nom + ".txt")
        try: t = open(self.fichier, encoding="utf-8").read()
        except OSError: t = ""
        self.charge = True; self.buf.set_text(t); self.charge = False
        open(os.path.join(CONF, "dernier"), "w").write(nom)
        self.recalculer(); self.ed.grab_focus()

    def pop_nouveau(self, ancre):
        pop = Gtk.Popover(relative_to=ancre); b = Gtk.Box(spacing=6); b.set_border_width(8)
        en = Gtk.Entry(placeholder_text="Nom du carnet (ex. Budget)")
        def creer(*_):
            n = re.sub(r"[/\\\\]", "-", en.get_text().strip())
            if not n: return
            f = os.path.join(DOSSIER, n + ".txt")
            if not os.path.exists(f): open(f, "w", encoding="utf-8").write(f"# {n}\n")
            en.set_text(""); pop.popdown(); self.remplir_choix(n)
        en.connect("activate", creer); ok = Gtk.Button(label="Créer"); ok.connect("clicked", creer)
        b.pack_start(en, True, True, 0); b.pack_start(ok, False, False, 0); b.show_all(); pop.add(b)
        return pop

    def pop_aide(self, ancre):
        pop = Gtk.Popover(relative_to=ancre); g = Gtk.Grid(column_spacing=18, row_spacing=4); g.set_border_width(14)
        r = 0
        for titre, exs in AIDE:
            l = self.c(Gtk.Label(label=titre, xalign=0), "aide-titre"); l.set_margin_top(6 if r else 0); g.attach(l, 0, r, 2, 1); r += 1
            for ex, txt in exs:
                g.attach(self.c(Gtk.Label(label=ex, xalign=0, selectable=True), "aide-ex"), 0, r, 1, 1)
                g.attach(self.c(Gtk.Label(label=txt, xalign=0), "aide-txt"), 1, r, 1, 1); r += 1
        g.show_all(); pop.add(g)
        return pop

    # ── calcul et couleurs ──
    def modifie(self, *_):
        if self.charge: return
        if self.att_calc: GLib.source_remove(self.att_calc)
        self.att_calc = GLib.timeout_add(250, self.recalculer)
        if self.att_save: GLib.source_remove(self.att_save)
        self.att_save = GLib.timeout_add(700, self.enregistrer)

    def texte(self):
        return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), True)

    def recalculer(self, *_):
        self.att_calc = None
        lignes = self.texte().split("\n")
        res, noms = calculer(lignes)
        self.rbuf.set_text("")
        for i, (t, typ) in enumerate(res):
            it = self.rbuf.get_end_iter()
            if typ in ("var", "err"): self.rbuf.insert_with_tags_by_name(it, t, typ)
            else: self.rbuf.insert(it, t)
            if i < len(res) - 1: self.rbuf.insert(self.rbuf.get_end_iter(), "\n")
        self.res_lignes = [t for t, _ in res]
        self.couleurs(lignes, noms)
        n = sum(1 for _, t in res if t == "err")
        self.etat.set_text(("🟣 variables : " + " · ".join(sorted(noms)) if noms else "Astuce : loyer = 650 crée une variable · ❓ Aide pour les exemples")
                           + (f"   ·   ⚠️ {n} ligne{'s' if n > 1 else ''} non comprise{'s' if n > 1 else ''} (?)" if n else "")
                           + "   ·   clic sur un résultat = copié")
        return False

    def couleurs(self, lignes, noms):
        b = self.buf; b.remove_all_tags(b.get_start_iter(), b.get_end_iter())
        def tag(n, a, z): b.apply_tag_by_name(n, b.get_iter_at_offset(a), b.get_iter_at_offset(z))
        pos = 0
        mots_noms = sorted(noms, key=len, reverse=True)
        for l in lignes:
            s = l.lstrip()
            if s.startswith("#") or s.startswith("//"): tag("com", pos, pos + len(l))
            else:
                for m in re.finditer(r"\d+(?:[.,]\d+)?", l): tag("num", pos + m.start(), pos + m.end())
                for m in re.finditer(r"[€$£¥%°]|\b(en|vers|de|km|m|cm|kg|g|miles?|Go|Mo|Ko|To|min|h|s|jours?|semaines?|°C|°F)\b", l):
                    tag("unite", pos + m.start(), pos + m.end())
                for m in re.finditer(r"\b(somme|moyenne|ans)\b", l, re.I): tag("mot", pos + m.start(), pos + m.end())
                for k in mots_noms:
                    for m in re.finditer(rf"(?<![\wÀ-ÿ]){re.escape(k)}(?![\wÀ-ÿ])", l): tag("varuse", pos + m.start(), pos + m.end())
                m = VAR_RE.match(l)
                if m and m.group(1).lower() not in SPECIAUX: tag("var", pos + m.start(1), pos + m.end(1))
            pos += len(l) + 1

    def clic_resultat(self, tv, e):
        x, y = tv.window_to_buffer_coords(Gtk.TextWindowType.TEXT, int(e.x), int(e.y))
        r = tv.get_iter_at_location(x, y); it = r[1] if isinstance(r, tuple) else r
        i = it.get_line()
        t = self.res_lignes[i] if i < len(getattr(self, "res_lignes", [])) else ""
        if t and t != "?":
            subprocess.run(["wl-copy"], input=t, text=True); self.etat.set_text(f"📋 « {t} » copié · Ctrl+V pour coller")
        return True

    def enregistrer(self, *_):
        self.att_save = None
        if self.fichier and not self.charge:
            t = self.texte()
            try:
                if t != open(self.fichier, encoding="utf-8").read(): open(self.fichier, "w", encoding="utf-8").write(t)
            except OSError: open(self.fichier, "w", encoding="utf-8").write(t)
        return False

    def quitter(self, *_):
        try: self.enregistrer()
        except Exception: pass
        Gtk.main_quit(); return True

if __name__ == "__main__":
    Carnet(); Gtk.main()
