#!/usr/bin/env python3
import os, sys, signal, subprocess, hashlib, urllib.parse, time, math, threading, bisect
# Petite fenêtre « En lecture » (clic sur la Cava) · ← Albums et 📋 ouvrent la grande fenêtre (Lecteur.py)
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
try:
    gi.require_version('GtkLayerShell', '0.1'); from gi.repository import GtkLayerShell; LS = True
except Exception:
    LS = False
PID = '/tmp/nowplaying-%d.pid' % os.getuid()
if os.path.exists(PID):
    try:
        os.kill(int(open(PID).read().strip()), signal.SIGTERM); sys.exit(0)
    except (ProcessLookupError, ValueError, PermissionError):
        pass
open(PID, 'w').write(str(os.getpid()))
HOME = os.path.expanduser('~'); CACHE = HOME + '/.cache/album-covers'
sys.path.insert(0, HOME + '/.config/hypr/UserScripts')
try: import MpvIpc as MI
except Exception: MI = None
try: import Paroles as PA
except Exception: PA = None
LECTEUR = HOME + '/.config/hypr/UserScripts/Lecteur.py'; PLATINE = HOME + '/.config/hypr/UserScripts/Platine.py'; BUREAU_CONF = HOME + '/.config/hypr/UserScripts/bureau.conf'
JAIME = HOME + '/.config/hypr/UserScripts/Jaime.sh'
def fichier_jaime():
    try: m = subprocess.run(['xdg-user-dir', 'MUSIC'], capture_output=True, text=True).stdout.strip()
    except Exception: m = ''
    return os.path.join(m if os.path.isdir(m) else HOME + '/Music', '.jaime')
FJ = fichier_jaime()
P = ['playerctl', '-p', 'mpv,%any']
I = dict(prev='󰒮', next='󰒭', play='󰐊', pause='󰏤', shuf='󰒟', rep='󰑖', rep1='󰑘', vol='󰕾', back='󰁍', close='󰅖')
def pc(*a):
    try: return subprocess.run(P + list(a), capture_output=True, text=True, timeout=1).stdout.strip()
    except Exception: return ''
def run(*a): subprocess.Popen(P + list(a), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
CAVA_CONF = HOME + '/.config/cava/config'
def cava_rgb():
    import re
    try: txt = open(CAVA_CONF).read()
    except Exception: return (0.91, 0.91, 0.91)
    for key in ('foreground', 'gradient_color_1'):
        m = re.search(r"^\s*%s\s*=\s*['\"]?#([0-9a-fA-F]{6})" % key, txt, re.M)
        if m: h = m.group(1); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    return (0.91, 0.91, 0.91)
def fmt(s): s = int(s); return '%d:%02d' % (s // 60, s % 60)
CSS = b"""
window { background-color: transparent; }
#card { background-color: rgba(18,18,22,0.97); border-radius: 18px; border: 1px solid rgba(255,255,255,0.10); padding: 16px 18px; }
label { color: #e8e8e8; font-family: "JetBrainsMono Nerd Font"; }
#title { font-size: 15px; font-weight: bold; }
#sub, #time, #state { color: #a0a0a0; font-size: 12px; }
button { background: transparent; background-image: none; border: none; box-shadow: none; color: #d6d6d6; padding: 4px 8px; border-radius: 10px; font-size: 18px; }
button label { color: inherit; }
button:hover { background-color: rgba(255,255,255,0.10); }
#back { font-size: 13px; border: 1px solid rgba(255,255,255,0.14); }
#play { font-size: 22px; border: 1px solid rgba(255,255,255,0.22); border-radius: 24px; min-width: 44px; min-height: 44px; padding: 0; }
.on { color: #8fd0ff; }
label.ly-ligne { color: #8a8a96; font-size: 14px; }
label.ly-ref { color: #b0b0c0; }
label.ly-near { color: #cfcfd8; font-size: 15px; }
label.ly-now { color: #ffffff; font-size: 18px; font-weight: bold; }
scale trough { background-color: rgba(255,255,255,0.14); min-height: 4px; border-radius: 4px; border: none; }
scale highlight { background-color: #e8e8e8; border-radius: 4px; border: none; }
scale slider { background-color: #ffffff; background-image: none; min-width: 12px; min-height: 12px; border-radius: 6px; border: none; box-shadow: none; }
"""
def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()
class NP(Gtk.Window):
    def __init__(self):
        super().__init__(title='NowPlaying'); self.done = False
        v = self.get_screen().get_rgba_visual()
        if v: self.set_visual(v)
        self.set_app_paintable(True)
        if LS:
            GtkLayerShell.init_for_window(self); GtkLayerShell.set_namespace(self, 'nowplaying')
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
            for e, m in ((GtkLayerShell.Edge.TOP, 6), (GtkLayerShell.Edge.LEFT, 10)):
                GtkLayerShell.set_anchor(self, e, True); GtkLayerShell.set_margin(self, e, m)
            try: GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
            except Exception:
                try: GtkLayerShell.set_keyboard_interactivity(self, True)
                except Exception: pass
        else:
            self.set_decorated(False)
        prov = Gtk.CssProvider(); prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), prov, 800)
        self.connect('key-press-event', lambda w, e: self.quit() if e.keyval == Gdk.KEY_Escape else False)
        self.connect('destroy', self.quit)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); card.set_name('card'); card.set_size_request(380, -1); self.add(card)
        head = Gtk.Box(spacing=8)
        self.state = Gtk.Label(); self.state.set_name('state')
        head.pack_start(self.btn(I['back'] + '  Albums', self.albums, 'back'), False, False, 0)
        head.pack_start(self.state, True, True, 0)
        head.pack_end(self.btn(I['close'], self.quit), False, False, 0)
        self.bfile = self.btn('📋', self.lecteur); self.bfile.set_tooltip_text('File d\'attente, playlists, ajouter (ouvre le Lecteur)')
        self.bplat = self.btn('💿', self.platine); self.bplat.set_tooltip_text('Platine sur le bureau (celle choisie dans Super+Z → Platine) : afficher / cacher')
        self.blyr = self.btn('🎤', self.bascule_paroles); self.blyr.set_tooltip_text('Paroles du titre (afficher / cacher)'); self.blyr.set_no_show_all(True)
        head.pack_end(self.bfile, False, False, 0); head.pack_end(self.bplat, False, False, 0); head.pack_end(self.blyr, False, False, 0); card.add(head)
        mid = Gtk.Box(spacing=14)
        self.cover = Gtk.DrawingArea(); self.cover.set_size_request(96, 96); self.cover.connect('draw', self.draw_cover)
        self.pix = None; self.cover_path = 0
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.title = Gtk.Label(xalign=0); self.title.set_name('title'); self.title.set_ellipsize(3); self.title.set_max_width_chars(24)
        self.sub = Gtk.Label(xalign=0); self.sub.set_name('sub'); self.sub.set_ellipsize(3); self.sub.set_max_width_chars(30)
        self.viz = Gtk.DrawingArea(); self.viz.set_size_request(240, 36); self.viz.connect('draw', self.draw_viz)
        info.pack_start(self.title, False, False, 0); info.pack_start(self.sub, False, False, 0); info.pack_end(self.viz, False, False, 0)
        mid.pack_start(self.cover, False, False, 0); mid.pack_start(info, True, True, 0); card.add(mid)
        self.prog = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1); self.prog.set_draw_value(False)
        self.seek = None; self.L = 0
        self.prog.connect('change-value', self.on_seek); self.prog.connect('button-release-event', self.on_seek_done); card.add(self.prog)
        times = Gtk.Box(); self.t0 = Gtk.Label(xalign=0); self.t1 = Gtk.Label(xalign=1)
        for l in (self.t0, self.t1): l.set_name('time')
        times.pack_start(self.t0, True, True, 0); times.pack_end(self.t1, True, True, 0); card.add(times)
        ctl = Gtk.Box(spacing=14); ctl.set_halign(Gtk.Align.CENTER)
        self.bshuf = self.btn(I['shuf'], lambda *_: run('shuffle', 'toggle'))
        self.bplay = self.btn(I['play'], lambda *_: run('play-pause'), 'play')
        self.brep = self.btn(I['rep'], self.cycle_loop)
        self.bshuf.set_tooltip_text('Lecture aléatoire'); self.bplay.set_tooltip_text('Lecture / pause'); self.brep.set_tooltip_text('Répéter : rien → la liste → le titre')
        self.bjaime = self.btn('🤍', self.jaime); self.bjaime.set_tooltip_text("J'aime (retrouvé dans la grille ♪ Albums → ❤️ J'aime)")
        self.cle = None; self.jm = None; self.aimes = set()
        for b in (self.bshuf, self.btn(I['prev'], lambda *_: run('previous')), self.bplay, self.btn(I['next'], lambda *_: run('next')), self.brep, self.bjaime):
            ctl.pack_start(b, False, False, 0)
        card.add(ctl)
        vb = Gtk.Box(spacing=10); vl = Gtk.Label(label=I['vol']); vl.set_name('sub')
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01); self.vol.set_draw_value(False); self.vol_t = 0
        self.vol.connect('change-value', self.on_vol)
        vb.pack_start(vl, False, False, 0); vb.pack_start(self.vol, True, True, 0); card.add(vb)
        # paroles (comme dans le grand Lecteur) : le bouton 🎤 apparaît quand des paroles existent
        self.ly_key = None; self.ly_times = []; self.ly_texts = []; self.ly_labels = []; self.ly_cur = -1; self.ly_anim = None
        self.p_now = 0; self.p_t = time.time(); self.joue = False
        self.ly_sw = Gtk.ScrolledWindow(); self.ly_sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); self.ly_sw.set_size_request(-1, 190)
        self.ly_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); self.ly_box.set_border_width(6); self.ly_sw.add(self.ly_box)
        self.ly_src = Gtk.Label(xalign=0); self.ly_src.set_name('sub')
        lyb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); lyb.pack_start(self.ly_sw, True, True, 0); lyb.pack_start(self.ly_src, False, False, 0)
        self.ly_rev = Gtk.Revealer(); self.ly_rev.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN); self.ly_rev.add(lyb); card.add(self.ly_rev)
        GLib.timeout_add(250, self.tick_paroles)
        self.bars = [0] * 24; self.buf = b''; self.cava = None
        conf = '/tmp/nowplaying-cava-%d.conf' % os.getuid()
        open(conf, 'w').write('[general]\nbars = 24\nframerate = 30\n[output]\nmethod = raw\nraw_target = /dev/stdout\ndata_format = ascii\nascii_max_range = 100\nbar_delimiter = 59\nframe_delimiter = 10\n')
        try:
            self.cava = subprocess.Popen(['cava', '-p', conf], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            GLib.io_add_watch(self.cava.stdout.fileno(), GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, self.on_cava)
        except Exception: self.cava = None
        self.cprov = Gtk.CssProvider(); Gtk.StyleContext.add_provider_for_screen(self.get_screen(), self.cprov, 801)
        self.cm = None; self.rgb = (0.91, 0.91, 0.91); self.recolor()
    def jaime(self, *_):
        subprocess.run([JAIME, 'basculer'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); self.jm = None; self.coeur()
    def coeur(self):
        try: m = os.path.getmtime(FJ)
        except OSError: m = 0
        if m != self.jm:
            self.jm = m
            try: self.aimes = {l.rstrip('\n').split('\t')[4] for l in open(FJ, encoding='utf-8') if l.count('\t') >= 4}
            except OSError: self.aimes = set()
        self.bjaime.set_label('❤️' if self.cle and self.cle in self.aimes else '🤍')
    def recolor(self):
        try: m = os.path.getmtime(CAVA_CONF)
        except OSError: m = 0
        if m == self.cm: return
        self.cm = m; self.rgb = cava_rgb(); h = '#%02x%02x%02x' % tuple(round(c * 255) for c in self.rgb)
        self.cprov.load_from_data(('scale highlight { background-color: %s; } scale slider { background-color: %s; } .on { color: %s; } #play { border-color: %s; }' % (h, h, h, h)).encode())
        self.viz.queue_draw()
    def btn(self, label, cb, name=None):
        b = Gtk.Button(label=label); b.set_relief(Gtk.ReliefStyle.NONE)
        if name: b.set_name(name)
        b.connect('clicked', cb); return b
    def toggle(self, b, on):
        c = b.get_style_context(); c.add_class('on') if on else c.remove_class('on')
    def on_seek(self, r, s, v): self.seek = v; return False
    def on_seek_done(self, *_):
        if self.seek is not None: run('position', str(int(self.seek)))
        self.seek = None; return False
    def on_vol(self, r, s, v): self.vol_t = time.time(); run('volume', '%.2f' % max(0, min(1, v))); return False
    def cycle_loop(self, *_): run('loop', {'None': 'Playlist', 'Playlist': 'Track'}.get(pc('loop'), 'None'))
    def albums(self, *_): subprocess.Popen(['python3', LECTEUR, 'albums'], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); self.quit()   # ← Albums = grande fenêtre, onglet Albums
    def lecteur(self, *_): subprocess.Popen(['python3', LECTEUR, 'file'], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); self.quit()
    def platine_on(self):
        try: os.kill(int(open('/tmp/platine-%d.pid' % os.getuid()).read().strip()), 0); return True
        except Exception: return False
    def platine(self, *_):
        """💿 affiche / cache la platine du bureau, dans le style déjà choisi (Super+Z → Platine)"""
        on = self.platine_on()
        try:
            L = [l for l in open(BUREAU_CONF, encoding='utf-8').read().splitlines() if not l.startswith('platine=')] + ['platine=' + ('off' if on else 'on')]
            open(BUREAU_CONF, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
        except Exception: pass
        if on: subprocess.run(['pkill', '-f', 'UserScripts/Platine.py'])
        else: subprocess.Popen(['python3', PLATINE], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        GLib.timeout_add(600, lambda: (self.toggle(self.bplat, self.platine_on()), False)[-1])
    def on_cava(self, fd, cond):
        if cond & GLib.IO_HUP: return False
        data = os.read(fd, 8192)
        if not data: return False
        self.buf += data; parts = self.buf.split(b'\n'); self.buf = parts[-1]
        if len(parts) > 1:
            vals = [int(x) for x in parts[-2].split(b';') if x.strip().isdigit()]
            if vals: self.bars = vals; self.viz.queue_draw()
        return True
    def draw_viz(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height(); n = len(self.bars) or 1; gap = 3
        bw = (W - gap * (n - 1)) / n; cr.set_source_rgba(*self.rgb, 0.85)
        for i, v in enumerate(self.bars):
            h = max(2, v / 100 * H); rrect(cr, i * (bw + gap), H - h, bw, h, 2); cr.fill()
    def draw_cover(self, w, cr):
        rrect(cr, 0, 0, 96, 96, 12); cr.clip()
        if self.pix: Gdk.cairo_set_source_pixbuf(cr, self.pix, 0, 0)
        else: cr.set_source_rgba(1, 1, 1, 0.08)
        cr.paint()
    def set_cover(self, path):
        if path == self.cover_path: return
        self.cover_path = path; self.pix = None
        if path and os.path.isfile(path):
            try:
                p = GdkPixbuf.Pixbuf.new_from_file(path); s = 96 / min(p.get_width(), p.get_height())
                w, h = max(96, round(p.get_width() * s)), max(96, round(p.get_height() * s))
                p = p.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR); self.pix = p.new_subpixbuf((w - 96) // 2, (h - 96) // 2, 96, 96)
            except Exception: pass
        self.cover.queue_draw()
    def update(self):
        if self.done: return False
        self.recolor(); self.toggle(self.bplat, self.platine_on())
        n = MI.nb_titres() if MI else 0
        self.bfile.set_tooltip_text(('Playlist : %d titres — ' % n if n > 1 else '') + "File d'attente : ouvre le Lecteur (ajouter, enregistrer)")
        o = pc('metadata', '--format', '{{status}}\t{{title}}\t{{artist}}\t{{album}}\t{{mpris:artUrl}}\t{{position}}\t{{mpris:length}}\t{{xesam:url}}\t{{volume}}')
        if not o:
            self.title.set_text('Rien en lecture'); self.sub.set_text('Choisis un album'); self.state.set_text('')
            self.bplay.set_label(I['play']); self.set_cover(None); self.bars = [0] * 24; self.viz.queue_draw(); self.paroles_aucune(); return True
        st, ti, ar, al, art, pos, ln, url, vol = (o.split('\t') + [''] * 9)[:9]
        path = urllib.parse.unquote(url[7:]) if url.startswith('file://') else ''
        self.cle = path or (url if 'open.spotify.com/track/' in url else f'{ar} — {ti}'); self.coeur()
        self.title.set_text(ti or os.path.splitext(os.path.basename(path))[0] or 'Sans titre')
        self.sub.set_text(' · '.join(x for x in (ar, al) if x) or os.path.basename(os.path.dirname(path)))
        self.state.set_text({'Playing': 'En lecture', 'Paused': 'En pause'}.get(st, st))
        self.bplay.set_label(I['pause'] if st == 'Playing' else I['play'])
        cover = urllib.parse.unquote(art[7:]) if art.startswith('file://') else None
        if not (cover and os.path.isfile(cover)) and path:
            cover = '%s/%s.jpg' % (CACHE, hashlib.md5(os.path.dirname(path).encode()).hexdigest()[:16])
        self.set_cover(cover)
        try: p, L = float(pos) / 1e6, float(ln) / 1e6
        except ValueError: p = L = 0
        if L > 0 and L != self.L: self.L = L; self.prog.set_range(0, L)
        if self.seek is None: self.prog.set_value(p)
        self.t0.set_text(fmt(p)); self.t1.set_text(fmt(L)); self.p_now = p; self.p_t = time.time(); self.joue = (st == 'Playing')
        kp = (ar, ti or os.path.splitext(os.path.basename(path))[0], al, int(L))
        if kp != self.ly_key: self.ly_key = kp; self.charge_paroles(*kp)
        if vol and time.time() - self.vol_t > 1:
            try: self.vol.set_value(float(vol))
            except ValueError: pass
        lp = pc('loop'); self.toggle(self.bshuf, pc('shuffle') == 'On')
        self.toggle(self.brep, lp in ('Playlist', 'Track')); self.brep.set_label(I['rep1'] if lp == 'Track' else I['rep'])
        if st != 'Playing': self.bars = [0] * 24; self.viz.queue_draw()
        return True
    # ── paroles ──
    def bascule_paroles(self, *_):
        self.ly_rev.set_reveal_child(not self.ly_rev.get_reveal_child()); self.ly_cur = -1
    def paroles_aucune(self):
        if self.ly_key is None: return
        self.ly_key = None; self.ly_times = []; self.ly_texts = []; self.ly_labels = []
        self.blyr.hide(); self.ly_rev.set_reveal_child(False)
    def charge_paroles(self, ar, ti, al, L):
        self.ly_times = []; self.ly_texts = []; self.ly_labels = []; self.blyr.hide(); self.ly_rev.set_reveal_child(False)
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
        try: _ref, rep = PA.refrain([t if t != '♪' else '' for t in textes])
        except Exception: rep = ()
        for i, t in enumerate(textes):
            l = Gtk.Label(label=t); l.set_line_wrap(True); l.set_justify(Gtk.Justification.CENTER); l.set_xalign(0.5)
            c = l.get_style_context(); c.add_class('ly-ligne')
            if i in rep: c.add_class('ly-ref')
            eb = Gtk.EventBox(); eb.add(l); eb.set_above_child(True)
            if self.ly_times: eb.connect('button-press-event', lambda _w, _e, i=i: self.saute_a(i))
            self.ly_box.pack_start(eb, False, False, 0); self.ly_labels.append(l)
        self.ly_box.show_all(); self.ly_cur = -1
        self.ly_src.set_text('%s%s' % (r.get('source', ''), ' · clic sur une ligne = y aller' if self.ly_times else ' · non synchronisées'))
        self.blyr.show()
    def saute_a(self, i):
        if i < len(self.ly_times): run('position', str(int(self.ly_times[i]))); self.p_now = self.ly_times[i]; self.p_t = time.time(); self.ly_cur = -1
    def tick_paroles(self):
        if self.done: return False
        if self.ly_times and self.ly_rev.get_reveal_child() and self.ly_labels:
            pos = self.p_now + ((time.time() - self.p_t) if self.joue else 0)
            idx = bisect.bisect_right(self.ly_times, pos + 0.2) - 1
            if idx != self.ly_cur:
                self.ly_cur = idx
                for i, l in enumerate(self.ly_labels):
                    c = l.get_style_context(); c.remove_class('ly-now'); c.remove_class('ly-near')
                    if i == idx: c.add_class('ly-now')
                    elif abs(i - idx) == 1: c.add_class('ly-near')
                if idx >= 0: self.defile_vers(idx)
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
    def quit(self, *_):
        if self.done: return False
        self.done = True
        if self.cava:
            try: self.cava.kill()
            except Exception: pass
        try: os.remove(PID)
        except Exception: pass
        Gtk.main_quit(); return False
w = NP(); w.show_all(); w.update(); GLib.timeout_add(500, w.update)
for sg in (signal.SIGTERM, signal.SIGINT): GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sg, w.quit)
Gtk.main()
