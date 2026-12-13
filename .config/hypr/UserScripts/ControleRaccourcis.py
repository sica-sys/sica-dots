#!/usr/bin/env python3
"""🔍 Contrôle des raccourcis (Super+Shift+D → Santé → « Contrôler les raccourcis » · s'ouvre tout seul après une mise à jour)
Compare tes raccourcis avec la dernière photo « avant MAJ » et vérifie que chaque script appelé existe encore.
Rien n'est supprimé automatiquement : chaque réparation fait d'abord une photo (Remonter le temps).
  ControleRaccourcis.py           → la fenêtre          --auto → seulement si une MAJ a eu lieu depuis la dernière fois
  ControleRaccourcis.py --json    → résultat brut (test)"""
import os, re, sys, json, glob, shutil, subprocess, time
HOME = os.path.expanduser("~"); H = HOME + "/.config/hypr"; U = H + "/UserScripts"
FICHIERS = [H + "/configs/system_keybinds.lua", H + "/UserConfigs/user_keybinds.lua"]
USER_F = FICHIERS[1]
IGN = H + "/.raccourcis-ignores.json"; STAMP = HOME + "/.cache/raccourcis-stamp"
ORDRE = ["SUPER", "CTRL", "ALT", "SHIFT"]; JOLI = {"SUPER": "Super", "CTRL": "Ctrl", "ALT": "Alt", "SHIFT": "Shift"}

def lire(f):
    try: return open(f, encoding="utf-8", errors="replace").read()
    except OSError: return ""

def analyser(texte):
    """→ [(type, mods, key, bloc, ligne)] pour chaque bind(...) / unbind(...) écrit en clair (lignes commentées ignorées, appels sur plusieurs lignes gérés)."""
    out = []; lignes = texte.split("\n"); n = len(lignes); i = 0
    while i < n:
        m = re.match(r"\s*(bind|unbind)\(", lignes[i])
        if not m or lignes[i].lstrip().startswith("--"): i += 1; continue
        bloc = []; prof = 0; j = i; ferme = False
        while j < n and not ferme:
            l = lignes[j]; bloc.append(l); q = None
            for ch in l:
                if q:
                    if ch == q: q = None
                elif ch in "\"'": q = ch
                elif ch == "(": prof += 1
                elif ch == ")":
                    prof -= 1
                    if prof == 0: ferme = True; break
            j += 1
        txt = "\n".join(bloc)
        a = re.match(r"\s*(?:un)?bind\(\s*\"([^\"]*)\"\s*,\s*\"([^\"]*)\"", txt)
        if a: out.append((m.group(1), a.group(1), a.group(2), txt, i + 1))
        i = j if j > i else i + 1
    return out

def cle(mods, key):
    ms = [x for x in ORDRE if x in mods.upper().split()]
    return "+".join(ms + [key.upper()])
def joli(c):
    p = c.split("+"); k = p[-1]
    return "+".join([JOLI.get(x, x) for x in p[:-1]] + [k.capitalize() if len(k) > 1 else k])

def table(textes):
    """textes = [(fichier, texte)] dans l'ordre de chargement → {clé: [entrées actives]}"""
    t = {}
    for f, txt in textes:
        for typ, mods, key, bloc, ligne in analyser(txt):
            k = cle(mods, key)
            if typ == "unbind": t[k] = []
            else: t.setdefault(k, []).append({"fichier": f, "ligne": ligne, "bloc": bloc, "mods": mods, "key": key})
    return {k: v for k, v in t.items() if v}

def chemins(bloc, home=HOME):
    """chemins de scripts cités dans l'action (en clair uniquement)"""
    res = []
    for m in re.finditer(r"(?:\$HOME|\$\{HOME\}|~)/([^\s\"'\)\\]+\.(?:sh|py|lua))", bloc): res.append(("$HOME/" + m.group(1), home + "/" + m.group(1)))
    for var, base in (("scriptsDir", H + "/scripts"), ("UserScripts", U), ("userScripts", U)):
        for m in re.finditer(r"\$" + var + r"/([^\s\"'\)\\]+\.(?:sh|py|lua))", bloc): res.append(("$" + var + "/" + m.group(1), base + "/" + m.group(1)))
    return res

def cherche(nom):
    for r, ds, fs in os.walk(H):
        ds[:] = [d for d in ds if d not in ("__pycache__", "_to_delete", ".git")]
        if nom in fs: return os.path.join(r, nom)
    return None

def programme(bloc):
    m = re.search(r"exec_cmd\(\s*[\"']([A-Za-z0-9._+-]+)(?:\s|[\"'])", bloc)
    return m.group(1) if m else None

def derniere_photo():
    ds = sorted(glob.glob(HOME + "/Sauvegardes-config/avant-maj/*/"))
    return ds[-1].rstrip("/") if ds else None

def ignores():
    try: return set(json.load(open(IGN)))
    except Exception: return set()

def verifier(home=HOME, photo="auto"):
    cur = table([(f, lire(f)) for f in FICHIERS]); ign = ignores(); pb = []
    for k, es in cur.items():
        for e in es:
            for brut, reel in chemins(e["bloc"], home):
                if not os.path.exists(reel):
                    c = cherche(os.path.basename(reel)); ident = f"lien|{k}|{brut}"
                    if ident in ign: continue
                    pb.append({"type": "lien", "id": ident, "cle": k, "fichier": e["fichier"], "ligne": e["ligne"], "brut": brut, "trouve": c, "titre": "Script introuvable"})
            p = programme(e["bloc"])
            if p and e["fichier"] == USER_F and not shutil.which(p):
                ident = f"prog|{k}|{p}"
                if ident not in ign: pb.append({"type": "prog", "id": ident, "cle": k, "fichier": e["fichier"], "ligne": e["ligne"], "brut": p, "titre": "Programme introuvable"})
        if len(es) > 1 and any(e["fichier"] == USER_F for e in es):
            ident = f"double|{k}"
            if ident not in ign: pb.append({"type": "double", "id": ident, "cle": k, "es": [(e["fichier"], e["ligne"]) for e in es], "titre": "Touche utilisée deux fois", "fichier": es[-1]["fichier"], "ligne": es[-1]["ligne"]})
    ph = derniere_photo() if photo == "auto" else photo
    if ph:
        ancien = table([(f, lire(ph + f[len(HOME):])) for f in FICHIERS])
        for k, es in ancien.items():
            if k in cur: continue
            ident = f"perdue|{k}"
            if ident in ign: continue
            e = es[-1]; pb.append({"type": "perdue", "id": ident, "cle": k, "fichier": e["fichier"], "ligne": e["ligne"], "bloc": e["bloc"], "mods": e["mods"], "key": e["key"], "titre": "Touche perdue", "photo": ph})
    return {"total": len(cur), "problemes": pb, "photo": ph}

# ───────────────────────── actions ─────────────────────────
def photo_avant(): subprocess.run([U + "/SauvegardeConfig.sh", "photo", "force"], capture_output=True)
def ouvrir_ligne(f, l):
    subprocess.Popen(["kitty", "--class", "raccourci-edit", "-e", "bash", "-c", f"${{EDITOR:-nvim}} +{l} '{f}'"], start_new_session=True)
def reparer_lien(p):
    if p["fichier"] != USER_F or not p["trouve"]: return False
    photo_avant(); nouveau = "$HOME/" + os.path.relpath(p["trouve"], HOME)
    L = lire(USER_F).split("\n"); i = p["ligne"] - 1
    for j in range(i, min(i + 12, len(L))):
        if p["brut"] in L[j]: L[j] = L[j].replace(p["brut"], nouveau); break
    else: return False
    open(USER_F, "w").write("\n".join(L)); return True
def remettre(p):
    photo_avant()
    with open(USER_F, "a") as f:
        f.write(f"\n-- remis par ControleRaccourcis le {time.strftime('%d/%m/%Y')}\nunbind(\"{p['mods']}\", \"{p['key']}\")\n{p['bloc']}\n")
    return True
def ignorer(p):
    s = ignores(); s.add(p["id"]); json.dump(sorted(s), open(IGN, "w")); return True

# ⌨️ touches libres : ce que Hyprland a VRAIMENT chargé (KooL + tes raccourcis), lettres A-Z et chiffres 0-9
MODS_LIBRES = [(64, "SUPER", "Super"), (65, "SUPER SHIFT", "Super+Maj"), (72, "SUPER ALT", "Super+Alt"), (68, "SUPER CTRL", "Super+Ctrl")]
CHIFFRES = {"1": (10, "ampersand"), "2": (11, "eacute"), "3": (12, "quotedbl"), "4": (13, "apostrophe"), "5": (14, "parenleft"),
            "6": (15, "minus"), "7": (16, "egrave"), "8": (17, "underscore"), "9": (18, "ccedilla"), "0": (19, "agrave")}   # clavier AZERTY

def libres():
    """→ [(mods_lua, joli, [touches libres])]"""
    try: B = json.loads(subprocess.run(["hyprctl", "binds", "-j"], capture_output=True, text=True, timeout=5).stdout)
    except Exception: return []
    pris = set()
    for b in B:
        k = (b.get("key") or "").upper(); kc = b.get("keycode") or 0; m = b.get("modmask", 0)
        if k: pris.add((m, k[5:] if k.startswith("CODE:") else k))
        if kc: pris.add((m, str(kc)))
    out = []
    for m, lua, nom in MODS_LIBRES:
        L = [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if (m, c) not in pris]
        L += [d for d, (kc, sym) in CHIFFRES.items() if not {(m, d), (m, str(kc)), (m, sym.upper())} & pris]
        out.append((lua, nom, L))
    return out

def ligne_bind(lua, touche, quoi):
    k = f"code:{CHIFFRES[touche][0]}" if touche in CHIFFRES else touche
    cmd = quoi.strip() or "$HOME/.config/hypr/UserScripts/MonScript.sh"
    return f'bind("{lua}", "{k}", exec_cmd("{cmd}"), {{ description = "…" }})'

def notif(t, m): subprocess.Popen(["notify-send", "-a", "Raccourcis", t, m])

def stamp():
    v = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "hyprland"], capture_output=True, text=True).stdout.strip()
    return v + "|" + ",".join(sorted(os.path.basename(x) for x in glob.glob(H + "/v[0-9]*")))

# ───────────────────────── fenêtre ─────────────────────────
CSS = b"""
window { background-color: rgba(23, 21, 34, 0.90); color: #e8e6f0; }
label { color: #e8e6f0; }
.pastille { background-color: alpha(#c678dd, 0.18); border: 1.5px solid #c678dd; border-radius: 18px; padding: 4px 14px; font-weight: bold; font-size: 14px; }
.muted { color: #b9b4d4; font-size: 11px; }
.ok { color: #c678dd; font-weight: bold; }
.ligne { background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.22); border-radius: 14px; }
.ligne.pb { border-color: #c678dd; background-color: alpha(#c678dd, 0.14); }
.touche { background-color: alpha(white, 0.14); border-radius: 8px; padding: 3px 9px; font-weight: bold; }
button.libre { border-radius: 10px; padding: 2px 10px; min-width: 22px; font-family: monospace; font-weight: bold; }
button.libre.on, button.filtre.on { background-color: alpha(#c678dd, 0.3); border-color: #c678dd; }
button.filtre { border-radius: 10px; padding: 3px 12px; }
.code { font-family: monospace; font-size: 12px; background-color: alpha(black, 0.35); border-radius: 10px; padding: 8px 12px; }
.cmd { font-family: monospace; font-size: 11px; background-color: alpha(black, 0.35); border-radius: 5px; padding: 1px 5px; }
button { background-image: none; background-color: alpha(white, 0.09); color: #e8e6f0; border: 1px solid alpha(white, 0.3); border-radius: 10px; box-shadow: none; text-shadow: none; padding: 4px 11px; font-size: 11px; }
button:hover { background-color: alpha(#c678dd, 0.3); }
button.accent { background-color: #c678dd; border-color: #c678dd; }
button.accent label { color: #1b1029; font-weight: bold; }
"""

def fenetre():
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    sys.path.insert(0, U); GLib.set_prgname("raccourcis")
    try: css = __import__("CouleurCava").teinter(CSS)
    except Exception: css = CSS
    pv = Gtk.CssProvider(); pv.load_from_data(css); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), pv, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    w = Gtk.Window(title="Contrôle des raccourcis"); w.set_default_size(980, 560); w.set_role("raccourcis")
    vis = w.get_screen().get_rgba_visual(); w.set_visual(vis) if vis else None
    w.connect("destroy", Gtk.main_quit); w.connect("key-press-event", lambda a, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    V = Gtk.Orientation.VERTICAL
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); box = Gtk.Box(orientation=V, spacing=9); box.set_border_width(20); sc.add(box); w.add(sc)
    def cls(x, *n):
        for c in n: x.get_style_context().add_class(c)
        return x
    def lab(t, *n, markup=False):
        l = Gtk.Label(xalign=0.0); l.set_line_wrap(True)
        l.set_markup(t) if markup else l.set_text(t); return cls(l, *n)
    def btn(t, fn, accent=False):
        b = Gtk.Button(label=t); b.connect("clicked", lambda *_: fn()); return cls(b, "accent") if accent else b
    def esc(s): return GLib.markup_escape_text(str(s))
    def construire():
        for c in box.get_children(): box.remove(c)
        r = verifier(); pbs = r["problemes"]
        top = Gtk.Box(spacing=12); top.pack_start(cls(Gtk.Label(label="🔍  Contrôle des raccourcis"), "pastille"), False, False, 0)
        top.pack_start(lab("après une mise à jour · rien n'est supprimé automatiquement", "muted"), False, False, 0); box.pack_start(top, False, False, 0)
        bil = Gtk.Box(spacing=12); bil.set_border_width(10); cls(bil, "ligne")
        bil.pack_start(lab(f"✔ {r['total'] - len({p['cle'] for p in pbs})} raccourcis OK", "ok"), False, False, 0)
        if pbs: bil.pack_start(lab(f"⚠ {len(pbs)} à regarder"), False, False, 0)
        bil.pack_start(Gtk.Label(), True, True, 0)
        if r["photo"]: bil.pack_start(btn("⏪ Comparer avec la photo « avant MAJ »", lambda: subprocess.Popen([U + "/SauvegardeConfig.sh", "point", r["photo"]], start_new_session=True)), False, False, 0)
        box.pack_start(bil, False, False, 0)
        if not pbs: box.pack_start(lab("✅  Tout est en ordre : chaque raccourci appelle un script qui existe, aucune touche n'a disparu.", "muted"), False, False, 20)
        def apres(f, *a):
            def go():
                f(*a); GLib.idle_add(construire)
            return go
        for p in pbs:
            ln = Gtk.Box(spacing=12); ln.set_border_width(10); cls(ln, "ligne", "pb")
            ln.pack_start(Gtk.Label(label="❌" if p["type"] == "lien" else "⚠️"), False, False, 0)
            ln.pack_start(cls(Gtk.Label(label=joli(p["cle"])), "touche"), False, False, 0)
            col = Gtk.Box(orientation=V, spacing=2); fich = os.path.basename(p["fichier"])
            if p["type"] == "lien":
                col.pack_start(lab(f"<b>Script introuvable</b>  <span font_family='monospace' size='small'>{esc(p['brut'].split('/', 1)[1] if '/' in p['brut'] else p['brut'])}</span>", markup=True), False, False, 0)
                s = f"appelé par {fich}:{p['ligne']}" + (f"  ·  💡 déplacé ? trouvé : {os.path.relpath(p['trouve'], H)}" if p["trouve"] else "  ·  💡 supprimé ou obsolète ?")
            elif p["type"] == "perdue":
                col.pack_start(lab("<b>Touche perdue</b>  (présente avant la MAJ, absente maintenant)", markup=True), False, False, 0)
                a = re.search(r"[\"']([^\"']*\.(?:sh|py))", p["bloc"]) or re.search(r"exec_cmd\(\s*[\"']([^\"']{0,60})", p["bloc"])
                s = "avant : " + (os.path.basename(a.group(1)) if a else p["bloc"].strip().split("\n")[0][:70]) + "  ·  peut-être remplacée par KooL"
            elif p["type"] == "double":
                col.pack_start(lab("<b>Touche utilisée deux fois</b>", markup=True), False, False, 0)
                s = " et ".join(f"{os.path.basename(f)}:{l}" for f, l in p["es"]) + "  ·  la dernière gagne"
            else:
                col.pack_start(lab(f"<b>Programme introuvable</b>  <span font_family='monospace' size='small'>{esc(p['brut'])}</span>", markup=True), False, False, 0)
                s = f"appelé par {fich}:{p['ligne']}  ·  désinstallé ?"
            col.pack_start(lab(s, "muted"), False, False, 0); ln.pack_start(col, True, True, 0)
            if p["type"] == "lien" and p["trouve"] and p["fichier"] == USER_F: ln.pack_start(btn("Réparer le lien", apres(reparer_lien, p), True), False, False, 0)
            if p["type"] == "perdue": ln.pack_start(btn("Remettre", apres(remettre, p), True), False, False, 0)
            if p["type"] == "double":
                for f, l in p["es"]: ln.pack_start(btn(f"Ouvrir {os.path.basename(f)[:6]}…:{l}", lambda f=f, l=l: ouvrir_ligne(f, l)), False, False, 0)
            elif p["type"] != "perdue": ln.pack_start(btn("Ouvrir la ligne", lambda p=p: ouvrir_ligne(p["fichier"], p["ligne"])), False, False, 0)
            ln.pack_start(btn("C'est voulu" if p["type"] == "perdue" else "Ignorer", apres(ignorer, p)), False, False, 0)
            box.pack_start(ln, False, False, 0)
        if pbs: box.pack_start(lab("Chaque « Réparer / Remettre » fait d'abord une photo (Remonter le temps) ; « Ignorer » masque la ligne, rien d'autre.", "muted"), False, False, 6)
        section_libres()
        box.show_all(); return False
    EL = {"filtre": "toutes", "sel": None}
    def section_libres():
        LB = libres(); n = sum(len(x[2]) for x in LB)
        t = Gtk.Box(spacing=10); t.pack_start(cls(Gtk.Label(label=f"⌨️  Touches libres ({n})"), "pastille"), False, False, 0)
        t.pack_start(lab("lues dans Hyprland (KooL + les tiennes) · clic sur une touche = la ligne à coller dans user_keybinds.lua", "muted"), False, False, 0)
        box.pack_start(t, False, False, 14)
        f = Gtk.Box(spacing=6); box.pack_start(f, False, False, 0)
        for k, nom in (("toutes", "Toutes"), ("lettres", "Lettres"), ("chiffres", "Chiffres")):
            b = cls(Gtk.Button(label=nom), "filtre", *(["on"] if EL["filtre"] == k else []))
            b.connect("clicked", lambda _b, k=k: (EL.update(filtre=k), GLib.idle_add(construire))); f.pack_start(b, False, False, 0)
        f.pack_start(Gtk.Label(), True, True, 0)
        quoi = Gtk.Entry(); quoi.set_placeholder_text("Que veux-tu lancer ? (commande ou script)"); quoi.set_width_chars(42); f.pack_start(quoi, False, False, 0)
        code = cls(Gtk.Label(xalign=0.0, selectable=True), "code"); code.set_line_wrap(True)
        bc = Gtk.Button(label="Copier"); bc.set_sensitive(False)
        def maj(*_):
            if EL["sel"]:
                code.set_text(ligne_bind(EL["sel"][0], EL["sel"][1], quoi.get_text())); bc.set_sensitive(True)
            else:
                code.set_text("Choisis une touche ci-dessous : la ligne bind(…) s'affiche ici.")
        quoi.connect("changed", maj)
        def copier(*_):
            subprocess.run(["wl-copy"], input=code.get_text(), text=True)
            notif("📋 Ligne copiée", "Colle-la dans UserConfigs/user_keybinds.lua, puis ajoute-la à Super+H (AideMemoire.sh).")
        bc.connect("clicked", copier)
        for lua, nom, L in LB:
            L = [c for c in L if EL["filtre"] == "toutes" or (EL["filtre"] == "chiffres") == c.isdigit()]
            r = Gtk.Box(spacing=10); r.set_border_width(8); cls(r, "ligne")
            r.pack_start(cls(Gtk.Label(label=nom), "touche"), False, False, 0)
            fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(26); fb.set_homogeneous(False); r.pack_start(fb, True, True, 0)
            if not L: fb.add(lab("aucune", "muted"))
            for c in L:
                b = cls(Gtk.Button(label=c), "libre", *(["on"] if EL["sel"] == (lua, c) else []))
                b.set_tooltip_text(f"{nom}+{c} est libre")
                b.connect("clicked", lambda _b, x=(lua, c): (EL.update(sel=x), GLib.idle_add(construire)))
                fb.add(b)
            box.pack_start(r, False, False, 0)
        lc = Gtk.Box(spacing=8); lc.pack_start(code, True, True, 0); lc.pack_start(bc, False, False, 0); box.pack_start(lc, False, False, 6)
        box.pack_start(lab("Chiffres : sur ton clavier AZERTY, la ligne vise la touche par son code (code:10 = 1 … code:19 = 0), pour marcher sans Maj.", "muted"), False, False, 0)
        maj()
    construire(); w.show_all(); Gtk.main()

def main():
    a = sys.argv[1:]
    if "--json" in a: print(json.dumps(verifier(), indent=1, ensure_ascii=False)); return
    if "--auto" in a:
        s = stamp(); vieux = lire(STAMP).strip()
        if s == vieux: return
        os.makedirs(os.path.dirname(STAMP), exist_ok=True); open(STAMP, "w").write(s)
        if not vieux and not os.path.isdir(HOME + "/Sauvegardes-config/avant-maj"): return          # première installation : on mémorise seulement
        r = verifier()
        if r["problemes"]: notif("🔍 Raccourcis à regarder", f"{len(r['problemes'])} point(s) après la mise à jour"); fenetre()
        else: notif("✔ Raccourcis OK", f"{r['total']} raccourcis vérifiés après la mise à jour")
        return
    fenetre()
if __name__ == "__main__": main()
