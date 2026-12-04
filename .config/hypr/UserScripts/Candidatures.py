#!/usr/bin/env python3
"""🎯 Suivi des candidatures : un tableau simple (organisme, poste, date, statut, prochaine étape) + relances automatiques.
   Candidatures.py             → ouvre le tableau (Échap = fermer)
   Candidatures.py ajouter     → ouvre le tableau avec la boîte « Ajouter » déjà ouverte
   Candidatures.py relances    → liste les relances à faire (texte)     Candidatures.py resume → « 2 candidatures à relancer » (ou rien)
   Candidatures.py csv         → exporte ~/Documents/CV/candidatures.csv
   Les données sont dans UN fichier : ~/.local/share/candidatures/candidatures.json (rien n'est envoyé nulle part).
   Statut : Envoyée → Relancée → Entretien → Acceptée / Refus (un clic sur le statut passe au suivant).
   Relance conseillée 7 jours après l'envoi (ou après la dernière relance)."""
import os, sys, json, csv, time, datetime as dt, subprocess

DATA = os.environ.get("CANDID_DATA") or os.path.expanduser("~/.local/share/candidatures/candidatures.json")
STATUTS = ["Envoyée", "Relancée", "Entretien", "Acceptée", "Refus"]
COULEUR = {"Envoyée": "#89b4fa", "Relancée": "#fab387", "Entretien": "#f9e2af", "Acceptée": "#a6e3a1", "Refus": "#f38ba8"}
DELAI = 7
FILTRES = [("toutes", "Toutes", None), ("envoyees", "Envoyées", ("Envoyée", "Relancée")), ("entretiens", "Entretiens", ("Entretien",)),
           ("reponses", "Réponses", ("Acceptée", "Refus"))]


# ───────────── logique (sans interface, testable) ─────────────
def charger(chemin=None):
    try:
        d = json.load(open(chemin or DATA, encoding="utf-8"))
        return [c for c in d if isinstance(c, dict)]
    except (OSError, ValueError):
        return []


def sauver(liste, chemin=None):
    chemin = chemin or DATA
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(liste, f, ensure_ascii=False, indent=1)
    os.replace(tmp, chemin)


def nouvelle(organisme, poste, lien="", date=None, today=None):
    today = today or dt.date.today()
    return {"id": int(time.time() * 1000), "organisme": organisme.strip(), "poste": poste.strip(), "lien": lien.strip(),
            "date": (date or today).isoformat(), "statut": "Envoyée", "relance_le": "", "etape": "", "notes": ""}


def lire_date(t):
    """'2026-10-29' ou '29/10/2026' (ou '29/10') → date, sinon None"""
    t = (t or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try: return dt.datetime.strptime(t, fmt).date()
        except ValueError: pass
    try:
        j, m = t.replace("-", "/").split("/")[:2]; today = dt.date.today()
        return dt.date(today.year, int(m), int(j))
    except Exception:
        return None


def fr(iso):
    d = lire_date(iso)
    return d.strftime("%d/%m/%Y") if d else (iso or "")


def suivant(statut):
    i = STATUTS.index(statut) if statut in STATUTS else -1
    return STATUTS[(i + 1) % len(STATUTS)]


def changer_statut(c, nouveau, today=None):
    c["statut"] = nouveau
    if nouveau == "Relancée": c["relance_le"] = (today or dt.date.today()).isoformat()


def base_relance(c):
    return lire_date(c.get("relance_le")) if c.get("statut") == "Relancée" else lire_date(c.get("date"))


def a_relancer(c, today=None):
    if c.get("statut") not in ("Envoyée", "Relancée"): return False
    b = base_relance(c)
    return bool(b) and ((today or dt.date.today()) - b).days >= DELAI


def prochaine_etape(c, today=None):
    """(texte, urgent)"""
    today = today or dt.date.today(); s = c.get("statut")
    if s in ("Envoyée", "Relancée"):
        b = base_relance(c)
        if not b: return "", False
        d = (b + dt.timedelta(days=DELAI))
        return ("Relancer (J+%d)" % DELAI, True) if d <= today else ("Relance le " + d.strftime("%d/%m"), False)
    if s == "Entretien": return (c.get("etape") or "Préparer l'entretien"), False
    if s == "Acceptée": return (c.get("etape") or "Confirmer"), False
    return (c.get("etape") or "Terminé"), False


def relances(liste, today=None):
    return [c for c in liste if a_relancer(c, today)]


def compter(liste):
    return {k: len([c for c in liste if f is None or c.get("statut") in f]) for k, _, f in FILTRES}


def resume(liste=None, today=None):
    r = relances(liste if liste is not None else charger(), today)
    return "%d candidature%s à relancer" % (len(r), "s" if len(r) > 1 else "") if r else ""


def filtrer(liste, cle):
    f = next((x[2] for x in FILTRES if x[0] == cle), None)
    out = [c for c in liste if f is None or c.get("statut") in f]
    return sorted(out, key=lambda c: c.get("date", ""), reverse=True)


def exporter_csv(liste, chemin):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["Organisme", "Poste", "Envoyée le", "Statut", "Prochaine étape", "Lien", "Notes"])
        for c in sorted(liste, key=lambda c: c.get("date", ""), reverse=True):
            w.writerow([c.get("organisme", ""), c.get("poste", ""), fr(c.get("date")), c.get("statut", ""), prochaine_etape(c)[0],
                        c.get("lien", ""), c.get("notes", "")])
    return chemin


def notifier(titre, texte):
    try: subprocess.run(["notify-send", titre, texte])
    except Exception: pass


# ───────────── fenêtre ─────────────
def deja_ouvert():
    """vrai si une AUTRE fenêtre de cet outil tourne déjà (sans compter ce processus ni le shell qui l'a lancé)"""
    moi = {os.getpid(), os.getppid()}
    r = subprocess.run(["pgrep", "-f", r"python3?\s.*Candidatures\.py(\s|$)"], capture_output=True, text=True)
    return any(int(p) not in moi for p in r.stdout.split())


def fenetre(ouvrir_ajout=False):
    import gi
    gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk, GLib
    GLib.set_prgname("candidatures")
    V = Gtk.Orientation.VERTICAL
    css = b"""
    window { background-color: rgba(23, 21, 34, 0.94); color: #e8e6f0; }
    label { color: #e8e6f0; }
    .gros { font-size: 20px; font-weight: 800; }
    .muted { color: #9a94b8; font-size: 12px; }
    .entete { color: #9a94b8; font-weight: bold; font-size: 12px; }
    .urgent { color: #fab387; font-weight: bold; }
    .carte { background-color: alpha(white, 0.05); border-radius: 12px; border: 1px solid alpha(#4f9cf9, 0.25); }
    button { background-image: none; background-color: alpha(white, 0.06); color: #e8e6f0; border: 1px solid alpha(#4f9cf9, 0.45);
             border-radius: 8px; box-shadow: none; text-shadow: none; padding: 4px 12px; }
    button:hover { background-color: alpha(#4f9cf9, 0.2); }
    button.chip { border-radius: 999px; padding: 4px 14px; }
    button.chip-actif { background-color: #4f9cf9; color: #1b1029; font-weight: bold; }
    button.ajout { background-color: #f9e2af; color: #1b1029; font-weight: bold; border-color: #f9e2af; }
    button.statut { border-radius: 999px; font-weight: bold; color: #11111b; border: none; padding: 2px 12px; }
    entry { background-color: alpha(white, 0.08); color: #e8e6f0; }
    """
    for s, c in COULEUR.items(): css += (" button.s-%s { background-color: %s; }" % (s, c)).encode()
    p = Gtk.CssProvider()
    try: p.load_from_data(__import__("CouleurCava").teinter(css))
    except Exception: p.load_from_data(css)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)

    def cls(w, *n):
        for x in n:
            if x: w.get_style_context().add_class(x)
        return w

    def L(t, *n, wrap=False):
        l = cls(Gtk.Label(label=t, xalign=0), *n); l.set_line_wrap(wrap); return l

    win = Gtk.Window(title="Candidatures"); win.set_default_size(1000, 700)
    v = win.get_screen().get_rgba_visual()
    if v: win.set_visual(v)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else False)
    etat = {"liste": charger(), "filtre": "toutes"}
    corps = Gtk.Box(orientation=V, spacing=12); corps.set_border_width(18)
    corps.pack_start(L("🎯  Mes candidatures", "gros"), False, False, 0)
    barre = Gtk.Box(spacing=8); corps.pack_start(barre, False, False, 0)
    zone = Gtk.Box(orientation=V, spacing=0)
    sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(zone)
    carte = cls(Gtk.EventBox(), "carte"); cb = Gtk.Box(orientation=V); cb.set_border_width(10); cb.pack_start(sc, True, True, 0); carte.add(cb)
    corps.pack_start(carte, True, True, 0)
    bas = L("", "muted", wrap=True); corps.pack_start(bas, False, False, 0)
    win.add(corps)

    def dialogue(titre, champs, statut=None, supprimable=False):
        """champs = [(étiquette, valeur)] → (textes, statut, 'ok'|'suppr') ou None si annulé"""
        dlg = Gtk.Dialog(title=titre, transient_for=win, modal=True)
        if supprimable: dlg.add_button("Supprimer", 2)
        dlg.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Valider", Gtk.ResponseType.OK)
        box = dlg.get_content_area(); box.set_spacing(6); box.set_border_width(12); ents = []
        for lib, val in champs:
            box.pack_start(L(lib, "muted"), False, False, 0)
            e = Gtk.Entry(); e.set_text(val); e.set_activates_default(True); e.set_width_chars(50); box.pack_start(e, False, False, 0); ents.append(e)
        cbs = None
        if statut:
            box.pack_start(L("Statut", "muted"), False, False, 0)
            cbs = Gtk.ComboBoxText()
            for s in STATUTS: cbs.append_text(s)
            cbs.set_active(STATUTS.index(statut) if statut in STATUTS else 0); box.pack_start(cbs, False, False, 0)
        dlg.set_default_response(Gtk.ResponseType.OK); dlg.show_all()
        r = dlg.run(); textes = [e.get_text() for e in ents]; st = cbs.get_active_text() if cbs else None
        dlg.destroy()
        if r == Gtk.ResponseType.OK: return textes, st, "ok"
        if r == 2: return textes, st, "suppr"
        return None

    def sauver_liste():
        sauver(etat["liste"]); dessiner()

    def ajouter(*_):
        r = dialogue("Ajouter une candidature", [("Organisme", ""), ("Poste ou formation", ""), ("Lien de l'offre (facultatif)", ""),
                                                 ("Date d'envoi (jj/mm/aaaa)", dt.date.today().strftime("%d/%m/%Y"))])
        if not r or not r[0][0].strip(): return
        t = r[0]; etat["liste"].append(nouvelle(t[0], t[1], t[2], lire_date(t[3])))
        sauver_liste()

    def modifier(c):
        r = dialogue("Modifier : " + c.get("organisme", ""), [("Organisme", c.get("organisme", "")), ("Poste ou formation", c.get("poste", "")),
                     ("Date d'envoi (jj/mm/aaaa)", fr(c.get("date"))), ("Lien de l'offre", c.get("lien", "")),
                     ("Prochaine étape (ex. entretien jeudi 14 h)", c.get("etape", "")), ("Notes", c.get("notes", ""))],
                     statut=c.get("statut", "Envoyée"), supprimable=True)
        if not r: return
        t, st, act = r
        if act == "suppr":
            m = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO,
                                  text="Supprimer « %s » du tableau ?" % c.get("organisme", ""))
            ok = m.run() == Gtk.ResponseType.YES; m.destroy()
            if ok: etat["liste"] = [x for x in etat["liste"] if x is not c]; sauver_liste()
            return
        c["organisme"], c["poste"], c["lien"], c["etape"], c["notes"] = t[0].strip(), t[1].strip(), t[3].strip(), t[4].strip(), t[5].strip()
        c["date"] = (lire_date(t[2]) or lire_date(c.get("date")) or dt.date.today()).isoformat()
        if st and st != c.get("statut"): changer_statut(c, st)
        sauver_liste()

    def avancer(c):
        changer_statut(c, suivant(c.get("statut", "Envoyée"))); sauver_liste()

    def ouvrir_lien(u):
        subprocess.Popen(["xdg-open", u], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def filtre(cle):
        etat["filtre"] = cle; dessiner()

    def dessiner():
        for w in barre.get_children(): barre.remove(w)
        n = compter(etat["liste"])
        for cle, nom, _ in FILTRES:
            b = cls(Gtk.Button(label="%s  %d" % (nom, n[cle])), "chip", "chip-actif" if etat["filtre"] == cle else "")
            b.connect("clicked", lambda _b, k=cle: filtre(k)); barre.pack_start(b, False, False, 0)
        bt = cls(Gtk.Button(label="➕  Ajouter"), "ajout"); bt.connect("clicked", ajouter); barre.pack_end(bt, False, False, 0)
        for w in zone.get_children(): zone.remove(w)
        lignes = filtrer(etat["liste"], etat["filtre"])
        g = Gtk.Grid(column_spacing=18, row_spacing=10); g.set_border_width(6)
        for i, t in enumerate(("Organisme", "Poste / formation", "Envoyée le", "Statut", "Prochaine étape", "")):
            g.attach(L(t, "entete"), i, 0, 1, 1)
        for r, c in enumerate(lignes, start=1):
            txt, urgent = prochaine_etape(c)
            g.attach(L(c.get("organisme", ""), wrap=True), 0, r, 1, 1)
            g.attach(L(c.get("poste", ""), wrap=True), 1, r, 1, 1)
            g.attach(L(fr(c.get("date"))), 2, r, 1, 1)
            s = c.get("statut", "Envoyée"); b = cls(Gtk.Button(label=s), "statut", "s-" + s)
            b.set_tooltip_text("Clic = passer au statut suivant"); b.connect("clicked", lambda _b, x=c: avancer(x)); b.set_halign(Gtk.Align.START)
            g.attach(b, 3, r, 1, 1)
            g.attach(L(txt, "urgent" if urgent else "", wrap=True), 4, r, 1, 1)
            act = Gtk.Box(spacing=6)
            e = Gtk.Button(label="✏️"); e.set_tooltip_text("Modifier, notes, supprimer"); e.connect("clicked", lambda _b, x=c: modifier(x)); act.pack_start(e, False, False, 0)
            if c.get("lien"):
                o = Gtk.Button(label="🔗"); o.set_tooltip_text("Ouvrir l'offre"); o.connect("clicked", lambda _b, u=c["lien"]: ouvrir_lien(u)); act.pack_start(o, False, False, 0)
            g.attach(act, 5, r, 1, 1)
        if not lignes:
            g.attach(L("Rien ici pour l'instant. Clique sur « Ajouter » après chaque candidature envoyée.", "muted"), 0, 1, 5, 1)
        zone.pack_start(g, False, False, 0)
        rel = relances(etat["liste"])
        bas.set_text(("🔔  À relancer : " + " · ".join(c.get("organisme", "") for c in rel)) if rel else
                     "Clic sur un statut = il passe au suivant (Envoyée → Relancée → Entretien → Acceptée ou Refus). ✏️ = notes, étape, suppression.")
        zone.show_all(); barre.show_all()

    dessiner(); win.show_all()
    if ouvrir_ajout: GLib.idle_add(lambda: (ajouter(), False)[1])
    Gtk.main()


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "relances":
        for c in relances(charger()): print("%s · %s · %s" % (c.get("organisme", ""), c.get("poste", ""), prochaine_etape(c)[0]))
    elif a == "resume": print(resume())
    elif a == "csv":
        ch = exporter_csv(charger(), os.path.expanduser("~/Documents/CV/candidatures.csv"))
        notifier("📤 Candidatures exportées", ch.replace(os.path.expanduser("~"), "~"))
    elif a in ("-h", "--help"): print(__doc__)
    else:
        if deja_ouvert(): sys.exit(0)
        fenetre(ouvrir_ajout=(a == "ajouter"))
