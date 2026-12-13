#!/usr/bin/env python3
"""🗂️ Espaces spéciaux (« tiroirs » Hyprland) : la fenêtre de Super+Shift+Z — style « commode » (maquette validée le 12/12 :
   https://claude.ai/artifact/AzyWtcUjeZqNxWPLQtiCb7). Clavier : ↑ ↓ ou 1…9 (AZERTY & é " … sans Maj) = choisir un tiroir
   · Entrée = l'ouvrir / le fermer · Maj+Entrée = y ranger la fenêtre où tu étais · Suppr (2 fois) = retirer · Ctrl+N = nouveau · Échap = fermer.
   Une tuile par espace (avec les vraies fenêtres qu'il contient) · clic = l'ouvrir / le fermer · 📤 = y envoyer la fenêtre où tu étais
   avant d'ouvrir celle-ci · ✕ = retirer l'espace (ses fenêtres reviennent sur ton bureau : rien n'est perdu) · ➕ ajouter un espace.
   Liste : UserScripts/especes.txt (un nom par ligne, la même qu'avant) · « Especes.sh ouvrir NOM » marche toujours. Re-lancer = fermer."""
import os, sys, json, re, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import deroulant
if not deroulant.basculer("espaces-poste"): sys.exit(0)


def hc(*a):
    try: return json.loads(subprocess.run(["hyprctl", "-j", *a], capture_output=True, text=True, timeout=3).stdout)
    except Exception: return {} if a and a[0] in ("activewindow", "activeworkspace") else []


AVANT = hc("activewindow")                     # la fenêtre où tu étais, retenue AVANT que celle-ci s'ouvre
from gi.repository import GLib
GLib.set_prgname("espaces-sica")
from HudFenetre import Hud, Gtk, Pango, V

LISTE = os.path.join(HERE, "especes.txt"); LOG = os.path.expanduser("~/.cache/especes.log")


def noms():
    try: L = [l.strip() for l in open(LISTE) if re.fullmatch(r"[a-z0-9_-]+", l.strip())]
    except OSError: L = []
    return list(dict.fromkeys(L)) or ["notes"]


AZERTY = ("ampersand", "eacute", "quotedbl", "apostrophe", "parenleft", "minus", "egrave", "underscore", "ccedilla")


def disp(expr):
    with open(LOG, "a") as f: f.write(f"{time.strftime('%T')} fenêtre : {expr}\n")
    subprocess.run(["hyprctl", "dispatch", expr], capture_output=True)


class Poste(Hud):
    def __init__(self):
        super().__init__("Espaces spéciaux", "ESPACES", "引出", aide="especes", taille=(980, 620))
        for w in (self.geant, self.kanji): w.set_no_show_all(True); w.hide()
        self.defile.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER); self.centre.set_margin_end(0); self.centre.set_border_width(0); self.centre.set_spacing(0)
        A = self.ACC; self.sel = 0; self.suppr = None
        from gi.repository import Gdk
        p = Gtk.CssProvider(); p.load_from_data(f"""
.co-com {{ border-right: 1px solid alpha(#ffffff,0.06); padding: 20px 22px 20px 20px; }}
.co-ti {{ border-radius: 12px; min-height: 52px; padding: 0 16px; background-image: linear-gradient(#141a28, #0d111b);
  border: 1px solid alpha(#ffffff,0.08); margin-right: 26px; transition: all 200ms ease; }}
.co-ti.on {{ margin-left: 22px; margin-right: 4px; border-color: {A}; box-shadow: -10px 8px 22px alpha(#000000,0.6), 0 0 16px alpha({A},0.25); }}
.co-ti.nv {{ border-style: dashed; background-image: none; }}
label.co-k {{ font-family: "JetBrainsMono Nerd Font"; color: #6f7896; font-size: 12px; }}
label.co-n {{ color: #ffffff; font-weight: bold; font-size: 14px; }} label.co-c {{ color: #6f7896; font-size: 12px; }}
.co-po {{ min-width: 46px; min-height: 8px; border-radius: 999px; background-color: alpha(#ffffff,0.12); }}
.co-po.ouvert {{ background-color: #5cff9d; box-shadow: 0 0 10px #5cff9d; }} .co-ti.on .co-po {{ background-color: {A}; }} .co-ti.on .co-po.ouvert {{ background-color: #5cff9d; }}
.co-det {{ padding: 22px; }}
label.co-h {{ color: #ffffff; font-size: 22px; font-weight: bold; }} label.co-s {{ color: #6f7896; font-family: "JetBrainsMono Nerd Font"; font-size: 12px; }}
.co-fen {{ border: 1px solid alpha(#ffffff,0.1); border-radius: 10px; padding: 10px; background-color: alpha(#ffffff,0.03); }}
label.co-fb {{ color: #ffffff; font-size: 12.5px; font-weight: bold; }} label.co-ft {{ color: #6f7896; font-size: 11px; }}
.co-vide {{ border: 1px dashed alpha(#ffffff,0.14); border-radius: 10px; padding: 18px; }}
label.co-kbd {{ font-family: "JetBrainsMono Nerd Font"; font-size: 12px; color: #5cff9d; border: 1px solid alpha(#ffffff,0.2); border-radius: 6px; padding: 2px 9px; }}
label.co-kbd.alerte {{ color: #ffc857; border-color: #ffc857; }}
entry.co-champ {{ background-color: alpha(#000000,0.3); border: 1px solid {A}; border-radius: 10px; color: #ffffff; padding: 6px 10px; }}
.co-pied {{ font-family: "JetBrainsMono Nerd Font"; font-size: 11px; color: #6f7896; border-top: 1px solid alpha(#ffffff,0.06); padding: 6px 14px; }}
""".encode()); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        t = (AVANT or {}).get("title") or ""; cl = (AVANT or {}).get("class") or ""
        self.avant = (AVANT or {}).get("address") if (t or cl) and cl != "espaces-sica" else None
        self.avant_nom = f"{cl} · {t[:40]}" if self.avant else ""
        co = Gtk.Box(homogeneous=False); self.centre.pack_start(co, True, True, 0)
        g = Gtk.ScrolledWindow(); g.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); g.set_size_request(420, -1)
        self.com = self.cls(Gtk.Box(orientation=V, spacing=8), "co-com"); g.add(self.com); co.pack_start(g, False, False, 0)
        self.det = self.cls(Gtk.Box(orientation=V, spacing=10), "co-det"); co.pack_start(self.det, True, True, 0)
        self.nouveau = self.cls(Gtk.Entry(), "co-champ"); self.nouveau.set_placeholder_text("nom du tiroir (lettres, chiffres, - _) puis Entrée")
        self.nouveau.connect("activate", lambda *_: self.ajouter()); self.nouveau.set_no_show_all(True)
        self.centre.pack_start(self.lbl("↑ ↓ ou 1…9 = choisir · Entrée = ouvrir / fermer · Maj+Entrée = y ranger ta fenêtre · Suppr ×2 = retirer (ses fenêtres reviennent) · Ctrl+N = nouveau · Échap = fermer",
                                        "co-pied", wrap=True), False, False, 0)
        self.connect("key-press-event", self.touche)
        self.remplir(); self.show_all()

    def etat(self):
        clients = hc("clients"); mons = hc("monitors")
        ouverts = {m.get("specialWorkspace", {}).get("name", "") for m in mons}
        par = {}
        for c in clients:
            w = c.get("workspace", {}).get("name", "")
            if w.startswith("special:"): par.setdefault(w[8:], []).append(c)
        return par, {o[8:] for o in ouverts if o.startswith("special:")}

    def remplir(self, msg=None):
        for x in self.com.get_children():
            if x is not self.nouveau: x.destroy()
        if self.nouveau.get_parent(): self.com.remove(self.nouveau)
        par, ouverts = self.etat(); L = noms(); self.autres = [n for n in par if n not in L]
        self.T = L + self.autres; self.par, self.ouverts = par, ouverts
        self.sel = max(0, min(self.sel, len(self.T) - 1)); self.tiroirs = []
        for i, n in enumerate(self.T):
            fen = par.get(n, []); ouvert = n in ouverts
            b = self.cls(Gtk.EventBox(), "co-ti"); b.set_size_request(-1, 54); bx = Gtk.Box(spacing=14); bx.set_margin_start(16); bx.set_margin_end(16); bx.set_valign(Gtk.Align.CENTER); b.add(bx)
            bx.pack_start(self.lbl(str(i + 1) if i < 9 else " ", "co-k"), False, False, 0)
            bx.pack_start(self.lbl(n, "co-n"), False, False, 0)
            bx.pack_start(self.lbl(f"{len(fen)} fenêtre{'s' if len(fen) > 1 else ''}" if fen else "vide", "co-c"), False, False, 0)
            po = self.cls(Gtk.Box(), "co-po", *(("ouvert",) if ouvert else ())); po.set_valign(Gtk.Align.CENTER); bx.pack_end(po, False, False, 0)
            b.connect("button-press-event", lambda _w, _e, i=i: self.choisir(i))
            self.com.pack_start(b, False, False, 0); self.tiroirs.append(b)
        nv = self.cls(Gtk.EventBox(), "co-ti", "nv"); nv.set_size_request(-1, 44); nv.set_margin_end(24); l = self.lbl("＋ nouveau tiroir   Ctrl+N", "co-c"); l.set_xalign(0.5); nv.add(l)
        nv.connect("button-press-event", lambda *_: self.nouveau_tiroir()); self.com.pack_start(nv, False, False, 0)
        self.com.pack_start(self.nouveau, False, False, 0)
        self.com.show_all()
        nf = sum(len(v) for v in par.values())
        self.statut.set_text(msg or f"STATUS: {len(L)} tiroirs · {nf} fenêtre{'s' if nf > 1 else ''} rangée{'s' if nf > 1 else ''} · ouvert : {', '.join(sorted(ouverts)) or 'aucun'}")
        self.choisir(self.sel)

    def choisir(self, i):
        if not self.T: return
        self.sel = max(0, min(i, len(self.T) - 1)); self.suppr = None
        for j, b in enumerate(self.tiroirs):   # le tiroir choisi « glisse » vers toi
            on = j == self.sel; (b.get_style_context().add_class if on else b.get_style_context().remove_class)("on")
            b.set_margin_start(24 if on else 0); b.set_margin_end(0 if on else 24)
        self.detail()

    def detail(self):
        for c in self.det.get_children(): c.destroy()
        n = self.T[self.sel]; fen = self.par.get(n, []); ouvert = n in self.ouverts
        self.det.pack_start(self.lbl(f"🗂️ {n}", "co-h"), False, False, 0)
        self.det.pack_start(self.lbl(("● ouvert à l'écran" if ouvert else "○ fermé") + (f" · touche {self.sel + 1}" if self.sel < 9 else "")
                                     + (" · pas dans ta liste" if n in self.autres else ""), "co-s"), False, False, 0)
        if fen:
            fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_min_children_per_line(2); fb.set_max_children_per_line(3)
            fb.set_column_spacing(10); fb.set_row_spacing(10); fb.set_homogeneous(True)
            for f in fen[:9]:
                c = self.cls(Gtk.Box(orientation=V, spacing=2), "co-fen")
                c.pack_start(self.lbl(f.get("class", "?"), "co-fb"), False, False, 0)
                t = self.lbl(f.get("title", ""), "co-ft"); t.set_ellipsize(Pango.EllipsizeMode.END); c.pack_start(t, False, False, 0); fb.add(c)
            self.det.pack_start(fb, False, False, 0)
            if len(fen) > 9: self.det.pack_start(self.lbl(f"… et {len(fen) - 9} autre(s)", "co-s"), False, False, 0)
        else:
            v = self.cls(Gtk.Box(), "co-vide"); l = self.lbl("Tiroir vide · Maj+Entrée pour y ranger ta fenêtre", "co-c"); l.set_xalign(0.5); v.pack_start(l, True, True, 0)
            self.det.pack_start(v, False, False, 0)
        kb = Gtk.Box(orientation=V, spacing=6); kb.add = lambda w: (w.set_halign(Gtk.Align.START), kb.pack_start(w, False, False, 0))
        kb.add(self.lbl("Entrée = " + ("fermer" if ouvert else "ouvrir"), "co-kbd"))
        kb.add(self.lbl(f"Maj+Entrée = ranger « {self.avant_nom[:28]} » ici" if self.avant else "Maj+Entrée : aucune fenêtre retenue", "co-kbd"))
        if n not in self.autres: kb.add(self.lbl("Suppr encore = confirmer" if self.suppr == n else "Suppr = retirer", "co-kbd", *(("alerte",) if self.suppr == n else ())))
        self.det.pack_start(kb, False, False, 8); self.det.show_all()

    def nouveau_tiroir(self):
        self.nouveau.show(); self.nouveau.grab_focus()

    def touche(self, _w, e):
        from gi.repository import Gdk
        k = e.keyval; maj = e.state & Gdk.ModifierType.SHIFT_MASK; ctrl = e.state & Gdk.ModifierType.CONTROL_MASK
        if k == Gdk.KEY_Escape:
            if self.nouveau.get_visible(): self.nouveau.set_text(""); self.nouveau.hide(); return True
            self.close(); return True
        if self.nouveau.has_focus(): return False
        if ctrl and k in (Gdk.KEY_n, Gdk.KEY_N) or k in (Gdk.KEY_plus, Gdk.KEY_KP_Add): self.nouveau_tiroir(); return True
        if k == Gdk.KEY_Down: self.choisir(self.sel + 1); return True
        if k == Gdk.KEY_Up: self.choisir(self.sel - 1); return True
        nom = Gdk.keyval_name(k) or ""
        n = AZERTY.index(nom) if nom in AZERTY else (int(nom) - 1 if len(nom) == 1 and nom in "123456789" else None)
        if n is not None and not ctrl: self.choisir(n); return True
        if not self.T: return False
        cur = self.T[self.sel]
        if k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if maj:
                if self.avant: self.envoyer(cur)
            else: self.basculer(cur)
            return True
        if k == Gdk.KEY_Delete and cur not in self.autres:
            if self.suppr == cur: self.suppr = None; self.retirer(cur)
            else: self.suppr = cur; self.detail()
            return True
        return False

    # ── actions (mêmes commandes que Especes.sh) ──
    def basculer(self, n):
        disp(f'hl.dsp.workspace.toggle_special("{n}")'); self.close()        # l'espace s'affiche : cette fenêtre se retire

    def envoyer(self, n):
        disp(f'hl.dsp.window.move({{ workspace = "special:{n}", follow = false, window = "address:{self.avant}" }})')
        subprocess.Popen(["notify-send", "-a", "Espaces", f"📤 Fenêtre rangée dans « {n} »", "Ouvre-le avec Super+Shift+Z"])
        self.avant = None; self.avant_nom = ""
        GLib.timeout_add(400, lambda: (self.remplir(), False)[1])

    def ajouter(self):
        n = re.sub(r"[^a-z0-9_-]", "", self.nouveau.get_text().lower().replace(" ", "-"))
        if not n: self.statut.set_text("STATUS: ⚠️ nom vide ou invalide (lettres, chiffres, - ou _)"); return
        if n in noms(): self.statut.set_text(f"STATUS: « {n} » existe déjà"); return
        if len(noms()) >= 97: self.statut.set_text("STATUS: ⚠️ 97 espaces maximum (limite de Hyprland)"); return
        with open(LISTE, "a") as f: f.write(n + "\n")
        self.nouveau.set_text(""); self.nouveau.hide(); self.sel = len(noms()) - 1; self.remplir(f"STATUS: ➕ tiroir « {n} » ajouté · Maj+Entrée pour y ranger une fenêtre")

    def retirer(self, n):
        par, ouverts = self.etat(); fen = par.get(n, [])
        ws = (hc("activeworkspace") or {}).get("id", 1)
        for f in fen: disp(f'hl.dsp.window.move({{ workspace = {ws}, follow = false, window = "address:{f.get("address")}" }})')
        if fen: time.sleep(0.4)
        par, ouverts = self.etat()
        if par.get(n): self.remplir(f"STATUS: ⚠️ « {n} » garde {len(par[n])} fenêtre(s) : ouvre-le, déplace-les à la main, puis réessaie"); return
        if n in ouverts: disp(f'hl.dsp.workspace.toggle_special("{n}")')
        L = [x for x in noms() if x != n]; open(LISTE, "w").write("\n".join(L) + "\n")
        self.remplir(f"STATUS: ➖ « {n} » retiré" + (f" · {len(fen)} fenêtre(s) ramenée(s) sur ton bureau" if fen else ""))


if __name__ == "__main__":
    Poste(); Gtk.main()
