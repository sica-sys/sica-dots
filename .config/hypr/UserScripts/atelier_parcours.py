"""🧭 Parcours de l'Atelier de code : des leçons dans l'ordre, une notion à la fois (Python d'abord).

Chaque leçon = 5 étapes : 1 Comprendre · 2 Regarder · 3 Changer une chose · 4 Compléter un trou (+ petite question) · 5 À toi.
Le contenu est dans AtelierData/parcours.json (des données, pas du code).
Progression rangée dans la mémoire de l'atelier (~/.local/share/atelier-code/memoire.json, clé « parcours ») :
  faites  = leçons finies · valides = étapes réussies (« l03:4 ») · cartes_attente = mots du jour à mettre dans Révisions.
Ce module a deux parties : la logique (testable sans fenêtre) et la page GTK (construire_page).
"""
import os, re, json, subprocess, threading, importlib.util

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, "AtelierData", "parcours.json")
ETAPES = ["Comprendre", "Regarder", "Changer", "Compléter", "À toi"]
PRATIQUE = (3, 4, 5)                                   # étapes qui comptent comme exercices (Objectif du jour)


# ═══════════════════════════ logique ═══════════════════════════
def charger(chemin=FICHIER):
    with open(chemin, encoding="utf-8") as f: d = json.load(f)
    d["par_id"] = {l["id"]: l for l in d["lecons"]}
    return d


def etat(mem):
    p = mem.d.setdefault("parcours", {})
    p.setdefault("faites", []); p.setdefault("valides", []); p.setdefault("cartes_attente", [])
    return p


def ordre(donnees):
    return [i for n in donnees["niveaux"] for i in n.get("lecons", [])]


def ouverte(donnees, p, lid):
    """une leçon est ouverte si c'est la 1re, ou si la précédente est finie"""
    o = ordre(donnees); i = o.index(lid)
    return i == 0 or o[i - 1] in p["faites"] or lid in p["faites"]


def prochaine(donnees, p):
    return next((l for l in ordre(donnees) if l not in p["faites"]), ordre(donnees)[-1])


def lecon_pour_theme(donnees, theme):
    """leçon du parcours qui prépare aux défis d'un thème (None si aucun)"""
    return next((l for l in donnees["lecons"] if theme in l.get("defis", [])), None)


def editable(code):
    """code avec ⟦valeur⟧ → (avant, valeur, après)"""
    m = re.search(r"⟦(.*?)⟧", code)
    if not m: return code, "", ""
    return code[:m.start()], m.group(1), code[m.end():]


def trou(code):
    """code avec ___ → (avant, après)"""
    i = code.find("___")
    return (code, "") if i < 0 else (code[:i], code[i + 3:])


def _lignes(s): return [l.rstrip() for l in s.rstrip().split("\n")] if s.strip() else []


def meme_sortie(sortie, attendu): return _lignes(sortie) == _lignes(attendu)


def expliquer_erreur(res):
    """message d'erreur Python traduit simplement"""
    err = (res.get("err") or "").strip()
    if res.get("delai"): return "Ton programme tourne trop longtemps (une boucle qui ne s'arrête pas ?)."
    if not err: return ""
    der = err.splitlines()[-1]
    ligne = re.findall(r'line (\d+)', err)
    ou = f" (ligne {ligne[-1]})" if ligne else ""
    if "NameError" in der:
        nom = re.search(r"name '(\w+)'", der)
        return f"Python ne connaît pas « {nom.group(1) if nom else '?'} »{ou} : texte oublié entre guillemets, ou boîte pas encore créée ?"
    if "IndentationError" in der or "unindent" in der or "expected an indented block" in der:
        return f"Problème de décalage{ou} : après un « : », les lignes suivantes doivent commencer par 4 espaces."
    if "SyntaxError" in der:
        if "unterminated string" in err or "EOL" in err: return f"Il manque un guillemet{ou}."
        if "expected ':'" in err: return f"Il manque les deux-points « : » à la fin de la ligne{ou}."
        if "'(' was never closed" in err: return f"Une parenthèse n'est pas fermée{ou}."
        return f"Python ne comprend pas l'écriture{ou} : regarde guillemets, parenthèses et deux-points."
    if "TypeError" in der and "str" in der and "int" in der:
        return f"On mélange texte et nombre{ou} : pour un nombre tapé avec input, utilise int(...)."
    if "ValueError" in der and "int()" in der: return f"int(...) a reçu quelque chose qui n'est pas un nombre{ou}."
    if "EOFError" in der: return "Le programme attend une réponse : remplis la case Saisie."
    # niveau 2 : listes, dictionnaires, fonctions, fichiers, JSON, commandes
    if "IndexError" in der: return f"Cette place n'existe pas dans la liste{ou} : on compte à partir de 0, la dernière est liste[-1]."
    if "KeyError" in der:
        cle = der.split(":", 1)[-1].strip()
        return f"La clé {cle} n'est pas dans le dictionnaire{ou} : vérifie l'orthographe et les guillemets."
    if "FileNotFoundError" in der: return f"Fichier introuvable{ou} : il faut l'écrire avant de le lire (ou vérifier son nom)."
    if "JSONDecodeError" in der: return f"Le texte JSON est mal écrit{ou} : guillemets doubles \" \" obligatoires, virgules entre les paires."
    if "required positional argument" in der: return f"La fonction attend une valeur entre parenthèses{ou} : regarde ses paramètres dans le def."
    if "AttributeError" in der and "has no attribute" in der:
        m = re.search(r"'(\w+)' object has no attribute '(\w+)'", der)
        return f"« .{m.group(2)} » n'existe pas pour ce type ({m.group(1)}){ou}." if m else der
    return der


def verifier(verif, code, res, origine=None):
    """→ (ok, message). origine = {"code":…, "out":…} pour l'étape « Changer »."""
    out = res.get("out", "")
    if res.get("rc", 0) != 0 or res.get("delai"):
        return False, "❌ " + (expliquer_erreur(res) or "Le programme s'est arrêté sur une erreur.")
    if verif.get("change") and origine is not None and _lignes(out) == _lignes(origine.get("out", "")):
        return False, "Le résultat est le même qu'avant : change la valeur dans la case, puis relance."
    if verif.get("change_code") and origine is not None and code == origine.get("code"):
        return False, "Tu n'as encore rien changé dans la case."
    if "sortie" in verif and not meme_sortie(out, verif["sortie"]):
        att = verif["sortie"].replace("\n", " / ")
        return False, f"Ton programme affiche « {out.strip().replace(chr(10), ' / ') or '(rien)'} », on attend « {att} »."
    if "contient" in verif and verif["contient"] not in out:
        return False, f"On devrait voir « {verif['contient']} » dans le résultat."
    if "code" in verif and not re.search(verif["code"], code):
        return False, "Le résultat est bon, mais le code n'utilise pas encore ce qu'on apprend ici (regarde l'indice)."
    if verif.get("non_vide") and not out.strip():
        return False, "Ton programme n'affiche rien pour l'instant."
    if "lignes" in verif and len([l for l in _lignes(out) if l.strip()]) < verif["lignes"]:
        return False, f"Il faut au moins {verif['lignes']} lignes affichées."
    return True, "✔️ Bravo !"


def verifier_trou(etape, valeur, res):
    """étape 4 : la case remplie → (ok, message)"""
    for e in etape.get("erreurs", []):
        if re.search(e["si"], valeur.strip()): return False, e["msg"]
    ok, msg = verifier({"sortie": etape["sortie"]}, "", res)
    return ok, ("✔️ Exact !" if ok else msg)


def valider(mem, lid, n):
    p = etat(mem); cle = f"{lid}:{n}"
    if cle not in p["valides"]: p["valides"].append(cle)
    mem.sauver()


def est_valide(mem, lid, n): return f"{lid}:{n}" in etat(mem)["valides"]


def finir(mem, lecon):
    """leçon finie : on la marque et on met son « mot du jour » dans les Révisions (paquet Code)"""
    p = etat(mem)
    if lecon["id"] not in p["faites"]: p["faites"].append(lecon["id"])
    mot = lecon.get("mot")
    if mot and not any(c["q"] == mot["q"] for c in p["cartes_attente"]): p["cartes_attente"].append(mot)
    mem.sauver(); envoyer_cartes(mem)


def revisions_ouvertes():
    try: return subprocess.run(["pgrep", "-f", r"^(/usr/bin/)?python3 \S*Revisions\.py"], capture_output=True).returncode == 0
    except Exception: return True


def envoyer_cartes(mem):
    """ajoute les mots du jour en attente dans les Révisions (paquet « code ») ; jamais pendant que la fenêtre Révisions est ouverte"""
    p = etat(mem)
    if not p["cartes_attente"] or revisions_ouvertes(): return 0
    try:
        spec = importlib.util.spec_from_file_location("revisions_parcours", os.path.join(ICI, "Revisions.py"))
        R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
        e = R.Etat(); n = 0
        for c in p["cartes_attente"]:
            e.ajouter("code", c["q"], c["a"]); n += 1
        p["cartes_attente"] = []; mem.sauver(); return n
    except Exception:
        return 0


# ═══════════════════════════ page GTK ═══════════════════════════
CSS = """
.p-cote { background-color: #151721; border-right: 1px solid #2a2d3e; }
.p-niv { color: #9b98ad; font-size: 10px; font-weight: 700; }
.p-lec { padding: 6px 8px; border-radius: 4px; border: 1px solid transparent; background-image: none; background-color: transparent; }
.p-lec.ici { background-color: alpha(#c678dd, 0.22); border-color: #c678dd; }
.p-lec.fait label { color: #9b98ad; }
.p-lec:disabled label { color: #5d5a70; }
.p-titre { font-size: 20px; font-weight: 800; }
.p-etape { border-radius: 4px; padding: 6px 4px; }
.p-etape.on { background-color: alpha(#c678dd, 0.28); border-color: #c678dd; }
.p-etape.fini label { color: #5dcaa5; }
.p-carte { background-color: #1b1d29; border: 1px solid #2a2d3e; border-radius: 6px; }
.p-texte { font-size: 14px; }
.p-boite { border: 2px solid #c678dd; border-radius: 6px; background-color: #12131a; padding: 10px 14px; font-family: monospace; font-size: 14px; }
.p-et { background-color: #c678dd; color: #12131a; font-size: 11px; font-weight: 700; border-radius: 3px; padding: 1px 7px; }
.p-code, .p-code text { font-family: monospace; font-size: 14px; background-color: #0f1017; color: #e9e7f4; }
.p-codelbl { font-family: monospace; font-size: 14px; color: #e9e7f4; }
.p-trou { font-family: monospace; font-size: 14px; color: #f2c06b; border: 1px dashed #c678dd; border-radius: 3px; background-color: #12131a; padding: 2px 6px; min-height: 0; }
.p-sortie { font-family: monospace; font-size: 13px; color: #5dcaa5; background-color: #0b0c12; border-left: 3px solid #5dcaa5; padding: 8px 10px; }
.p-bon { background-color: #173126; border-radius: 4px; padding: 8px 10px; }
.p-bon label { color: #5dcaa5; }
.p-pasbon { background-color: #3a1820; border-radius: 4px; padding: 8px 10px; }
.p-pasbon label { color: #ff8a96; }
.p-indice { background-color: #2a2416; border-left: 3px solid #f2c06b; padding: 8px 10px; }
.p-indice label { color: #f6e3b4; }
.p-mot { border: 1px solid #2a2d3e; border-radius: 4px; padding: 8px 10px; }
button.p-btn { background-color: #c678dd; color: #12131a; border-color: #c678dd; font-weight: 700; border-radius: 4px; }
button.p-btn label { color: #12131a; }
button.p-btn2 { background-color: transparent; border-color: #c678dd; border-radius: 4px; }
button.p-choix { border-radius: 4px; font-family: monospace; }
button.p-choix.bon { border-color: #5dcaa5; } button.p-choix.bon label { color: #5dcaa5; }
button.p-choix.pasbon { border-color: #f06a6a; } button.p-choix.pasbon label { color: #f06a6a; }
"""


def construire_page(Gtk, GLib, atelier, mem, executer, rafraichir=None):
    """→ widget de la page Parcours. atelier = l'objet Atelier (pour cls/etiquette) ; executer = Atelier.executer."""
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    D = charger(); P = etat(mem); envoyer_cartes(mem)
    S = {"lid": prochaine(D, P), "etape": 1, "indices": 0, "origine": None}
    cls = atelier.cls

    def lbl(t, *noms, wrap=True, sel=False):
        l = Gtk.Label(label=t); l.set_xalign(0); l.set_line_wrap(wrap); l.set_selectable(sel)
        if wrap: l.set_max_width_chars(80)
        return cls(l, *noms)

    racine = Gtk.Box(orientation=H)
    # ── colonne de gauche : niveaux et leçons
    cote = cls(Gtk.Box(orientation=V, spacing=3), "p-cote"); cote.set_size_request(270, -1); cote.set_border_width(10)
    sc_cote = Gtk.ScrolledWindow(); sc_cote.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc_cote.add(cote)
    racine.pack_start(sc_cote, False, False, 0)
    # ── partie droite
    droite = Gtk.Box(orientation=V, spacing=10); droite.set_border_width(16)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(droite)
    racine.pack_start(sc, True, True, 0)

    def remplir_cote():
        for w in cote.get_children(): cote.remove(w)
        for n in D["niveaux"]:
            ids = n.get("lecons", [])
            faites = len([i for i in ids if i in P["faites"]])
            t = Gtk.Box(); t.pack_start(lbl(n["titre"].upper(), "p-niv", wrap=False), True, True, 0)
            t.pack_end(lbl(f"{faites}/{len(ids)}" if ids else "🔒 bientôt", "p-niv", wrap=False), False, False, 0)
            t.set_margin_top(8); cote.pack_start(t, False, False, 0)
            if ids:
                pb = Gtk.ProgressBar(); pb.set_fraction(faites / len(ids)); cote.pack_start(pb, False, False, 2)
            for lid in ids:
                l = D["par_id"][lid]; fait = lid in P["faites"]; ouv = ouverte(D, P, lid)
                b = cls(Gtk.Button(), "p-lec"); b.set_relief(Gtk.ReliefStyle.NONE)
                b.add(lbl(("✓  " if fait else "▶  " if ouv else "🔒  ") + l["titre"], wrap=False))
                if fait: cls(b, "fait")
                if lid == S["lid"]: cls(b, "ici")
                b.set_sensitive(ouv); b.connect("clicked", lambda _b, lid=lid: ouvrir(lid))
                cote.pack_start(b, False, False, 0)
            for t2 in n.get("bientot", []):
                b = cls(Gtk.Button(), "p-lec"); b.set_relief(Gtk.ReliefStyle.NONE); b.add(lbl("🔒  " + t2, wrap=False)); b.set_sensitive(False)
                cote.pack_start(b, False, False, 0)
        semaine = len(P["valides"])
        cote.pack_start(lbl(f"\n🐍 Langage : Python\nBash et JavaScript arrivent au niveau 2.\n🎯 {semaine} étape(s) réussie(s) : elles comptent dans ton Objectif du jour.", "muted"), False, False, 6)
        cote.show_all()

    def ouvrir(lid, etape=None):
        S.update(lid=lid, etape=etape or 1, indices=0, origine=None); remplir_cote(); afficher()

    def aller(n): S.update(etape=n, indices=0, origine=None); afficher()

    def bouton(t, cl="p-btn", f=None):
        b = cls(Gtk.Button(label=t), cl); b.set_halign(Gtk.Align.START)
        if f: b.connect("clicked", lambda *_: f())
        return b

    def retour_box(ok, msg):
        b = cls(Gtk.Box(), "p-bon" if ok else "p-pasbon"); b.pack_start(lbl(msg), True, True, 0); b.show_all(); return b

    def zone_code(code, editable_=False):
        buf = Gtk.TextBuffer(); buf.set_text(code.rstrip("\n"), -1)
        v = cls(Gtk.TextView(buffer=buf), "p-code"); v.set_monospace(True); v.set_editable(editable_); v.set_cursor_visible(editable_)
        for m in ("left", "right", "top", "bottom"): getattr(v, f"set_{m}_margin")(10)
        return v, buf

    def lancer_async(code, saisie, fin):
        def tache():
            r = executer("python", code, saisie)
            GLib.idle_add(fin, r)
        threading.Thread(target=tache, daemon=True).start()

    def montrer_sortie(boite, res):
        for w in boite.get_children(): boite.remove(w)
        txt = (res.get("out") or "").rstrip() or "(rien d'affiché)"
        boite.pack_start(lbl(txt, "p-sortie", sel=True), False, False, 0); boite.show_all()

    def suivant(n):
        if n < 5: return bouton("Étape suivante →", "p-btn2", lambda: aller(n + 1))
        return None

    def afficher():
        for w in droite.get_children(): droite.remove(w)
        L = D["par_id"][S["lid"]]; n = S["etape"]
        tete = Gtk.Box(); tete.pack_start(lbl(L["titre"], "p-titre", wrap=False), True, True, 0)
        tete.pack_end(lbl(f"Leçon {ordre(D).index(L['id']) + 1} · environ {L['duree']} min", "muted", wrap=False), False, False, 0)
        droite.pack_start(tete, False, False, 0)
        barre = Gtk.Box(spacing=6, homogeneous=True)
        for i, nom in enumerate(ETAPES, 1):
            fini = i < n or (i in PRATIQUE and est_valide(mem, L["id"], i)) or L["id"] in P["faites"]
            b = cls(Gtk.Button(label=f"{i}  {nom}"), "p-etape")
            if i == n: cls(b, "on")
            elif fini: cls(b, "fini")
            b.connect("clicked", lambda _b, i=i: aller(i)); barre.pack_start(b, True, True, 0)
        droite.pack_start(barre, False, False, 0)
        carte = cls(Gtk.Box(orientation=V, spacing=12), "p-carte"); carte.set_border_width(16)
        droite.pack_start(carte, False, False, 0)
        [etape1, etape2, etape3, etape4, etape5][n - 1](L, carte)
        droite.show_all()

    # ── 1. Comprendre
    def etape1(L, c):
        for p in L["comprendre"]: c.pack_start(lbl(p, "p-texte"), False, False, 0)
        for s in L.get("schema", []):
            row = Gtk.Box(spacing=14)
            boite = Gtk.Box(orientation=V); et = Gtk.Box(); et.pack_start(lbl(s["etiquette"], "p-et", wrap=False), False, False, 0)
            boite.pack_start(et, False, False, 0); boite.pack_start(lbl(s["valeur"], "p-boite", wrap=False), False, False, 0)
            row.pack_start(boite, False, False, 0); row.pack_start(lbl(s["note"], "muted"), False, False, 0)
            c.pack_start(row, False, False, 0)
        mot = L.get("mot")
        if mot:
            m = cls(Gtk.Box(), "p-mot"); m.pack_start(lbl(f"📖 Mot du jour · {mot['q']}\n→ {mot['a']}\nIl rejoint tes Révisions (paquet Code) quand tu finis la leçon.", "muted"), True, True, 0)
            c.pack_start(m, False, False, 0)
        c.pack_start(bouton("J'ai compris, étape suivante →", f=lambda: aller(2)), False, False, 0)

    # ── 2. Regarder
    def etape2(L, c):
        R = L["regarder"]
        c.pack_start(lbl("Regarde ce programme. Ne change rien, appuie juste sur ▶ Lancer.", "p-texte"), False, False, 0)
        v, _ = zone_code(R["code"]); c.pack_start(v, False, False, 0)
        if R.get("saisie"): c.pack_start(lbl("Saisie déjà remplie : " + R["saisie"].strip().replace("\n", " puis "), "muted"), False, False, 0)
        sortie = Gtk.Box(orientation=V, spacing=6)
        expl = lbl("✔️ " + R["explication"], "p-texte"); expl.set_no_show_all(True)
        b = bouton("▶ Lancer")
        def fin(res): montrer_sortie(sortie, res); expl.show(); b.set_sensitive(True)
        b.connect("clicked", lambda *_: (b.set_sensitive(False), lancer_async(R["code"], R.get("saisie", ""), fin)))
        c.pack_start(b, False, False, 0); c.pack_start(sortie, False, False, 0); c.pack_start(expl, False, False, 0)
        c.pack_start(suivant(2), False, False, 0)

    # ── 3. Changer une chose
    def etape3(L, c):
        E = L["changer"]; avant, val, apres = editable(E["code"])
        c.pack_start(lbl(E["consigne"], "p-texte"), False, False, 0)
        c.pack_start(ligne_a_trou(avant, apres, val), False, False, 0)
        if E.get("saisie"): c.pack_start(lbl("Saisie déjà remplie : " + E["saisie"].strip(), "muted"), False, False, 0)
        sortie = Gtk.Box(orientation=V, spacing=6); ret = Gtk.Box(orientation=V)
        code_orig = avant + val + apres
        def run(*_):
            code = avant + S["entree"].get_text() + apres
            def fin_orig(r0):
                S["origine"] = {"code": code_orig, "out": r0.get("out", "")}
                lancer_async(code, E.get("saisie", ""), lambda r: fin(code, r))
            if S["origine"] is None: lancer_async(code_orig, E.get("saisie", ""), fin_orig)
            else: lancer_async(code, E.get("saisie", ""), lambda r: fin(code, r))
        def fin(code, res):
            montrer_sortie(sortie, res); ok, msg = verifier(E["verif"], code, res, S["origine"])
            for w in ret.get_children(): ret.remove(w)
            ret.pack_start(retour_box(ok, msg), False, False, 0)
            if ok: valider(mem, L["id"], 3); remplir_cote()
        S["entree"].connect("activate", run)
        c.pack_start(bouton("▶ Lancer", f=run), False, False, 0)
        c.pack_start(sortie, False, False, 0); c.pack_start(ret, False, False, 0); c.pack_start(suivant(3), False, False, 0)

    def ligne_a_trou(avant, apres, valeur="", aide=""):
        """affiche le code avec une case à remplir au bon endroit"""
        boite = cls(Gtk.Box(orientation=V), "p-code"); boite.set_border_width(10)
        lignes_av = avant.split("\n"); lignes_ap = apres.split("\n")
        for l in lignes_av[:-1]: boite.pack_start(lbl(l or " ", "p-codelbl", wrap=False), False, False, 0)
        milieu = Gtk.Box()
        milieu.pack_start(lbl(lignes_av[-1], "p-codelbl", wrap=False), False, False, 0)
        e = cls(Gtk.Entry(), "p-trou"); e.set_text(valeur); e.set_placeholder_text(aide or "___"); e.set_width_chars(max(8, len(valeur) + 2))
        e.set_has_frame(False); S["entree"] = e
        milieu.pack_start(e, False, False, 0); milieu.pack_start(lbl(lignes_ap[0], "p-codelbl", wrap=False), False, False, 0)
        boite.pack_start(milieu, False, False, 0)
        for l in lignes_ap[1:]:
            if l or l != lignes_ap[-1]: boite.pack_start(lbl(l or " ", "p-codelbl", wrap=False), False, False, 0)
        GLib.idle_add(e.grab_focus)
        return boite

    # ── 4. Compléter + petite question
    def etape4(L, c):
        E = L["completer"]; avant, apres = trou(E["code"])
        c.pack_start(lbl(E["consigne"], "p-texte"), False, False, 0)
        c.pack_start(ligne_a_trou(avant, apres), False, False, 0)
        if E.get("saisie"): c.pack_start(lbl("Saisie déjà remplie : " + E["saisie"].strip(), "muted"), False, False, 0)
        ret = Gtk.Box(orientation=V); etat_q = {"trou": est_valide(mem, L["id"], 4), "quiz": est_valide(mem, L["id"], 4)}
        def montrer(ok, msg):
            for w in ret.get_children(): ret.remove(w)
            ret.pack_start(retour_box(ok, msg), False, False, 0)
        def verif(*_):
            v = S["entree"].get_text()
            if not v.strip(): montrer(False, "La case est vide."); return
            lancer_async(avant + v + apres, E.get("saisie", ""), lambda r: fin(v, r))
        def fin(v, r):
            ok, msg = verifier_trou(E, v, r); montrer(ok, msg)
            if ok: etat_q["trou"] = True; tout_bon()
        def indice():
            for w in ret.get_children(): ret.remove(w)
            b = cls(Gtk.Box(), "p-indice"); b.pack_start(lbl("💡 " + E["indice"]), True, True, 0); ret.pack_start(b, False, False, 0); ret.show_all()
        S["entree"].connect("activate", verif)
        bx = Gtk.Box(spacing=8); bx.pack_start(bouton("Vérifier", f=verif), False, False, 0); bx.pack_start(bouton("💡 Un indice", "p-btn2", indice), False, False, 0)
        c.pack_start(bx, False, False, 0); c.pack_start(ret, False, False, 0)
        # question
        Q = L["quiz"]; c.pack_start(lbl("Petite question :", "p-texte"), False, False, 6)
        c.pack_start(lbl(Q["question"], "p-codelbl"), False, False, 0)
        retq = Gtk.Box(orientation=V)
        for i, ch in enumerate(Q["choix"]):
            b = cls(Gtk.Button(label=ch), "p-choix"); b.get_child().set_xalign(0)
            def choisir(btn, i=i):
                ok = i == Q["bon"]; cls(btn, "bon" if ok else "pasbon")
                for w in retq.get_children(): retq.remove(w)
                retq.pack_start(retour_box(ok, ("✔️ " if ok else "Pas tout à fait : ") + Q["explication"]), False, False, 0)
                if ok: etat_q["quiz"] = True; tout_bon()
            b.connect("clicked", choisir); c.pack_start(b, False, False, 0)
        c.pack_start(retq, False, False, 0)
        def tout_bon():
            if etat_q["trou"] and etat_q["quiz"]: valider(mem, L["id"], 4); remplir_cote()
        c.pack_start(suivant(4), False, False, 0)

    # ── 5. À toi
    def etape5(L, c):
        E = L["atoi"]
        c.pack_start(lbl("À toi : " + E["consigne"], "p-texte"), False, False, 0)
        c.pack_start(lbl("Le début est déjà écrit. Écris sous les lignes ✏️.", "muted"), False, False, 0)
        v, buf = zone_code(E["depart"], editable_=True); v.set_size_request(-1, 150); c.pack_start(v, False, False, 0)
        GLib.idle_add(v.grab_focus)
        sai = None
        if E.get("saisie"):
            c.pack_start(lbl("SAISIE (une ligne par réponse)", "muted"), False, False, 0)
            sai = Gtk.Entry(); sai.set_text(E["saisie"].strip().replace("\n", " | ")); c.pack_start(sai, False, False, 0)
        sortie = Gtk.Box(orientation=V, spacing=6); ret = Gtk.Box(orientation=V, spacing=6); ind = Gtk.Box(orientation=V, spacing=6)
        def run(*_):
            code = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
            s = (sai.get_text().replace(" | ", "\n") + "\n") if sai else ""
            lancer_async(code, s, lambda r: fin(code, r))
        def fin(code, res):
            montrer_sortie(sortie, res); ok, msg = verifier(E["verif"], code, res)
            for w in ret.get_children(): ret.remove(w)
            if ok:
                valider(mem, L["id"], 5); finir(mem, L)
                o = ordre(D); reste = [x for x in o[o.index(L["id"]) + 1:] + o if x not in P["faites"]]
                suiv = reste[0] if reste else L["id"]                     # la leçon qui suit (sinon la 1re pas encore faite)
                msg = "🎉 Leçon finie ! " + (f"« {D['par_id'][suiv]['titre']} » est ouverte." if suiv != L["id"] and suiv not in P["faites"] else "Tu as fini le niveau 1, bravo !")
                ret.pack_start(retour_box(True, msg), False, False, 0)
                if suiv != L["id"] and suiv not in P["faites"]:
                    ret.pack_start(bouton("Leçon suivante →", f=lambda: ouvrir(suiv)), False, False, 0)
                remplir_cote()
                if rafraichir: rafraichir()
            else: ret.pack_start(retour_box(False, msg), False, False, 0)
            ret.show_all()
        def indice():
            if S["indices"] < len(E["indices"]):
                b = cls(Gtk.Box(), "p-indice"); b.pack_start(lbl(f"💡 Indice {S['indices'] + 1} : " + E["indices"][S["indices"]]), True, True, 0)
                ind.pack_start(b, False, False, 0); S["indices"] += 1; ind.show_all()
                b_ind.set_label(f"💡 Indice {min(S['indices'] + 1, len(E['indices']))}/{len(E['indices'])}")
        def solution():
            texte = E["solution"].rstrip() + "\n\n" + "\n".join("# " + x for x in E.get("explication", []))
            vs, _ = zone_code(texte); ind.pack_start(lbl("👀 Une solution possible (lis-la, puis réécris-la toi-même) :", "muted"), False, False, 0)
            ind.pack_start(vs, False, False, 0); ind.show_all()
        bx = Gtk.Box(spacing=8)
        bx.pack_start(bouton("▶ Lancer et vérifier", f=run), False, False, 0)
        b_ind = bouton(f"💡 Indice 1/{len(E['indices'])}", "p-btn2", indice); bx.pack_start(b_ind, False, False, 0)
        bx.pack_start(bouton("👀 Voir la solution", "p-btn2", solution), False, False, 0)
        c.pack_start(bx, False, False, 0); c.pack_start(sortie, False, False, 0); c.pack_start(ret, False, False, 0); c.pack_start(ind, False, False, 0)

    remplir_cote(); afficher()
    test = os.environ.get("PARCOURS_OUVRIR", "")              # test : PARCOURS_OUVRIR=l03:4 ouvre une étape (n'enregistre rien)
    if ":" in test and test.split(":")[0] in D["par_id"]: ouvrir(test.split(":")[0], int(test.split(":")[1]))
    racine.ouvrir = ouvrir
    return racine
