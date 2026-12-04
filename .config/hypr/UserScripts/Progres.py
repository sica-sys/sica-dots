#!/usr/bin/env python3
"""📊 Ma progression : tous tes outils d'apprentissage sur une seule page, avec une barre de progression par module (fenêtre GTK3, 100 % sur le PC)
   Progres.py        → ouvre la page
Elle LIT seulement les fichiers de progression des autres outils (Révisions, Atelier de code, ateliers réseau / logs / web / crypto, simulateur d'entretien) :
elle ne modifie jamais leurs données. Elle garde juste son propre petit carnet de jours : ~/.local/share/atelier-code/progres.json
Barres : Révisions = cartes déjà vues · Atelier de code = recettes comprises et défis réussis · ateliers = thèmes maîtrisés (objectif : 20 réussites du premier coup par thème)."""
import os, sys, re, json, time, subprocess, importlib.util, datetime as dt

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.expanduser("~/.local/share/atelier-code")
OBJECTIF = 20          # réussites du premier coup par thème pour remplir sa barre
SEUIL_FAIBLE = 75      # sous ce taux de réussite (et au moins 5 essais), un thème est « à revoir »
MODULES = [("reseau", "🌐 Atelier réseau", "Reseau.py"), ("logs", "🔍 Atelier logs / SOC", "Logs.py"),
           ("web", "🕸️ Atelier web (OWASP)", "Web.py"), ("crypto", "🔐 Atelier crypto", "CryptoAtelier.py"),
           ("entretien", "🎤 Simulateur d'entretien", "Entretien.py")]
JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]


def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8") as f: d = json.load(f)
        return d if isinstance(d, type(defaut)) else defaut
    except (OSError, ValueError):
        return defaut


def aujourdhui():
    return dt.date.today().toordinal()


# ═══════════════════════════ lecture de chaque outil ═══════════════════════════
def themes_du_module(fichier):
    """noms des thèmes d'un atelier (lus dans son fichier, sans ouvrir de fenêtre) ; liste vide si introuvable"""
    try:
        spec = importlib.util.spec_from_file_location("m_" + fichier[:-3], os.path.join(ICI, fichier))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return list(m.THEMES)
    except Exception:
        return []


def lire_quiz(cle, fichier, dossier=DOSSIER, themes=None):
    d = lire_json(os.path.join(dossier, cle + ".json"), {})
    stats = d.get("stats", {}) if isinstance(d.get("stats"), dict) else {}
    noms = themes if themes is not None else themes_du_module(fichier)
    noms = list(noms) + [t for t in stats if t not in noms]
    lignes = []
    for t in noms:
        s = stats.get(t, {}) if isinstance(stats.get(t), dict) else {}
        lignes.append((t, int(s.get("ok", 0)), int(s.get("tot", 0))))
    ex = d.get("examens", []) if isinstance(d.get("examens"), list) else []
    return {"themes": lignes, "serie_max": int(d.get("serie_max", 0) or 0), "examens": ex}


def fraction_quiz(themes):
    return sum(min(1.0, ok / OBJECTIF) for _, ok, _ in themes) / len(themes) if themes else 0.0


def taux(ok, tot):
    return round(100 * ok / tot) if tot else 0


def lire_code(dossier=DOSSIER, donnees=None):
    d = lire_json(os.path.join(dossier, "memoire.json"), {})
    base = lire_json(donnees or os.path.join(ICI, "AtelierData", "recettes.json"), {})
    ids_r = {x.get("id") for x in base.get("recettes", []) if isinstance(x, dict)}
    ids_d = {x.get("id") for x in base.get("defis", []) if isinstance(x, dict)}
    comp = [x for x in d.get("compris", []) if x in ids_r] if ids_r else list(d.get("compris", []))
    defis = [x for x in d.get("defis", []) if x in ids_d] if ids_d else list(d.get("defis", []))
    return {"comprises": len(set(comp)), "recettes": len(ids_r) or max(1, len(comp)), "defis_faits": len(set(defis)), "defis": len(ids_d) or max(1, len(defis)),
            "favoris": len(d.get("favoris", [])),
            "parcours": len((d.get("parcours") or {}).get("valides", [])) if isinstance(d.get("parcours"), dict) else 0}   # 🧭 étapes réussies du Parcours


def lire_revisions(dossier=DOSSIER, today=None):
    today = today or aujourdhui()
    d = lire_json(os.path.join(dossier, "revisions", "etat.json"), {})
    imp = d.get("import", {}) if isinstance(d.get("import"), dict) else {}
    caches = set(d.get("caches", [])) if isinstance(d.get("caches"), list) else set()
    perso = d.get("perso", []) if isinstance(d.get("perso"), list) else []
    total = len([c for c in imp if c not in caches]) + len(perso)
    cartes = d.get("cartes", {}) if isinstance(d.get("cartes"), dict) else {}
    vues = sum(1 for e in cartes.values() if isinstance(e, dict))
    mures = sum(1 for e in cartes.values() if isinstance(e, dict) and e.get("iv", 0) >= 21)
    dues = sum(1 for e in cartes.values() if isinstance(e, dict) and e.get("due", 1 << 30) <= today)
    jours = d.get("jours", {}) if isinstance(d.get("jours"), dict) else {}
    n = 0; k = today if str(today) in jours else today - 1
    while str(k) in jours and jours[str(k)].get("n", 0) > 0: n += 1; k -= 1
    j30 = [jours.get(str(today - i), {}) for i in range(30)]
    rep = sum(x.get("n", 0) for x in j30); okk = sum(x.get("ok", 0) for x in j30)
    return {"total": total, "vues": min(vues, total) if total else vues, "mures": mures, "dues": dues, "serie": n, "reponses30": rep, "reussite30": taux(okk, rep), "jours": jours}


# ═══════════════════════════ carnet de jours (cumuls relevés à chaque ouverture) ═══════════════════════════
def totaux(dossier=DOSSIER, quiz=None, code=None):
    t = {}
    for cle, _, fichier in MODULES:
        q = quiz[cle] if quiz else lire_quiz(cle, fichier, dossier, themes=[])
        t[cle] = sum(x[2] for x in q["themes"])
    c = code or lire_code(dossier)
    t["code"] = c["comprises"] + c["defis_faits"] + c["favoris"] + c.get("parcours", 0)
    return t


def charger_carnet(dossier=DOSSIER):
    d = lire_json(os.path.join(dossier, "progres.json"), {})
    if not isinstance(d.get("jours"), dict): d["jours"] = {}
    return d


def enregistrer(carnet, t, today=None, dossier=DOSSIER, ecrire=True):
    today = today or aujourdhui()
    carnet["jours"][str(today)] = dict(t)
    for k in sorted(carnet["jours"], key=int)[:-120]: carnet["jours"].pop(k, None)
    if ecrire:
        try:
            os.makedirs(dossier, exist_ok=True); tmp = os.path.join(dossier, "progres.json.tmp")
            with open(tmp, "w", encoding="utf-8") as f: json.dump(carnet, f, ensure_ascii=False)
            os.replace(tmp, os.path.join(dossier, "progres.json"))
        except OSError:
            pass


def delta_jour(carnet, jour):
    """exercices faits un jour donné, par module (écart avec le relevé précédent) ; vide si on n'a pas de point de comparaison"""
    j = carnet["jours"]; cle = str(jour)
    if cle not in j: return {}
    avant = [int(k) for k in j if int(k) < jour]
    if not avant: return {}
    prec = j[str(max(avant))]
    return {m: max(0, v - prec.get(m, 0)) for m, v in j[cle].items()}


def activite(carnet, rev_jours, today=None, n=7):
    """liste de (jour, nombre d'exercices) pour les n derniers jours : ateliers (écarts des relevés) + cartes de révision (exact)"""
    today = today or aujourdhui(); out = []
    for i in range(n - 1, -1, -1):
        d = today - i
        ateliers = sum(delta_jour(carnet, d).values())
        rev = rev_jours.get(str(d), {}).get("n", 0) if isinstance(rev_jours.get(str(d), {}), dict) else 0
        out.append((d, ateliers + rev))
    return out


def serie_jours(act):
    """jours d'affilée avec de l'activité, en finissant par aujourd'hui (ou hier si rien aujourd'hui)"""
    vals = [n for _, n in act]; i = len(vals) - 1
    if vals and vals[i] == 0: i -= 1
    s = 0
    while i >= 0 and vals[i] > 0: s += 1; i -= 1
    return s


def barres(valeurs):
    blocs = "▁▂▃▄▅▆▇█"; m = max(valeurs) if valeurs else 0
    return "".join("·" if v == 0 else blocs[min(7, int(v / m * 7.999))] for v in valeurs)


def conseils(quiz, rev=None):
    """thèmes à revoir (taux faible), thèmes à découvrir (jamais essayés) → (liste de (module, thème, taux, tot), liste de (module, thème))"""
    faibles, neufs = [], []
    for cle, nom, _ in MODULES:
        for t, ok, tot in quiz[cle]["themes"]:
            if tot == 0: neufs.append((cle, nom, t))
            elif tot >= 5 and taux(ok, tot) < SEUIL_FAIBLE: faibles.append((cle, nom, t, taux(ok, tot), tot))
    faibles.sort(key=lambda x: x[3])
    return faibles[:3], neufs[:3]


def tout_calculer(dossier=DOSSIER, today=None, ecrire=True):
    today = today or aujourdhui()
    quiz = {cle: lire_quiz(cle, fichier, dossier) for cle, _, fichier in MODULES}
    code = lire_code(dossier); rev = lire_revisions(dossier, today)
    carnet = charger_carnet(dossier); t = totaux(dossier, quiz, code)
    enregistrer(carnet, t, today, dossier, ecrire)
    act = activite(carnet, rev["jours"], today)
    faibles, neufs = conseils(quiz, rev)
    return {"quiz": quiz, "code": code, "rev": rev, "act": act, "serie": serie_jours(act), "faibles": faibles, "neufs": neufs, "today": today}


# ═══════════════════════════ fenêtre ═══════════════════════════
def charger_atelier():
    spec = importlib.util.spec_from_file_location("atelier_code", os.path.join(ICI, "Atelier.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


EXTRA_CSS = """
.kpi { font-size: 24px; font-weight: 800; }
.spark { font-family: monospace; font-size: 22px; }
.modtitre { font-size: 15px; font-weight: 800; }
.bon { color: #5dcaa5; font-weight: 700; } .mauvais { color: #f06a6a; font-weight: 700; } .indice { color: #f2c06b; }
progressbar.grosse trough, progressbar.grosse progress { min-height: 10px; border-radius: 5px; }
.p-lab { color: #a29cb8; font-size: 11.5px; font-weight: 800; letter-spacing: 1px; }
.p-kpi { background-color: alpha(white, 0.08); border-radius: 12px; }
.p-kval { font-size: 24px; font-weight: 800; }
.p-sous { color: #a29cb8; font-size: 12px; }
.p-chip { border-radius: 999px; padding: 3px 10px; font-size: 12px; }
.p-chip.rv { background-color: alpha(#fab387, 0.16); color: #fab387; } .p-chip.dec { background-color: alpha(#a6e3a1, 0.14); color: #a6e3a1; }
.p-puce { border: 1px solid alpha(white, 0.14); border-radius: 999px; padding: 2px 10px; color: #a29cb8; font-size: 12px; }
.p-at { background-color: alpha(white, 0.08); border-radius: 14px; }
.p-det { background-color: alpha(black, 0.18); border-radius: 10px; }
.p-titre { font-size: 14px; font-weight: 800; }
button.p-plein { background-color: #c678dd; border-color: #c678dd; } button.p-plein label { color: #1b1029; font-weight: bold; }
button.p-btn { padding: 2px 10px; }
"""
FICHIERS_ICONES = {"reseau": "🌐", "logs": "🔍", "web": "🕸️", "crypto": "🔐", "entretien": "🎤"}


def carres(ok, total=OBJECTIF, n=10, couleur="#fab387"):
    """▰▰▱▱▱… en texte Pango (comme les infobulles de la barre)"""
    k = min(n, round(n * ok / total)) if total else 0
    return f"<span font_family='monospace' size='large' foreground='{couleur}'>{'▰' * k}</span><span font_family='monospace' size='large' foreground='#6a6385'>{'▱' * (n - k)}</span>"
LANCEURS = {"revisions": ["python3", "Revisions.py"], "code": ["bash", "Atelier.sh", "ouvrir"], "reseau": ["python3", "Reseau.py"],
            "logs": ["python3", "Logs.py"], "web": ["python3", "Web.py"], "crypto": ["python3", "CryptoAtelier.py"], "entretien": ["python3", "Entretien.py"]}


def fenetre(integre=False, parent=None):
    """integre=True : pas de fenêtre à soi, on rend l'objet (app.sc = zone à insérer, app.afficher = recalcul)"""
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    if not integre: GLib.set_prgname("atelier-progres")
    V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
    at = charger_atelier()

    class App:
        def __init__(self):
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
            if integre: self.win = parent
            else:
                self.win = Gtk.Window(title="Ma progression"); self.win.set_default_size(980, 820)
                self.win.connect("destroy", lambda *_: Gtk.main_quit()); self.win.connect("key-press-event", self.touche)
                hb = Gtk.HeaderBar(); hb.set_show_close_button(True); hb.set_title("Ma progression")
                b = Gtk.Button(label="❓"); b.connect("clicked", self.aide); hb.pack_start(b)
                r = Gtk.Button(label="🔄 Actualiser"); r.connect("clicked", lambda *_: self.afficher()); hb.pack_end(r)
                self.win.set_titlebar(hb)
            sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); self.sc = sc
            self.col = Gtk.Box(orientation=V, spacing=12); self.col.set_border_width(16); sc.add(self.col)
            if not integre: self.win.add(sc)

        def cls(self, w, *n):
            for x in n: w.get_style_context().add_class(x)
            return w

        def lbl(self, t="", *n, wrap=True):
            l = Gtk.Label(label=t); l.set_xalign(0); l.set_line_wrap(wrap); return self.cls(l, *n)

        def barre(self, frac, grosse=False):
            b = Gtk.ProgressBar(); b.set_fraction(max(0.0, min(1.0, frac))); b.set_hexpand(True)
            return self.cls(b, "grosse") if grosse else b

        def carte(self, titre, cle=None):
            c = self.cls(Gtk.Box(orientation=V, spacing=6), "carte"); c.set_border_width(14)
            tete = Gtk.Box(spacing=8); tete.pack_start(self.lbl(titre, "modtitre"), True, True, 0)
            if cle:
                o = Gtk.Button(label="Ouvrir ›"); o.connect("clicked", lambda *_: self.ouvrir(cle)); tete.pack_end(o, False, False, 0)
            c.pack_start(tete, False, False, 0); self.col.pack_start(c, False, False, 0); return c

        def ligne(self, c, texte, frac, droite):
            h = Gtk.Box(spacing=10); g = self.lbl(texte); g.set_size_request(250, -1)
            h.pack_start(g, False, False, 0); h.pack_start(self.barre(frac), True, True, 0)
            h.pack_end(self.cls(Gtk.Label(label=droite), "muted"), False, False, 0); c.pack_start(h, False, False, 0)

        def anneau(self, pct, couleur, texte, taille=54):
            import math
            z = Gtk.DrawingArea(); z.set_size_request(taille, taille)
            def dessin(_w, cr):
                r, c = taille / 2 - 5, taille / 2
                cr.set_line_width(7); cr.set_source_rgba(1, 1, 1, 0.1); cr.arc(c, c, r, 0, 2 * math.pi); cr.stroke()
                if pct > 0:
                    cr.new_path(); cr.set_source_rgb(*(int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)))
                    cr.arc(c, c, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(pct, 100) / 100); cr.stroke()
                cr.new_path(); cr.set_source_rgb(0.93, 0.91, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(12)
                e = cr.text_extents(texte); cr.move_to(c - e.width / 2 - e.x_bearing, c + e.height / 2); cr.show_text(texte)
            z.connect("draw", dessin); return z

        def graphique(self, act):
            """barres des 7 jours, valeur au-dessus, aujourd'hui en jaune"""
            z = Gtk.DrawingArea(); z.set_size_request(320, 140)
            def dessin(w, cr):
                W, Hh = w.get_allocated_width(), w.get_allocated_height(); n = len(act); m = max([v for _, v in act] + [1])
                pas = W / n; haut = Hh - 36
                for i, (j, v) in enumerate(act):
                    ici = i == n - 1; x = pas * i + pas * 0.18; lw = pas * 0.64; h = max(3, haut * v / m)
                    cr.new_path()
                    if ici: cr.set_source_rgb(0.976, 0.886, 0.686)
                    else: cr.set_source_rgba(0.776, 0.471, 0.867, 0.75)
                    cr.rectangle(x, 18 + haut - h, lw, h); cr.fill()
                    cr.select_font_face("Sans", 0, 1); cr.set_font_size(11); cr.set_source_rgb(0.93, 0.91, 0.96)
                    s = str(v); e = cr.text_extents(s); cr.move_to(x + lw / 2 - e.width / 2, 14 + haut - h); cr.show_text(s)
                    cr.select_font_face("Sans", 0, 1 if ici else 0); cr.set_source_rgb(*((0.976, 0.886, 0.686) if ici else (0.64, 0.61, 0.72)))
                    s = JOURS[dt.date.fromordinal(j).weekday()]; e = cr.text_extents(s); cr.move_to(x + lw / 2 - e.width / 2, Hh - 4); cr.show_text(s)
            z.connect("draw", dessin); return z

        def boite(self, *classes, bord=14):
            e = self.cls(Gtk.EventBox(), *classes); b = Gtk.Box(orientation=V, spacing=8); b.set_border_width(bord); e.add(b); return e, b

        def afficher(self):
            for ch in self.col.get_children(): self.col.remove(ch)
            d = tout_calculer(); self.d = d
            if not hasattr(self, "ouverts"): self.ouverts = set(x for x in os.environ.get("PROGRES_OUVERT", "").split(",") if x)   # (variable de test)
            # ── cette semaine : 3 chiffres + graphique + puces ──
            e, c = self.boite("carte"); self.col.pack_start(e, False, False, 0)
            c.pack_start(self.lbl("📅  CETTE SEMAINE", "p-lab"), False, False, 0)
            h = Gtk.Box(spacing=16); c.pack_start(h, False, False, 0)
            try: import Responsive; Responsive.empiler(h, 760)          # 📐 chiffres et graphique l'un sous l'autre si étroit
            except Exception: pass
            g = Gtk.Box(orientation=V, spacing=10); h.pack_start(g, True, True, 0)
            k = Gtk.Box(spacing=8, homogeneous=True); g.pack_start(k, False, False, 0)
            auj = d["act"][-1][1]; sem = sum(n for _, n in d["act"])
            for val, nom in ((str(auj), "aujourd'hui"), (str(sem), "sur 7 jours"), (f"{d['serie']} 🔥", "jours d'affilée")):
                ek, bk = self.boite("p-kpi", bord=10); bk.set_spacing(0)
                bk.pack_start(self.lbl(val, "p-kval"), False, False, 0); bk.pack_start(self.lbl(nom, "p-sous"), False, False, 0); k.pack_start(ek, True, True, 0)
            fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, column_spacing=6, row_spacing=6); g.pack_start(fl, False, False, 0)
            for _, _, th, tx, _ in d["faibles"]: fl.add(self.cls(Gtk.Label(label=f"🔁 {th} · {tx} %"), "p-chip", "rv"))
            for _, _, th in d["neufs"]: fl.add(self.cls(Gtk.Label(label=f"🌱 {th}"), "p-chip", "dec"))
            if not d["faibles"] and not d["neufs"]: fl.add(self.cls(Gtk.Label(label="✅ Rien à rattraper"), "p-chip", "dec"))
            h.pack_start(self.graphique(d["act"]), True, True, 0)
            c.pack_start(self.lbl("Ateliers comptés d'une ouverture de la page à la suivante · Révisions exactes jour par jour.", "p-sous"), False, False, 0)
            # ── révisions ──
            r = d["rev"]; e, c = self.boite("carte"); self.col.pack_start(e, False, False, 0)
            h = Gtk.Box(spacing=8); h.pack_start(self.lbl("🃏  RÉVISIONS", "p-lab"), True, True, 0)
            if r["dues"]:
                bd = self.cls(Gtk.Button(label=f"▶ {r['dues']} à revoir"), "p-plein"); bd.connect("clicked", lambda *_: self.ouvrir("revisions")); h.pack_end(bd, False, False, 0)
            bo = self.cls(Gtk.Button(label="Ouvrir ›"), "p-btn"); bo.connect("clicked", lambda *_: self.ouvrir("revisions")); h.pack_end(bo, False, False, 0)
            c.pack_start(h, False, False, 0)
            self.ligne(c, f"Cartes déjà vues : {r['vues']} / {r['total']}", r["vues"] / r["total"] if r["total"] else 0, f"{taux(r['vues'], r['total'])} %")
            self.ligne(c, f"Cartes mûres (bien ancrées) : {r['mures']}", r["mures"] / r["total"] if r["total"] else 0, f"{taux(r['mures'], r['total'])} %")
            pu = Gtk.Box(spacing=6); c.pack_start(pu, False, False, 0)
            for s in (f"🔥 série {r['serie']} jour(s)", f"30 jours : {r['reponses30']} réponses", f"✅ {r['reussite30']} % de réussite"):
                pu.pack_start(self.cls(Gtk.Label(label=s), "p-puce"), False, False, 0)
            # ── ateliers en cartes ──
            e, c = self.boite("carte"); self.col.pack_start(e, False, False, 0)
            c.pack_start(self.lbl("🧪  MES ATELIERS · Détails ▾ = chaque thème", "p-lab"), False, False, 0)
            grille = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True); c.pack_start(grille, False, False, 0)
            kc = d["code"]
            ateliers = [("code", "🧑‍💻 Atelier de code", 100 * (kc["comprises"] + kc["defis_faits"]) / max(1, kc["recettes"] + kc["defis"]),
                         f"Recettes {kc['comprises']}/{kc['recettes']} · défis {kc['defis_faits']}/{kc['defis']}", "#c678dd")]
            for cle, nom, _ in MODULES:
                q = d["quiz"][cle]; fr = fraction_quiz(q["themes"])
                faits = [(th, ok, tot) for th, ok, tot in q["themes"] if tot]
                det = (f"{faits[0][0]} {faits[0][1]}/{OBJECTIF} · {taux(faits[0][1], faits[0][2])} % de réussite" if len(faits) == 1 else
                       f"{len(faits)} thème(s) commencé(s) sur {len(q['themes'])}" if faits else f"{len(q['themes'])} thèmes · pas encore commencé")
                ateliers.append((cle, nom, 100 * fr, det, {"reseau": "#89b4fa", "logs": "#f9e2af", "web": "#a6e3a1", "crypto": "#fab387", "entretien": "#f38ba8"}.get(cle, "#c678dd")))
            ligne, col = 0, 0
            for cle, nom, pct, det, coul in ateliers:
                ouvert = cle in self.ouverts
                ea, ba = self.boite("p-at", bord=12)
                hh = Gtk.Box(spacing=12); ba.pack_start(hh, False, False, 0)
                hh.pack_start(self.anneau(pct, coul, f"{round(pct)}%"), False, False, 0)
                vb = Gtk.Box(orientation=V, spacing=4); hh.pack_start(vb, True, True, 0)
                tl = Gtk.Box(spacing=6); vb.pack_start(tl, False, False, 0)
                tl.pack_start(self.lbl(nom, "p-titre", wrap=False), True, True, 0)
                bdet = self.cls(Gtk.Button(label="Détails ▴" if ouvert else "Détails ▾"), "p-btn")
                bdet.connect("clicked", lambda _b, k=cle: (self.ouverts.symmetric_difference_update({k}), self.afficher()))
                bouv = self.cls(Gtk.Button(label="Ouvrir ›"), "p-btn"); bouv.connect("clicked", lambda _b, k=cle: self.ouvrir(k))
                tl.pack_end(bouv, False, False, 0); tl.pack_end(bdet, False, False, 0)
                vb.pack_start(self.lbl(det, "p-sous"), False, False, 0)
                if ouvert:
                    ed, bd = self.boite("p-det", bord=10); ba.pack_start(ed, False, False, 0)
                    gd = Gtk.Grid(column_spacing=14, row_spacing=4); bd.pack_start(gd, False, False, 0)
                    if cle == "code":
                        lignes = [("Recettes comprises", kc["comprises"], kc["recettes"], f"{kc['comprises']}/{kc['recettes']} · {taux(kc['comprises'], kc['recettes'])} %"),
                                  ("Défis réussis", kc["defis_faits"], kc["defis"], f"{kc['defis_faits']}/{kc['defis']} · {taux(kc['defis_faits'], kc['defis'])} %")]
                        pied = f"⭐ {kc['favoris']} recette(s) en favori"
                    else:
                        q = d["quiz"][cle]
                        lignes = [(th, ok, OBJECTIF, f"{ok}/{OBJECTIF} · " + (f"{taux(ok, tot)} %" if tot else "—")) for th, ok, tot in q["themes"]]
                        ex = q["examens"][0] if q["examens"] else None
                        pied = f"🏅 meilleure série : {q['serie_max']} · " + (f"🎓 dernier examen : {ex['score']}/{ex['total']}" if ex else "🎓 examen : pas encore passé")
                    for i, (th, ok, tot, droite) in enumerate(lignes):
                        a1 = self.lbl(th, wrap=False); a1.set_hexpand(True); gd.attach(a1, 0, i, 1, 1)
                        sq = Gtk.Label(); sq.set_markup(carres(ok, tot, couleur=coul)); gd.attach(sq, 1, i, 1, 1)
                        gd.attach(self.cls(Gtk.Label(label=droite, xalign=1), "p-sous"), 2, i, 1, 1)
                    bd.pack_start(self.lbl(pied, "p-sous"), False, False, 0)
                    if col == 1: ligne += 1; col = 0
                    grille.attach(ea, 0, ligne, 2, 1); ligne += 1; col = 0
                else:
                    grille.attach(ea, col, ligne, 1, 1); col += 1
                    if col == 2: col = 0; ligne += 1
            try: import Responsive; Responsive.colonnes(grille, 1000, 1)   # 📐 ateliers sur 1 colonne si étroit
            except Exception: pass
            self.col.show_all()

        def ouvrir(self, cle):
            cmd = list(LANCEURS[cle]); cmd[1] = os.path.join(ICI, cmd[1])
            subprocess.Popen(["setsid", "-f"] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def aide(self, *_):
            m = Gtk.MessageDialog(parent=self.win, flags=Gtk.DialogFlags.MODAL, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.CLOSE, text="Ma progression")
            m.format_secondary_text("Une page pour voir où tu en es dans tous tes outils d'apprentissage.\n"
                                    "• 🃏 Révisions : cartes déjà vues et cartes « mûres » (bien ancrées).\n"
                                    f"• 🧑‍💻 Atelier de code : recettes comprises (✓) et défis réussis.\n"
                                    f"• Ateliers réseau, logs, web, crypto et 🎤 entretien : une barre par thème, pleine à {OBJECTIF} réussites (entretien : réponses couvrant au moins 75 % des points clés). Le pourcentage est ton taux de réussite.\n"
                                    f"• 🔁 « À revoir » = thèmes sous {SEUIL_FAIBLE} % de réussite (au moins 5 essais). 🌱 « À découvrir » = jamais essayés.\n"
                                    "• « Ouvrir › » lance l'outil. 🔄 recalcule la page.\n"
                                    "• Cette page ne modifie rien chez les autres outils. Son petit carnet : ~/.local/share/atelier-code/progres.json")
            m.run(); m.destroy()

        def touche(self, _w, ev):
            if ev.keyval == Gdk.KEY_Escape: self.win.destroy(); return True
            return False

    app = App(); app.afficher()
    if integre: return app
    app.win.show_all(); Gtk.main(); return app


def une_seule_fenetre():
    moi = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", "UserScripts/Progres.py"], capture_output=True, text=True).stdout.split():
        if int(pid) != moi:
            subprocess.run(["hyprctl", "dispatch", "hl.dsp.focus({ window = 'class:^(atelier-progres)$' })"], capture_output=True); return True
    return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0)
    if une_seule_fenetre(): sys.exit(0)
    fenetre()
