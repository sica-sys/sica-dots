#!/usr/bin/env python3
"""💿 Bibliothèque : tous les albums (grille ou liste) + tous les titres + recherche, en un seul morceau de fenêtre.
   Utilisé dans l'onglet ♪ Albums du Lecteur (Lecteur.py). Même index, mêmes pochettes et même lecture que Albums.py :
   ~/.cache/album-covers/index.txt (refait tout seul quand un dossier de ta musique change) · pochettes.txt · mpv sur /tmp/mpv-sica.sock"""
import os, re, hashlib, subprocess, time
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib, GdkPixbuf, Pango

HOME = os.path.expanduser('~'); U = HOME + '/.config/hypr/UserScripts'
CACHE = HOME + '/.cache/album-covers'; INDEX = CACHE + '/index.txt'; MAP = CACHE + '/pochettes.txt'; RECENTS = CACHE + '/recents.txt'
EXT_AUDIO = ('.mp3', '.flac', '.ogg', '.opus', '.m4a', '.wav', '.webm', '.aac', '.wma', '.mka', '.alac', '.aif', '.aiff')
V = Gtk.Orientation.VERTICAL


def dossier_musique():
    try: m = subprocess.run(['xdg-user-dir', 'MUSIC'], capture_output=True, text=True).stdout.strip()
    except Exception: m = ''
    return m if m and os.path.isdir(m) else HOME + '/Music'


MUSIC = dossier_musique()


def index_perime():
    try: t = os.path.getmtime(INDEX)
    except OSError: return True
    for r, _ds, _fs in os.walk(MUSIC, followlinks=True):
        try:
            if os.path.getmtime(r) > t: return True
        except OSError: pass
    return False


def reindexer():
    """relit le dossier musique (nouveaux sons / albums) ; les pochettes des nouveaux albums se font en arrière-plan"""
    fs = []
    for r, _ds, nf in os.walk(MUSIC, followlinks=True):
        fs += [os.path.join(r, n) for n in nf if n.lower().endswith(EXT_AUDIO)]
    fs.sort(key=str.lower); os.makedirs(CACHE, exist_ok=True)
    open(INDEX + '.t', 'w', encoding='utf-8').write('\n'.join(fs) + ('\n' if fs else '')); os.replace(INDEX + '.t', INDEX)
    subprocess.Popen(['bash', U + '/AlbumPicker.sh', '--cache'], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def lire_index():
    try: fs = [l.rstrip('\n') for l in open(INDEX, encoding='utf-8') if l.strip()]
    except OSError: fs = []
    dirs = {}
    for f in fs: dirs.setdefault(os.path.dirname(f), []).append(f)
    return fs, dirs


def lire_pochettes():
    m = {}
    try:
        for l in open(MAP, encoding='utf-8'):
            if '\t' in l: d, c = l.rstrip('\n').split('\t', 1); m[d] = c
    except OSError: pass
    return m


def pochette(d, carte):
    c = carte.get(d)
    if c and os.path.isfile(c): return c
    c = '%s/%s.jpg' % (CACHE, hashlib.md5(d.encode()).hexdigest()[:16])
    return c if os.path.isfile(c) else None


def nom_dossier(d): return 'Titres en vrac' if d == MUSIC else os.path.basename(d.rstrip('/')) or d


def noter_recent(d):
    try: L = [l.strip() for l in open(RECENTS, encoding='utf-8') if l.strip()]
    except OSError: L = []
    L = [d] + [x for x in L if x != d]
    try: open(RECENTS, 'w', encoding='utf-8').write('\n'.join(L[:12]) + '\n')
    except OSError: pass


def _mpv(args):
    subprocess.run(['pkill', '-f', 'mpv.*--no-video']); time.sleep(0.2)
    subprocess.Popen(['setsid', '-f', 'mpv', '--no-video', '--title=AlbumPicker', '--input-ipc-server=/tmp/mpv-sica.sock'] + args,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def jouer_dossier(d): _mpv([d]); noter_recent(d)


def jouer_titre(f):
    d = os.path.dirname(f); pl = '/tmp/albumpicker-%d.m3u' % os.getuid()
    audio = re.compile(r'.*\.(mp3|flac|ogg|opus|m4a|wav|webm|aac|wma|mka|alac|aiff?)$', re.I)
    fs = sorted(x for x in (os.path.join(d, n) for n in os.listdir(d)) if audio.match(x) and os.path.isfile(x))
    if f in fs: fs = fs[fs.index(f):]
    open(pl, 'w', encoding='utf-8').write('\n'.join(fs) + '\n'); _mpv(['--playlist=' + pl]); noter_recent(d)


class Bibliotheque(Gtk.Box):
    """apres_lecture() est appelé quand un album ou un titre démarre (le Lecteur repasse sur la file d'attente)"""
    def __init__(self, apres_lecture=None):
        super().__init__(orientation=V, spacing=8)
        self.apres = apres_lecture or (lambda: None); self.vue = 'albums'; self.mode = 'grille'; self.q = ''; self.a_charger = []
        if index_perime(): reindexer()
        self.fs, self.dirs = lire_index(); self.carte = lire_pochettes()
        self.noms = sorted(self.dirs, key=lambda d: nom_dossier(d).lower())
        haut = Gtk.Box(spacing=6); self.pack_start(haut, False, False, 0); self.navs = {}
        for cle, lab in (('albums', '💿  Albums'), ('titres', '♪  Tous les titres')):
            b = self.bouton(lab, lambda _b, c=cle: self.va(c)); self.navs[cle] = b; haut.pack_start(b, False, False, 0)
        self.b_mode = self.bouton('▦ / ☰', self.bascule_mode, 'Grille ou liste'); haut.pack_start(self.b_mode, False, False, 0)
        self.entree = Gtk.SearchEntry(placeholder_text='🔍  Chercher…'); self.entree.connect('search-changed', self.cherche)
        haut.pack_start(self.entree, True, True, 0)
        self.contenu = Gtk.Box(orientation=V); self.pack_start(self.contenu, True, True, 0)
        self.montrer()

    def bouton(self, lab, cb, tip=None):
        b = Gtk.Button(label=lab); b.set_relief(Gtk.ReliefStyle.NONE); b.get_style_context().add_class('tab')
        if tip: b.set_tooltip_text(tip)
        b.connect('clicked', cb); return b

    def va(self, cle): self.vue = cle; self.montrer()
    def bascule_mode(self, *_): self.mode = 'liste' if self.mode == 'grille' else 'grille'; self.montrer()
    def cherche(self, e): self.q = e.get_text().strip().lower(); self.montrer()
    def ok(self, d): return not self.q or self.q in nom_dossier(d).lower()

    def montrer(self):
        for c in self.contenu.get_children(): self.contenu.remove(c)
        self.a_charger = []
        for k, b in self.navs.items():
            c = b.get_style_context(); c.add_class('tab-on') if k == self.vue else c.remove_class('tab-on')
        self.b_mode.set_visible(self.vue == 'albums')
        w = self.vue_titres() if self.vue == 'titres' else self.vue_albums()
        self.contenu.pack_start(w, True, True, 0); self.contenu.show_all(); GLib.idle_add(self.charge_pochettes)

    def defile(self, w):
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); sw.set_vexpand(True); sw.add(w); return sw

    def image(self, d, taille):
        img = Gtk.Image.new_from_icon_name('audio-x-generic', Gtk.IconSize.DIALOG); img.set_pixel_size(taille)
        p = pochette(d, self.carte)
        if p: self.a_charger.append((img, p, taille))
        return img

    def charge_pochettes(self):
        n = 0
        while self.a_charger and n < 12:
            img, p, t = self.a_charger.pop(0); n += 1
            try: img.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(p, t, t, True))
            except Exception: pass
        return bool(self.a_charger)

    def vue_albums(self):
        L = [d for d in self.noms if self.ok(d)]
        if not self.noms: return Gtk.Label(label='Aucune musique trouvée dans %s' % MUSIC)
        col = Gtk.Box(orientation=V, spacing=6)
        t = Gtk.Label(label='Tous les albums (%d)' % len(L), xalign=0); t.get_style_context().add_class('muted'); col.pack_start(t, False, False, 0)
        if self.mode == 'grille':
            w = Gtk.FlowBox(); w.set_selection_mode(Gtk.SelectionMode.NONE); w.set_homogeneous(True); w.set_min_children_per_line(3)
            w.set_max_children_per_line(10); w.set_column_spacing(6); w.set_row_spacing(6); w.set_valign(Gtk.Align.START); w.set_activate_on_single_click(True)
            for d in L:
                b = Gtk.Box(orientation=V, spacing=3); b.dossier = d; b.pack_start(self.image(d, 84), False, False, 0)
                lab = Gtk.Label(label=nom_dossier(d)); lab.set_ellipsize(Pango.EllipsizeMode.END); lab.set_max_width_chars(11); lab.get_style_context().add_class('muted')
                b.pack_start(lab, False, False, 0); b.set_tooltip_text(nom_dossier(d)); w.add(b)
            w.connect('child-activated', lambda _f, c: self.joue(c.get_children()[0].dossier))
        else:
            w = Gtk.ListBox(); w.set_selection_mode(Gtk.SelectionMode.SINGLE)
            for d in L:
                row = Gtk.ListBoxRow(); row.dossier = d; bx = Gtk.Box(spacing=10); bx.pack_start(self.image(d, 36), False, False, 0)
                bx.pack_start(Gtk.Label(label=nom_dossier(d), xalign=0, ellipsize=Pango.EllipsizeMode.END), True, True, 0)
                n = Gtk.Label(label='%d titres' % len(self.dirs[d])); n.get_style_context().add_class('muted'); bx.pack_end(n, False, False, 0)
                row.add(bx); w.add(row)
            w.connect('row-activated', lambda _l, r: self.joue(r.dossier))
        col.pack_start(self.defile(w), True, True, 0); return col

    def vue_titres(self):
        lb = Gtk.ListBox(); n = plus = 0
        for f in self.fs:
            nom = os.path.splitext(os.path.basename(f))[0]; alb = nom_dossier(os.path.dirname(f))
            if self.q and self.q not in (nom + ' ' + alb).lower(): continue
            if n >= 300: plus += 1; continue
            row = Gtk.ListBoxRow(); row.fichier = f; bx = Gtk.Box(spacing=10)
            bx.pack_start(Gtk.Label(label=nom, xalign=0, ellipsize=Pango.EllipsizeMode.END), True, True, 0)
            a = Gtk.Label(label=alb, xalign=1, ellipsize=Pango.EllipsizeMode.END); a.set_max_width_chars(26); a.get_style_context().add_class('muted'); bx.pack_end(a, False, False, 0)
            row.add(bx); lb.add(row); n += 1
        lb.connect('row-activated', lambda _l, r: (jouer_titre(r.fichier), self.apres()))
        col = Gtk.Box(orientation=V, spacing=4)
        info = Gtk.Label(label='%d titres%s' % (len(self.fs), ('  ·  %d autres : affine la recherche' % plus) if plus else ''), xalign=0)
        info.get_style_context().add_class('muted'); col.pack_start(info, False, False, 0); col.pack_start(self.defile(lb), True, True, 0); return col

    def joue(self, d): jouer_dossier(d); self.apres()
