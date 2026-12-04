#!/usr/bin/env python3
# Platine vinyle sur le bureau : pochette en cours + disque qui tourne pendant la lecture
# Style néon (le seul gardé le 17/11) — couleur = couleur Cava · clic droit = Super+Z → Cava et platine
import os, sys, signal, subprocess, hashlib, urllib.parse, math, time, fcntl
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
import cairo
try:
    gi.require_version('GtkLayerShell', '0.1'); from gi.repository import GtkLayerShell; LS = True
except Exception:
    LS = False

HOME = os.path.expanduser('~'); U = HOME + '/.config/hypr/UserScripts'
sys.path.insert(0, U)
try:
    from CavaLiquide import conf as cava_conf, palette
except Exception:
    cava_conf = palette = None
CONF = U + '/bureau.conf'; CACHE = HOME + '/.cache/album-covers'
PID = '/tmp/platine-%d.pid' % os.getuid()
P = ['playerctl', '-p', 'mpv,%any']
DBL = getattr(Gdk.EventType, 'DOUBLE_BUTTON_PRESS', None) or getattr(Gdk.EventType, '_2BUTTON_PRESS', None)

def conf():
    d = {'platine_pos': 'bas-droite', 'platine_taille': 'moyenne'}
    try:
        for l in open(CONF, encoding='utf-8'):
            if '=' in l:
                k, v = l.strip().split('=', 1); d[k] = v
    except Exception:
        pass
    return d

def pc(*a):
    try: return subprocess.run(P + list(a), capture_output=True, text=True, timeout=1).stdout.strip()
    except Exception: return ''

def spawn(cmd):
    subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2); cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()

# Dimensions de base (taille "moyenne")
BW, BH = 780, 340
SIZES = {'petite': 0.7, 'moyenne': 1.0, 'grande': 1.3}
PLINTH = (300, 150, 450, 150)    # x, y, w, h du dessus de la platine
REC = (500, 225, 170, 62)        # centre x, centre y, rayon x, rayon y
LABEL = 0.30                     # rayon de l'étiquette / rayon du disque
PIVOT = (708, 172)

W_NEON, H_NEON = 300, 345        # taille du style néon (le seul gardé, 17/11)
NBARRES = 16
CAVA_CONF = HOME + '/.cache/cava-platine.conf'


def couleur_cava():
    try: cs = palette(cava_conf(), pour_waybar=True) if palette else None
    except Exception: cs = None
    return cs[0] if cs else (0.03, 0.73, 0.66)


def texte(cr, t, x, y, taille, rgba, gras=False, maxw=9999, centre=False):
    cr.select_font_face('Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if gras else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(taille); t = t or ''
    while t and cr.text_extents(t)[4] > maxw: t = t[:-2] + '…' if not t.endswith('…') else t[:-2] + '…'
    w = cr.text_extents(t)[4]
    cr.move_to(x - w / 2 if centre else x, y); cr.set_source_rgba(*rgba); cr.show_text(t)



class Platine(Gtk.Window):
    def __init__(self):
        super().__init__(title='Platine')
        c = conf(); self.s = SIZES.get(c.get('platine_taille'), 1.0); pos = c.get('platine_pos', 'bas-droite')
        self.W, self.H = W_NEON, H_NEON
        v = self.get_screen().get_rgba_visual()
        if v: self.set_visual(v)
        self.set_app_paintable(True)
        self.set_size_request(int(self.W * self.s), int(self.H * self.s))
        if LS:
            GtkLayerShell.init_for_window(self); GtkLayerShell.set_namespace(self, 'platine')
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
            E = GtkLayerShell.Edge
            anchors = {'bas-droite': (E.BOTTOM, E.RIGHT), 'bas-gauche': (E.BOTTOM, E.LEFT), 'bas-centre': (E.BOTTOM,),
                       'haut-droite': (E.TOP, E.RIGHT), 'haut-gauche': (E.TOP, E.LEFT), 'centre': ()}
            for e in anchors.get(pos, (E.BOTTOM, E.RIGHT)):
                GtkLayerShell.set_anchor(self, e, True)
                GtkLayerShell.set_margin(self, e, 70 if e == E.TOP else 40)
            try: GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)
            except Exception: pass
        else:
            self.set_decorated(False)
        prov = Gtk.CssProvider(); prov.load_from_data(b'window { background-color: transparent; }')
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), prov, 800)
        self.area = Gtk.DrawingArea(); self.add(self.area)
        self.area.connect('draw', self.draw)
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.area.connect('button-press-event', self.click)
        self.playing = False; self.angle = 0.0; self.arm = 0.0
        self.cover = None; self.old = None; self.fade = 1.0; self.cover_path = 0
        self.title = ''; self.artist = ''; self.pos = 0; self.len = 0; self.zones = {}
        self.c = couleur_cava(); self.niv = [0.0] * NBARRES; self.cible = [0.0] * NBARRES; self.proc = None; self.buf = b''
        self.lancer_cava()
        self.anim = None; self.last = time.monotonic()
        self.update(); GLib.timeout_add(1000, self.update)
        self.connect('destroy', self.quit)

    # ---------- données ----------
    def load(self, path):
        if not (path and os.path.isfile(path)): return None
        try:
            p = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 512, 512, True)
            n = min(p.get_width(), p.get_height())
            return p.new_subpixbuf((p.get_width() - n) // 2, (p.get_height() - n) // 2, n, n).copy()
        except Exception:
            return None

    def update(self):
        o = pc('metadata', '--format', '{{status}}\t{{title}}\t{{artist}}\t{{mpris:artUrl}}\t{{xesam:url}}\t{{position}}\t{{mpris:length}}')
        st, ti, ar, art, url, po, ln = (o.split('\t') + [''] * 7)[:7]
        try: self.pos, self.len = float(po or 0), float(ln or 0)
        except ValueError: self.pos, self.len = 0, 0
        self.c = couleur_cava()
        path = urllib.parse.unquote(url[7:]) if url.startswith('file://') else ''
        cov = urllib.parse.unquote(art[7:]) if art.startswith('file://') else None
        if not (cov and os.path.isfile(cov)) and path:
            cov = '%s/%s.jpg' % (CACHE, hashlib.md5(os.path.dirname(path).encode()).hexdigest()[:16])
        if not o: cov = None
        if cov != self.cover_path:
            self.cover_path = cov; self.old = self.cover; self.cover = self.load(cov); self.fade = 0.0
        self.title = ti or os.path.splitext(os.path.basename(path))[0]
        self.artist = ar or os.path.basename(os.path.dirname(path))
        self.playing = (st == 'Playing')
        self.kick()
        return True

    def kick(self):
        if self.anim is None:
            self.last = time.monotonic(); self.anim = GLib.timeout_add(66, self.tick)

    def tick(self):
        now = time.monotonic(); dt = min(0.1, now - self.last); self.last = now
        target = 1.0 if self.playing else 0.0
        self.arm += (target - self.arm) * min(1, dt * 3)
        if self.playing: self.angle = (self.angle + dt * 2 * math.pi * 33.3 / 60) % (2 * math.pi)
        if self.fade < 1: self.fade = min(1.0, self.fade + dt * 2)
        if self.playing: self.pos += dt * 1e6
        self.niv = [a + (b - a) * min(1, dt * 12) for a, b in zip(self.niv, self.cible if self.playing else [0.0] * NBARRES)]
        self.area.queue_draw()
        busy = self.playing or self.fade < 1 or abs(target - self.arm) > 0.01
        if not busy: self.anim = None
        return busy

    # ---------- dessin ----------
    # ---------- cava (barres et halo qui suivent la musique) ----------
    def lancer_cava(self):
        try:
            open(CAVA_CONF, 'w').write('[general]\nbars = %d\nframerate = 25\nsleep_timer = 2\n'
                '[output]\nmethod = raw\nraw_target = /dev/stdout\ndata_format = ascii\nascii_max_range = 1000\n'
                'bar_delimiter = 59\nframe_delimiter = 10\n[smoothing]\nnoise_reduction = 70\n' % NBARRES)
            self.proc = subprocess.Popen(['cava', '-p', CAVA_CONF], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except Exception:
            self.proc = None; return False
        fd = self.proc.stdout.fileno(); fcntl.fcntl(fd, fcntl.F_SETFL, fcntl.fcntl(fd, fcntl.F_GETFL) | os.O_NONBLOCK)
        GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, self.lire_cava)
        return False

    def lire_cava(self, fd, cond):
        try: data = os.read(fd, 65536)
        except BlockingIOError: return True
        except OSError: data = b''
        if not data: GLib.timeout_add_seconds(3, self.lancer_cava); return False
        self.buf += data; l = self.buf.split(b'\n'); self.buf = l[-1]
        if len(l) > 1:
            try: v = [int(x) / 1000 for x in l[-2].decode().strip(';').split(';') if x]
            except ValueError: v = []
            if v: self.cible = (v + [0.0] * NBARRES)[:NBARRES]
        return True

    # ---------- dessin ----------
    def disque(self, cr, cx, cy, r, halo=0.0):
        rr, g, b = self.c
        if halo:
            for k in range(6, 0, -1):
                cr.arc(cx, cy, r + k * 4 * (0.6 + halo), 0, 2 * math.pi)
                cr.set_source_rgba(rr, g, b, 0.05 + 0.05 * halo); cr.fill()
        cr.arc(cx, cy, r + 3, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, 0.45); cr.fill()
        cr.arc(cx, cy, r, 0, 2 * math.pi); cr.set_source_rgb(0.05, 0.05, 0.06); cr.fill()
        cr.set_line_width(1.1)
        for k in range(1, 22):
            rk = r * (1 - k * 0.032)
            if rk <= r * 0.36: break
            cr.arc(cx, cy, rk, 0, 2 * math.pi); gg = 0.13 if k % 2 else 0.09; cr.set_source_rgb(gg, gg, gg + 0.01); cr.stroke()
        for a0 in (200, 20):                                   # reflets fixes
            cr.move_to(cx, cy); cr.arc(cx, cy, r, math.radians(a0), math.radians(a0 + 28)); cr.close_path()
            cr.set_source_rgba(1, 1, 1, 0.06); cr.fill()
        if halo:
            cr.arc(cx, cy, r, 0, 2 * math.pi); cr.set_line_width(3); cr.set_source_rgb(rr, g, b); cr.stroke()
        lr = r * 0.34
        cr.save(); cr.translate(cx, cy); cr.rotate(self.angle); cr.arc(0, 0, lr, 0, 2 * math.pi); cr.clip()
        src = self.cover or self.old
        if src is not None:
            sc = 2 * lr / src.get_width(); cr.scale(sc, sc)
            Gdk.cairo_set_source_pixbuf(cr, src, -src.get_width() / 2, -src.get_height() / 2); cr.paint()
        else:
            cr.set_source_rgb(rr, g, b); cr.paint()
        cr.restore()
        cr.arc(cx, cy, 4, 0, 2 * math.pi); cr.set_source_rgb(0.9, 0.9, 0.92); cr.fill()
        self.zones['disque'] = (cx, cy, r)

    def barres(self, cr, x, yb, n, larg, ecart, hmax):
        rr, g, b = self.c
        for i in range(n):
            v = self.niv[i * NBARRES // n] if self.playing else 0
            h = max(3, hmax * min(1, v)); rrect(cr, x + i * (larg + ecart), yb - h, larg, h, 2)
            cr.set_source_rgba(rr, g, b, 0.92); cr.fill()

    def draw_neon(self, cr):
        rr, g, b = self.c; W = self.W
        moy = sum(self.niv) / NBARRES if self.playing else 0
        self.disque(cr, W / 2, 140, 108, halo=0.25 + min(1, moy * 2.5))
        n, larg, ec = 15, 5, 4; x0 = W / 2 - (n * (larg + ec) - ec) / 2
        self.barres(cr, x0, 300, n, larg, ec, 34)
        for k, a in ((3, 0.25), (0, 1)):                        # titre lumineux
            texte(cr, self.title, W / 2, 324, 18, (rr, g, b, 0.35) if k else (0.95, 1, 1, a), True, W - 30, True)
        texte(cr, self.artist, W / 2, 342, 13, (0.84, 0.96, 0.95, 0.9), False, W - 30, True)

    def draw(self, w, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        cr.scale(self.s, self.s)
        self.zones = {}; self.draw_neon(cr)

    # ---------- clics ----------
    def click(self, w, ev):
        x, y = ev.x / self.s, ev.y / self.s
        if ev.button == 3:
            spawn(['python3', U + '/Bureau.py', 'perso', 'cava']); return True     # clic droit = réglages Cava et platine
        if ev.button != 1: return False
        return self.click_style(ev, x, y)

    def click_style(self, ev, x, y):
        def dans(z):
            if z is None: return False
            if len(z) == 3: return (x - z[0]) ** 2 + (y - z[1]) ** 2 <= z[2] ** 2
            return z[0] <= x <= z[0] + z[2] and z[1] <= y <= z[1] + z[3]
        Z = self.zones
        if DBL is not None and ev.type == DBL and dans(Z.get('disque')):
            spawn([U + '/AlbumPicker.sh']); return True
        if ev.type != Gdk.EventType.BUTTON_PRESS: return True
        for k, cmd in (('prev', 'previous'), ('next', 'next'), ('play', 'play-pause')):
            if dans(Z.get(k)): subprocess.Popen(P + [cmd]); GLib.timeout_add(250, self.update); return True
        if dans(Z.get('disque')): subprocess.Popen(P + ['play-pause']); GLib.timeout_add(250, self.update)
        return True

    def quit(self, *_):
        try: self.proc and self.proc.terminate()
        except Exception: pass
        try: os.remove(PID)
        except Exception: pass
        Gtk.main_quit(); return False

if __name__ == '__main__':
    if os.path.exists(PID):
        try:
            os.kill(int(open(PID).read().strip()), 0); sys.exit(0)   # déjà lancée
        except (ProcessLookupError, ValueError, PermissionError):
            pass
    open(PID, 'w').write(str(os.getpid()))
    w = Platine(); w.show_all()
    for sg in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sg, w.quit)
    Gtk.main()
