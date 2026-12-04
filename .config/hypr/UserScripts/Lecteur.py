#!/usr/bin/env python3
"""🎼 Lecteur : la grande fenêtre musique (disque qui tourne · file d'attente · playlists · humeur IA)
   Ouvre-la : bouton 📋 de la fenêtre « En lecture » (clic sur la Cava) · Super+Z → 🎧 Lecteur · Lecteur.py  (re-lancer = fermer)
   File d'attente : clic double ou Entrée = jouer ce titre · Suppr = le retirer · playlists dans ~/.local/share/sica-playlists/"""
import os, sys, signal, subprocess, hashlib, urllib.parse, time, math, re, threading, bisect
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango
try:
    gi.require_version('GtkLayerShell', '0.1'); from gi.repository import GtkLayerShell; LS = True
except Exception:
    LS = False
HOME = os.path.expanduser('~'); U = HOME + '/.config/hypr/UserScripts'
sys.path.insert(0, U)
import MpvIpc as M
try: import Paroles as PA
except Exception: PA = None
PID = '/tmp/lecteur-%d.pid' % os.getuid()
if os.path.exists(PID):
    try:
        os.kill(int(open(PID).read().strip()), signal.SIGTERM); sys.exit(0)
    except (ProcessLookupError, ValueError, PermissionError):
        pass
open(PID, 'w').write(str(os.getpid()))
CACHE = HOME + '/.cache/album-covers'; INDEX = CACHE + '/index.txt'
MAP = CACHE + '/pochettes.txt'
LISTES = HOME + '/.local/share/sica-playlists'; os.makedirs(LISTES, exist_ok=True)
THEME = (__import__("subprocess").run(["bash", __import__("os").path.expanduser("~/.config/hypr/UserScripts/RofiMenus.sh")], capture_output=True, text=True).stdout.strip() or HOME + '/.config/hypr/rofi/themes/Cava-Verre-opaque.rasi')
CONF = U + '/bureau.conf'; CAVA_CONF = HOME + '/.config/cava/config'
P = ['playerctl', '-p', 'mpv,%any']
I = dict(prev='󰒮', next='󰒭', play='󰐊', pause='󰏤', shuf='󰒟', rep='󰑖', rep1='󰑘', vol='󰕾', close='󰅖')
V = Gtk.Orientation.VERTICAL
def pc(*a):
    try: return subprocess.run(P + list(a), capture_output=True, text=True, timeout=1).stdout.strip()
    except Exception: return ''
def run(*a): subprocess.Popen(P + list(a), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def spawn(cmd, **kw): subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
def fmt(s): s = int(s); return '%d:%02d' % (s // 60, s % 60)
def slug(n): return re.sub(r'[^\w-]+', '-', n.strip().lower()).strip('-') or 'playlist'
def cava_rgb():
    try: txt = open(CAVA_CONF).read()
    except Exception: return (0.78, 0.47, 0.87)
    for key in ('foreground', 'gradient_color_1'):
        m = re.search(r"^\s*%s\s*=\s*['\"]?#([0-9a-fA-F]{6})" % key, txt, re.M)
        if m: h = m.group(1); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    return (0.78, 0.47, 0.87)
def conf_get(k, d=''):
    try:
        for l in open(CONF, encoding='utf-8'):
            if l.startswith(k + '='): return l.strip().split('=', 1)[1]
    except Exception: pass
    return d
def conf_set(k, v):
    try: L = open(CONF, encoding='utf-8').read().splitlines()
    except Exception: L = []
    L = [l for l in L if not l.startswith(k + '=')] + ['%s=%s' % (k, v)]
    open(CONF, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
def platine_en_marche():
    try: os.kill(int(open('/tmp/platine-%d.pid' % os.getuid()).read().strip()), 0); return True
    except Exception: return False

CSS = b"""
window { background-color: transparent; }
#card { background-color: rgba(18,18,22,0.78); border-radius: 20px; border: 1px solid rgba(255,255,255,0.12); padding: 18px 20px; }
label { color: #e8e8e8; font-family: "JetBrainsMono Nerd Font"; }
#title { font-size: 16px; font-weight: bold; }
#sub, #time, .muted { color: #a0a0a0; font-size: 12px; }
button { background: transparent; background-image: none; border: none; box-shadow: none; color: #d6d6d6; padding: 4px 8px; border-radius: 10px; font-size: 18px; }
button label { color: inherit; }
button:hover { background-color: rgba(255,255,255,0.10); }
button.petit { font-size: 13px; border: 1px solid rgba(255,255,255,0.14); }
button.tab { font-size: 13px; border: 1px solid rgba(255,255,255,0.14); }
button.tab-on { background-color: rgba(255,255,255,0.14); }
#play { font-size: 22px; border: 1px solid rgba(255,255,255,0.22); border-radius: 24px; min-width: 44px; min-height: 44px; padding: 0; }
.on { color: #8fd0ff; }
scale trough { background-color: rgba(255,255,255,0.14); min-height: 4px; border-radius: 4px; border: none; }
scale highlight { background-color: #e8e8e8; border-radius: 4px; border: none; }
scale slider { background-color: #ffffff; background-image: none; min-width: 12px; min-height: 12px; border-radius: 6px; border: none; box-shadow: none; }
list, row { background-color: transparent; }
row { border-radius: 8px; padding: 4px 8px; margin: 1px 0; }
row:hover { background-color: rgba(255,255,255,0.06); }
row:selected { background-color: rgba(255,255,255,0.14); }
row.cur { background-color: rgba(143,208,255,0.18); }
popover, popover.background { background-color: rgba(30,27,45,0.97); border: 1px solid rgba(255,255,255,0.2); border-radius: 10px; }
popover button { font-size: 13px; border: none; padding: 4px 10px; }
label.ly-ligne { color: #6f6a8c; font-size: 16px; }
label.ly-ref { color: #8e86b4; }
label.ly-near { color: #b9b3d6; font-size: 18px; }
label.ly-now { color: #ffffff; font-size: 23px; font-weight: bold; }
flowboxchild { border-radius: 10px; padding: 4px; }
flowboxchild:hover { background-color: rgba(255,255,255,0.06); }
scrolledwindow, viewport { background: transparent; }
entry { background-color: rgba(255,255,255,0.08); color: #e8e8e8; border: 1px solid rgba(255,255,255,0.25); border-radius: 8px; padding: 4px 8px; font-size: 13px; }
"""


EXT_AUDIO = ('.mp3', '.flac', '.ogg', '.opus', '.m4a', '.wav', '.webm', '.aac', '.wma', '.mka', '.alac', '.aif', '.aiff')

def index_perime(musique):
    """vrai si l'index des sons manque ou si un dossier de la musique a changé depuis"""
    try: t = os.path.getmtime(INDEX)
    except OSError: return True
    for r, ds, _fs in os.walk(musique, followlinks=True):
        try:
            if os.path.getmtime(r) > t: return True
        except OSError: pass
    return False

def reindexer(musique):
    """🔄 relit le dossier musique et refait l'index (nouveaux sons / albums) ; renvoie le nombre de sons"""
    fs = []
    for r, ds, nf in os.walk(musique, followlinks=True):
        fs += [os.path.join(r, n) for n in nf if n.lower().endswith(EXT_AUDIO)]
    fs.sort(key=str.lower)
    os.makedirs(CACHE, exist_ok=True)
    open(INDEX + '.t', 'w', encoding='utf-8').write('\n'.join(fs) + ('\n' if fs else ''))
    os.replace(INDEX + '.t', INDEX)
    try: os.remove(MAP)
    except OSError: pass
    return len(fs)

def dossier_musique():
    try: m = subprocess.run(['xdg-user-dir', 'MUSIC'], capture_output=True, text=True).stdout.strip()
    except Exception: m = ''
    return m if m and os.path.isdir(m) else HOME + '/Music'

class Lecteur(Gtk.Window):
    def __init__(self):
        super().__init__(title='Lecteur'); self.done = False
        v = self.get_screen().get_rgba_visual()
        if v: self.set_visual(v)
        self.set_app_paintable(True)
        if LS:      # collé au bureau comme avant (Sica préfère au mode « vraie fenêtre », 19/11)
            GtkLayerShell.init_for_window(self); GtkLayerShell.set_namespace(self, 'lecteur')
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
            try: GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
            except Exception:
                try: GtkLayerShell.set_keyboard_interactivity(self, True)
                except Exception: pass
        else:
            self.set_decorated(False); self.set_position(Gtk.WindowPosition.CENTER)
        prov = Gtk.CssProvider(); prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), prov, 800)
        self.cprov = Gtk.CssProvider(); Gtk.StyleContext.add_provider_for_screen(self.get_screen(), self.cprov, 801)
        self.fprov = Gtk.CssProvider(); Gtk.StyleContext.add_provider_for_screen(self.get_screen(), self.fprov, 802)   # pochette en fond (19/11)
        self.connect('key-press-event', self.touche); self.connect('destroy', self.quit)
        self.cm = None; self.rgb = (0.78, 0.47, 0.87)
        card = Gtk.Box(spacing=22); card.set_name('card'); card.set_size_request(900, 480); self.add(card)
        # ── gauche : disque + commandes ──
        g = Gtk.Box(orientation=V, spacing=6); g.set_size_request(250, -1); card.pack_start(g, False, False, 0)
        self.disque = Gtk.DrawingArea(); self.disque.set_size_request(250, 250); self.disque.connect('draw', self.dessine)
        self.angle = 0.0; self.pix = None; self.cover_path = 0; self.joue = False
        g.pack_start(self.disque, False, False, 0)
        self.titre = Gtk.Label(xalign=0.5); self.titre.set_name('title'); self.titre.set_ellipsize(3); self.titre.set_max_width_chars(26)
        self.sous = Gtk.Label(xalign=0.5); self.sous.set_name('sub'); self.sous.set_ellipsize(3); self.sous.set_max_width_chars(32)
        g.pack_start(self.titre, False, False, 0); g.pack_start(self.sous, False, False, 0)
        self.prog = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1); self.prog.set_draw_value(False); self.seek = None; self.L = 0
        self.prog.connect('change-value', lambda r, s, v: (setattr(self, 'seek', v), False)[-1])
        self.prog.connect('button-release-event', self.fin_seek); g.pack_start(self.prog, False, False, 4)
        tt = Gtk.Box(); self.t0 = Gtk.Label(xalign=0); self.t1 = Gtk.Label(xalign=1)
        for l in (self.t0, self.t1): l.set_name('time')
        tt.pack_start(self.t0, True, True, 0); tt.pack_end(self.t1, True, True, 0); g.pack_start(tt, False, False, 0)
        ctl = Gtk.Box(spacing=8); ctl.set_halign(Gtk.Align.CENTER)
        self.bshuf = self.btn(I['shuf'], lambda *_: run('shuffle', 'toggle'), tip='Lecture aléatoire')
        self.bplay = self.btn(I['play'], lambda *_: run('play-pause'), 'play', 'Lecture / pause')
        self.brep = self.btn(I['rep'], self.cycle_loop, tip='Répéter : rien → la liste → le titre')
        self.bjaime = self.btn('🤍', self.jaime, tip="J'aime")
        for b in (self.bshuf, self.btn(I['prev'], lambda *_: run('previous')), self.bplay, self.btn(I['next'], lambda *_: run('next')), self.brep, self.bjaime): ctl.pack_start(b, False, False, 0)
        g.pack_start(ctl, False, False, 4)
        vb = Gtk.Box(spacing=8); vb.pack_start(Gtk.Label(label=I['vol']), False, False, 0)
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01); self.vol.set_draw_value(False); self.vol_t = 0
        self.vol.connect('change-value', lambda r, s, v: (setattr(self, 'vol_t', time.time()), run('volume', '%.2f' % max(0, min(1, v))), False)[-1])
        vb.pack_start(self.vol, True, True, 0); g.pack_start(vb, False, False, 0)
        # ── droite : onglets ──
        d = Gtk.Box(orientation=V, spacing=8); card.pack_start(d, True, True, 0)
        tabs = Gtk.Box(spacing=6); self.tabs = {}
        for cle, lab in (('file', '📋  File d\'attente'), ('albums', '♪  Albums')):
            b = self.btn(lab, lambda _b, c=cle: self.onglet(c), cls='tab'); self.tabs[cle] = b; tabs.pack_start(b, False, False, 0)
        bp = self.btn('🎤', lambda _b: self.onglet('file' if self.pile.get_visible_child_name() == 'paroles' else 'paroles'), tip='Paroles du titre (afficher / revenir)')
        bp.set_no_show_all(True); self.tabs['paroles'] = bp
        self.bplat = self.btn('💿', self.platine, cls='petit', tip='Platine sur le bureau (celle choisie dans Super+Z → Platine) : afficher / cacher')
        b_ia = Gtk.MenuButton(label='🎧  IA ▾'); b_ia.get_style_context().add_class('petit'); b_ia.set_relief(Gtk.ReliefStyle.NONE)
        pop = Gtk.Popover(); pb = Gtk.Box(orientation=V, spacing=2); pb.set_border_width(6); pop.add(pb); b_ia.set_popover(pop)
        for lab, arg, tip in (('🎧  Playlist d\'humeur…', 'humeur', "L'IA locale choisit des artistes dans TA musique selon ton humeur (calme, coder, fête…) ; la file se remplit ici"),
                              ('🎵  Parle-moi de ce titre', 'titre', "L'IA locale raconte le titre qui joue")):
            b = self.btn(lab, lambda _b, a=arg: (pop.popdown(), spawn(['python3', U + '/IA.py', a])), tip=tip); b.get_child().set_xalign(0); pb.pack_start(b, False, False, 0)
        pb.show_all()
        b_aime = self.btn('❤️', lambda *_: spawn([U + '/Jaime.sh', 'menu']), tip="Mes J'aime : ouvrir la liste")
        tabs.pack_end(self.btn(I['close'], self.quit), False, False, 0); tabs.pack_end(self.bplat, False, False, 0)
        tabs.pack_end(bp, False, False, 0); tabs.pack_end(b_aime, False, False, 0); tabs.pack_end(b_ia, False, False, 0)
        d.pack_start(tabs, False, False, 0)
        self.pile = Gtk.Stack(); d.pack_start(self.pile, True, True, 0)
        # page file d'attente
        pf = Gtk.Box(orientation=V, spacing=8)
        self.info_file = Gtk.Label(xalign=0); self.info_file.get_style_context().add_class('muted'); pf.pack_start(self.info_file, False, False, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw.set_vexpand(True)
        self.liste = Gtk.ListBox(); self.liste.set_selection_mode(Gtk.SelectionMode.SINGLE); self.liste.set_activate_on_single_click(False); self.liste.connect('row-activated', self.jouer_ligne)
        sw.add(self.liste); self.sw = sw; pf.pack_start(sw, True, True, 0)
        bas = Gtk.Box(spacing=6)
        self.b_add = Gtk.MenuButton(label='➕  Ajouter'); self.b_add.get_style_context().add_class('petit'); self.b_add.set_popover(self.pop_ajout())
        b_ret = self.btn('➖  Retirer', self.retirer, cls='petit', tip='Retire le titre sélectionné (Suppr)')
        self.b_save = Gtk.MenuButton(label='💾  Enregistrer'); self.b_save.get_style_context().add_class('petit'); self.b_save.set_popover(self.pop_enregistrer())
        self.b_mes = Gtk.MenuButton(label='📂  Mes playlists'); self.b_mes.get_style_context().add_class('petit'); self.pop_mes = Gtk.Popover(); self.b_mes.set_popover(self.pop_mes)
        self.b_mes.connect('clicked', lambda *_: self.remplir_mes())
        self.b_vers = Gtk.MenuButton(label='🎵  Ajouter à une playlist'); self.b_vers.get_style_context().add_class('petit'); self.pop_vers = Gtk.Popover(); self.b_vers.set_popover(self.pop_vers)
        self.b_vers.set_tooltip_text('Ajoute SEULEMENT le titre sélectionné (ou, sans sélection, celui qui joue) à une playlist : tu peux changer d\'album et en ajouter d\'autres')
        self.b_vers.connect('clicked', lambda *_: self.remplir_vers())
        self.b_save.set_label('💾  Enregistrer toute la file'); self.b_save.set_tooltip_text('Enregistre TOUTE la file d\'attente (par exemple un album entier) comme nouvelle playlist')
        for b in (self.b_add, b_ret, self.b_vers, self.b_save, self.b_mes): bas.pack_start(b, False, False, 0)
        pf.pack_start(bas, False, False, 0); self.pile.add_named(pf, 'file')
        # page albums : tous les albums / titres directement (Bibliotheque.py) ; clic = lecture puis retour à la file
        import Bibliotheque
        self.biblio = Bibliotheque.Bibliotheque(lambda: GLib.timeout_add(600, lambda: (self.onglet('file'), False)[1]))
        self.pile.add_named(self.biblio, 'albums')
        # page paroles (visible seulement si des paroles existent pour le titre)
        pp = Gtk.Box(orientation=V, spacing=8)
        self.ly_sw = Gtk.ScrolledWindow(); self.ly_sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); self.ly_sw.set_vexpand(True)
        self.ly_box = Gtk.Box(orientation=V, spacing=12); self.ly_box.set_border_width(12); self.ly_box.set_margin_top(120); self.ly_box.set_margin_bottom(120)
        self.ly_sw.add(self.ly_box); pp.pack_start(self.ly_sw, True, True, 0)
        bl = Gtk.Box(spacing=6)
        self.b_ref = self.btn('🎶  Aller au refrain', self.va_refrain, cls='petit', tip='Saute au refrain (et y place la musique si les paroles sont synchronisées)')
        self.b_auto = self.btn('🔁  Défilement auto : on', self.bascule_auto, cls='petit', tip='Les paroles suivent la musique')
        self.b_copy = self.btn('📋  Copier', self.copier_paroles, cls='petit', tip='Copie les paroles dans le presse-papier')
        self.ly_src = Gtk.Label(xalign=1); self.ly_src.get_style_context().add_class('muted')
        for b in (self.b_ref, self.b_auto, self.b_copy): bl.pack_start(b, False, False, 0)
        bl.pack_end(self.ly_src, True, True, 0); pp.pack_start(bl, False, False, 0); self.pile.add_named(pp, 'paroles')
        self.ly_key = None; self.ly_labels = []; self.ly_times = []; self.ly_texts = []; self.ly_cur = -1; self.ly_auto = True; self.ref_idx = None
        self.p_now = 0.0; self.p_t = time.time(); self.ly_anim = None
        GLib.timeout_add(250, self.tick_paroles)
        self.sig = None; self.cle = None; self.jm = None; self.aimes = set(); self.n_lignes = 0
        self.onglet('file')
        GLib.timeout_add(33, self.tourne)
    # ── petits outils ──
    def btn(self, label, cb, name=None, tip=None, cls=None):
        b = Gtk.Button(label=label); b.set_relief(Gtk.ReliefStyle.NONE)
        if name: b.set_name(name)
        if cls: b.get_style_context().add_class(cls)
        if tip: b.set_tooltip_text(tip)
        b.connect('clicked', cb); return b
    def toggle(self, b, on):
        c = b.get_style_context(); c.add_class('on') if on else c.remove_class('on')
    def onglet(self, cle):
        self.pile.set_visible_child_name(cle)
        for k, b in self.tabs.items():
            c = b.get_style_context(); c.add_class('tab-on') if k == cle else c.remove_class('tab-on')
    def touche(self, w, e):
        if e.keyval == Gdk.KEY_Escape: self.quit(); return True
        if e.keyval == Gdk.KEY_Delete and self.pile.get_visible_child_name() == 'file': self.retirer(); return True
        if self.pile.get_visible_child_name() == 'albums' and not self.biblio.entree.has_focus() and e.string and e.string.isprintable() \
                and not e.state & Gdk.ModifierType.CONTROL_MASK:
            self.biblio.entree.grab_focus(); return False
        return False
    def fin_seek(self, *_):
        if self.seek is not None: run('position', str(int(self.seek)))
        self.seek = None; return False
    def cycle_loop(self, *_): run('loop', {'None': 'Playlist', 'Playlist': 'Track'}.get(pc('loop'), 'None'))
    def jaime(self, *_):
        subprocess.run([U + '/Jaime.sh', 'basculer'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); self.jm = None; self.coeur()
    def coeur(self):
        try:
            m = subprocess.run(['xdg-user-dir', 'MUSIC'], capture_output=True, text=True).stdout.strip()
            fj = os.path.join(m if os.path.isdir(m) else HOME + '/Music', '.jaime'); mt = os.path.getmtime(fj)
        except Exception: fj = None; mt = 0
        if mt != self.jm and fj:
            self.jm = mt
            try: self.aimes = {l.rstrip('\n').split('\t')[4] for l in open(fj, encoding='utf-8') if l.count('\t') >= 4}
            except OSError: self.aimes = set()
        self.bjaime.set_label('❤️' if self.cle and self.cle in self.aimes else '🤍')
    def platine(self, *_):
        if platine_en_marche():
            conf_set('platine', 'off'); subprocess.run(['pkill', '-f', 'UserScripts/Platine.py'])
        else:
            conf_set('platine', 'on'); spawn(['python3', U + '/Platine.py'])
        GLib.timeout_add(600, self.maj_platine)
    def maj_platine(self):
        self.toggle(self.bplat, platine_en_marche()); return False
    def recolor(self):
        try: m = os.path.getmtime(CAVA_CONF)
        except OSError: m = 0
        if m == self.cm: return
        self.cm = m; self.rgb = cava_rgb(); h = '#%02x%02x%02x' % tuple(round(c * 255) for c in self.rgb)
        self.cprov.load_from_data(('scale highlight { background-color: %s; } scale slider { background-color: %s; } .on { color: %s; } #play { border-color: %s; } button.tab-on { border-color: %s; } row.cur { background-color: alpha(%s, 0.22); } label.ly-ref { color: alpha(%s, 0.85); } label.ly-ligne { color: alpha(%s, 0.50); } label.ly-near { color: alpha(%s, 0.80); } label.ly-now { color: #ffffff; text-shadow: 0 0 14px %s; }' % ((h,) * 10)).encode())
        self.disque.queue_draw()
    # ── disque qui tourne ──
    def tourne(self):
        if self.done: return False
        if self.joue: self.angle = (self.angle + 0.045) % (2 * math.pi); self.disque.queue_draw()
        return True
    def dessine(self, w, cr):
        cx = cy = 125; R = 118
        cr.arc(cx, cy + 3, R + 3, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, 0.35); cr.fill()
        cr.save(); cr.translate(cx, cy); cr.rotate(self.angle)
        cr.arc(0, 0, R, 0, 2 * math.pi); cr.set_source_rgb(0.06, 0.06, 0.08); cr.fill()
        cr.set_line_width(1)
        for r in range(int(R * 0.64), int(R) - 2, 4):
            cr.arc(0, 0, r, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.045); cr.stroke()
        Lb = R * 0.60
        cr.save(); cr.arc(0, 0, Lb, 0, 2 * math.pi); cr.clip()
        if self.pix: Gdk.cairo_set_source_pixbuf(cr, self.pix, -Lb, -Lb)
        else: cr.set_source_rgba(*self.rgb, 0.35)
        cr.paint(); cr.restore()
        cr.arc(0, 0, Lb, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.18); cr.set_line_width(1.5); cr.stroke()
        cr.arc(0, 0, 5, 0, 2 * math.pi); cr.set_source_rgb(0.1, 0.1, 0.12); cr.fill()
        cr.restore()
        cr.arc(cx, cy, R, -2.2, -1.2); cr.set_source_rgba(1, 1, 1, 0.10); cr.set_line_width(14); cr.stroke()   # reflet fixe
    def set_cover(self, path):
        if path == self.cover_path: return
        self.cover_path = path; self.pix = None
        try:      # la pochette remplit toute la fenêtre, telle quelle, avec un voile sombre de 12 % (19/11)
            if path and os.path.isfile(path):
                u = GLib.filename_to_uri(path, None).replace('"', '%22')
                self.fprov.load_from_data(('#card { background-image: linear-gradient(rgba(0,0,0,0.12), rgba(0,0,0,0.12)), url("%s"); '
                                           'background-size: cover; background-position: center; background-repeat: no-repeat; } '
                                           '#card label { text-shadow: 0 1px 3px rgba(0,0,0,0.75); }' % u).encode())
            else: self.fprov.load_from_data(b'')
        except Exception: self.fprov.load_from_data(b'')
        if path and os.path.isfile(path):
            try:
                n = int(118 * 0.60 * 2); p = GdkPixbuf.Pixbuf.new_from_file(path); s = n / min(p.get_width(), p.get_height())
                w, h = max(n, round(p.get_width() * s)), max(n, round(p.get_height() * s))
                p = p.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR); self.pix = p.new_subpixbuf((w - n) // 2, (h - n) // 2, n, n)
            except Exception: pass
        self.disque.queue_draw()
    # ── file d'attente ──
    def lignes(self, pl):
        for c in self.liste.get_children(): self.liste.remove(c)
        for i, e in enumerate(pl):
            ligne = Gtk.Box(spacing=10)
            cur = bool(e.get('current'))
            n = Gtk.Label(label='▶' if cur else str(i + 1), xalign=1); n.set_size_request(26, -1); n.get_style_context().add_class('muted' if not cur else 'on')
            t = Gtk.Label(label=M.nom_piste(e), xalign=0); t.set_ellipsize(Pango.EllipsizeMode.END)
            if cur: t.get_style_context().add_class('on')
            a = Gtk.Label(label=M.album_piste(e), xalign=1); a.get_style_context().add_class('muted'); a.set_ellipsize(Pango.EllipsizeMode.END); a.set_max_width_chars(18)
            ligne.pack_start(n, False, False, 0); ligne.pack_start(t, True, True, 0); ligne.pack_end(a, False, False, 0)
            r = Gtk.ListBoxRow(); r.add(ligne); r.idx = i
            if cur: r.get_style_context().add_class('cur')
            self.liste.add(r)
        self.liste.show_all()
    def maj_file(self):
        pl = M.playlist()
        if pl is None:
            sig = ('rien',)
            if sig != self.sig:
                self.sig = sig; self.lignes([]); self.info_file.set_text("Rien en lecture dans mpv. Choisis un album (onglet ♪ Albums), ou ➕ Ajouter.\n(Si une musique joue déjà : relance-la une fois pour activer la file.)")
            return
        sig = tuple((e.get('filename'), bool(e.get('current'))) for e in pl)
        if sig == self.sig: return
        courant_avant = None if self.sig is None or self.sig == ('rien',) else next((i for i, x in enumerate(self.sig) if x[1]), None)
        self.sig = sig; sel = self.liste.get_selected_row(); selidx = sel.idx if sel is not None else None
        self.lignes(pl); self.n_lignes = len(pl)
        self.info_file.set_text('%d titre%s dans la file' % (len(pl), 's' if len(pl) > 1 else ''))
        if selidx is not None and selidx < len(pl): self.liste.select_row(self.liste.get_row_at_index(selidx))
        cur = next((i for i, e in enumerate(pl) if e.get('current')), None)
        if cur is not None and cur != courant_avant:
            GLib.idle_add(lambda: self.defile(cur))
    def defile(self, i):
        r = self.liste.get_row_at_index(i)
        if r is not None:
            a = self.sw.get_vadjustment(); y = r.get_allocation().y
            a.set_value(max(0, y - 2 * r.get_allocation().height))
        return False
    def jouer_ligne(self, _l, r):
        M.commande('playlist-play-index', r.idx); self.sig = None; GLib.timeout_add(300, self.maj_file)
    def retirer(self, *_):
        r = self.liste.get_selected_row()
        if r is None: return
        M.commande('playlist-remove', r.idx); self.sig = None; GLib.timeout_add(300, self.maj_file)
    # ── ajouter ──
    def pop_ajout(self):
        p = Gtk.Popover(); b = Gtk.Box(orientation=V, spacing=2); b.set_border_width(6)
        for lab, fn in (('♪  Un titre…', self.ajout_titre), ('💿  Un album entier…', self.ajout_album), ('🔄  Recharger la liste de musique', self.recharger)):
            x = Gtk.Button(label=lab); x.set_relief(Gtk.ReliefStyle.NONE); x.connect('clicked', lambda _b, fn=fn, p=p: (p.popdown(), fn())); b.pack_start(x, False, False, 0)
        p.add(b); b.show_all(); return p
    def recharger(self):
        n = reindexer(dossier_musique()); self.info_file.set_text('🔄 Musique rechargée : %d sons' % n)
        subprocess.Popen(['notify-send', '🔄 Musique rechargée', '%d sons' % n])
    def fichiers_index(self):
        if index_perime(dossier_musique()): reindexer(dossier_musique())
        try: return [l.rstrip('\n') for l in open(INDEX, encoding='utf-8') if l.strip()]
        except OSError: return []
    def rofi_choix(self, lignes, prompt, apres, icones=None, aide=None):
        """rofi dans un thread (la fenêtre ne gèle pas) → apres(indice) dans la fenêtre.
        icones = une image par ligne (pochettes) · aide = page du Guide ouverte par « ❓ Comment ça marche ? » (1re ligne)"""
        import threading
        def travail():
            args = ['rofi', '-dmenu', '-i', '-format', 'i', '-p', prompt] + (['-theme', THEME] if os.path.exists(THEME) else [])
            tete = []                                     # 01/12 : plus de ligne ❓ (demande de Sica)
            if icones:
                args += ['-show-icons', '-theme-str', 'listview { columns: 1; lines: 7; flow: vertical; } '
                         'element { orientation: horizontal; children: [ element-icon, element-text ]; padding: 6px 10px; spacing: 14px; } '
                         'element-icon { size: 64px; border-radius: 4px; } element-text { vertical-align: 0.5; horizontal-align: 0.0; }']
                corps = [l + ('\0icon\x1f' + ic if ic else '') for l, ic in zip(lignes, icones)]
            else: corps = list(lignes)
            try: r = subprocess.run(args, input='\n'.join(tete + corps), capture_output=True, text=True).stdout.strip()
            except Exception: r = ''
            if not r.isdigit(): return
            i = int(r) - len(tete)
            if i < 0: subprocess.Popen(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Guide.py'), aide], start_new_session=True); return
            GLib.idle_add(lambda: (apres(i), False)[-1])
        threading.Thread(target=travail, daemon=True).start()
    @staticmethod
    def pochette(dossier):
        """pochette déjà en cache pour un dossier d'album (même nom que la grille ♪ Albums), sinon ''"""
        import hashlib
        p = os.path.join(CACHE, hashlib.md5(dossier.encode()).hexdigest()[:16] + '.jpg')
        return p if os.path.exists(p) else ''
    def ajout_titre(self):
        fs = self.fichiers_index()
        if not fs: self.info_file.set_text("Liste de musique introuvable : ouvre une fois la grille ♪ Albums."); return
        lignes = ['%s   ·   %s' % (os.path.splitext(os.path.basename(f))[0], os.path.basename(os.path.dirname(f))) for f in fs]
        self.rofi_choix(lignes, '➕ Ajouter un titre', lambda i: (M.ajouter([fs[i]]), self.rafraichir()),
                        icones=[self.pochette(os.path.dirname(f)) for f in fs], aide='musique')
    def ajout_album(self):
        fs = self.fichiers_index(); dirs = sorted({os.path.dirname(f) for f in fs}, key=str.lower)
        if not dirs: self.info_file.set_text("Liste de musique introuvable : ouvre une fois la grille ♪ Albums."); return
        def go(i):
            M.ajouter(sorted(f for f in fs if os.path.dirname(f) == dirs[i])); self.rafraichir()
        self.rofi_choix(['%s   ·   %d titres' % (os.path.basename(d) or d, sum(1 for f in fs if os.path.dirname(f) == d)) for d in dirs],
                        '➕ Ajouter un album', go, icones=[self.pochette(d) for d in dirs], aide='musique')
    def rafraichir(self): self.sig = None; GLib.timeout_add(500, self.maj_file)
    # ── playlists enregistrées ──
    def pop_enregistrer(self):
        p = Gtk.Popover(); b = Gtk.Box(orientation=V, spacing=6); b.set_border_width(8)
        b.pack_start(Gtk.Label(label='Nom de la playlist :', xalign=0), False, False, 0)
        e = Gtk.Entry(placeholder_text='ex. coder le soir'); b.pack_start(e, False, False, 0)
        def ok(*_):
            nom = e.get_text().strip()
            if nom: p.popdown(); self.enregistrer(nom); e.set_text('')
        e.connect('activate', ok); ok_b = Gtk.Button(label='💾  Enregistrer'); ok_b.connect('clicked', ok); b.pack_start(ok_b, False, False, 0)
        p.add(b); b.show_all(); return p
    def enregistrer(self, nom):
        pl = M.playlist() or []
        fs = [e['filename'] for e in pl if e.get('filename', '').startswith('/')]
        if not fs: self.info_file.set_text("⚠️ rien à enregistrer (la file est vide)"); return
        open(os.path.join(LISTES, slug(nom) + '.m3u'), 'w', encoding='utf-8').write('\n'.join(fs) + '\n')
        self.info_file.set_text('💾 « %s » enregistrée (%d titres) — 📂 Mes playlists' % (nom, len(fs)))
    def titre_cible(self):
        """le titre à ajouter : celui qui est sélectionné dans la file, sinon celui qui joue"""
        pl = M.playlist() or []
        r = self.liste.get_selected_row(); e = None
        if r is not None and r.idx < len(pl): e = pl[r.idx]
        else: e = next((x for x in pl if x.get('current')), None)
        f = (e or {}).get('filename', '')
        return f if f.startswith('/') else None
    def vers_liste(self, chemin, nom):
        f = self.titre_cible()
        if not f: self.info_file.set_text("⚠️ aucun titre à ajouter (sélectionne un titre dans la file ou lance-en un)"); return
        deja = []
        try: deja = [l.rstrip('\n') for l in open(chemin, encoding='utf-8') if l.strip()]
        except OSError: pass
        joli = os.path.splitext(os.path.basename(f))[0]
        if f in deja: self.info_file.set_text('ℹ️ « %s » est déjà dans « %s »' % (joli, nom)); return
        deja.append(f); open(chemin, 'w', encoding='utf-8').write('\n'.join(deja) + '\n')
        self.info_file.set_text('🎵 « %s » ajouté à « %s » (%d titres)' % (joli, nom, len(deja)))
    def remplir_vers(self):
        b = self.pop_vers.get_child()
        if b: self.pop_vers.remove(b)
        box = Gtk.Box(orientation=V, spacing=3); box.set_border_width(8)
        f = self.titre_cible(); joli = os.path.splitext(os.path.basename(f))[0] if f else None
        box.pack_start(Gtk.Label(label=('Ajouter « %s » à :' % joli) if joli else 'Sélectionne un titre dans la file', xalign=0), False, False, 4)
        for fl in sorted(x for x in os.listdir(LISTES) if x.endswith('.m3u')):
            chemin = os.path.join(LISTES, fl); n = sum(1 for l in open(chemin, encoding='utf-8') if l.strip())
            x = Gtk.Button(label='%s  (%d)' % (fl[:-4], n)); x.set_relief(Gtk.ReliefStyle.NONE)
            x.connect('clicked', lambda _b, c=chemin, nm=fl[:-4]: (self.pop_vers.popdown(), self.vers_liste(c, nm))); box.pack_start(x, False, False, 0)
        e = Gtk.Entry(placeholder_text='➕ nouvelle playlist…'); box.pack_start(e, False, False, 4)
        def nouvelle(*_):
            nom = e.get_text().strip()
            if nom: self.pop_vers.popdown(); self.vers_liste(os.path.join(LISTES, slug(nom) + '.m3u'), nom)
        e.connect('activate', nouvelle)
        self.pop_vers.add(box); box.show_all()
    def remplir_mes(self):
        b = self.pop_mes.get_child()
        if b: self.pop_mes.remove(b)
        box = Gtk.Box(orientation=V, spacing=3); box.set_border_width(8)
        fs = sorted(f for f in os.listdir(LISTES) if f.endswith('.m3u'))
        if not fs: box.pack_start(Gtk.Label(label='Aucune playlist enregistrée.\nUtilise 💾 Enregistrer.'), False, False, 4)
        for f in fs:
            chemin = os.path.join(LISTES, f); n = sum(1 for l in open(chemin, encoding='utf-8') if l.strip())
            ligne = Gtk.Box(spacing=4); ligne.pack_start(Gtk.Label(label='%s  (%d)' % (f[:-4], n), xalign=0), True, True, 8)
            for lab, tip, fn in (('▶', 'Jouer (remplace la file)', lambda _b, c=chemin: (self.pop_mes.popdown(), M.charger_liste(c, True), self.rafraichir())),
                                 ('➕', 'Ajouter à la file', lambda _b, c=chemin: (self.pop_mes.popdown(), M.charger_liste(c, False), self.rafraichir())),
                                 ('🗑', 'Supprimer', lambda _b, c=chemin: (os.remove(c), self.remplir_mes()))):
                x = Gtk.Button(label=lab); x.set_relief(Gtk.ReliefStyle.NONE); x.set_tooltip_text(tip); x.connect('clicked', fn); ligne.pack_start(x, False, False, 0)
            box.pack_start(ligne, False, False, 0)
        self.pop_mes.add(box); box.show_all()
    # ── mise à jour ──
    def update(self):
        if self.done: return False
        self.recolor(); self.maj_file(); self.toggle(self.bplat, platine_en_marche())
        o = pc('metadata', '--format', '{{status}}\t{{title}}\t{{artist}}\t{{album}}\t{{mpris:artUrl}}\t{{position}}\t{{mpris:length}}\t{{xesam:url}}\t{{volume}}')
        if not o:
            self.paroles_aucune(); self.titre.set_text('Rien en lecture'); self.sous.set_text('Choisis un album ou une playlist'); self.joue = False; self.bplay.set_label(I['play']); self.set_cover(None); return True
        st, ti, ar, al, art, pos, ln, url, vol = (o.split('\t') + [''] * 9)[:9]
        path = urllib.parse.unquote(url[7:]) if url.startswith('file://') else ''
        self.cle = path or (url if 'open.spotify.com/track/' in url else f'{ar} — {ti}'); self.coeur()
        self.titre.set_text(ti or os.path.splitext(os.path.basename(path))[0] or 'Sans titre')
        self.sous.set_text(' · '.join(x for x in (ar, al) if x) or os.path.basename(os.path.dirname(path)))
        self.joue = (st == 'Playing'); self.bplay.set_label(I['pause'] if self.joue else I['play'])
        cover = urllib.parse.unquote(art[7:]) if art.startswith('file://') else None
        if not (cover and os.path.isfile(cover)) and path:
            cover = '%s/%s.jpg' % (CACHE, hashlib.md5(os.path.dirname(path).encode()).hexdigest()[:16])
        self.set_cover(cover)
        try: p, L = float(pos) / 1e6, float(ln) / 1e6
        except ValueError: p = L = 0
        if L > 0 and L != self.L: self.L = L; self.prog.set_range(0, L)
        if self.seek is None: self.prog.set_value(p)
        self.t0.set_text(fmt(p)); self.t1.set_text(fmt(L)); self.p_now = p; self.p_t = time.time()
        kp = (ar, ti or os.path.splitext(os.path.basename(path))[0], al, int(L))
        if kp != self.ly_key: self.ly_key = kp; self.charge_paroles(*kp)
        if vol and time.time() - self.vol_t > 1:
            try: self.vol.set_value(float(vol))
            except ValueError: pass
        lp = pc('loop'); self.toggle(self.bshuf, pc('shuffle') == 'On')
        self.toggle(self.brep, lp in ('Playlist', 'Track')); self.brep.set_label(I['rep1'] if lp == 'Track' else I['rep'])
        return True
    # ── paroles ──
    def paroles_aucune(self):
        if self.ly_key is None: return
        self.ly_key = None; self.ly_times = []; self.ly_texts = []; self.ly_labels = []; self.ref_idx = None
        self.tabs['paroles'].hide()
        if self.pile.get_visible_child_name() == 'paroles': self.onglet('file')
    def charge_paroles(self, ar, ti, al, L):
        self.ly_times = []; self.ly_texts = []; self.ly_labels = []; self.ref_idx = None; self.tabs['paroles'].hide()
        if self.pile.get_visible_child_name() == 'paroles': self.onglet('file')
        if PA is None or not ti: return
        cle = self.ly_key
        def travail():
            try: r = PA.chercher(ar, ti, al, L)
            except Exception: r = None
            GLib.idle_add(lambda: (self.recu_paroles(cle, r), False)[-1])
        threading.Thread(target=travail, daemon=True).start()
    def recu_paroles(self, cle, r):
        if cle != self.ly_key or not r: return
        for c in self.ly_box.get_children(): self.ly_box.remove(c)
        if r['synchro']: self.ly_times = [t for t, _ in r['synchro']]; textes = [x or '♪' for _, x in r['synchro']]
        else:
            self.ly_times = []; textes = [l.strip() for l in r['texte'].splitlines()]
            while textes and not textes[0]: textes.pop(0)
        if not textes: textes = ['♪  Morceau instrumental' if r.get('instrumental') else '(paroles vides)']
        self.ly_texts = textes; self.ly_labels = []
        self.ref_idx, rep = PA.refrain([t if t != '♪' else '' for t in textes])
        for i, t in enumerate(textes):
            l = Gtk.Label(label=t); l.set_line_wrap(True); l.set_justify(Gtk.Justification.CENTER); l.set_xalign(0.5)
            c = l.get_style_context(); c.add_class('ly-ligne')
            if i in rep: c.add_class('ly-ref')
            eb = Gtk.EventBox(); eb.add(l); eb.set_above_child(True)
            if self.ly_times: eb.connect('button-press-event', lambda _w, _e, i=i: self.saute_a(i))
            self.ly_box.pack_start(eb, False, False, 0); self.ly_labels.append(l)
        self.ly_box.show_all(); self.ly_cur = -1; self.b_ref.set_sensitive(self.ref_idx is not None)
        self.ly_src.set_text('%s%s' % (r.get('source', ''), ' · clic sur une ligne = y aller' if self.ly_times else ' · non synchronisées'))
        self.tabs['paroles'].show()
    def saute_a(self, i):
        if i < len(self.ly_times): run('position', str(int(self.ly_times[i]))); self.p_now = self.ly_times[i]; self.p_t = time.time(); self.ly_cur = -1
    def tick_paroles(self):
        if self.done: return False
        if self.ly_times and self.pile.get_visible_child_name() == 'paroles' and self.ly_labels:
            pos = self.p_now + ((time.time() - self.p_t) if self.joue else 0)
            idx = bisect.bisect_right(self.ly_times, pos + 0.2) - 1
            if idx != self.ly_cur:
                self.ly_cur = idx
                for i, l in enumerate(self.ly_labels):
                    c = l.get_style_context(); c.remove_class('ly-now'); c.remove_class('ly-near')
                    if i == idx: c.add_class('ly-now')
                    elif abs(i - idx) == 1: c.add_class('ly-near')
                if self.ly_auto and idx >= 0: self.defile_vers(idx)
        return True
    def defile_vers(self, i):
        if i < 0 or i >= len(self.ly_labels): return
        l = self.ly_labels[i]; a = self.ly_sw.get_vadjustment(); al = l.get_parent().get_allocation()
        cible = al.y + al.height / 2 - a.get_page_size() / 2
        cible = max(a.get_lower(), min(cible, a.get_upper() - a.get_page_size()))
        if self.ly_anim: GLib.source_remove(self.ly_anim)
        def pas():
            d = cible - a.get_value()
            if abs(d) < 2: a.set_value(cible); self.ly_anim = None; return False
            a.set_value(a.get_value() + d * 0.3); return True
        self.ly_anim = GLib.timeout_add(25, pas)
    def va_refrain(self, *_):
        if self.ref_idx is None: return
        if self.ly_times: self.saute_a(self.ref_idx)
        self.defile_vers(self.ref_idx)
    def bascule_auto(self, *_):
        self.ly_auto = not self.ly_auto; self.b_auto.set_label('🔁  Défilement auto : ' + ('on' if self.ly_auto else 'off'))
        if self.ly_auto: self.ly_cur = -1
    def copier_paroles(self, *_):
        try: subprocess.run(['wl-copy'], input='\n'.join(self.ly_texts), text=True, timeout=3); self.ly_src.set_text('📋 copiées')
        except Exception: self.ly_src.set_text('⚠️ wl-copy introuvable')
    def quit(self, *_):
        if self.done: return False
        self.done = True
        try: os.remove(PID)
        except Exception: pass
        Gtk.main_quit(); return False

if __name__ == '__main__':
    GLib.set_prgname('lecteur-sica')
    w = Lecteur(); w.show_all()
    if len(sys.argv) > 1 and sys.argv[1] in ('albums', 'file'): w.onglet(sys.argv[1])
    if len(sys.argv) > 1 and sys.argv[1] == 'paroles': GLib.timeout_add(3500, lambda: (w.tabs['paroles'].get_visible() and w.onglet('paroles'), False)[1])
    w.update(); GLib.timeout_add(1000, w.update)
    for sg in (signal.SIGTERM, signal.SIGINT): GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sg, w.quit)
    Gtk.main()
