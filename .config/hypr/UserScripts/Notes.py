#!/usr/bin/env python3
"""📝 Bloc-notes (clic droit sur la date · menu principal Super+Z → Agenda)
Notes en Markdown dans ~/Notes/ (une note = un fichier .md) · enregistrement automatique.
Le Markdown est mis en forme pendant qu'on tape : # titres, **gras**, *italique*, `code`, - listes, - [ ] cases à cocher (clic = cocher).
Ctrl+N nouvelle note · Ctrl+F chercher · Ctrl+P épingler · Ctrl+B gras · Ctrl+I italique · Ctrl+Entrée cocher · Échap fermer.
« / » en début de ligne = menu de mise en forme et de priorité au clavier · priorité : 1! (urgent) … 5! (quand j'ai le temps) en fin de ligne.
  Notes.py          → les notes (nouvelle note prête)
  Notes.py menu     → la fenêtre 📝 Notes (Super+O, NotesPoste.py) : note rapide, mes notes, dernières notes, agenda, cyber
  Notes.py rapide   → note rapide (Super+O → ⚡) : Entrée = dans 📥 Boîte de réception · Ctrl+Entrée = aussi dans Super Productivity
  Notes.py boite    → ouvre la note 📥 Boîte de réception
  Notes.py ~/Notes/x.md → ouvre cette note-là"""
import os, re, sys, time, hashlib, datetime as dt, subprocess, gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
import Responsive                                   # 📐 fenêtre qui s'adapte à sa taille

# La syntaxe et les notes cyber sont dans des fichiers à part (plus faciles à lire et à tester) :
from notes_syntaxe import (TAG_RE, PRIO_RE, PRIOS, CASE_RE, COMMENT_RE, RE_LIEU, RE_DUREE, RE_RAPPEL, RE_START,
    RE_RECUR, RE_DUE, RE_PRIO2, JOURS, COULEUR_RE, WIKI_RE, BLOC_RE, BLOCS, SEP_RE, SEPC, TERM_RE, BARRE_RE,
    RE_LIEU_TXT, sans_comment, _fait, fin_term, terminer, reactiver, progres, barre_prog, diff_texte, parse_heure,
    parse_jour, analyser, REL_RE, delta_de, rappel_datetime, jolie_echeance, lire, prio_de, sans_prio,
    dessin_cadre, dessin_bulle, dessin_titre, dessin_ligne, fleche_auto, DESSIN_RE)
from notes_cyber import (CY, MODELES, SOURCES_NOMS, MODELE_DEPART, MODELE_SALLE, CARTE_SEP, CARTE_TITRE,
    CARTE_PAQUET, cartes_de_note, envoyer_cartes, ip_vpn, slug, remplir_modele, sources_cyber, modeles_cyber,
    modele_defaut)

D = os.path.expanduser("~/Notes"); os.makedirs(D, exist_ok=True)
EP = os.path.join(D, ".epingles"); CORB = os.path.join(D, ".corbeille"); TAGS = os.path.join(D, ".tags")
SPW = os.path.expanduser("~/.config/hypr/UserScripts/superprod/sp-waybar.py")
BOITE = os.path.join(D, "Boite-de-reception.md")
MODE = sys.argv[1] if len(sys.argv) > 1 else ""
REPRISE = os.path.join(D, ".reprise")                      # dernière note fermée + l'heure
REPRISE_MIN = os.path.join(D, ".reprise-duree")            # minutes avant oubli (-1 = toujours, 0 = jamais, défaut 10)
MODES = os.path.join(D, ".modes")                          # fichier -> type (normale | taches)
RAPPELS = os.path.join(D, ".rappels"); os.makedirs(RAPPELS, exist_ok=True)
LIEUX = os.path.join(D, ".lieux.json")                                                   # 📍 lieux connus + adresse (reste sur ton PC)

def lieux_memoire():
    import json
    try: d = json.loads(lire(LIEUX) or "{}")
    except Exception: d = {}
    return d if isinstance(d, dict) else {}

GLib.set_prgname("note-rapide" if MODE == "rapide" else "bloc-notes")
V = Gtk.Orientation.VERTICAL

CSS = b"""
/* style HUD du Bureau (18/11) : fond sombre, coins nets 4 px, cadres fins, accent = couleur Cava (#c678dd remplace par teinter) */
window { background-color: #131419; color: #ecedf2; }
label { color: #ecedf2; }
.cote { background-color: #0d0e12; border-right: 1px solid #2b2e38; }
.titre-app { font-family: "Space Grotesk", sans-serif; font-weight: bold; font-size: 17px; letter-spacing: 1px; }
.muted { color: #8d92a3; font-size: 11px; font-family: "JetBrains Mono", monospace; }
list, row { background-color: transparent; }
row { border-radius: 3px; padding: 6px 8px; margin: 1px 4px; border: 1px solid transparent; }
row:selected { background-color: alpha(#c678dd, 0.16); border-color: alpha(#c678dd, 0.6); }
row:hover { background-color: #1a1c23; }
.note-titre { font-weight: bold; font-size: 13px; }
.note-apercu { color: #8d92a3; font-size: 11px; }
textview, textview text { background-color: transparent; color: #ecedf2; font-size: 14px; caret-color: #c678dd; }
entry { background-color: #0d0e12; color: #ecedf2; border: 1px solid #2b2e38; border-radius: 4px; padding: 6px 9px; }
entry:focus { border-color: #c678dd; }
button { background-image: none; background-color: #20232c; color: #ecedf2; border: 1px solid #2b2e38;
         border-radius: 4px; box-shadow: none; text-shadow: none; padding: 4px 10px; }
button:hover { border-color: #c678dd; background-color: alpha(#c678dd, 0.12); }
button.accent { background-color: #c678dd; border-color: #c678dd; }
button.accent label { color: #1b1029; font-weight: bold; }
.barre { border-top: 1px solid #2b2e38; }.bandeau { color: #f2c06b; font-size: 12px; padding: 6px 10px; background-color: alpha(#f2c06b, 0.08); border-radius: 4px; border-left: 2px solid #f2c06b; }
.outils button { padding: 2px 9px; min-height: 0; border-color: #2b2e38; background-color: #1a1c23; }
.outils button:hover { background-color: alpha(#c678dd, 0.16); border-color: #c678dd; }
.puce-tag { padding: 1px 8px; min-height: 0; border-radius: 3px; font-size: 11px; background-color: alpha(#f2c06b, 0.10); border-color: alpha(#f2c06b, 0.45); }
.puce-tag label { color: #f2c06b; }
.puce-tag.actif { background-color: alpha(#f2c06b, 0.30); }
popover, popover.background { background-color: #16171d; border: 1px solid #2b2e38; border-radius: 4px; }
popover button { border: none; background-color: transparent; padding: 3px 10px; }
popover button:hover, popover button.premier { background-color: alpha(#c678dd, 0.18); }
popover list, popover row { background-color: transparent; }
popover row { padding: 3px 8px; border-radius: 3px; margin: 0; }
popover row:selected, popover row:hover { background-color: alpha(#c678dd, 0.18); }
.menu-titre { color: #5b6070; font-size: 10px; font-weight: bold; letter-spacing: 2px; padding: 4px 6px 0 6px; font-family: "JetBrains Mono", monospace; }
.menu-astuce { color: #5b6070; font-size: 11px; font-family: "JetBrains Mono", monospace; }
.rapide-aide { color: #8d92a3; font-size: 11px; }
.bandeau-syn { color: #7aa2f7; font-size: 12px; padding: 5px 10px; background-color: alpha(#7aa2f7, 0.10); border-radius: 4px; font-family: monospace; }
"""

# 24/11 : habillage « verre » arrondi (maquette https://claude.ai/artifact/7fUzG82ypCQQrWxF2fNSzc), même famille que Super+O.
# Ajouté APRÈS teinter (qui remet les boutons à 4 px) ; #c678dd = couleur Cava.
VERRE = """
window { background-color: #14151d;
  background-image: radial-gradient(ellipse at 90% 0%, alpha(#c678dd,0.22), transparent 60%), radial-gradient(ellipse at 0% 100%, alpha(#c678dd,0.10), transparent 60%); }
.cote { background-color: alpha(black,0.22); border-right: 1px solid alpha(white,0.10); }
row { border-radius: 10px; }
row:selected { background-color: alpha(#c678dd,0.16); border-color: alpha(#c678dd,0.45); }
row:hover { background-color: alpha(white,0.05); }
entry { background-color: alpha(black,0.25); border: 1px solid alpha(white,0.10); border-radius: 11px; }
button { border-radius: 10px; background-color: alpha(white,0.05); border-color: alpha(white,0.10); }
button.accent { border-radius: 10px; }
.puce-tag { border-radius: 20px; padding: 1px 9px; background-color: alpha(#c678dd,0.16); border: 1px solid alpha(#c678dd,0.35); }
.puce-tag label { color: #eceef5; }
.puce-tag.actif { background-color: alpha(#c678dd,0.45); }
popover, popover.background { border-radius: 12px; background-color: #181a23; border-color: alpha(white,0.10); }
popover button, popover row { border-radius: 8px; }
.barre-verre { background-color: alpha(white,0.05); border: 1px solid alpha(white,0.10); border-radius: 16px; padding: 10px 12px; }
.texte-verre { background-color: alpha(white,0.05); border: 1px solid alpha(white,0.10); border-radius: 14px; padding: 12px 16px; }
label.bulle-jour { border-radius: 20px; padding: 3px 11px; font-size: 11.5px; color: #eceef5; border: 1px solid alpha(white,0.10);
  background-image: linear-gradient(110deg, mix(#c678dd,#1a1030,0.6), mix(#c678dd,#14151d,0.85)); }
label.groupe-titre { font-family: "JetBrains Mono", monospace; font-size: 9.5px; letter-spacing: 2px; color: #9298ab; padding-left: 8px; }
.groupe { background-color: alpha(black,0.22); border: 1px solid alpha(white,0.10); border-radius: 20px; padding: 3px; }
.groupe button { background-color: transparent; border: none; border-radius: 20px; padding: 3px 11px; min-height: 0; box-shadow: none; }
.groupe button:hover, .groupe button:checked { background-color: alpha(white,0.08); }
.groupe button label { font-weight: 600; }
.groupe button.accent { background-color: #c678dd; }
.groupe button.rouge label { color: #f38ba8; }
.puce-ech { border-radius: 20px; }
label.kj-fond { font-size: 260px; font-weight: 900; color: alpha(#c678dd,0.13); }
label.anneau-txt { color: #c9f5da; font-size: 11px; }
label.syn-bulle { font-family: "JetBrains Mono", monospace; font-size: 10.5px; border-radius: 20px; padding: 1px 9px; color: #eceef5; }
label.sb-bleu { background-color: alpha(#7aa2f7,0.28); } label.sb-vert { background-color: alpha(#5fd38d,0.26); }
label.sb-jaune { background-color: alpha(#f0c46a,0.28); } label.sb-mauve { background-color: alpha(#b48ead,0.35); } label.sb-gris { background-color: alpha(white,0.10); }
"""


def kanji_fond(w, cr):
    """dessine 記録 en très grand, en bas à droite, à la couleur Cava (transparent) ; le contenu se dessine ensuite par-dessus"""
    try:
        import CouleurCava; r, g, b = (x / 255 for x in CouleurCava.accent())
    except Exception: r, g, b = 0.78, 0.47, 0.87
    lay = w.create_pango_layout("記\n録"); lay.set_font_description(Pango.FontDescription("Noto Sans CJK JP Black 190"))
    _i, lg = lay.get_pixel_extents()
    cr.set_source_rgba(r, g, b, 0.13); cr.move_to(w.get_allocated_width() - lg.width - 20, w.get_allocated_height() - lg.height - 70)
    PangoCairo.show_layout(cr, lay); return False


def groupe(titre, *boutons):
    """bulle groupée de la maquette : petit titre au-dessus, boutons collés dans une pilule"""
    v = Gtk.Box(orientation=V, spacing=3)
    v.pack_start(cls(Gtk.Label(label=titre, xalign=0), "groupe-titre"), False, False, 0)
    h = cls(Gtk.Box(spacing=2), "groupe")
    for b in boutons: h.pack_start(b, False, False, 0)
    v.pack_start(h, False, False, 0); return v


def anneau(pf, pt):
    """anneau d'avancement des tâches (vert), le % au milieu"""
    import math
    z = Gtk.DrawingArea(); z.set_size_request(36, 36); pc = pf / pt if pt else 0
    def dessin(_z, cr):
        w, h = _z.get_allocated_width(), _z.get_allocated_height(); r = min(w, h) / 2 - 3; cx, cy = w / 2, h / 2
        cr.set_line_width(5); cr.set_source_rgba(1, 1, 1, 0.10); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.stroke()
        cr.set_source_rgb(0.37, 0.83, 0.55); cr.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * pc); cr.stroke()
        t = f"{round(100 * pc)}%"; cr.set_source_rgb(0.93, 0.94, 0.96); cr.select_font_face("Sans", 0, 1); cr.set_font_size(10)
        e = cr.text_extents(t); cr.move_to(cx - e.width / 2 - e.x_bearing, cy - e.height / 2 - e.y_bearing); cr.show_text(t)
    z.connect("draw", dessin); return z


def cls(w, *n):
    for x in n:
        if x: w.get_style_context().add_class(x)
    return w


def titre_de(txt, p):
    for l in txt.splitlines():
        l = l.strip().lstrip("#").strip()
        if l: return l[:60]
    return dt.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%d/%m %Hh%M") if os.path.exists(p) else "Nouvelle note"

def quand(p):
    t = os.path.getmtime(p); d = dt.datetime.fromtimestamp(t); auj = dt.date.today()
    if d.date() == auj: return d.strftime("%H:%M")
    if (auj - d.date()).days == 1: return "hier"
    return d.strftime("%d/%m")


def epingles():
    return set(l.strip() for l in lire(EP).splitlines() if l.strip())


def bandeau_resume():
    """☀️ une ligne du résumé du jour, clic = la fenêtre du résumé (remplie en fond pour ne rien ralentir)"""
    import threading, importlib.util
    boite = Gtk.Box(spacing=6); lab = cls(Gtk.Label(label="☀️ …"), "bulle-jour"); boite.pack_start(lab, False, False, 0)
    ev = Gtk.EventBox(); ev.add(boite); ev.set_tooltip_text("Ma journée (clic pour l'ouvrir)")
    def bulles(t):                                   # « ☀️ Aujourd'hui · 2 rendez-vous · … » → une bulle par morceau (24/11)
        for c in boite.get_children(): boite.remove(c)
        for m in [x.strip() for x in t.split("·") if x.strip()]: boite.pack_start(cls(Gtk.Label(label=m), "bulle-jour"), False, False, 0)
        boite.show_all(); return False
    f = os.path.expanduser("~/.config/hypr/UserScripts/Resume.py")
    ev.connect("button-press-event", lambda *_: subprocess.Popen([sys.executable, f], start_new_session=True))
    def run():
        try:
            spec = importlib.util.spec_from_file_location("resume", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            t = m.ligne()
        except Exception as e: t = "☀️ Ma journée (clic pour l'ouvrir)"
        GLib.idle_add(bulles, t)
    threading.Thread(target=run, daemon=True).start()
    return ev

class Historique:
    """Ctrl+Z / Ctrl+Maj+Z (ou Ctrl+Y) pour le bloc-notes : on note chaque insertion / suppression (position, texte).
    Les lettres tapées à la suite sont regroupées (1 s), un changement fait d'un coup par un bouton ou le menu / = 1 seul pas."""
    MAX = 400
    def __init__(self): self.u = []; self.r = []
    def clear(self): self.u.clear(); self.r.clear()
    def noter(self, op, off, txt, t=None):
        t = time.monotonic() if t is None else t
        self.r.clear()
        if self.u:
            g = self.u[-1]
            if t - g["t"] < 0.03: g["ops"].append([op, off, txt]); g["t"] = t; return          # rafale = un seul pas
            if len(g["ops"]) == 1 and t - g["t"] < 1.0:
                o = g["ops"][0]
                if o[0] == op == "i" and off == o[1] + len(o[2]) and "\n" not in txt and not o[2].endswith("\n"):
                    o[2] += txt; g["t"] = t; return
                if o[0] == op == "d":
                    if off + len(txt) == o[1]: o[1] = off; o[2] = txt + o[2]; g["t"] = t; return   # Retour arrière
                    if off == o[1]: o[2] += txt; g["t"] = t; return                                 # Suppr
        self.u.append({"ops": [[op, off, txt]], "t": t})
        if len(self.u) > self.MAX: self.u.pop(0)
    def annuler(self):
        """→ (liste d'actions à faire, position du curseur) · action = ("del", début, fin) ou ("ins", position, texte)"""
        if not self.u: return None
        g = self.u.pop(); self.r.append(g); acts = []; cur = 0
        for op, off, txt in reversed(g["ops"]):
            if op == "i": acts.append(("del", off, off + len(txt))); cur = off
            else: acts.append(("ins", off, txt)); cur = off + len(txt)
        return acts, cur
    def refaire(self):
        if not self.r: return None
        g = self.r.pop(); self.u.append(g); acts = []; cur = 0
        for op, off, txt in g["ops"]:
            if op == "i": acts.append(("ins", off, txt)); cur = off + len(txt)
            else: acts.append(("del", off, off + len(txt))); cur = off
        return acts, cur

class Notes:
    def __init__(self):
        p = Gtk.CssProvider(); p.load_from_data(__import__("CouleurCava").teinter(CSS) + __import__("CouleurCava").teinter(VERRE.encode()).replace(b"border-radius: 4px", b"border-radius: 10px"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        css2 = (".puce-ech { padding: 0 9px; min-height: 20px; border-radius: 20px; font-size: 10.5px; background-color: alpha(white, 0.05); border: 1px solid alpha(#9a94b8, 0.45); }\n"
                ".tp .puce-ech { font-size: 9.5px; padding: 0 7px; min-height: 16px; }\n.tg .puce-ech { font-size: 12px; padding: 1px 12px; min-height: 26px; }\n")
        css2 += (".puce-ech.pe-retard { border-color: #ff6b6b; background-color: alpha(#ff6b6b, 0.20); }\n"
                 ".puce-ech.pp0 { border-color: #ff6b6b; }\n.puce-ech.pp1 { border-color: #f5c66d; }\n.puce-ech.pp2 { border-color: #5fd7a0; }\n"
                 ".puce-ech.pp3 { border-color: #5fd7a0; background-color: alpha(#5fd7a0, 0.22); }\n")
        try: Gtk.rc_parse_string('style "sica-curseur" { GtkWidget::cursor-aspect-ratio = 0.22 }\nclass "GtkTextView" style "sica-curseur"')   # curseur plus épais
        except Exception: pass
        try: Gtk.Settings.get_default().set_property("gtk-cursor-blink-time", 1000)
        except Exception: pass
        for n_, (_e, _t, c_, _f) in PRIOS.items(): css2 += f".puce-ech.pe{n_} {{ border-color: {c_}; }}\n"
        css2 += ".puce-ech.puce-neon { border: 2px solid #ffffff; box-shadow: 0 0 6px 1px rgba(255,255,255,0.85); background-color: alpha(white, 0.10); }\n"
        p2 = Gtk.CssProvider(); p2.load_from_data(css2.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p2, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.win = Gtk.Window(title="Notes"); self.win.set_default_size(920, 600)
        v = self.win.get_screen().get_rgba_visual()
        if v: self.win.set_visual(v)
        self.win.connect("destroy", self.quitter)
        self.win.connect("key-press-event", self.touches)
        self.courant = None; self.attente = None; self.charge = False
        self.cyber = False
        self.term_ouvert = False; self.orig = {}; self.sep_pref = []; self.term_cache = None; self.lieux_adr = set(); self.charger_lieux_adr()
        racine = Gtk.Box(orientation=V)
        corps = Gtk.Box()
        # ── colonne de gauche ──
        cote = Gtk.Box(orientation=V, spacing=8); cote.set_border_width(12); cote.set_size_request(260, -1)
        tete = Gtk.Box(spacing=6)
        self.titre_liste = cls(Gtk.Label(label="📝  Notes", xalign=0), "titre-app"); tete.pack_start(self.titre_liste, True, True, 0)
        nv = cls(Gtk.Button(label="➕"), "accent"); nv.set_tooltip_text("Nouvelle note (Ctrl+N) · en mode cyber : nouvelle machine"); nv.connect("clicked", lambda *_: self.nouvelle_machine() if self.cyber else self.nouvelle())
        tete.pack_end(nv, False, False, 0)
        self.b_mod = Gtk.Button(label="🧩"); self.b_mod.set_tooltip_text("Modèles de machine : ajouter, renommer, retirer")
        self.b_mod.connect("clicked", lambda *_: self.gerer_modeles()); self.b_mod.set_no_show_all(True); self.b_mod.hide(); tete.pack_end(self.b_mod, False, False, 0)
        self.b_cartes = Gtk.Button(label="🃏"); self.b_cartes.set_tooltip_text("Envoyer les cartes de cette note (« question ; réponse » sous « Cartes à retenir » ou « Leçons apprises ») dans tes Révisions")
        self.b_cartes.connect("clicked", lambda *_: self.vers_revisions()); self.b_cartes.set_no_show_all(True); self.b_cartes.hide(); tete.pack_end(self.b_cartes, False, False, 0)
        self.cherche = Gtk.SearchEntry(placeholder_text="Chercher dans les notes…"); self.cherche.connect("search-changed", lambda *_: self.remplir())
        self.liste = Gtk.ListBox(); self.liste.connect("row-selected", self.choisie)
        sc = Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sc.add(self.liste)
        self.puces = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=6, row_spacing=4, column_spacing=4)
        cote.pack_start(tete, False, False, 0); cote.pack_start(self.cherche, False, False, 0)
        cote.pack_start(self.puces, False, False, 0); cote.pack_start(sc, True, True, 0)
        ec = cls(Gtk.EventBox(), "cote"); ec.add(cote)
        # ── la note ──
        droite = Gtk.Box(orientation=V, spacing=8); droite.set_border_width(16)
        self.texte = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=4, right_margin=4, pixels_below_lines=3)
        self.buf = self.texte.get_buffer(); self.buf.connect("changed", self.modifie)
        self.hist = Historique(); self.en_histo = False
        self.buf.connect_after("insert-text", self.h_insere); self.buf.connect("delete-range", self.h_supprime)
        self.buf.connect("notify::cursor-position", lambda *_: (self.montrer_echeance(), self.neon(), self.surligne()))
        self.texte.connect("key-press-event", self.touche_texte)
        self.texte.connect("button-release-event", self.clic_texte)
        self.creer_tags(); self.mise_en_forme = None
        outils = cls(Responsive.Rangee(10), "outils")                        # 📐 les groupes passent à la ligne si la fenêtre est étroite
        self.b_liste = Gtk.ToggleButton(label="☰"); self.b_liste.set_tooltip_text("Afficher / cacher la liste des notes (fenêtre étroite)")
        self.b_liste.set_focus_on_click(False)
        mbs = {}
        for lab, items, tip in (("Aa  Mise en forme ▾", self.items_forme(), "Titres, gras, listes, cases… (ou tape / en début de ligne)"),
                                ("❗  Priorité ▾", self.items_prio(), "1! urgent … 5! quand j'ai le temps, en fin de ligne"),
                                ("✏️  Dessiner ▾", self.items_dessin(), "Cadres, bulles, titre encadré, lignes, flèches (Ctrl+D au clavier)"),
                                ("📋  Syntaxe ▾", self.items_syntaxe(), "@date @@lieu ~durée rem:rappel @chaque… : un clic = ajouté à la ligne (même syntaxe que cfait)")):
            mb = Gtk.MenuButton(label=lab); mb.set_tooltip_text(tip); mb.set_focus_on_click(False)
            mb.set_popover(self.menu(items, mb)); mbs[lab.split()[1]] = mb
        bt = Gtk.Button(label="#  Tag"); bt.set_tooltip_text("Ajouter un tag (#cyber, #shopping…) · tape # puis 2 lettres pour une proposition, Tab pour la prendre")
        bt.set_focus_on_click(False); bt.connect("clicked", self.menu_tags)
        bk = Gtk.Button(label="▭  Bloc"); bk.set_tooltip_text("Encadrer la sélection dans un bloc coloré (ou ouvrir un bloc vide)")
        bk.set_focus_on_click(False); bk.connect("clicked", lambda *_: self.bloc_menu())
        bl = Gtk.Button(label="🔗  Liens"); bl.set_tooltip_text("Les pages [[…]] de cette note, et les notes qui pointent vers elle")
        bl.set_focus_on_click(False); bl.connect("clicked", self.menu_liens)
        petits = []
        for lab, tip, fn in (("➖", "Trait de séparation (choisir la couleur, écrire un titre au milieu)", self.trait_menu),
                             ("🚩", "Drapeau sur la ligne du curseur (re-clic = l'enlever)", lambda *_: self.drapeau()),
                             ("📍", "Mes lieux : adresses, renommer, supprimer", lambda *_: self.gerer_lieux())):
            bb = Gtk.Button(label=lab); bb.set_tooltip_text(tip); bb.set_focus_on_click(False); bb.connect("clicked", fn); petits.append(bb)
        br = Gtk.Button(label="🔔  Rappels"); br.set_tooltip_text("Tous les rem: à venir dans tes notes, groupés par jour")
        br.set_focus_on_click(False); br.connect("clicked", lambda *_: self.rappels_popover(br))
        outils.pack_start(self.b_liste, False, False, 0)
        outils.pack_start(groupe("ÉCRIRE", mbs["Mise"], mbs["Priorité"], bt, bk, bl), False, False, 0)
        outils.pack_start(groupe("AJOUTER", mbs["Dessiner"], *petits), False, False, 0)
        outils.pack_start(groupe("TÂCHES", mbs["Syntaxe"], br), False, False, 0)
        self.haut = cls(Gtk.Box(orientation=V, spacing=9), "barre-verre")       # 24/11 : résumé + outils + aide-mémoire dans une seule barre arrondie
        self.haut.pack_start(bandeau_resume(), False, False, 0)
        self.haut.pack_start(outils, False, False, 0)
        droite.pack_start(self.haut, False, False, 0)
        self.syn = Gtk.Box(spacing=5); self.syn.pack_start(cls(Gtk.Label(label="Aide-mémoire :"), "muted"), False, False, 0)   # bulles arrondies (24/11)
        for t, c in (("@demain 14h", "bleu"), ("@@lieu", "vert"), ("~30m", "jaune"), ("rem:1h", "bleu"), ("@chaque lundi", "bleu"), ("!1 … !5", "gris"), ("#tag", "mauve")):
            self.syn.pack_start(cls(Gtk.Label(label=t), "syn-bulle", "sb-" + c), False, False, 0)
        self.syn.pack_start(cls(Gtk.Label(label="   (📋 Syntaxe ▾ = exemples)"), "muted"), False, False, 0)
        self.syn.show_all()
        self.syn.set_no_show_all(True); self.syn.hide(); self.haut.pack_start(self.syn, False, False, 0)
        self.prop = Gtk.Popover(relative_to=self.texte, modal=False, position=Gtk.PositionType.BOTTOM)
        self.prop_box = Gtk.Box(orientation=V, spacing=2); self.prop_box.set_border_width(4); self.prop.add(self.prop_box)
        self.propositions = []; self.prop_i = 0; self.prop_nav = False; self.prop_btns = []
        st = Gtk.ScrolledWindow(); st.add(self.texte); cls(st, "texte-verre")
        self.etat = cls(Gtk.Label(label="", xalign=1), "muted")
        if MODE != "rapide": self.etat.set_ellipsize(Pango.EllipsizeMode.END); self.etat.set_max_width_chars(90)    # un long message ne doit plus élargir la fenêtre
        self.ech_box = Gtk.Box(spacing=8); self.ech_box.set_halign(Gtk.Align.CENTER); self.ech_cles = None; self.ech_focus = None; self.ech_btns = []
        self.chk_term = Gtk.CheckButton(label="✓ Tâches terminées"); self.chk_term.set_no_show_all(True); self.chk_term.hide(); self.chk_term.set_halign(Gtk.Align.START)
        self.chk_term.set_tooltip_text("Voir ou cacher les tâches terminées rangées en bas de la note"); self.chk_term.connect("toggled", self.bascule_term)
        droite.pack_start(st, True, True, 0); droite.pack_start(self.chk_term, False, False, 0); droite.pack_start(self.ech_box, False, False, 2); droite.pack_start(self.etat, False, False, 0)
        GLib.timeout_add_seconds(60, lambda: (self.maj_ech(), True)[1])
        corps.pack_start(ec, False, False, 0); corps.pack_start(droite, True, True, 0)
        # ── barre du bas ──
        barre = Responsive.Rangee(6); barre.set_border_width(10)              # 📐 passe à la ligne au lieu de couper
        self.b_ep = Gtk.Button(label="📌  Épingler"); self.b_ep.connect("clicked", lambda *_: self.epingler())
        self.b_ep.set_tooltip_text("Épingler cette NOTE en haut de la liste (Ctrl+P)\nPour mettre une TÂCHE à l'écran : Ctrl+Maj+P sur sa ligne (ou / → 📌)")
        b_copier = Gtk.Button(label="📋  Copier"); b_copier.set_tooltip_text("Copier toute la note"); b_copier.connect("clicked", lambda *_: self.copier())
        sp = Gtk.MenuButton(label="✅  → Super Productivity ▾"); sp.set_tooltip_text("Envoyer dans Super Productivity (aujourd'hui)")
        sp.set_popover(self.menu([("—", "ENVOYER DANS SUPER PRODUCTIVITY"),
            ("☐  Chaque case → 1 tâche", "les lignes en dessous d'une case vont dans les notes de sa tâche", lambda: self.vers_sp("cases")),
            ("➖  Cette ligne → 1 tâche", "la ligne du curseur", lambda: self.vers_sp("ligne")),
            ("▭  La sélection → 1 tâche", "1re ligne = titre, le reste dans les notes", lambda: self.vers_sp("selection")),
            ("📄  Toute la note → 1 tâche", "titre de la note, tout le texte dans les notes", lambda: self.vers_sp("note"))], sp))
        cls(sp, "accent")
        ia = Gtk.MenuButton(label="🤖  IA ▾"); ia.set_tooltip_text("IA locale sur cette note (Ollama, sur le PC)")
        ia.set_popover(self.menu([("—", "🤖 IA LOCALE SUR CETTE NOTE"),
            ("📝  Résumer", "puis ➕ l'ajouter à la fin de la note", lambda: self.ia("resumer")),
            ("☐  En cases ☐", "une tâche par ligne · ✅ chaque case → Super Productivity", lambda: self.ia("cases")),
            ("✏️  Corriger l'orthographe", "puis ✍️ remplacer la note (l'ancienne est gardée)", lambda: self.ia("corriger"))], ia))
        self.b_type = Gtk.Button(label="🗒️  Note normale"); self.b_type.set_tooltip_text("Type de note : normale ↔ tâches (cfait). Change juste l'aide ; la syntaxe @date @@lieu marche dans les deux.")
        self.b_type.connect("clicked", lambda *_: self.set_type("normale" if self.type_note() == "taches" else "taches"))
        self.b_cyber = Gtk.Button(label="🎯  Cyber"); self.b_cyber.set_tooltip_text("Basculer dans le module cyber : notes de machines (THM, HTB, labo), modèles")
        self.b_cyber.connect("clicked", lambda *_: self.set_cyber(not self.cyber))
        ag = Gtk.Button(label="📅  Agenda"); ag.set_tooltip_text("Ouvrir l'agenda du mois")
        ag.connect("clicked", lambda *_: subprocess.Popen([os.path.expanduser("~/.config/hypr/UserScripts/AgendaMeteo.sh"), "agenda"], start_new_session=True))
        dossier = Gtk.Button(label="📂"); dossier.set_tooltip_text("Ouvrir le dossier ~/Notes"); dossier.connect("clicked", lambda *_: subprocess.Popen(["xdg-open", D]))
        sup = cls(Gtk.Button(label="🗑️  Supprimer"), "rouge"); sup.connect("clicked", lambda *_: self.supprimer())
        barre.pack_start(groupe("ENVOYER", sp, ia, b_copier), False, False, 0)
        barre.pack_start(groupe("RANGER", self.b_ep, self.b_type, dossier), False, False, 0)
        barre.pack_start(groupe("ALLER À", ag, self.b_cyber), False, False, 0)

        bas = Gtk.Box(spacing=10); bas.pack_start(barre, True, True, 0)
        g_sup = groupe(" ", sup); g_sup.set_border_width(10); g_sup.set_valign(Gtk.Align.END); bas.pack_end(g_sup, False, False, 0)   # seul tout à droite : moins de clics par erreur
        eb = cls(Gtk.EventBox(), "barre"); eb.add(bas)
        racine.pack_start(corps, True, True, 0); racine.pack_start(eb, False, False, 0)
        if MODE != "rapide": Responsive.replier(self.win, ec, 700, self.b_liste)   # 📐 liste cachée sous 700 px, ☰ pour l'ouvrir
        self.slash = self.menu(self.items_forme() + self.items_syntaxe() + self.items_dessin()[1:] + self.items_prio()
                               + [("—", "📌 À L'ÉCRAN"), ("📌  Épingler cette ligne à l'écran", "Ctrl+Maj+P", lambda: self.epingler_ecran())], self.texte, clavier=True)
        self.dessin = self.menu(self.items_dessin(), self.texte, touches=True); self._fleche = None   # ✏️ Ctrl+D (une lettre = la forme)
        if MODE == "rapide":                               # ⚡ note rapide : juste le texte
            corps.remove(ec); racine.remove(eb); droite.remove(self.haut)
            for w in droite.get_children():
                if isinstance(w, Gtk.EventBox): droite.remove(w)      # bandeau du résumé
            self.win.set_title("Note rapide"); self.win.set_default_size(640, 220)
            droite.pack_start(cls(Gtk.Label(label="⚡  Note rapide → 📥 Boîte de réception", xalign=0), "titre-app"), False, False, 0)
            droite.reorder_child(droite.get_children()[-1], 0)
            self.etat.set_text("Entrée = garder · Ctrl+Entrée = garder + Super Productivity · Maj+Entrée = nouvelle ligne · / = menu · Échap = annuler")
            cls(self.etat, "rapide-aide"); self.etat.set_xalign(0)
        if MODE != "rapide": racine.connect("draw", kanji_fond)          # grand 記録 peint SOUS le contenu (24/11)
        self.win.add(racine); self.win.show_all()
        if MODE == "boite": self.ouvrir_boite()
        elif MODE.endswith(".md") and os.path.isfile(MODE): self.remplir(MODE); self.ouvrir(MODE)      # Notes.py CHEMIN.md → ouvre cette note (fenêtre Super+O)
        elif MODE.startswith("#"): self.cherche.set_text(MODE); self.reprendre() or self.nouvelle()      # Notes.py #tag → liste filtrée (étiquettes de Super+O, 24/11)
        elif MODE in ("cyber", "machine", "modeles", "salle"):
            self.nouvelle(); self.set_cyber(True)
            if MODE == "machine": GLib.idle_add(lambda: (self.nouvelle_machine(), False)[-1])
            if MODE == "modeles": GLib.idle_add(lambda: (self.gerer_modeles(), False)[-1])
            if MODE == "salle": GLib.idle_add(lambda: (self.nouvelle_salle(), False)[-1])
        elif MODE == "" and self.reprendre(): pass
        else: self.nouvelle()

    # ── liste ──
    def fichiers(self):
        if self.cyber:
            fs = [os.path.join(CY, sd, f) for sd in sources_cyber() for f in os.listdir(os.path.join(CY, sd)) if f.endswith((".md", ".txt")) and not f.startswith(".")]
        else:
            fs = [os.path.join(D, f) for f in os.listdir(D) if f.endswith((".md", ".txt")) and not f.startswith(".")]
        ep = epingles(); q = self.cherche.get_text().strip().lower()
        if q: fs = [f for f in fs if q in lire(f).lower() or q in os.path.basename(f).lower()]
        return sorted(fs, key=lambda f: (os.path.basename(f) not in ep, -os.path.getmtime(f)))

    def remplir(self, garder=None):
        self.charge = True
        for r in self.liste.get_children(): self.liste.remove(r)
        ep = epingles(); choisir = None
        elements = []
        if self.cyber:
            fs = self.fichiers()
            for sd in sources_cyber():
                gf = [f for f in fs if os.path.basename(os.path.dirname(f)) == sd]
                elements.append(("h", f"▸ {SOURCES_NOMS.get(sd, sd.capitalize())}  ({len(gf)})")); elements += [("f", f) for f in gf]
        else: elements = [("f", f) for f in self.fichiers()]
        for genre, f in elements:
            if genre == "h":
                hl = cls(Gtk.Label(label=f, xalign=0), "menu-titre"); r = Gtk.ListBoxRow(); r.add(hl); r.set_selectable(False); r.set_activatable(False); r.chemin = None
                self.liste.add(r); continue
            txt = lire(f); t = titre_de(txt, f)
            ap = " ".join(l.strip() for l in txt.splitlines()[1:] if l.strip())[:70]
            b = Gtk.Box(orientation=V, spacing=1)
            pr = prio_de(txt)
            l1 = cls(Gtk.Label(label=("📌 " if os.path.basename(f) in ep else "") + (PRIOS[pr][0] + " " if pr else "") + sans_prio(t), xalign=0), "note-titre"); l1.set_ellipsize(Pango.EllipsizeMode.END)
            pf, pt = progres(txt); bp = (f"{barre_prog(pf, pt)} {round(100 * pf / pt)} %  ·  " if pt else "")
            l2 = cls(Gtk.Label(label=f"{bp}{quand(f)}  ·  {ap}" if ap else f"{bp}{quand(f)}", xalign=0), "note-apercu"); l2.set_ellipsize(Pango.EllipsizeMode.END)
            b.pack_start(l1, False, False, 0); b.pack_start(l2, False, False, 0)
            r = Gtk.ListBoxRow(); r.add(b); r.chemin = f; self.liste.add(r)
            if garder and f == garder: choisir = r
        self.liste.show_all()
        if choisir: self.liste.select_row(choisir)
        self.remplir_puces()
        self.charge = False

    def choisie(self, _l, r):
        if self.charge or r is None or not getattr(r, "chemin", None): return
        self.enregistrer()
        self.ouvrir(r.chemin)

    # ── note ──
    def ouvrir(self, f):
        self.courant = f; self.charge = True
        if self.chk_term.get_active(): self.chk_term.set_active(False)
        self.term_ouvert = False; self.orig = {}
        self.buf.set_text(lire(f)); self.charge = False; self.hist.clear(); self.styler()
        self.b_ep.set_label("📌  Désépingler" if os.path.basename(f) in epingles() else "📌  Épingler")
        self.etat.set_text(f"modifiée le {dt.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%d/%m %H:%M')}  ·  Ctrl+Z annuler · Ctrl+Maj+Z refaire")
        self.maj_type(); self.ech_cles = None; self.ech_focus = None; self.maj_ech()
        self.texte.grab_focus()

    def nouvelle(self):
        self.enregistrer()
        self.courant = None; self.charge = True; self.buf.set_text(""); self.charge = False; self.hist.clear()
        self.term_ouvert = False; self.orig = {}
        self.ech_cles = None; self.ech_focus = None; self.maj_ech()
        if MODE == "rapide": self.texte.grab_focus(); return
        self.liste.unselect_all(); self.remplir()
        self.b_ep.set_label("📌  Épingler"); self.etat.set_text("nouvelle note · tape, c'est enregistré tout seul · Ctrl+Z annuler · Ctrl+Maj+Z refaire · # titre · **gras** · - [ ] tâche")
        self.texte.grab_focus()

    def contenu(self):
        return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), True)

    def h_insere(self, buf, it, texte, *_):
        if self.charge or self.en_histo: return
        self.hist.noter("i", it.get_offset() - len(texte), texte)
    def h_supprime(self, buf, a, z):
        if self.charge or self.en_histo: return
        self.hist.noter("d", a.get_offset(), buf.get_text(a, z, True))
    def historique(self, refaire=False):
        r = self.hist.refaire() if refaire else self.hist.annuler()
        if r is None: self.etat.set_text("↩️ rien à " + ("refaire" if refaire else "annuler")); return
        acts, cur = r; self.en_histo = True
        try:
            for a in acts:
                if a[0] == "del": self.buf.delete(self.buf.get_iter_at_offset(a[1]), self.buf.get_iter_at_offset(a[2]))
                else: self.buf.insert(self.buf.get_iter_at_offset(a[1]), a[2])
            self.buf.place_cursor(self.buf.get_iter_at_offset(min(cur, self.buf.get_char_count())))
        finally: self.en_histo = False
        self.texte.scroll_to_mark(self.buf.get_insert(), 0.1, False, 0, 0)
        self.etat.set_text("↪️ refait" if refaire else "↩️ annulé (Ctrl+Maj+Z pour refaire)")

    def modifie(self, *_):
        if self.mise_en_forme: GLib.source_remove(self.mise_en_forme)
        self.mise_en_forme = GLib.timeout_add(120, self.styler)
        if not self.charge: GLib.idle_add(self.proposer)
        if self.charge or MODE == "rapide": return
        self.etat.set_text("…")
        if self.attente: GLib.source_remove(self.attente)
        self.attente = GLib.timeout_add(700, self.enregistrer)

    def enregistrer(self, *_):
        if self.attente: GLib.source_remove(self.attente); self.attente = None
        if MODE == "rapide": return False
        txt = self.contenu()
        if self.courant is None:
            if not txt.strip(): return False
            self.courant = os.path.join(self.dossier_nouvelle(), dt.datetime.now().strftime("%Y-%m-%d_%Hh%M%S") + ".md")
            open(self.courant, "w", encoding="utf-8").write(txt); self.remplir(self.courant)
        else:
            if txt == lire(self.courant): return False
            open(self.courant, "w", encoding="utf-8").write(txt)
            self.remplir(self.courant)
        self.memoriser(txt)
        try: rm = self.planifier_rappels()
        except Exception: rm = []
        self.etat_rappels(rm); self.maj_ech()
        return False

    # ── Markdown mis en forme pendant qu'on tape ──
    def creer_tags(self):
        b = self.buf
        b.create_tag("ligne_cur", paragraph_background="#2b2845")            # la ligne où tu écris (créé en premier = priorité la plus basse)
        b.create_tag("marque", foreground="#6e6888")
        b.create_tag("h1", scale=1.7, weight=800, foreground="#c678dd", pixels_above_lines=6)
        b.create_tag("h2", scale=1.4, weight=700, foreground="#4f9cf9", pixels_above_lines=4)
        b.create_tag("h3", scale=1.18, weight=700, foreground="#56d6c0", pixels_above_lines=2)
        b.create_tag("gras", weight=800)
        b.create_tag("ital", style=Pango.Style.ITALIC)
        b.create_tag("code", family="monospace", foreground="#56d6c0", background="#2a2640")
        b.create_tag("dessin", family="monospace")                  # ✏️ cadres, bulles, lignes : police à chasse fixe pour qu'ils restent droits
        b.create_tag("puce", foreground="#c678dd", weight=800)
        b.create_tag("case", foreground="#f5c66d", weight=800, family="monospace")
        b.create_tag("fait", strikethrough=True, foreground="#8a84a8")
        b.create_tag("citation", style=Pango.Style.ITALIC, foreground="#b9b4d4", left_margin=22)
        b.create_tag("lien", underline=Pango.Underline.SINGLE, foreground="#4f9cf9")
        for n, (fond, acc) in SEPC.items():     # ➖ trait fin (sans titre) · trait avec titre centré
            b.create_tag("sep_" + (n or "defaut"), foreground=acc, paragraph_background=acc, scale=0.4)
            b.create_tag("sept_" + (n or "defaut"), foreground=acc, paragraph_background=fond, weight=700, scale=0.95, justification=Gtk.Justification.CENTER, pixels_above_lines=3, pixels_below_lines=3)
        b.create_tag("sep_cache", invisible=True)
        b.create_tag("cache", invisible=True)
        b.create_tag("barre_c", strikethrough=True, foreground="#ff6b6b")
        b.create_tag("drap", paragraph_background="#3b1d27")
        for n, (fond, acc) in BLOCS.items():
            b.create_tag("bloc_" + n, paragraph_background=fond, left_margin=14, right_margin=14)
            b.create_tag("bloc_" + n + "_t", paragraph_background=fond, foreground=acc, weight=700, scale=0.9, left_margin=14, right_margin=14)
        b.create_tag("wiki", foreground="#56d6c0", underline=Pango.Underline.SINGLE, weight=600)
        b.create_tag("tag", foreground="#f5c66d", background="#3a3050", weight=700)
        b.create_tag("comment", foreground="#6f6a86", style=Pango.Style.ITALIC)
        for n, c in (("rouge", "#ff6b6b"), ("vert", "#5fd7a0"), ("jaune", "#f5c66d"), ("bleu", "#4f9cf9")): b.create_tag("c_" + n, foreground=c, weight=700)
        b.create_tag("ech", foreground="#10131f", background="#7aa2f7", weight=700)
        b.create_tag("ech_lieu", foreground="#10131f", background="#9ece6a", weight=700)
        b.create_tag("ech_lieu_ok", foreground="#10131f", background="#9ece6a", weight=700, underline=Pango.Underline.SINGLE)
        b.create_tag("ech_retard", foreground="#ffffff", background="#e5484d", weight=700)
        b.create_tag("ech_dur", foreground="#10131f", background="#e0af68", weight=700)
        b.create_tag("ech_rem", foreground="#10131f", background="#bb9af7", weight=700)
        b.create_tag("ech_rec", foreground="#10131f", background="#7dcfff", weight=700)
        for n, (_e, _t, c, fond) in PRIOS.items():
            b.create_tag("prio" + n, foreground="#15131f", background=c, weight=800)
            b.create_tag("fond" + n, paragraph_background=fond)

    def tag(self, nom, a, z):
        self.buf.apply_tag_by_name(nom, self.buf.get_iter_at_offset(a), self.buf.get_iter_at_offset(z))

    def styler(self):
        self.mise_en_forme = None
        b = self.buf; b.remove_all_tags(b.get_start_iter(), b.get_end_iter()); self.sep_pref = []
        pos = 0; lignes = self.contenu().split("\n"); roles = {}
        i = 0
        while i < len(lignes):                    # ▭ un bloc = :::couleur … ::: · sans ligne de fermeture, ce n'est PAS un bloc
            mb = BLOC_RE.match(lignes[i])
            if mb:
                j = next((k for k in range(i + 1, len(lignes)) if re.match(r"^:{3,}\s*$", lignes[k])), None)
                if j is not None:
                    c = mb.group(1) or "bleu"; roles[i] = ("o", c, mb)
                    for k in range(i + 1, j): roles[k] = ("i", c, None)
                    roles[j] = ("f", c, None); i = j + 1; continue
            i += 1
        for idx, l in enumerate(lignes):
            ro = roles.get(idx)
            if ro:
                if ro[0] == "i": self.tag("bloc_" + ro[1], pos, pos + len(l))
                else:
                    self.tag("bloc_" + ro[1] + "_t", pos, pos + len(l))
                    if ro[0] == "o" and ro[2].group(2): self.tag("gras", pos + ro[2].start(2), pos + ro[2].end(2))
            m = re.match(r"(#{1,3})(\s+)(.*)", l)
            if m:
                self.tag("h" + str(len(m.group(1))), pos, pos + len(l)); self.tag("marque", pos, pos + len(m.group(1)))
            elif SEP_RE.match(l):
                ms = SEP_RE.match(l); c = ms.group(1) or ""
                if ms.group(2):
                    self.tag("sept_" + (c or "defaut"), pos, pos + len(l))
                    pre = l.index(ms.group(2)); self.sep_pref.append((pos, pos + pre, pos, pos + len(l)))
                else: self.tag("sep_" + (c or "defaut"), pos, pos + len(l))
            elif l.startswith(">"): self.tag("citation", pos, pos + len(l)); self.tag("marque", pos, pos + 1)
            elif l.lstrip().startswith("// "): self.tag("comment", pos, pos + len(l))
            else:
                m = re.match(r"(\s*[-*+]\s)(\[[ xX]\])(\s?)(.*)", l)
                if m:
                    a = pos + len(m.group(1)); self.tag("case", a, a + 3)
                    if m.group(2).lower() == "[x]": self.tag("fait", a + 3, pos + len(l))
                    self.tag("marque", pos, a)
                else:
                    m = re.match(r"(\s*)([-*+•]|\d+[.)])\s", l)
                    if m: self.tag("puce", pos + len(m.group(1)), pos + m.end(2))
            for m in re.finditer(r"\*\*(.+?)\*\*", l):
                self.tag("gras", pos + m.start(), pos + m.end()); self.tag("marque", pos + m.start(), pos + m.start() + 2); self.tag("marque", pos + m.end() - 2, pos + m.end())
            for m in re.finditer(r"(?<![*\w])\*(?!\*)([^*\n]+?)\*(?![*\w])", l):
                self.tag("ital", pos + m.start(), pos + m.end()); self.tag("marque", pos + m.start(), pos + m.start() + 1); self.tag("marque", pos + m.end() - 1, pos + m.end())
            for m in re.finditer(r"`([^`]+)`", l): self.tag("code", pos + m.start(), pos + m.end())
            for m in re.finditer(r"https?://\S+", l): self.tag("lien", pos + m.start(), pos + m.end())
            for m in TAG_RE.finditer(l): self.tag("tag", pos + m.start(), pos + m.end())
            for m in COMMENT_RE.finditer(l): self.tag("comment", pos + m.start(), pos + m.end())
            for m in WIKI_RE.finditer(l): self.tag("wiki", pos + m.start(), pos + m.end())
            for m in COULEUR_RE.finditer(l):
                self.tag("marque", pos + m.start(), pos + m.start(2)); self.tag("c_" + m.group(1), pos + m.start(2), pos + m.end(2)); self.tag("marque", pos + m.end() - 1, pos + m.end())
            for m in BARRE_RE.finditer(l):
                self.tag("barre_c", pos + m.start(), pos + m.end()); self.tag("marque", pos + m.start(), pos + m.start() + 2); self.tag("marque", pos + m.end() - 2, pos + m.end())
            if "🚩" in l and not _fait(l): self.tag("drap", pos, pos + len(l))
            for m in RE_LIEU.finditer(l): self.tag("ech_lieu_ok" if m.group(1).lower() in self.lieux_adr else "ech_lieu", pos + m.start(), pos + m.end())
            for m in RE_DUREE.finditer(l): self.tag("ech_dur", pos + m.start(), pos + m.end())
            for m in RE_RAPPEL.finditer(l): self.tag("ech_rem", pos + m.start(), pos + m.end())
            for m in RE_RECUR.finditer(l): self.tag("ech_rec", pos + m.start(), pos + m.end())
            for m in RE_START.finditer(l): self.tag("ech", pos + m.start(), pos + m.end())
            retard = False
            if "@" in l and not _fait(l):
                try:
                    dd = analyser(l)[1].get("date"); retard = bool(dd and dd < dt.date.today())
                except Exception: retard = False
            for m in RE_DUE.finditer(l): self.tag("ech_retard" if retard else "ech", pos + m.start(), pos + m.end())
            if DESSIN_RE.search(l): self.tag("dessin", pos, pos + len(l))
            m = PRIO_RE.search(l)
            if m:
                self.tag("fond" + m.group(1), pos, pos + len(l)); self.tag("prio" + m.group(1), pos + m.start(1), pos + m.end(1) + 1)
            pos += len(l) + 1
        self.term_cache = None
        mt = next((k for k, x in enumerate(lignes) if TERM_RE.match(x)), None)
        nt = 0
        if mt is not None:
            kt = fin_term(lignes, mt); nt = kt - mt
            if nt > 0:
                a = sum(len(x) + 1 for x in lignes[:mt + 1]); z = min(sum(len(x) + 1 for x in lignes[:kt + 1]), b.get_char_count())
                self.term_cache = (a, z)
                if not self.term_ouvert: self.tag("cache", a, z)
        if MODE != "rapide":
            self.chk_term.set_label(f"✓ Tâches terminées ({nt})")
            (self.chk_term.show if nt else self.chk_term.hide)()
        self.surligne()
        return False

    def surligne(self):
        """la ligne du curseur est légèrement éclairée · le début « ---rouge » d'un trait à titre se cache sauf sur la ligne en cours · le curseur qui entre dans les tâches cachées les rouvre"""
        try:
            b = self.buf; deb, fin = b.get_start_iter(), b.get_end_iter()
            b.remove_tag_by_name("ligne_cur", deb, fin); b.remove_tag_by_name("sep_cache", deb, fin)
            it = b.get_iter_at_mark(b.get_insert()); ln = it.get_line()
            if not b.get_has_selection() and MODE != "rapide":
                d = b.get_iter_at_line(ln); f = d.copy()
                if not f.forward_line(): f = b.get_end_iter()
                b.apply_tag_by_name("ligne_cur", d, f)
            for a, z, ls, le in self.sep_pref:
                if not (ls <= it.get_offset() <= le): self.tag("sep_cache", a, z)
            if self.term_cache and not self.term_ouvert and self.term_cache[0] <= it.get_offset() < self.term_cache[1]:
                self.chk_term.set_active(True)
        except Exception: pass

    def bascule_term(self, chk):
        self.term_ouvert = chk.get_active(); self.styler()

    # ── tags : mémoire, puces, propositions ──
    def tous_les_tags(self):
        """{tag: nombre de notes} · la mémoire (~/Notes/.tags) garde aussi les tags des notes supprimées"""
        n = {}
        for t in lire(TAGS).split():
            n.setdefault(t.lstrip("#").lower(), 0)
        for f in os.listdir(D):
            if f.endswith((".md", ".txt")) and not f.startswith("."):
                for t in set(m.group(1).lower() for m in TAG_RE.finditer(lire(os.path.join(D, f)))):
                    n[t] = n.get(t, 0) + 1
        return n

    def charger_lieux_adr(self):
        self.lieux_adr = {k for k, v in lieux_memoire().items() if isinstance(v, dict) and v.get("adresse")}

    def tous_les_lieux(self):
        """{clé: {nom, adresse, n}} : la mémoire (~/Notes/.lieux.json) + tout ce qui est écrit dans les notes · n = nombre d'utilisations"""
        res = {k: {"nom": v.get("nom", k), "adresse": v.get("adresse", ""), "n": 0} for k, v in lieux_memoire().items() if isinstance(v, dict)}
        for f in self.toutes_les_notes():
            for m in RE_LIEU.finditer(sans_comment(lire(f))):
                e = res.setdefault(m.group(1).lower(), {"nom": m.group(1), "adresse": "", "n": 0}); e["n"] += 1
        return res

    def ecrire_lieux(self, mem):
        import json
        try: open(LIEUX, "w", encoding="utf-8").write(json.dumps(mem, ensure_ascii=False, indent=1))
        except Exception: pass
        self.charger_lieux_adr()

    def ouvrir_carte(self, q):
        import urllib.parse
        subprocess.Popen(["xdg-open", "https://www.openstreetmap.org/search?query=" + urllib.parse.quote(q)], start_new_session=True)

    def gerer_lieux(self, focus=None):
        dlg = Gtk.Dialog(title="📍 Mes lieux", transient_for=self.win, modal=True); dlg.set_default_size(620, 480)
        dlg.add_button("Fermer", Gtk.ResponseType.CLOSE)
        box = dlg.get_content_area(); box.set_spacing(6); box.set_border_width(12)
        info = cls(Gtk.Label(label="Un lieu AVEC adresse devient cliquable : Ctrl+clic sur @@lieu ouvre la carte. Sans adresse (ex. @@maison) c'est un simple mot.\nLes adresses restent dans ~/Notes/.lieux.json, sur ton PC seulement.", xalign=0), "muted")
        info.set_line_wrap(True); box.pack_start(info, False, False, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw.set_vexpand(True)
        lst = Gtk.Box(orientation=V, spacing=4); sw.add(lst); box.pack_start(sw, True, True, 0)
        champs = {}
        def remplir_liste():
            for c in lst.get_children(): lst.remove(c)
            champs.clear()
            tous = sorted(self.tous_les_lieux().items(), key=lambda kv: (-kv[1]["n"], kv[1]["nom"].lower()))
            if not tous: lst.pack_start(Gtk.Label(label="Aucun lieu pour l'instant : écris @@nom dans une note."), False, False, 8)
            for k, e in tous:
                ligne = Gtk.Box(spacing=6)
                nom = Gtk.Label(label=f"📍 {e['nom'].replace('_', ' ')}  ({e['n']}×)", xalign=0); nom.set_size_request(190, -1); nom.set_ellipsize(Pango.EllipsizeMode.END)
                en = Gtk.Entry(placeholder_text="adresse (pour la carte)…"); en.set_text(e["adresse"]); champs[k] = en
                def sauve(w, k=k, e=e):
                    mem = lieux_memoire(); v = mem.setdefault(k, {"nom": e["nom"]}); v["adresse"] = w.get_text().strip(); self.ecrire_lieux(mem)
                en.connect("changed", sauve)
                voir = Gtk.Button(label="🗺️"); voir.set_tooltip_text("Voir sur la carte (adresse, sinon le nom)")
                voir.connect("clicked", lambda _b, en=en, e=e: self.ouvrir_carte(en.get_text().strip() or e["nom"].replace("_", " ")))
                ren = Gtk.Button(label="✏️"); ren.set_tooltip_text("Renommer (dans toutes les notes)")
                ren.connect("clicked", lambda _b, k=k, e=e: (self.renommer_lieu(k, e), remplir_liste()))
                sup = Gtk.Button(label="🗑️"); sup.set_tooltip_text("Supprimer ce lieu")
                sup.connect("clicked", lambda _b, k=k, e=e: (self.supprimer_lieu(k, e), remplir_liste()))
                ligne.pack_start(nom, False, False, 0); ligne.pack_start(en, True, True, 0)
                for w in (voir, ren, sup): ligne.pack_start(w, False, False, 0)
                lst.pack_start(ligne, False, False, 0)
            lst.show_all()
        remplir_liste(); dlg.show_all()
        if focus and focus in champs: champs[focus].grab_focus()
        dlg.run(); dlg.destroy()
        self.charger_lieux_adr(); self.styler(); self.texte.grab_focus()

    def _motif_lieu(self, nom):
        return re.compile(r"(?<![\S@])@@" + re.escape(nom) + r"(?!" + RE_LIEU_TXT + ")", re.I)

    def renommer_lieu(self, k, e):
        dlg = Gtk.Dialog(title="Renommer le lieu", transient_for=self.win, modal=True)
        dlg.add_button("Annuler", Gtk.ResponseType.CANCEL); dlg.add_button("Renommer", Gtk.ResponseType.OK)
        en = Gtk.Entry(); en.set_text(e["nom"].replace("_", " ")); en.set_activates_default(True); dlg.set_default_response(Gtk.ResponseType.OK)
        b = dlg.get_content_area(); b.set_border_width(12); b.set_spacing(6)
        b.add(Gtk.Label(label=f"Nouveau nom pour @@{e['nom']} (remplacé dans toutes les notes) :", xalign=0)); b.add(en); dlg.show_all()
        ok = dlg.run() == Gtk.ResponseType.OK; neuf = en.get_text().strip().replace(" ", "_"); dlg.destroy()
        if not ok or not neuf or neuf.lower() == e["nom"].lower() and neuf == e["nom"]: return
        self.enregistrer(); motif = self._motif_lieu(e["nom"])
        for f in self.toutes_les_notes():
            t = lire(f); nv = motif.sub(lambda _m: "@@" + neuf, t)
            if nv != t: open(f, "w", encoding="utf-8").write(nv)
        mem = lieux_memoire(); anc = mem.pop(k, {}); mem[neuf.lower()] = {"nom": neuf, "adresse": anc.get("adresse", e["adresse"])}
        self.ecrire_lieux(mem)
        if self.courant and os.path.exists(self.courant): self.ouvrir(self.courant)
        self.remplir(self.courant); self.etat.set_text(f"✏️ @@{e['nom']} → @@{neuf}")

    def supprimer_lieu(self, k, e):
        if e["n"]:
            d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO, text=f"Supprimer le lieu @@{e['nom']} ?")
            d.format_secondary_text(f"Il est écrit {e['n']} fois dans tes notes : « @@{e['nom']} » sera retiré de ces notes (le reste du texte ne change pas).")
            r = d.run(); d.destroy()
            if r != Gtk.ResponseType.YES: return
            self.enregistrer(); motif = re.compile(r"[ \t]?" + self._motif_lieu(e["nom"]).pattern, re.I)
            for f in self.toutes_les_notes():
                t = lire(f); nv = motif.sub("", t)
                if nv != t: open(f, "w", encoding="utf-8").write(nv)
        mem = lieux_memoire(); mem.pop(k, None); self.ecrire_lieux(mem)
        if self.courant and os.path.exists(self.courant): self.ouvrir(self.courant)
        self.remplir(self.courant); self.etat.set_text(f"🗑️ lieu @@{e['nom']} supprimé")

    def memoriser(self, txt):
        try:
            mem = lieux_memoire(); neuf = False
            for m in RE_LIEU.finditer(sans_comment(txt)):
                if m.group(1).lower() not in mem: mem[m.group(1).lower()] = {"nom": m.group(1), "adresse": ""}; neuf = True
            if neuf: self.ecrire_lieux(mem)
        except Exception: pass
        connus = set(lire(TAGS).split())
        neufs = {"#" + m.group(1).lower() for m in TAG_RE.finditer(txt)} - connus
        if neufs: open(TAGS, "w").write("\n".join(sorted(connus | neufs)) + "\n")

    def remplir_puces(self):
        for c in self.puces.get_children(): self.puces.remove(c)
        q = self.cherche.get_text().strip().lower()
        for t, n in sorted(self.tous_les_tags().items(), key=lambda x: (-x[1], x[0]))[:12]:
            b = cls(Gtk.Button(label=f"#{t}" + (f" {n}" if n else "")), "puce-tag", "actif" if q == "#" + t else "")
            b.set_tooltip_text(f"Voir les notes #{t} (re-clic = toutes les notes)")
            b.connect("clicked", lambda _b, t=t: self.cherche.set_text("" if self.cherche.get_text().strip().lower() == "#" + t else "#" + t))
            self.puces.add(b)
        nf = sum(1 for f in self.toutes_les_notes() if "🚩" in lire(f))
        if nf:
            b = cls(Gtk.Button(label=f"🚩 {nf}"), "puce-tag", "actif" if q == "🚩" else "")
            b.set_tooltip_text("Voir seulement les notes avec un drapeau (re-clic = toutes les notes)")
            b.connect("clicked", lambda _b: self.cherche.set_text("" if self.cherche.get_text().strip() == "🚩" else "🚩")); self.puces.add(b)
        self.puces.show_all()

    def mot_tag(self):
        """le #début de tag juste avant le curseur, ou None"""
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        d = it.copy(); d.set_line_offset(0)
        m = re.search(r"(?<![\w#&/])#([^\W\d_][\w-]*)$", self.buf.get_text(d, it, True))
        return m.group(1) if m else None

    def mot_lieu(self):
        """le début de @@lieu juste avant le curseur (peut être vide juste après @@), ou None"""
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        d = it.copy(); d.set_line_offset(0)
        m = re.search(r"(?<![\S@])@@(" + RE_LIEU_TXT + r"*)$", self.buf.get_text(d, it, True))
        return m.group(1) if m else None

    def proposer(self):
        mot = self.mot_tag(); genre = "tag"; cnt = {}
        if not mot or len(mot) < 2:
            mot = self.mot_lieu(); genre = "lieu"
            if mot is None: self.prop.popdown(); return False
        if genre == "tag":
            props = [t for t, _ in sorted(self.tous_les_tags().items(), key=lambda x: (-x[1], x[0])) if t.startswith(mot.lower()) and t != mot.lower()][:6]
        else:
            ls = sorted(self.tous_les_lieux().values(), key=lambda e: (-e["n"], e["nom"].lower())); cnt = {e["nom"]: e["n"] for e in ls}
            props = [e["nom"] for e in ls if e["nom"].lower().startswith(mot.lower()) and e["nom"].lower() != mot.lower()][:6]
        if not props:
            self.prop.popdown(); return False
        for c in self.prop_box.get_children(): self.prop_box.remove(c)
        self.propositions = props; self.prop_i = 0; self.prop_nav = False; self.prop_btns = []
        mot0 = mot
        for i, t in enumerate(props):
            etiq = f"#{t}" if genre == "tag" else f"📍 {t.replace('_', ' ')}  ({cnt.get(t, 0)}×)"
            b = cls(Gtk.Button(label=etiq + ("   ⇥ Tab  ·  ↑↓ pour choisir" if i == 0 else "")), "premier" if i == 0 else "")
            b.set_focus_on_click(False); b.get_child().set_xalign(0)
            b.connect("button-press-event", lambda _b, ev, t=t, m=mot0: (self.completer(t, m), True)[-1])   # le clic passe avant la perte du focus
            self.prop_box.pack_start(b, False, False, 0); self.prop_btns.append(b)
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        r = self.texte.get_iter_location(it)
        x, y = self.texte.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y)
        rect = Gdk.Rectangle(); rect.x, rect.y, rect.width, rect.height = x, y, 1, r.height
        self.prop.set_pointing_to(rect); self.prop_box.show_all(); self.prop.popup()
        return False

    def choisir_prop(self, delta):
        """↑ ↓ : déplace la sélection dans la liste des propositions de tags"""
        if not self.propositions: return
        self.prop_i = (self.prop_i + delta) % len(self.propositions); self.prop_nav = True
        for i, b in enumerate(self.prop_btns):
            c = b.get_style_context()
            (c.add_class if i == self.prop_i else c.remove_class)("premier")

    def completer(self, t, mot=None):
        cand = self.mot_tag()
        if not cand or len(cand) < 2:
            ml = self.mot_lieu(); cand = ml if ml is not None else (cand or mot)
        mot = cand
        if mot is None: return
        it = self.buf.get_iter_at_mark(self.buf.get_insert()); d = it.copy(); d.backward_chars(len(mot))
        self.buf.delete(d, it); self.buf.insert_at_cursor(t + " ")
        self.prop.popdown(); self.texte.grab_focus()

    def menu_tags(self, bouton):
        pop = Gtk.Popover(relative_to=bouton); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
        tags = sorted(self.tous_les_tags().items(), key=lambda x: (-x[1], x[0]))
        if not tags: box.pack_start(Gtk.Label(label="Pas encore de tag : tape #cyber, #shopping…"), False, False, 0)
        for t, n in tags[:20]:
            ligne = Gtk.Box(spacing=2)
            b = Gtk.Button(label=f"#{t}   ({n} note{'s' if n > 1 else ''})"); b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, t=t: (self.inserer_tag(t), pop.popdown())); ligne.pack_start(b, True, True, 0)
            x = Gtk.Button(label="🗑️"); x.set_tooltip_text(f"Supprimer #{t}")
            x.connect("clicked", lambda _b, t=t, n=n: (pop.popdown(), self.supprimer_tag(t, n))); ligne.pack_end(x, False, False, 0)
            box.pack_start(ligne, False, False, 0)
        nv = Gtk.Entry(placeholder_text="nouveau tag…"); nv.connect("activate", lambda e: (self.inserer_tag(e.get_text().strip().lstrip("#").replace(" ", "-")), pop.popdown()))
        box.pack_start(nv, False, False, 4); pop.add(box); box.show_all(); pop.popup()

    def supprimer_tag(self, t, n):
        """retire #t de la mémoire, et (si on confirme) de toutes les notes — le reste du texte ne bouge pas"""
        if n:
            d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION,
                                  buttons=Gtk.ButtonsType.YES_NO, text=f"Supprimer le tag #{t} ?")
            d.format_secondary_text(f"Il est dans {n} note{'s' if n > 1 else ''} : « #{t} » sera retiré de ces notes (le reste du texte ne change pas).")
            r = d.run(); d.destroy()
            if r != Gtk.ResponseType.YES: return
            self.enregistrer()
            motif = re.compile(r"[ \t]?(?<![\w#&/])#" + re.escape(t) + r"(?![\w-])", re.IGNORECASE)
            for f in os.listdir(D):
                p = os.path.join(D, f)
                if f.endswith((".md", ".txt")) and not f.startswith("."):
                    txt = lire(p); nv = motif.sub("", txt)
                    if nv != txt: open(p, "w", encoding="utf-8").write(nv)
        open(TAGS, "w").write("".join(l + "\n" for l in lire(TAGS).split() if l.lower() != "#" + t.lower()))
        if self.cherche.get_text().strip().lower() == "#" + t.lower(): self.cherche.set_text("")
        if self.courant: self.ouvrir(self.courant)
        self.remplir(self.courant); self.etat.set_text(f"🗑️ tag #{t} supprimé")

    def inserer_tag(self, t):
        if not t: return
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        avant = "" if it.starts_line() or it.get_char() == " " else " "
        it2 = it.copy()
        if not it2.starts_line():
            it2.backward_char()
            if it2.get_char() in (" ", "\t"): avant = ""
        self.buf.insert_at_cursor(avant + "#" + t + " "); self.texte.grab_focus()

    # ── menus déroulants (souris ou clavier : flèches + Entrée) ──
    def items_forme(self):
        return [("—", "MISE EN FORME"),
                ("H1   Grand titre", "", lambda: self.prefixe("# ")), ("H2   Titre", "", lambda: self.prefixe("## ")),
                ("H3   Petit titre", "", lambda: self.prefixe("### ")), ("𝐁    Gras", "Ctrl+B", lambda: self.entoure("**")),
                ("𝐼    Italique", "Ctrl+I", lambda: self.entoure("*")), ("</>  Code", "", lambda: self.entoure("`")), ("S̶    Barré en rouge", "~~mot~~", lambda: self.entoure("~~")),
                ("•    Liste", "", lambda: self.prefixe("- ")), ("1.   Liste numérotée", "", lambda: self.prefixe("1. ")),
                ("☐    Case à cocher", "Ctrl+Entrée = cocher", lambda: self.prefixe("- [ ] ")),
                ("❝    Citation", "", lambda: self.prefixe("> ")), ("—    Séparation", "", lambda: self.ligne_sep()),
                ("🔗   Lien vers une page", "[[nom]] · Ctrl+clic = ouvrir ou créer", lambda: self.lien_note()),
                ("▭    Bloc encadré…", ":::bleu … :::", lambda: self.bloc_menu()),
                ("🔴   Mot en rouge", "{rouge: mot}", lambda: self.couleur("rouge")), ("🟢   Mot en vert", "{vert: mot}", lambda: self.couleur("vert")),
                ("🟡   Mot en jaune", "{jaune: mot}", lambda: self.couleur("jaune")), ("🔵   Mot en bleu", "{bleu: mot}", lambda: self.couleur("bleu")),
                ("💬   Commentaire caché", "<!-- mot pour moi, ignoré -->", lambda: self.commentaire()),
                ("📅   Échéance, lieu, rappel…", "pour une tâche", lambda: self.echeance_dialog())]

    def items_syntaxe(self):
        def ins(t): return lambda: self.inserer_echeance(t)
        return [("—", "SYNTAXE DES TÂCHES (un clic = ajouté à la fin de la ligne)"),
                ("📅  Échéance", "@demain · @vendredi · @20/10 · @2j", ins("@demain")),
                ("🕑  Échéance + heure", "@demain 14h · @vendredi 9h30", ins("@demain 14h")),
                ("🚦  Début", "^lundi", ins("^lundi")),
                ("📍  Lieu", "@@La_Poste", ins("@@lieu")),
                ("⏱  Durée prévue", "~30m · ~1h30", ins("~30m")),
                ("⏰  Rappel AVANT l'échéance", "rem:10m · rem:1h · rem:1j", ins("rem:1h")),
                ("⏰  Rappel À une heure", "rem:8:00", ins("rem:8:00")),
                ("⏰  Deux rappels sur la ligne", "rem:1j rem:1h · rem:29/10_14h rem:30/10_9h", ins("rem:1j rem:1h")),
                ("⏰  Rappel DANS X min (pour tester)", "rem:in 2m", ins("rem:in 2m")),
                ("🔁  Répéter", "@chaque lundi · @chaque jour", ins("@chaque lundi")),
                ("❗  Priorité", "!1 … !5  ou  1! … 5!", ins("!2")),
                ("🏷  Tag", "#cyber", ins("#tag")),
                ("🚩  Drapeau", "bouton 🚩 de la barre", lambda: self.drapeau()),
                ("➖  Trait avec titre…", "---rouge Titre", lambda: self.trait_menu(self.texte)),
                ("▭  Bloc encadré…", ":::bleu … :::  (sélection = encadrée)", lambda: self.bloc_menu()),
                ("📅  Formulaire avec calendrier…", "", lambda: self.echeance_dialog()),
                ("📖  Tout le tuto (exemples à copier)…", "", lambda: subprocess.Popen([sys.executable, os.path.expanduser("~/.config/hypr/UserScripts/Guide.py"), "syntaxe"], start_new_session=True))]

    def items_prio(self):
        return [("—", "PRIORITÉ (fin de ligne)")] + \
               [(f"{e}  {n}!  {t}", "", lambda n=n: self.priorite(n)) for n, (e, t, _c, _f) in PRIOS.items()] + \
               [("✖   Enlever la priorité", "", lambda: self.priorite(None))]

    def menu(self, items, ancre, clavier=False, touches=False):
        """items : (libellé, astuce à droite, action[, info-bulle[, lettre]]) · ("—", "TITRE") = titre de section
        touches=True : taper la lettre d'une ligne la lance tout de suite (menu ✏️ Ctrl+D)"""
        pop = Gtk.Popover(relative_to=ancre, position=Gtk.PositionType.BOTTOM)
        pop.connect("closed", lambda *_: setattr(self, "_menu_ferme", time.monotonic()))
        lb = Gtk.ListBox(); lb.set_selection_mode(Gtk.SelectionMode.BROWSE); lb.set_activate_on_single_click(True)
        for lab, astuce, *f in items:
            r = Gtk.ListBoxRow(); h = Gtk.Box(spacing=12)
            if lab == "—":
                h.pack_start(cls(Gtk.Label(label=astuce, xalign=0), "menu-titre"), True, True, 0)
                r.set_selectable(False); r.set_activatable(False); r.action = None
            else:
                h.pack_start(Gtk.Label(label=lab, xalign=0), True, True, 0)
                if touches and len(f) > 2: astuce = f"{f[2]}   {astuce}".strip()
                if astuce: h.pack_end(cls(Gtk.Label(label=astuce, xalign=1), "menu-astuce"), False, False, 0)
                r.action = f[0]; r.lettre = f[2] if len(f) > 2 else None
                if len(f) > 1 and f[1]: r.set_tooltip_text(f[1])
            r.add(h); lb.add(r)
        def activer(_lb, r):
            if r and r.action:
                pop.popdown(); r.action(); self.texte.grab_focus()
        lb.connect("row-activated", activer)
        if touches:
            def lettre(_p, e):
                c = chr(Gdk.keyval_to_unicode(e.keyval) or 0)
                r = next((r for r in lb.get_children() if getattr(r, "lettre", None) == c), None) if c.strip() else None
                if r: activer(lb, r); return True
                return False
            pop.connect("key-press-event", lettre)
        def ouvert(*_):
            for r in lb.get_children():
                if r.action: lb.select_row(r); r.grab_focus(); break
        pop.connect("show", lambda *_: GLib.idle_add(ouvert))
        if clavier:   # « / » : Échap remet le / tapé (pour écrire un chemin, par ex.)
            pop.connect("key-press-event", lambda _p, e: (pop.popdown(), self.buf.insert_at_cursor("/"), self.texte.grab_focus(), True)[-1]
                        if e.keyval == Gdk.KEY_Escape else False)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)   # menu long = défilement (sinon il ne s'ouvre plus sur un petit écran)
        try: hmax = max(240, min(520, int(Gdk.Screen.get_default().get_height() * 0.55)))
        except Exception: hmax = 380
        sw.set_max_content_height(hmax); sw.set_propagate_natural_height(True); sw.set_propagate_natural_width(True)
        sw.add(lb); sw.show_all(); lb.show_all(); pop.add(sw); pop.lb = lb
        return pop

    def ouvrir_slash(self):
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        r = self.texte.get_iter_location(it)
        x, y = self.texte.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y)
        rect = Gdk.Rectangle(); rect.x, rect.y, rect.width, rect.height = x, y, 1, r.height
        self.slash.set_pointing_to(rect); self.slash.popup()

    def priorite(self, n):
        """met (ou enlève) la priorité n! en fin de la ligne du curseur, ou de chaque ligne sélectionnée"""
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); l1, l2 = a.get_line(), z.get_line()
        else:
            l1 = l2 = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()
        for i in range(l1, l2 + 1):
            d = self.buf.get_iter_at_line(i); f = d.copy()
            if not f.ends_line(): f.forward_to_line_end()
            l = self.buf.get_text(d, f, True)
            if not l.strip() and l1 != l2: continue
            nu = sans_prio(l)
            if n: nu = (nu + " " if nu else "") + n + "!"
            self.buf.delete(d, f); self.buf.insert(self.buf.get_iter_at_line(i), nu)

    def ligne_courante(self):
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        d = it.copy(); d.set_line_offset(0); f = it.copy()
        if not f.ends_line(): f.forward_to_line_end()
        return d, f, self.buf.get_text(d, f, True)

    def remplace_ligne(self, nouveau, curseur_fin=True):
        d, f, _ = self.ligne_courante()
        self.buf.delete(d, f); self.buf.insert(d, nouveau)

    def prefixe(self, p):
        d, f, l = self.ligne_courante()
        nu = re.sub(r"^(\s*)(#{1,3}\s+|[-*+]\s\[[ xX]\]\s?|[-*+•]\s|\d+[.)]\s|>\s?)", r"\1", l)
        self.remplace_ligne(nu if l.startswith(p) else p + nu)

    def entoure(self, m):
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); t = self.buf.get_text(a, z, True)
            self.buf.delete(a, z); self.buf.insert_at_cursor(m + t + m)
        else:
            self.buf.insert_at_cursor(m + m)
            it = self.buf.get_iter_at_mark(self.buf.get_insert()); it.backward_chars(len(m)); self.buf.place_cursor(it)

    def montrer_echeance(self):
        """curseur sur une ligne avec @date / @@lieu / ~durée / rem: → on l'affiche en clair dans la barre d'état"""
        if MODE == "rapide" or self.charge: return
        try: _d, _f, l = self.ligne_courante()
        except Exception: return
        off = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line_offset()
        for w in WIKI_RE.finditer(l):
            if w.start() <= off <= w.end(): self.etat.set_text(f"🔗 Ctrl+clic = ouvrir la page « {w.group(1)} »"); return
        if not re.search(r"(?<!\S)(@|\^|~|rem:)", l): return
        j = jolie_echeance(analyser(l)[1])
        if j: self.etat.set_text(j)

    def commentaire(self):
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); t = self.buf.get_text(a, z, True)
            self.buf.delete(a, z); self.buf.insert_at_cursor("<!-- " + t + " -->")
        else:
            self.buf.insert_at_cursor("<!--  -->")
            it = self.buf.get_iter_at_mark(self.buf.get_insert()); it.backward_chars(4); self.buf.place_cursor(it)

    def echeance_dialog(self):
        dlg = Gtk.Dialog(title="Échéance, lieu, rappel", transient_for=self.win, modal=True)
        dlg.add_button("Annuler", Gtk.ResponseType.CANCEL); b = dlg.add_button("Insérer", Gtk.ResponseType.OK)
        b.get_style_context().add_class("accent")
        box = dlg.get_content_area(); box.set_spacing(8); box.set_border_width(12)
        box.add(cls(Gtk.Label(label="Sur la ligne de la tâche (le curseur)", xalign=0), "muted"))
        cal = Gtk.Calendar(); box.add(cal)
        sansdate = Gtk.CheckButton(label="pas de date (juste lieu / durée)"); box.add(sansdate)
        def champ(ph):
            e = Gtk.Entry(placeholder_text=ph); box.add(e); return e
        heure = champ("heure — ex. 14h, 14h30, 9h  (vide = toute la journée)")
        lieu = champ("lieu — ex. La Poste")
        duree = champ("durée prévue — ex. 30m, 1h30")
        rem = Gtk.ComboBoxText()
        for t in ["(pas de rappel)", "10 min avant", "30 min avant", "1 h avant", "la veille", "le matin (8h)"]: rem.append_text(t)
        rem.set_active(0)
        lr = Gtk.Box(spacing=6); lr.add(Gtk.Label(label="⏰ Rappel :")); lr.add(rem); box.add(lr)
        chaque = Gtk.ComboBoxText()
        for t in ["ne se répète pas", "chaque jour", "chaque semaine", "chaque mois", "chaque année"]: chaque.append_text(t)
        chaque.set_active(0)
        cr = Gtk.Box(spacing=6); cr.add(Gtk.Label(label="🔁 Répéter :")); cr.add(chaque); box.add(cr)
        dlg.show_all()
        if dlg.run() == Gtk.ResponseType.OK:
            toks = []
            if not sansdate.get_active():
                y, mo, d = cal.get_date(); dd = dt.date(y, mo + 1, d); t = f"@{dd.isoformat()}"
                if heure.get_text().strip(): t += " " + heure.get_text().strip()
                toks.append(t)
            rc = {1: "@chaque jour", 2: "@chaque semaine", 3: "@chaque mois", 4: "@chaque année"}.get(chaque.get_active())
            if rc: toks.append(rc)
            if lieu.get_text().strip(): toks.append("@@" + lieu.get_text().strip().replace(" ", "_"))
            if duree.get_text().strip(): toks.append("~" + duree.get_text().strip().replace(" ", ""))
            rr = {1: "rem:10m", 2: "rem:30m", 3: "rem:1h", 4: "rem:1j", 5: "rem:8:00"}.get(rem.get_active())
            if rr: toks.append(rr)
            if toks: self.inserer_echeance(" ".join(toks))
        dlg.destroy(); self.texte.grab_focus()

    def inserer_echeance(self, bout):
        d, f, l = self.ligne_courante()
        self.buf.insert(f, (" " if l and not l.endswith(" ") else "") + bout)

    # ── type de note : normale / tâches (façon cfait) ──
    def type_note(self, f=None):
        f = f or self.courant
        if not f: return "normale"
        for ln in lire(MODES).splitlines():
            if "\t" in ln and ln.split("\t", 1)[0] == os.path.basename(f): return ln.split("\t", 1)[1].strip()
        return "normale"

    def set_type(self, t):
        if not self.courant: self.etat.set_text("⚠️ écris d'abord quelque chose"); return
        nom = os.path.basename(self.courant); lignes = [ln for ln in lire(MODES).splitlines() if ln.split("\t", 1)[0] != nom]
        lignes.append(f"{nom}\t{t}"); open(MODES, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
        self.maj_type()

    def maj_type(self):
        if not hasattr(self, "b_type"): return
        t = self.type_note()
        self.b_type.set_label("📋  Tâches (cfait)" if t == "taches" else "🗒️  Note normale")
        if t == "taches": self.syn.show()
        else: self.syn.hide()
        if t == "taches": self.etat.set_text("📋 Note tâches : @date  @@lieu  ~durée  rem:rappel  @chaque…  (❓ pour la syntaxe)")

    def ligne_sep(self):
        d, f, l = self.ligne_courante()
        self.buf.insert(f, ("\n" if l.strip() else "") + "---\n")

    def cocher(self, ligne_iter=None):
        if ligne_iter is None: d, f, l = self.ligne_courante()
        else:
            d = ligne_iter.copy(); d.set_line_offset(0); f = d.copy()
            if not f.ends_line(): f.forward_to_line_end()
            l = self.buf.get_text(d, f, True)
        m = re.match(r"(\s*[-*+]\s)\[([ xX])\]", l)
        if not m: return False
        a = d.copy(); a.forward_chars(len(m.group(1)) + 1); z = a.copy(); z.forward_char()
        self.buf.delete(a, z); self.buf.insert(a, " " if m.group(2) in "xX" else "x")
        if MODE != "rapide": GLib.idle_add(self.apres_cocher, a.get_line())
        return True

    def appliquer_lignes(self, nouv, ligne_curseur):
        """remplace seulement la partie du texte qui change (une tâche qui descend ou remonte) puis remet le curseur"""
        old = self.contenu(); new = "\n".join(nouv)
        p, e, rem = diff_texte(old, new)
        a = self.buf.get_iter_at_offset(p); z = self.buf.get_iter_at_offset(e)
        self.buf.delete(a, z); self.buf.insert(self.buf.get_iter_at_offset(p), rem)
        n = self.buf.get_line_count()
        self.buf.place_cursor(self.buf.get_iter_at_line(max(0, min(ligne_curseur, n - 1))))

    def apres_cocher(self, num):
        """✅ tâche cochée = elle descend sous « ✓ Terminé » · décochée = elle remonte · 🎉 à 100 %"""
        try:
            lignes = self.contenu().split("\n")
            if num >= len(lignes): return False
            m = CASE_RE.match(lignes[num])
            if not m or m.group(1): return False                                  # seules les cases de 1er niveau bougent
            avant = progres(self.contenu())
            mt = next((k for k, x in enumerate(lignes) if TERM_RE.match(x)), None)
            dedans = mt is not None and mt < num <= fin_term(lignes, mt)
            if m.group(2) in "xX" and not dedans:
                cle = re.sub(r"\[[xX]\]", "[ ]", lignes[num], count=1); self.orig[cle] = num
                self.appliquer_lignes(terminer(lignes, num), num)
            elif m.group(2) == " " and dedans:
                cle = re.sub(r"\[[xX]\]", "[ ]", lignes[num], count=1)
                self.appliquer_lignes(reactiver(lignes, num, self.orig.get(cle)), min(num, len(lignes) - 1))
            f, t = progres(self.contenu())
            if t and f == t and avant[0] < avant[1]:
                subprocess.Popen(["notify-send", "-a", "Notes", "-t", "5000", "🏁 Tout est terminé !", f"{t} tâche{'s' if t > 1 else ''} cochée{'s' if t > 1 else ''} dans cette note"])
        except Exception as ex:
            self.etat.set_text(f"⚠️ tâche terminée : {ex}")
        return False

    # ── 🚩 drapeau · ➖ trait ──
    def drapeau(self):
        d, f, l = self.ligne_courante()
        if not l.strip(): self.etat.set_text("🚩 mets le curseur sur une ligne avec du texte"); return
        if "🚩" in l: nu = re.sub(r"\s*🚩", "", l)
        else:
            mp = PRIO_RE.search(l)
            nu = (l[:mp.start()].rstrip() + " 🚩 " + l[mp.start():]) if mp else l.rstrip() + " 🚩"
        self.remplace_ligne(nu)
        it = self.buf.get_iter_at_mark(self.buf.get_insert()); e = it.copy()
        if not e.ends_line(): e.forward_to_line_end()
        self.buf.place_cursor(e); self.texte.grab_focus()
        self.etat.set_text("🚩 drapeau " + ("retiré" if "🚩" in l else "posé"))

    def trait_menu(self, bouton):
        pop = Gtk.Popover(relative_to=bouton); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
        box.pack_start(cls(Gtk.Label(label="Trait de séparation — couleur :", xalign=0), "muted"), False, False, 2)
        for n, ico in (("", "➖"), ("bleu", "🟦"), ("vert", "🟩"), ("jaune", "🟨"), ("rouge", "🟥"), ("violet", "🟪"), ("gris", "⬜")):
            b = Gtk.Button(label=f"{ico}  {n or 'normal'}"); b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, n=n: (pop.popdown(), self.poser_trait(n))); box.pack_start(b, False, False, 0)
        box.pack_start(cls(Gtk.Label(label="Écris un titre après le trait pour le mettre au milieu.", xalign=0), "muted"), False, False, 4)
        pop.add(box); box.show_all(); pop.popup()

    def poser_trait(self, c):
        d, f, l = self.ligne_courante()
        self.buf.place_cursor(f)
        self.buf.insert_at_cursor(("\n" if l.strip() else "") + "---" + c + " ")
        self.texte.grab_focus()


    def clic_texte(self, tv, e):
        if e.button == 1 and self.buf.get_has_selection():                  # plusieurs lignes sélectionnées → petit menu bloc / commentaire…
            a, z = self.buf.get_selection_bounds()
            if z.get_line() > a.get_line(): GLib.timeout_add(90, self.menu_selection)
            return False
        if e.button != 1: return False
        x, y = tv.window_to_buffer_coords(Gtk.TextWindowType.TEXT, int(e.x), int(e.y))
        r = tv.get_iter_at_location(x, y); it = r[1] if isinstance(r, tuple) else r
        d = it.copy(); d.set_line_offset(0); f = d.copy()
        if not f.ends_line(): f.forward_to_line_end()
        lt = self.buf.get_text(d, f, True)
        if e.state & Gdk.ModifierType.CONTROL_MASK:                     # 🔗 Ctrl+clic sur [[page]]
            for w in WIKI_RE.finditer(lt):
                if w.start() <= it.get_line_offset() < w.end(): self.ouvrir_page(w.group(1)); return True
            for w in RE_LIEU.finditer(lt):                                     # 📍 Ctrl+clic sur @@lieu : la carte, ou ajouter son adresse
                if w.start() <= it.get_line_offset() < w.end():
                    k = w.group(1).lower(); adr = (lieux_memoire().get(k) or {}).get("adresse", "")
                    if adr: self.ouvrir_carte(adr)
                    else: self.etat.set_text(f"📍 @@{w.group(1)} n'a pas d'adresse : ajoute-la ici pour avoir la carte"); self.gerer_lieux(focus=k)
                    return True
        m = re.match(r"(\s*[-*+]\s)\[[ xX]\]", lt)
        if m and len(m.group(1)) <= it.get_line_offset() <= len(m.group(1)) + 3:
            self.cocher(it); return True
        return False

    # ── fermetures automatiques ( ) [ ] { } " " * * ` ` — comme sur Neovim ──
    PAIRES = {Gdk.KEY_parenleft: ("(", ")"), Gdk.KEY_bracketleft: ("[", "]"), Gdk.KEY_braceleft: ("{", "}"),
              Gdk.KEY_quotedbl: ('"', '"'), Gdk.KEY_asterisk: ("*", "*"), Gdk.KEY_grave: ("`", "`")}
    FERME = {Gdk.KEY_parenright: ")", Gdk.KEY_bracketright: "]", Gdk.KEY_braceright: "}"}

    def auto_paire(self, e):
        if e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.SUPER_MASK): return False
        b = self.buf; kv = e.keyval
        if kv == Gdk.KEY_BackSpace and not b.get_has_selection():   # efface aussi la fermeture d'une paire vide : (|) → rien
            it = b.get_iter_at_mark(b.get_insert()); pr = it.copy()
            if pr.backward_char():
                o, f = pr.get_char(), it.get_char()
                if any(o == p[0] and f == p[1] for p in self.PAIRES.values()):
                    sv = it.copy(); sv.forward_char(); b.delete(pr, sv); return True
            return False
        if kv in self.PAIRES:
            o, f = self.PAIRES[kv]
            if b.get_has_selection():                                # une sélection : on l'entoure
                a1, z1 = b.get_selection_bounds(); txt = b.get_text(a1, z1, True)
                b.begin_user_action(); b.delete(a1, z1); b.insert_at_cursor(o + txt + f); b.end_user_action()
                return True
            it = b.get_iter_at_mark(b.get_insert()); nxt = it.get_char() if not it.is_end() else ""
            pr = it.copy(); prc = pr.get_char() if pr.backward_char() else ""
            if o == f and nxt == f:                                  # fermeture déjà là : on passe devant (ex. **gras**)
                it.forward_char(); b.place_cursor(it); return True
            if o == f and prc and (prc.isalnum() or prc == o): return False   # apostrophe, mot collé : pas de paire
            if o == "*" and (it.starts_line() or not prc.strip()): return False   # « * » en début de ligne = puce de liste
            if nxt and nxt.isalnum(): return False                   # devant un mot déjà écrit : juste l'ouvrante
            b.begin_user_action(); b.insert_at_cursor(o + f)
            it = b.get_iter_at_mark(b.get_insert()); it.backward_char(); b.place_cursor(it); b.end_user_action()
            return True
        if kv in self.FERME and not b.get_has_selection():           # on tape la fermante alors qu'elle est déjà là : on passe devant
            it = b.get_iter_at_mark(b.get_insert())
            if not it.is_end() and it.get_char() == self.FERME[kv]: it.forward_char(); b.place_cursor(it); return True
        return False

    def touche_texte(self, _tv, e):
        ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        fl, self._fleche = self._fleche, None                     # la dernière flèche auto ne s'annule que juste après
        if ctrl and Gdk.keyval_to_lower(e.keyval) == Gdk.KEY_z and fl and self.garder_fleche(fl): return True
        if ctrl and e.keyval in (Gdk.KEY_d, Gdk.KEY_D): self.ouvrir_dessin(); return True   # ✏️ Dessiner (comme Espace d dans Neovim)
        if self.prop.get_visible() and self.propositions:
            if e.keyval == Gdk.KEY_Down: self.choisir_prop(1); return True
            if e.keyval == Gdk.KEY_Up: self.choisir_prop(-1); return True
            if e.keyval in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab) or (self.prop_nav and e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter)):
                self.completer(self.propositions[min(self.prop_i, len(self.propositions) - 1)]); return True
            if e.keyval == Gdk.KEY_Escape: self.prop.popdown(); return True
        if ctrl and e.keyval == Gdk.KEY_space and self.buf.get_has_selection(): self.menu_selection(); return True
        if e.keyval == Gdk.KEY_slash and not ctrl:
            d, f, l = self.ligne_courante()
            it = self.buf.get_iter_at_mark(self.buf.get_insert())
            avant = self.buf.get_text(d, it, True)
            if not avant.strip() or avant[-1].isspace(): self.ouvrir_slash(); return True
        if self.fleche_tapee(e): return True
        if self.auto_paire(e): return True
        if MODE == "rapide" and e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not (e.state & Gdk.ModifierType.SHIFT_MASK):
            self.garder_rapide(sp=bool(ctrl)); return True
        if ctrl and Gdk.keyval_to_lower(e.keyval) == Gdk.KEY_z:
            self.historique(refaire=bool(e.state & Gdk.ModifierType.SHIFT_MASK)); return True       # Ctrl+Z · Ctrl+Maj+Z
        if ctrl and e.keyval in (Gdk.KEY_y, Gdk.KEY_Y): self.historique(refaire=True); return True  # Ctrl+Y
        if ctrl and e.keyval in (Gdk.KEY_b, Gdk.KEY_B): self.entoure("**"); return True
        if ctrl and e.keyval in (Gdk.KEY_i, Gdk.KEY_I): self.entoure("*"); return True
        if ctrl and e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.cocher(); return True
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not ctrl:   # les listes continuent toutes seules
            d, f, l = self.ligne_courante()
            m = re.match(r"(\s*)([-*+]\s\[[ xX]\]\s|[-*+•]\s|(\d+)([.)])\s|>\s)(.*)", l)
            if m:
                if not m.group(5).strip():                       # puce vide + Entrée = fin de la liste
                    self.remplace_ligne(m.group(1)); return True
                suite = m.group(2)
                if m.group(3): suite = f"{int(m.group(3)) + 1}{m.group(4)} "
                elif "[" in suite: suite = suite[:2] + "[ ] "
                self.buf.insert_at_cursor("\n" + m.group(1) + suite); return True
        return False

    # ── actions ──
    def epingler_ecran(self):
        """📌 la ligne du curseur (ou chaque ligne sélectionnée) devient une épingle à l'écran (Epingle.py) · la syntaxe reste (@demain 14h, rem:1h, 2!…)"""
        if self.buf.get_has_selection(): l1, l2 = self.sel_bornes()
        else: l1 = l2 = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()
        ep = os.path.expanduser("~/.config/hypr/UserScripts/Epingle.py"); n = 0
        for i in range(l1, l2 + 1):
            d = self.buf.get_iter_at_line(i); f = d.copy()
            if not f.ends_line(): f.forward_to_line_end()
            l = self.buf.get_text(d, f, True)
            if _fait(l) or DESSIN_RE.search(l): continue                   # tâche déjà faite, ou ligne de dessin : on saute
            t = re.sub(r"^\s*(#{1,3}\s+|[-*+]\s\[[ xX]\]\s?|[-*+•]\s|\d+[.)]\s|>\s?)", "", COMMENT_RE.sub("", l)).strip()
            if not t: continue
            try: subprocess.run([sys.executable, ep, "ajouter", t], timeout=8); n += 1          # une à la fois (le fichier des épingles est partagé)
            except Exception: pass
        msg = f"📌 {n} tâche(s) épinglée(s) à l'écran" if n else "📌 Rien à épingler sur cette ligne"
        self.etat.set_text(msg); subprocess.Popen(["notify-send", "-a", "Notes", msg, "Carte en haut à gauche · clic sur 📌 dans la barre = toutes les épingles" if n else "Ligne vide, déjà cochée ou dessin"])

    def epingler(self):
        self.enregistrer()
        if not self.courant: return
        ep = epingles(); n = os.path.basename(self.courant)
        ep.symmetric_difference_update({n}); open(EP, "w").write("\n".join(sorted(ep)) + "\n")
        self.b_ep.set_label("📌  Désépingler" if n in ep else "📌  Épingler"); self.remplir(self.courant)

    def ia(self, action):
        """🤖 ouvre l'IA locale sur la note ; si elle a modifié le fichier, on le recharge à la fermeture"""
        self.enregistrer()
        f = self.courant
        if not f or not self.contenu().strip(): self.etat.set_text("⚠️ la note est vide"); return
        avant = os.path.getmtime(f)
        p = subprocess.Popen([sys.executable, os.path.expanduser("~/.config/hypr/UserScripts/IA.py"), "note", action, f])
        self.etat.set_text("🤖 l'IA travaille sur la note (fenêtre IA locale)…")
        def fini(*_):
            if self.courant == f and os.path.exists(f) and os.path.getmtime(f) != avant:
                self.ouvrir(f); self.etat.set_text("🤖 note mise à jour par l'IA")
            return False
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, p.pid, fini)

    def copier(self):
        subprocess.run(["wl-copy"], input=self.contenu(), text=True)
        self.etat.set_text("📋 copiée · Ctrl+V pour coller")

    def sp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("spw", SPW); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m

    @staticmethod
    def titre_tache(t):
        """« - [ ] banque @vendredi 14h 1! » → « 🟥 banque » (l'échéance part dans les infos de la tâche)"""
        titre, info = analyser(t)
        return ((PRIOS[info["prio"]][0] + " ") if info.get("prio") else "") + titre

    def creer_tache(self, m, titre, notes="", info=None):
        info = info or {}
        jour = info.get("date") or dt.date.today()
        corps = {"title": titre[:200], "dueDay": jour.isoformat()}
        if info.get("heure"):
            h, mi = info["heure"]; corps["dueWithTime"] = int(dt.datetime.combine(jour, dt.time(h, mi)).timestamp() * 1000)
        if info.get("duree_min"): corps["timeEstimate"] = int(info["duree_min"] * 60000)
        extra = []
        if info.get("lieu"): extra.append("📍 " + info["lieu"])
        if info.get("recur"): extra.append("🔁 " + info["recur"])
        for r in (info.get("rappels") or ([info["rappel"]] if info.get("rappel") else [])):
            rd = rappel_datetime(info, None, r); extra.append("⏰ rappel " + (rd.strftime("%d/%m %H:%M") if rd else r))
        corps_notes = "\n".join([x for x in [sans_comment(notes).strip()] + extra if x]).strip()
        if corps_notes: corps["notes"] = corps_notes
        t = m.api("POST", "/tasks", corps)
        if corps_notes and isinstance(t, dict) and t.get("id") and not t.get("notes"):
            try: m.api("PATCH", f"/tasks/{t['id']}", {"notes": corps_notes})       # si la création a ignoré les notes
            except Exception: pass

    @staticmethod
    def decouper_cases(lignes):
        """chaque case « - [ ] » = 1 tâche ; les lignes juste en dessous (jusqu'à la case suivante, un titre ou une ligne vide) = ses notes"""
        taches, cur = [], None
        for l in lignes:
            m = CASE_RE.match(l)
            if m:
                cur = None
                if m.group(2) == " " and m.group(3).strip(): cur = [m.group(3), []]; taches.append(cur)
            elif not l.strip() or re.match(r"#{1,3}\s", l): cur = None
            elif cur is not None: cur[1].append(l.strip())
        return [(t, "\n".join(n)) for t, n in taches]

    def vers_sp(self, mode="ligne", texte=None):
        txt = texte if texte is not None else self.contenu()
        try: m = self.sp()
        except Exception: self.etat.set_text("❌ module Super Productivity introuvable"); return False
        try:
            if mode == "cases":
                if texte is None and self.buf.get_has_selection():
                    a, z = self.buf.get_selection_bounds(); txt = self.buf.get_text(a, z, True)
                taches = self.decouper_cases(txt.splitlines())
                if not taches: self.etat.set_text("⚠️ aucune case ☐ à envoyer (les cases cochées sont ignorées)"); return False
                for t, n in taches: self.creer_tache(m, self.titre_tache(t), n, analyser(t)[1])
                msg = f"✅ {len(taches)} tâche{'s' if len(taches) > 1 else ''} ajoutée{'s' if len(taches) > 1 else ''} à Super Productivity"
            elif mode in ("selection", "note"):
                if mode == "selection":
                    if not self.buf.get_has_selection(): self.etat.set_text("⚠️ sélectionne d'abord du texte"); return False
                    a, z = self.buf.get_selection_bounds(); txt = self.buf.get_text(a, z, True)
                ls = [l for l in txt.splitlines()]
                i = next((k for k, l in enumerate(ls) if l.strip()), None)
                if i is None: self.etat.set_text("⚠️ rien à envoyer"); return False
                titre = self.titre_tache(ls[i]); self.creer_tache(m, titre, "\n".join(ls[i + 1:]), analyser(ls[i])[1])
                msg = f"✅ « {titre[:40]} » ajoutée avec ses notes"
            else:
                _d, _f, l = self.ligne_courante(); titre = self.titre_tache(l)
                if not titre: self.etat.set_text("⚠️ mets le curseur sur une ligne avec du texte"); return False
                self.creer_tache(m, titre, "", analyser(l)[1]); msg = f"✅ « {titre[:40]} » ajoutée"
            m.rafraichir(); self.etat.set_text(msg); return True
        except Exception:
            self.etat.set_text("❌ Super Productivity : fermé ou API locale désactivée"); return False

    # ── note rapide → 📥 Boîte de réception ──
    def garder_rapide(self, sp=False):
        t = self.contenu().strip()
        if not t: self.quitter(); return
        if not os.path.exists(BOITE): open(BOITE, "w", encoding="utf-8").write("# 📥 Boîte de réception\n")
        # la plus récente EN HAUT (juste sous le titre)
        ancien = open(BOITE, encoding="utf-8").read(); tete, _, reste = ancien.partition("\n")
        with open(BOITE, "w", encoding="utf-8") as f:
            f.write(f"{tete}\n\n**{dt.datetime.now():%d/%m %H:%M}**\n{t}\n" + (("\n" + reste.lstrip("\n")) if reste.strip() else ""))
        envoye = ""
        if sp:
            mode = "cases" if any(CASE_RE.match(l) for l in t.splitlines()) else "note"
            envoye = " + Super Productivity" if self.vers_sp(mode, texte=t) else " (Super Productivity : échec)"
        subprocess.Popen(["notify-send", "-a", "Notes", "📥 Note rapide gardée" + envoye, t[:120]])
        Gtk.main_quit()

    def ouvrir_boite(self):
        if not os.path.exists(BOITE): open(BOITE, "w", encoding="utf-8").write("# 📥 Boîte de réception\n")
        self.remplir(BOITE); self.ouvrir(BOITE)
        fin = self.buf.get_end_iter(); self.buf.place_cursor(fin); self.texte.scroll_to_iter(fin, 0, False, 0, 1)

    def supprimer(self):
        """🗑️ supprime la note affichée, même pleine : confirmation, puis corbeille (~/Notes/.corbeille, récupérable)"""
        txt = self.contenu()
        titre = next((l.strip().lstrip("#").strip() for l in txt.splitlines() if l.strip()), "") or "note sans titre"
        if txt.strip():
            d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO,
                                  text=f"Supprimer « {titre[:60]} » ?")
            d.format_secondary_text("Elle part dans la corbeille (~/Notes/.corbeille) : tu pourras la récupérer.")
            ok = d.run() == Gtk.ResponseType.YES; d.destroy()
            if not ok: return
        if self.attente: GLib.source_remove(self.attente); self.attente = None
        if self.courant:
            self.enregistrer()                                      # la corbeille garde la toute dernière version
            os.makedirs(CORB, exist_ok=True)
            base, ext = os.path.splitext(os.path.basename(self.courant)); cible = os.path.join(CORB, base + ext); n = 2
            while os.path.exists(cible): cible = os.path.join(CORB, f"{base} ({n}){ext}"); n += 1
            os.replace(self.courant, cible)
        # on vide l'écran AVANT de préparer la note suivante : sinon le texte était réenregistré comme nouvelle note
        self.courant = None; self.charge = True; self.buf.set_text(""); self.charge = False; self.hist.clear()
        self.nouvelle()
        self.etat.set_text(f"🗑️ « {titre[:40]} » mise dans ~/Notes/.corbeille")

    def reprise_minutes(self):
        try: return int(lire(REPRISE_MIN).strip())
        except Exception: return 10

    def reprendre(self):
        mn = self.reprise_minutes()
        if mn == 0: self.nouvelle(); return False
        try: p, t = lire(REPRISE).split("\t")
        except Exception: self.nouvelle(); return False
        if not os.path.exists(p) or (mn > 0 and time.time() - int(t) > mn * 60):
            self.nouvelle(); return False
        if os.path.abspath(p).startswith(CY + os.sep): self.set_cyber(True, nouveau=False)
        self.remplir(p); self.ouvrir(p)
        try: os.remove(REPRISE)
        except OSError: pass
        self.etat.set_text("↩️ reprise de la dernière note")
        return True

    def planifier_rappels(self):
        """programme une notification (systemd --user) pour chaque rem: (jusqu'à 3 par ligne) · renvoie [(message, priorité)] pour la barre d'état"""
        if not self.courant: return []
        mid = hashlib.md5(self.courant.encode()).hexdigest()[:10]
        listf = os.path.join(RAPPELS, mid + ".list"); vuf = os.path.join(RAPPELS, mid + ".json")
        for u in lire(listf).split():                       # on annule les anciens, puis on reprogramme
            subprocess.run(["systemctl", "--user", "stop", u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if "rem:" not in self.contenu():
            try: open(listf, "w").write("")
            except Exception: pass
            return []
        import json
        try: vus = json.loads(lire(vuf) or "{}")
        except Exception: vus = {}
        units, msgs = [], []; now = dt.datetime.now()
        for i, l in enumerate(self.contenu().splitlines()):
            if "rem:" not in l: continue
            titre, info = analyser(l); prio = info.get("prio")
            for k, r in enumerate(info.get("rappels") or []):
                t0 = None
                if REL_RE.match(r.strip()):                 # « rem:in 2m » : compté depuis la 1re fois qu'on l'a écrit
                    cle = f"{i}|{r}"
                    if cle not in vus: vus[cle] = now.isoformat()
                    t0 = dt.datetime.fromisoformat(vus[cle])
                fire = rappel_datetime(info, t0, r)
                if not fire: msgs.append((f"⚠️ rappel « {r} » non compris", prio)); continue
                quand = f"{fire:%H:%M}" + (f" le {fire:%d/%m}" if fire.date() != now.date() else "")
                if fire <= now:
                    ech = (f" (échéance {info['heure'][0]:02d}:{info['heure'][1]:02d})" if info.get("heure") else "")
                    msgs.append((f"⚠️ rappel déjà passé ({quand}){ech} : rien ne sera envoyé", prio)); continue
                unit = f"note-rem-{mid}-{i}-{k}"
                ok = False
                try:
                    p = subprocess.run(["systemd-run", "--user", "--quiet", f"--unit={unit}",
                                        f"--on-calendar={fire:%Y-%m-%d %H:%M:%S}", "--timer-property=AccuracySec=1s",
                                        "notify-send", "-a", "Notes", "-u", "critical", "⏰ Rappel", titre[:120] or "Rappel"],
                                       capture_output=True, text=True, timeout=5)
                    ok = p.returncode == 0
                except Exception: ok = False
                if ok: units.append(unit + ".timer"); msgs.append((f"⏰ rappel programmé à {quand}", prio))
                else: msgs.append(("⚠️ impossible de programmer le rappel (systemd --user ?)", prio))
        try: open(listf, "w").write(" ".join(units)); open(vuf, "w").write(json.dumps(vus))
        except Exception: pass
        return msgs

    def tous_rappels(self, jours=7):
        """scanne ~/Notes et renvoie les rem: à venir dans les `jours` prochains jours, triés par heure
        [{"titre","fire","prio","flag","fichier"}] · réutilise analyser() et rappel_datetime() (comme les notifications)"""
        now = dt.datetime.now(); fin = now + dt.timedelta(days=jours); out = []
        try: fichiers = [f for f in os.listdir(D) if f.endswith((".md", ".txt")) and not f.startswith(".")]
        except Exception: fichiers = []
        for f in fichiers:
            chemin = os.path.join(D, f)
            try: lignes = lire(chemin).splitlines()
            except Exception: continue
            for l in lignes:
                if "rem:" not in l: continue
                titre, info = analyser(l)
                for r in info.get("rappels") or []:
                    try: fire = rappel_datetime(info, None, r)
                    except Exception: fire = None
                    if fire and now <= fire <= fin:
                        out.append({"titre": titre or "(sans titre)", "fire": fire,
                                    "prio": info.get("prio"), "flag": info.get("flag"), "fichier": chemin})
        out.sort(key=lambda x: x["fire"])
        return out

    def rappels_popover(self, bouton):
        """🔔 Rappels : popover avec les rem: à venir, groupés par jour · toggle Semaine/Mois · clic sur une ligne = ouvre la note"""
        mode = getattr(self, "_rappels_mode", "semaine")
        pop = Gtk.Popover(relative_to=bouton, modal=True); box = Gtk.Box(orientation=V, spacing=8); box.set_border_width(10)
        entete = Gtk.Box(spacing=8)
        tt = Gtk.Label(xalign=0); tt.set_markup("<b>🔔 Rappels</b>"); entete.pack_start(tt, True, True, 0)
        b_sem = Gtk.ToggleButton(label="Semaine"); b_mois = Gtk.ToggleButton(label="Mois")
        b_sem.set_active(mode == "semaine"); b_mois.set_active(mode == "mois")
        def bascule(m):
            self._rappels_mode = m; pop.popdown()
            GLib.idle_add(lambda: (self.rappels_popover(bouton), False)[1])
        b_sem.connect("toggled", lambda b: b.get_active() and mode != "semaine" and bascule("semaine"))
        b_mois.connect("toggled", lambda b: b.get_active() and mode != "mois" and bascule("mois"))
        tg = Gtk.Box(spacing=0); tg.get_style_context().add_class("linked")
        tg.pack_start(b_sem, False, False, 0); tg.pack_start(b_mois, False, False, 0)
        entete.pack_end(tg, False, False, 0); box.pack_start(entete, False, False, 0)
        rm = self.tous_rappels(7 if mode == "semaine" else 30)
        if not rm:
            box.pack_start(Gtk.Label(label="Rien de prévu pour l'instant.", xalign=0), False, False, 0)
        else:
            sc = Gtk.ScrolledWindow(min_content_height=280, max_content_width=340); sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            liste = Gtk.Box(orientation=V, spacing=4); jour_cour = None
            for r in rm:
                jkey = r["fire"].strftime("%A %d %B").capitalize()
                if jkey != jour_cour:
                    jour_cour = jkey
                    lj = Gtk.Label(xalign=0); lj.set_markup(f"<small><b>{GLib.markup_escape_text(jkey)}</b></small>")
                    liste.pack_start(lj, False, False, 4)
                c = PRIOS.get(r["prio"], (None, None, "#9a94b8", None))[2]
                ligne = Gtk.Box(spacing=6)
                pastille = Gtk.Label(); pastille.set_markup(f'<span foreground="{c}">●</span>'); ligne.pack_start(pastille, False, False, 0)
                txt = ("🚩 " if r["flag"] else "") + f'{r["fire"].strftime("%Hh%M")} — {r["titre"]}'
                l = Gtk.Label(label=txt, xalign=0); l.set_ellipsize(Pango.EllipsizeMode.END); l.set_max_width_chars(36)
                ligne.pack_start(l, True, True, 0)
                eb = Gtk.EventBox(); eb.add(ligne)
                eb.connect("button-release-event", lambda _w, _e, ch=r["fichier"]: (pop.popdown(), self.enregistrer(), self.ouvrir(ch)))
                liste.pack_start(eb, False, False, 0)
            sc.add(liste); box.pack_start(sc, True, True, 0)
        box.show_all(); pop.add(box); pop.popup()

    def etat_rappels(self, rm):
        """barre d'état après sauvegarde : chaque rappel dans la couleur de la priorité de sa ligne (1! rouge … 5! bleu) · 3 messages au maximum, le reste dans l'infobulle"""
        esc = GLib.markup_escape_text; parts = []
        for txt, prio in rm[:3]:
            c = PRIOS[prio][2] if prio in PRIOS else None
            parts.append(f'<span foreground="{c}" weight="bold">{esc(txt)}</span>' if c else esc(txt))
        if len(rm) > 3: parts.append(esc(f"+{len(rm) - 3} autres (survole)"))
        fin = f"sauvegardé ✓ · {dt.datetime.now().strftime('%d/%m %H:%M')}  ·  Ctrl+Z annuler · Ctrl+Maj+Z refaire"
        self.etat.set_markup("  ·  ".join(parts + [esc(fin)]))
        self.etat.set_tooltip_text("\n".join(t for t, _p in rm) or None)

    def taille_puces(self):
        t = lire(os.path.join(D, ".puces-taille")).strip()
        return t if t in ("petit", "moyen", "grand") else "moyen"

    def cycle_taille(self, *_):
        n = {"petit": "moyen", "moyen": "grand", "grand": "petit"}[self.taille_puces()]
        try: open(os.path.join(D, ".puces-taille"), "w").write(n)
        except Exception: pass
        self.maj_ech(); self.etat.set_text(f"🗓️ barre des échéances : taille {n}")

    def neon(self):
        """le contour devient BLANC NÉON sur la pastille de la ligne où tu écris : tu vois tout de suite qu'elle est prise en compte"""
        try:
            ln = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()
            for b, i in getattr(self, "ech_btns", []):
                c = b.get_style_context(); (c.add_class if i == ln else c.remove_class)("puce-neon")
        except Exception: pass

    def maj_ech(self):
        """🗓️ barre du bas : les prochaines échéances / rappels de CETTE note, dans l'ordre (la plus proche à gauche) ·
           contour blanc néon = la ligne où tu écris · taille petit / moyen / grand (bouton Aa) · +N = la liste complète"""
        if MODE == "rapide" or not hasattr(self, "ech_box"): return
        try:
            import json
            for c in self.ech_box.get_children(): self.ech_box.remove(c)
            self.ech_btns = []
            tl = self.taille_puces(); nb, nt = {"petit": (4, 10), "moyen": (5, 18), "grand": (6, 30)}[tl]
            sc = self.ech_box.get_style_context()
            for c in ("tp", "tm", "tg"): sc.remove_class(c)
            sc.add_class({"petit": "tp", "moyen": "tm", "grand": "tg"}[tl])
            vj = {}
            if self.courant:
                try: vj = json.loads(lire(os.path.join(RAPPELS, hashlib.md5(self.courant.encode()).hexdigest()[:10] + ".json")) or "{}")
                except Exception: vj = {}
            now = dt.datetime.now(); L = []
            for i, l in enumerate(self.contenu().splitlines()):
                if not re.search(r"(?<!\S)(@|rem:)", l) or _fait(l): continue         # une tâche terminée n'a plus d'échéance
                titre, info = analyser(l); prio = info.get("prio"); d = info.get("date")
                if d:
                    h = info.get("heure"); quand = dt.datetime.combine(d, dt.time(*(h or (9, 0))))
                    retard = (quand < now) if h else (d < now.date())
                    if quand >= now or (not h and d >= now.date()) or retard: L.append((quand, "📅", bool(h), titre, prio, i, ("e", titre, quand.isoformat(), retard, info.get("flag")), info.get("lieu")))
                for r in info.get("rappels") or []:
                    t0 = None
                    if REL_RE.match(r.strip()):
                        try: t0 = dt.datetime.fromisoformat(vj[f"{i}|{r}"])
                        except Exception: continue
                    rd = rappel_datetime(info, t0, r)
                    if rd and rd >= now: L.append((rd, "⏰", True, titre, prio, i, ("r", titre, rd.isoformat(), False, info.get("flag")), None))
            L.sort(key=lambda x: x[0])
            pf, pt = progres(self.contenu())
            if pt:
                pc = round(100 * pf / pt); k = 3 if pc >= 100 else 2 if pc >= 67 else 1 if pc >= 34 else 0
                an = anneau(pf, pt); an.set_tooltip_text("Avancement des tâches de cette note (cases cochées / cases en tout)"); self.ech_box.pack_start(an, False, False, 0)
                bp = cls(Gtk.Button(label=("🏁 " if pc >= 100 else "") + f"{pf} / {pt} faites"), "puce-ech", f"pp{k}"); bp.set_focus_on_click(False)
                bp.set_tooltip_text("Avancement des tâches de cette note (cases cochées / cases en tout)"); self.ech_box.pack_start(bp, False, False, 0)
            ln = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()
            idx = next((j for j, x in enumerate(L) if x[5] == ln), None)
            vus = L[:nb] if (idx is None or idx < nb) else L[:nb - 1] + [L[idx]]
            for x in vus:
                quand, ico, avec_h, titre, prio, i, cle, lieu = x
                retard, drap = cle[3], cle[4]
                txt = ("🚩 " if (retard or drap) else "") + f"{ico} {quand:%d/%m}" + (f" {quand:%H:%M}" if avec_h else "") + (f"  {titre[:nt]}" if titre else "")
                b = cls(Gtk.Button(), "puce-ech", "pe" + prio if prio in PRIOS else "", "pe-retard" if retard else "")
                b.set_label(txt); b.set_focus_on_click(False)
                b.set_tooltip_text(f"{titre}\n{quand:%d/%m/%Y}" + (f" {quand:%H:%M}" if avec_h else "") + (f"\n📍 {lieu}" if lieu else "") + ("\n🚩 EN RETARD" if retard else "") + "\n(clic = aller à la ligne)")
                b.connect("clicked", lambda _b, i=i: self.aller_ligne(i))
                self.ech_box.pack_start(b, False, False, 0); self.ech_btns.append((b, i))
            reste = [x for x in L if x not in vus]
            if reste:
                mb = Gtk.MenuButton(label=f"+{len(reste)}"); mb.set_focus_on_click(False); cls(mb, "puce-ech")
                mb.set_tooltip_text("Voir toutes les échéances de la note")
                pop = Gtk.Popover(relative_to=mb, position=Gtk.PositionType.TOP); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
                for x in L:
                    quand, ico, avec_h, titre, prio, i, cle, lieu = x
                    bb = Gtk.Button(label=f"{ico} {quand:%d/%m}" + (f" {quand:%H:%M}" if avec_h else "") + f"  {titre[:40]}"); bb.get_child().set_xalign(0)
                    bb.connect("clicked", lambda _b, i=i, pop=pop: (pop.popdown(), self.aller_ligne(i))); box.pack_start(bb, False, False, 0)
                pop.add(box); box.show_all(); mb.set_popover(pop); self.ech_box.pack_start(mb, False, False, 0)
            if L or True:
                tb = Gtk.Button(label="Aa"); cls(tb, "puce-ech"); tb.set_focus_on_click(False)
                tb.set_tooltip_text(f"Taille de cette barre : {tl} (clic = petit → moyen → grand)"); tb.connect("clicked", self.cycle_taille)
                if L: self.ech_box.pack_start(tb, False, False, 0)
            for c in self.ech_box.get_children(): c.set_valign(Gtk.Align.CENTER)      # bulles fines, pas étirées à la hauteur de l'anneau
            self.ech_box.show_all(); self.neon()
        except Exception:
            pass

    def aller_ligne(self, i):
        it = self.buf.get_iter_at_line(i); self.buf.place_cursor(it)
        self.texte.scroll_to_iter(it, 0.1, False, 0, 0); self.texte.grab_focus()

    # ── 🎯 module cyber : notes de machines, modèles ──
    def set_cyber(self, on, nouveau=True):
        if on == self.cyber and nouveau is True and MODE not in ("cyber", "machine", "modeles", "salle"): return
        self.enregistrer(); self.cyber = on
        self.titre_liste.set_text("🎯  Notes cyber" if on else "📝  Notes")
        self.b_cyber.set_label("🗒️  Normal" if on else "🎯  Cyber")
        (self.b_mod.show if on else self.b_mod.hide)(); (self.b_cartes.show if on else self.b_cartes.hide)()
        self.win.set_title("Notes cyber" if on else "Notes")
        self.cherche.set_text("")
        if nouveau: self.nouvelle()
        else: self.remplir()
        self.etat.set_text("🎯 mode cyber : ➕ = nouvelle machine · 🧩 = modèles · 🗒️ Normal pour revenir" if on else "🗒️ notes normales")

    def nouvelle_machine(self):
        srcs = sources_cyber(); mods = modeles_cyber()
        dlg = Gtk.Dialog(title="🎯 Nouvelle note de machine", transient_for=self.win, modal=True)
        dlg.add_button("Annuler", Gtk.ResponseType.CANCEL); ok = dlg.add_button("Créer", Gtk.ResponseType.OK); cls(ok, "accent"); dlg.set_default_response(Gtk.ResponseType.OK)
        box = dlg.get_content_area(); box.set_spacing(8); box.set_border_width(14)
        src = Gtk.ComboBoxText()
        for sd in srcs: src.append(sd, SOURCES_NOMS.get(sd, sd.capitalize()))
        src.append("__autre__", "➕ Autre source…"); src.set_active_id("thm")
        autre = Gtk.Entry(placeholder_text="nom de la nouvelle source (ex. CTF)"); autre.set_no_show_all(True); autre.hide()
        src.connect("changed", lambda c: (autre.show() if c.get_active_id() == "__autre__" else autre.hide()))
        nom = Gtk.Entry(placeholder_text="nom de la machine (ex. Blue)"); nom.set_activates_default(True)
        ip = Gtk.Entry(placeholder_text="IP de la cible (facultatif)"); ip.set_activates_default(True)
        mod = Gtk.ComboBoxText()
        for m in mods: mod.append(m, m)
        if not mods: mod.append("", "(aucun modèle : note vide)")
        mod.set_active_id(modele_defaut() or "")
        for lab, w in (("Source", src), ("", autre), ("Machine", nom), ("IP", ip), ("Modèle", mod)):
            if lab: box.add(cls(Gtk.Label(label=lab, xalign=0), "muted"))
            box.add(w)
        dlg.show_all(); autre.hide(); nom.grab_focus()
        if dlg.run() != Gtk.ResponseType.OK: dlg.destroy(); return
        sid = src.get_active_id() or "labo"; nm = nom.get_text().strip(); ipt = ip.get_text().strip(); mid = mod.get_active_id() or ""
        sid = slug(autre.get_text()) if sid == "__autre__" and autre.get_text().strip() else ("labo" if sid == "__autre__" else sid)
        dlg.destroy()
        if not nm: self.etat.set_text("⚠️ il faut un nom de machine"); return
        dossier = os.path.join(CY, sid); os.makedirs(dossier, exist_ok=True)
        f = os.path.join(dossier, slug(nm) + ".md")
        if os.path.exists(f): self.etat.set_text(f"↩️ la note « {nm} » existait déjà : je l'ouvre")
        else:
            modele = lire(os.path.join(MODELES, mid + ".md")) if mid else f"# 🎯 {nm}\n\n"
            open(f, "w", encoding="utf-8").write(remplir_modele(modele, nm, ipt, sid, dt.date.today().strftime("%d/%m/%Y")))
        self.enregistrer(); self.set_cyber(True, nouveau=False); self.remplir(f); self.ouvrir(f)
        self.buf.place_cursor(self.buf.get_start_iter())

    def nouvelle_salle(self):
        """📚 une salle TryHackMe en un geste : nom + IP cible, ton IP VPN (tun0) est remplie toute seule"""
        mods = modeles_cyber(); mi = ip_vpn()
        dlg = Gtk.Dialog(title="📚 Nouvelle salle TryHackMe", transient_for=self.win, modal=True)
        dlg.add_button("Annuler", Gtk.ResponseType.CANCEL); ok = dlg.add_button("Créer", Gtk.ResponseType.OK); cls(ok, "accent"); dlg.set_default_response(Gtk.ResponseType.OK)
        box = dlg.get_content_area(); box.set_spacing(8); box.set_border_width(14)
        nom = Gtk.Entry(placeholder_text="nom de la salle (ex. Pre Security, Blue)"); nom.set_activates_default(True)
        ip = Gtk.Entry(placeholder_text="IP de la cible (facultatif, tu pourras la remplir après)"); ip.set_activates_default(True)
        box.add(cls(Gtk.Label(label="Salle", xalign=0), "muted")); box.add(nom); box.add(cls(Gtk.Label(label="IP cible", xalign=0), "muted")); box.add(ip)
        box.add(cls(Gtk.Label(label=("🔌 VPN connecté : ton IP " + mi + " sera notée dans la note") if mi else "VPN coupé : l'IP VPN sera à remplir (Super+Alt+G → 🎯 TryHackMe pour le connecter)", xalign=0), "muted"))
        dlg.show_all(); nom.grab_focus()
        if dlg.run() != Gtk.ResponseType.OK: dlg.destroy(); return
        nm = nom.get_text().strip(); ipt = ip.get_text().strip(); dlg.destroy()
        if not nm: self.etat.set_text("⚠️ il faut un nom de salle"); return
        dossier = os.path.join(CY, "thm"); os.makedirs(dossier, exist_ok=True); f = os.path.join(dossier, slug(nm) + ".md")
        if os.path.exists(f): self.etat.set_text(f"↩️ la note « {nm} » existait déjà : je l'ouvre")
        else:
            modele = lire(os.path.join(MODELES, "salle-thm.md")) if "salle-thm" in mods else MODELE_SALLE
            open(f, "w", encoding="utf-8").write(remplir_modele(modele, nm, ipt, "thm", dt.date.today().strftime("%d/%m/%Y"), mi))
        self.enregistrer(); self.set_cyber(True, nouveau=False); self.remplir(f); self.ouvrir(f)
        self.buf.place_cursor(self.buf.get_start_iter())

    def vers_revisions(self):
        """🃏 envoie les cartes de la note ouverte dans 🃏 Révisions (paquet Cybersécurité), sans doublon"""
        cs = cartes_de_note(self.contenu())
        if not cs: self.etat.set_text("🃏 Aucune carte trouvée : écris « question ; réponse » (une par ligne) sous un titre « Cartes à retenir » ou « Leçons apprises »"); return
        try: nv, deja = envoyer_cartes(cs)
        except Exception as ex: self.etat.set_text(f"⚠️ envoi impossible : {ex}"); return
        self.etat.set_text(f"🃏 {nv} carte(s) ajoutée(s) aux Révisions" + (f" · {deja} déjà là" if deja else "") + " · rouvre les Révisions pour les voir")

    def gerer_modeles(self):
        etat = {"apres": None}
        dlg = Gtk.Dialog(title="🧩 Modèles de machine", transient_for=self.win, modal=True); dlg.set_default_size(560, 460)
        dlg.add_button("Fermer", Gtk.ResponseType.CLOSE)
        box = dlg.get_content_area(); box.set_spacing(6); box.set_border_width(12)
        info = cls(Gtk.Label(label="Un modèle = une note de départ. {{nom}} {{ip}} {{source}} {{date}} sont remplacés à la création.\nLes modèles sont dans ~/Notes/cyber/.modeles/ (sur ton PC seulement).", xalign=0), "muted")
        info.set_line_wrap(True); box.pack_start(info, False, False, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw.set_vexpand(True)
        lst = Gtk.Box(orientation=V, spacing=4); sw.add(lst); box.pack_start(sw, True, True, 0)
        def demander(titre, defaut=""):
            d2 = Gtk.Dialog(title=titre, transient_for=dlg, modal=True); d2.add_button("Annuler", Gtk.ResponseType.CANCEL); d2.add_button("OK", Gtk.ResponseType.OK)
            d2.set_default_response(Gtk.ResponseType.OK); e = Gtk.Entry(); e.set_text(defaut); e.set_activates_default(True)
            c = d2.get_content_area(); c.set_border_width(12); c.add(e); d2.show_all(); r = d2.run() == Gtk.ResponseType.OK; t = e.get_text().strip(); d2.destroy()
            return t if r and t else None
        def chemin(m): return os.path.join(MODELES, m + ".md")
        def remplir_liste():
            for c in lst.get_children(): lst.remove(c)
            ms = modeles_cyber(); dflt = modele_defaut()
            if not ms: lst.pack_start(Gtk.Label(label="Aucun modèle. Crée-en un avec ➕ ci-dessous."), False, False, 8)
            for m in ms:
                ligne = Gtk.Box(spacing=6); ligne.pack_start(Gtk.Label(label=("⭐ " if m == dflt else "    ") + m, xalign=0), True, True, 0)
                def modif(_b, m=m): etat["apres"] = lambda: self.ouvrir_modele(chemin(m)); dlg.response(Gtk.ResponseType.CLOSE)
                def defaut(_b, m=m): open(os.path.join(MODELES, ".defaut"), "w").write(m); remplir_liste()
                def renom(_b, m=m):
                    n = demander("Renommer le modèle", m)
                    if n and slug(n) != m and not os.path.exists(chemin(slug(n))):
                        os.replace(chemin(m), chemin(slug(n)))
                        if lire(os.path.join(MODELES, ".defaut")).strip() == m: open(os.path.join(MODELES, ".defaut"), "w").write(slug(n))
                    remplir_liste()
                def retire(_b, m=m):
                    d3 = Gtk.MessageDialog(transient_for=dlg, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.YES_NO, text=f"Retirer le modèle « {m} » ?")
                    d3.format_secondary_text("Le fichier du modèle est supprimé (tes notes de machines ne changent pas)."); r = d3.run(); d3.destroy()
                    if r == Gtk.ResponseType.YES: os.remove(chemin(m)); remplir_liste()
                for lab, tip, fn in (("✏️", "Modifier le texte du modèle", modif), ("⭐", "Modèle par défaut", defaut), ("🏷", "Renommer", renom), ("🗑️", "Retirer", retire)):
                    b = Gtk.Button(label=lab); b.set_tooltip_text(tip); b.connect("clicked", fn); ligne.pack_start(b, False, False, 0)
                lst.pack_start(ligne, False, False, 0)
            lst.show_all()
        def nouveau_vide(_b):
            n = demander("Nom du nouveau modèle")
            if n and not os.path.exists(chemin(slug(n))): open(chemin(slug(n)), "w", encoding="utf-8").write("# 🎯 {{nom}}      #{{source}}\n\nIP : {{ip}}   Date : {{date}}\n\n## Notes\n\n"); remplir_liste()
        def depuis_note(_b):
            txt = self.contenu()
            if not txt.strip(): self.etat.set_text("⚠️ la note ouverte est vide"); return
            n = demander("Nom du modèle (copie de la note ouverte)", slug(titre_de(txt, self.courant or "")) if self.courant else "")
            if n and not os.path.exists(chemin(slug(n))):
                open(chemin(slug(n)), "w", encoding="utf-8").write(txt); remplir_liste()
                self.etat.set_text(f"🧩 modèle « {slug(n)} » créé : ✏️ pour remplacer le nom de la machine par {{{{nom}}}}")
        def depart(_b):
            f = chemin("machine") if not os.path.exists(chemin("machine")) else chemin("machine-depart")
            open(f, "w", encoding="utf-8").write(MODELE_DEPART); remplir_liste()
        pied = Gtk.Box(spacing=6)
        for lab, fn in (("➕ Nouveau modèle vide", nouveau_vide), ("📋 Depuis la note ouverte", depuis_note), ("↺ Remettre celui de départ", depart)):
            b = Gtk.Button(label=lab); b.connect("clicked", fn); pied.pack_start(b, False, False, 0)
        box.pack_start(pied, False, False, 0)
        remplir_liste(); dlg.show_all(); dlg.run(); dlg.destroy()
        if etat["apres"]: etat["apres"]()
        self.texte.grab_focus()

    def ouvrir_modele(self, f):
        self.enregistrer(); self.ouvrir(f)
        self.etat.set_text(f"✏️ tu modifies le modèle « {os.path.basename(f)[:-3]} » — {{{{nom}}}} {{{{ip}}}} {{{{source}}}} {{{{date}}}} seront remplacés · enregistré tout seul")

    # ── 🔗 pages liées [[…]] ──
    def toutes_les_notes(self):
        if self.cyber: return [os.path.join(CY, sd, f) for sd in sources_cyber() for f in os.listdir(os.path.join(CY, sd)) if f.endswith((".md", ".txt")) and not f.startswith(".")]
        return [os.path.join(D, f) for f in os.listdir(D) if f.endswith((".md", ".txt")) and not f.startswith(".")]

    def dossier_nouvelle(self):
        if self.cyber:
            d = os.path.join(CY, "labo"); os.makedirs(d, exist_ok=True); return d
        return D

    def ouvrir_page(self, nom):
        """ouvre la note dont le titre est « nom », ou la crée (comme [[page]] dans Logseq)"""
        nom = nom.strip()
        if not nom: return
        self.enregistrer()
        for f in self.toutes_les_notes():
            if sans_prio(titre_de(lire(f), f)).strip().lower() == nom.lower(): self.remplir(f); self.ouvrir(f); return
        base = re.sub(r'[\\/:*?"<>|]', "-", nom)[:60] or "page"
        f = os.path.join(self.dossier_nouvelle(), base + ".md")
        if os.path.exists(f): f = os.path.join(self.dossier_nouvelle(), base + dt.datetime.now().strftime("-%H%M%S") + ".md")
        open(f, "w", encoding="utf-8").write(f"# {nom}\n\n")
        self.remplir(f); self.ouvrir(f); self.buf.place_cursor(self.buf.get_end_iter())
        self.etat.set_text(f"🆕 page « {nom} » créée")

    # ── sélection de plusieurs lignes : bloc de code · commentaire · citation · cases à cocher · encadré ──
    def menu_selection(self):
        if not self.buf.get_has_selection(): return False
        items = [("—", "SÉLECTION (Ctrl+Z pour annuler)"),
                 ("▮   Faire un bloc de code", "```", lambda: self.sel_bloc_code()),
                 ("//   Mettre en commentaire", "re-cliquer = enlever", lambda: self.sel_prefixe("// ")),
                 ("❝   Citation", "> ", lambda: self.sel_prefixe("> ")),
                 ("☐   Liste de tâches", "- [ ] ", lambda: self.sel_prefixe("- [ ] ")),
                 ("▭   Mettre en encadré…", ":::couleur", lambda: self.bloc_menu()),
                 ("📌   Épingler à l'écran", "Ctrl+Maj+P · 1 ligne = 1 épingle", lambda: self.epingler_ecran())]
        pop = self.menu(items, self.texte); self.pointer_curseur(pop); pop.popup(); return False

    def sel_bornes(self):
        a, z = self.buf.get_selection_bounds(); l1, l2 = a.get_line(), z.get_line()
        if z.starts_line() and l2 > l1: l2 -= 1                                  # la sélection finit au tout début d'une ligne : celle-ci n'est pas comprise
        return l1, l2

    def sel_bloc_code(self):
        a, z = self.buf.get_selection_bounds(); a.set_line_offset(0)
        if not z.ends_line(): z.forward_to_line_end()
        txt = self.buf.get_text(a, z, True); self.buf.begin_user_action()
        self.buf.delete(a, z); self.buf.insert(self.buf.get_iter_at_line(a.get_line()), "```\n" + txt + "\n```"); self.buf.end_user_action()

    def sel_prefixe(self, p):
        l1, l2 = self.sel_bornes(); lignes = []
        for i in range(l1, l2 + 1):
            d = self.buf.get_iter_at_line(i); f = d.copy()
            if not f.ends_line(): f.forward_to_line_end()
            lignes.append((i, self.buf.get_text(d, f, True)))
        utiles = [l for _i, l in lignes if l.strip()]
        enlever = bool(utiles) and all(l.lstrip().startswith(p.strip()) for l in utiles)
        self.buf.begin_user_action()
        for i, l in lignes:
            if not l.strip(): continue
            d = self.buf.get_iter_at_line(i); f = d.copy()
            if not f.ends_line(): f.forward_to_line_end()
            if enlever:
                n = re.sub(r"^(\s*)" + re.escape(p.strip()) + r"\s?", r"\1", l, count=1)
            else:
                n = re.sub(r"^(\s*)(?:[-*+]\s\[[ xX]\]\s?|[-*+•]\s|>\s?)", r"\1", l, count=1) if p != "// " else l       # citation / case : remplace une puce existante
                n = p + n.lstrip() if p != "// " else re.sub(r"^(\s*)", r"\1" + p, n, count=1)
            self.buf.delete(d, f); self.buf.insert(self.buf.get_iter_at_line(i), n)
        self.buf.end_user_action()

    def pointer_curseur(self, pop):
        it = self.buf.get_iter_at_mark(self.buf.get_insert()); r = self.texte.get_iter_location(it)
        x, y = self.texte.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y)
        rect = Gdk.Rectangle(); rect.x, rect.y, rect.width, rect.height = x, y, 1, r.height
        pop.set_pointing_to(rect)

    def poser_lien(self, nom):
        nom = nom.strip().replace("[", "").replace("]", "")
        if not nom: return
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); self.buf.delete(a, z)
        self.buf.insert_at_cursor(f"[[{nom}]]"); self.texte.grab_focus()

    def lien_note(self):
        pop = Gtk.Popover(relative_to=self.texte, position=Gtk.PositionType.BOTTOM); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
        en = Gtk.Entry(placeholder_text="nom de la page… (Entrée)"); en.connect("activate", lambda e: (pop.popdown(), self.poser_lien(e.get_text())))
        box.pack_start(en, False, False, 4)
        notes = sorted((f for f in self.toutes_les_notes() if f != self.courant), key=os.path.getmtime, reverse=True)[:12]
        for f in notes:
            t = sans_prio(titre_de(lire(f), f))
            b = Gtk.Button(label=t[:50]); b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, t=t: (pop.popdown(), self.poser_lien(t))); box.pack_start(b, False, False, 0)
        pop.add(box); box.show_all(); self.pointer_curseur(pop)
        GLib.timeout_add(120, lambda: (pop.popup(), en.grab_focus(), False)[-1])

    def menu_liens(self, bouton):
        pop = Gtk.Popover(relative_to=bouton); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
        txt = self.contenu(); titre = sans_prio(titre_de(txt, self.courant)).strip().lower() if self.courant else ""
        sortants = []
        for w in WIKI_RE.finditer(txt):
            n = w.group(1).strip()
            if n.lower() not in [x.lower() for x in sortants]: sortants.append(n)
        entrants = []
        for f in self.toutes_les_notes():
            if f == self.courant or not titre: continue
            t2 = lire(f)
            if any(w.group(1).strip().lower() == titre for w in WIKI_RE.finditer(t2)): entrants.append((sans_prio(titre_de(t2, f)), f))
        if not sortants and not entrants:
            box.pack_start(Gtk.Label(label="Aucun lien pour l'instant.\nTape [[nom d'une page]], puis Ctrl+clic dessus."), False, False, 4)
        if sortants:
            box.pack_start(cls(Gtk.Label(label="Cette note renvoie vers :", xalign=0), "muted"), False, False, 2)
            for n in sortants:
                b = Gtk.Button(label="→  " + n[:50]); b.get_child().set_xalign(0)
                b.connect("clicked", lambda _b, n=n: (pop.popdown(), self.ouvrir_page(n))); box.pack_start(b, False, False, 0)
        if entrants:
            box.pack_start(cls(Gtk.Label(label="Notes qui renvoient ici :", xalign=0), "muted"), False, False, 2)
            for t, f in entrants:
                b = Gtk.Button(label="←  " + t[:50]); b.get_child().set_xalign(0)
                b.connect("clicked", lambda _b, f=f: (pop.popdown(), self.enregistrer(), self.remplir(f), self.ouvrir(f))); box.pack_start(b, False, False, 0)
        pop.add(box); box.show_all(); pop.popup()

    # ── ▭ blocs encadrés ──
    def bloc_menu(self):
        pop = Gtk.Popover(relative_to=self.texte, position=Gtk.PositionType.BOTTOM); box = Gtk.Box(orientation=V, spacing=2); box.set_border_width(6)
        box.pack_start(cls(Gtk.Label(label="Couleur du bloc :", xalign=0), "muted"), False, False, 2)
        for n, ico in (("bleu", "🟦"), ("vert", "🟩"), ("jaune", "🟨"), ("rouge", "🟥"), ("violet", "🟪"), ("gris", "⬜")):
            b = Gtk.Button(label=f"{ico}  {n}"); b.get_child().set_xalign(0)
            b.connect("clicked", lambda _b, n=n: (pop.popdown(), self.poser_bloc(n))); box.pack_start(b, False, False, 0)
        pop.add(box); box.show_all(); self.pointer_curseur(pop)
        GLib.timeout_add(120, lambda: (pop.popup(), False)[-1])

    def poser_bloc(self, c):
        """encadre la sélection (lignes entières) ou ouvre un bloc vide sous la ligne du curseur : :::couleur Titre … :::"""
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); a.set_line_offset(0)
            if not z.ends_line(): z.forward_to_line_end()
            t = self.buf.get_text(a, z, True); self.buf.delete(a, z)
            self.buf.insert_at_cursor(f":::{c}\n{t}\n:::")
        else:
            it = self.buf.get_iter_at_mark(self.buf.get_insert()); f = it.copy()
            if not f.ends_line(): f.forward_to_line_end()
            d = f.copy(); d.set_line_offset(0); vide = not self.buf.get_text(d, f, True).strip()
            self.buf.place_cursor(f)
            self.buf.insert_at_cursor(("" if vide else "\n") + f":::{c} \n\n:::")
            it = self.buf.get_iter_at_mark(self.buf.get_insert()); it.backward_chars(4); self.buf.place_cursor(it)
        self.texte.grab_focus()

    # ── ✏️ Dessiner (comme Espace d de Neovim) : cadres, bulles, titre, lignes, flèches ──
    def items_dessin(self):
        """(libellé, astuce, action, info-bulle, lettre au clavier après Ctrl+D)"""
        G = os.path.expanduser("~/.config/hypr/UserScripts/Guide.py")
        return [("❓  Comment ça marche ?", "", lambda: subprocess.Popen([sys.executable, G, "dessiner"], start_new_session=True),
                 "La page Dessiner du Guide, avec des exemples", "?"),
                ("—", "✏️ DESSINER (autour de la ligne ou de la sélection)"),
                ("┌┐  Cadre simple", "", lambda: self.dessiner(lambda l: dessin_cadre(l, "simple")), "Trait fin à angles droits : le plus discret", "s"),
                ("╭╮  Cadre arrondi", "", lambda: self.dessiner(lambda l: dessin_cadre(l, "arrondi")), "Coins arrondis, comme tes fenêtres", "a"),
                ("╔╗  Cadre double", "", lambda: self.dessiner(lambda l: dessin_cadre(l, "double")), "Double trait : pour ce qui compte vraiment", "d"),
                ("┏┓  Cadre gras", "", lambda: self.dessiner(lambda l: dessin_cadre(l, "gras")), "Trait épais, se voit de loin", "g"),
                ("💬  Bulle de parole", "", lambda: self.dessiner(lambda l: dessin_bulle(l, True)), "Bulle avec une pointe ╰─▸ : une phrase, une citation", "p"),
                ("💭  Bulle de pensée", "", lambda: self.dessiner(lambda l: dessin_bulle(l, False)), "Bulle avec des ronds ○ : une idée, une hypothèse", "b"),
                ("╔T  Titre encadré", "", lambda: self.dessiner(dessin_titre), "Le texte en MAJUSCULES dans un grand cadre double", "t"),
                ("──  Ligne simple", "", lambda: self.ligne_dessin("─"), "Ligne de séparation sous la ligne du curseur", "l"),
                ("══  Ligne double", "", lambda: self.ligne_dessin("═"), "Séparation plus marquée", "="),
                ("┄┄  Ligne pointillée", "", lambda: self.ligne_dessin("┄"), "Séparation légère", "."),
                ("→   Flèche…", "", lambda: self.fleche_menu(self.texte), "→ ← ↔ ⇒ ⟶ ⟵ ⟷ ↑ ↓ insérée au curseur, n'écrase jamais le texte", "f"),
                ("⚙   Flèches auto on/off", "-> devient →", lambda: self.basculer_fleches_auto(),
                 "Pendant que tu tapes : -> → · => ⇒ · <- ← · <-> ↔  (Ctrl+Z juste après = garder le texte)", "o")]

    def lignes_visees(self):
        """lignes entières de la sélection, sinon la ligne du curseur → (1re, dernière, textes)"""
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds(); l1 = a.get_line(); l2 = z.get_line()
            if l2 > l1 and z.starts_line(): l2 -= 1           # sélection qui finit au tout début d'une ligne : celle-ci n'en fait pas partie
        else: l1 = l2 = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()
        d = self.buf.get_iter_at_line(l1); f = self.buf.get_iter_at_line(l2)
        if not f.ends_line(): f.forward_to_line_end()
        return d, f, self.buf.get_text(d, f, True).split("\n")

    def dessiner(self, forme):
        d, f, lignes = self.lignes_visees()
        b = self.buf; b.begin_user_action(); b.delete(d, f); b.insert(d, "\n".join(forme(lignes))); b.end_user_action()
        self.texte.grab_focus()

    def ligne_dessin(self, car):
        _d, f, _l = self.lignes_visees()
        self.buf.place_cursor(f); self.buf.insert_at_cursor("\n" + dessin_ligne(car)); self.texte.grab_focus()

    def ouvrir_dessin(self):
        self.pointer_curseur(self.dessin); self.dessin.popup()

    def fleche_menu(self, bouton):
        pop = Gtk.Popover(relative_to=bouton); box = Gtk.Box(spacing=4); box.set_border_width(6)
        for c in ("→", "←", "↔", "⇒", "⟶", "⟵", "⟷", "↑", "↓"):
            b = Gtk.Button(label=c)
            b.connect("clicked", lambda _b, c=c: (pop.popdown(), self.inserer_fleche(c)))
            box.pack_start(b, False, False, 0)
        pop.add(box); box.show_all(); self.pointer_curseur(pop)
        GLib.timeout_add(120, lambda: (pop.popup(), False)[-1])

    def inserer_fleche(self, c):
        self.buf.insert_at_cursor(c); self.texte.grab_focus()

    FLECHES_OFF = os.path.join(D, ".fleches-auto-off")         # fichier présent = flèches auto désactivées

    def basculer_fleches_auto(self):
        if os.path.exists(self.FLECHES_OFF): os.remove(self.FLECHES_OFF); self.etat.set_text("⚙ Flèches auto activées : -> devient →")
        else: open(self.FLECHES_OFF, "w").close(); self.etat.set_text("⚙ Flèches auto désactivées : -> reste -> ")

    def fleche_tapee(self, e):
        """-> → · => ⇒ · <- ← · <-> ↔ pendant qu'on tape (sauf dans du `code` ou si désactivé)"""
        if e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK) or self.buf.get_has_selection(): return False
        car = chr(Gdk.keyval_to_unicode(e.keyval) or 0)
        if car not in "->" or os.path.exists(self.FLECHES_OFF): return False
        it = self.buf.get_iter_at_mark(self.buf.get_insert()); d = it.copy(); d.set_line_offset(0)
        r = fleche_auto(self.buf.get_text(d, it, True), car)
        if not r: return False
        n, fl = r; a = it.copy(); a.backward_chars(n); avant = self.buf.get_text(a, it, True)
        self.buf.begin_user_action(); self.buf.delete(a, it); self.buf.insert_at_cursor(fl); self.buf.end_user_action()
        self._fleche = (self.buf.get_iter_at_mark(self.buf.get_insert()).get_offset(), fl, avant + car)
        return True

    def garder_fleche(self, f):
        """Ctrl+Z juste après une flèche auto : on remet le texte tapé (« -> ») au lieu de la flèche"""
        it = self.buf.get_iter_at_mark(self.buf.get_insert())
        if it.get_offset() != f[0]: return False
        a = it.copy(); a.backward_chars(len(f[1]))
        if self.buf.get_text(a, it, True) != f[1]: return False
        self.buf.begin_user_action(); self.buf.delete(a, it); self.buf.insert_at_cursor(f[2]); self.buf.end_user_action()
        return True

    def couleur(self, n):
        """🎨 met le mot du curseur (ou la sélection) en rouge / vert / jaune / bleu : {rouge: mot}"""
        if self.buf.get_has_selection():
            a, z = self.buf.get_selection_bounds()
        else:
            it = self.buf.get_iter_at_mark(self.buf.get_insert()); a = it.copy(); z = it.copy()
            if not a.starts_word(): a.backward_word_start()
            if not z.ends_word(): z.forward_word_end()
            if a.compare(z) >= 0:
                self.buf.insert_at_cursor("{%s: }" % n)
                c = self.buf.get_iter_at_mark(self.buf.get_insert()); c.backward_char(); self.buf.place_cursor(c); return
        t = COULEUR_RE.sub(r"\2", self.buf.get_text(a, z, True))
        self.buf.delete(a, z); self.buf.insert_at_cursor("{%s: %s}" % (n, t))

    def touches(self, _w, e):
        ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        if self.prop.get_visible() and (e.keyval in (Gdk.KEY_Escape, Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab, Gdk.KEY_Down, Gdk.KEY_Up) or (self.prop_nav and e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter))):
            return self.touche_texte(self.texte, e)        # la proposition de tag passe avant
        if e.keyval == Gdk.KEY_Escape and time.monotonic() - getattr(self, "_menu_ferme", 0) < 0.4: return True   # l'Échap vient d'un menu : on ne ferme pas la fenêtre
        if e.keyval == Gdk.KEY_Escape:
            if MODE == "rapide": Gtk.main_quit(); return True
            self.quitter(); return True
        if ctrl and e.keyval in (Gdk.KEY_n, Gdk.KEY_N): self.nouvelle(); return True
        if ctrl and e.keyval in (Gdk.KEY_f, Gdk.KEY_F): self.cherche.grab_focus(); return True
        if ctrl and e.state & Gdk.ModifierType.SHIFT_MASK and e.keyval in (Gdk.KEY_p, Gdk.KEY_P): self.epingler_ecran(); return True   # 📌 à l'écran
        if ctrl and e.keyval in (Gdk.KEY_p, Gdk.KEY_P): self.epingler(); return True
        if ctrl and e.keyval in (Gdk.KEY_s, Gdk.KEY_S): self.enregistrer(); return True
        return False

    def quitter(self, *_):
        try: self.enregistrer()
        except Exception: pass
        try:
            if MODE in ("", "boite", "cyber", "machine", "modeles", "salle") and self.courant and os.path.exists(self.courant) and os.path.dirname(self.courant) != MODELES:
                open(REPRISE, "w").write(f"{self.courant}\t{int(time.time())}")
        except Exception: pass
        Gtk.main_quit()

if MODE == "menu": os.execv(sys.executable, [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "NotesPoste.py")])   # Super+O : la fenêtre (18/11)
else: Notes(); Gtk.main()
