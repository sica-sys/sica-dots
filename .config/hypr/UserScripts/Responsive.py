"""📐 Fenêtres qui s'adaptent à leur taille, en direct (pour mes fenêtres GTK : Notes d'abord, puis les autres).

Deux outils :
  Rangee(espace)  → remplace une rangée de boutons Gtk.Box : les boutons PASSENT À LA LIGNE quand la place manque
                    (une Gtk.Box empêche la fenêtre de rétrécir et coupe ce qui dépasse). Garde pack_start / pack_end.
  replier(win, panneau, seuil, bouton)
                  → cache un panneau (ex. la liste des notes) quand la fenêtre fait moins de « seuil » pixels de large,
                    le remontre quand on agrandit. Le bouton (☰) permet de l'ouvrir / fermer à la main quand c'est étroit.
"""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

class Rangee(Gtk.Container):
    """rangée de boutons qui coule comme du texte : chaque bouton garde sa taille, passe à la ligne s'il n'y a plus de place.
    S'utilise comme une Gtk.Box : pack_start / pack_end (pack_end = groupe de fin, même ordre visuel qu'une Box)."""
    __gtype_name__ = "SicaRangee"
    # valeurs par défaut AU NIVEAU DE LA CLASSE : GTK interroge la rangée (forall, tailles) pendant sa création,
    # avant que __init__ ait fini → sans elles : AttributeError en boucle, puis plantage quand on redimensionne beaucoup
    debut = (); fin = (); esp = 6; bord = 0

    def __init__(self, spacing=6):
        super().__init__(); self.set_has_window(False)
        self.esp = spacing; self.debut = []; self.fin = []; self.bord = 0

    # ── ajout / retrait
    def pack_start(self, w, *_): self.debut = list(self.debut) + [w]; w.set_parent(self); self.queue_resize()
    def pack_end(self, w, *_): self.fin = [w] + list(self.fin); w.set_parent(self); self.queue_resize()
    def do_add(self, w): self.pack_start(w)
    def do_remove(self, w):
        self.debut = [x for x in self.debut if x is not w]; self.fin = [x for x in self.fin if x is not w]
        w.unparent(); self.queue_resize()
    def do_forall(self, internes, cb, *data):
        for w in list(self.debut + self.fin): cb(w, *data)
    def set_border_width(self, n): self.bord = n; self.queue_resize()
    def get_children(self): return list(self.debut + self.fin)

    # ── calcul de la place
    def _enfants(self): return [w for w in self.debut + self.fin if w.get_visible()]
    def _lignes(self, largeur):
        """répartit les boutons en lignes pour une largeur donnée → [(hauteur, [(widget, l, h)])]"""
        lignes, cour, x, hmax = [], [], 0, 0
        for w in self._enfants():
            l = w.get_preferred_width()[1]; h = w.get_preferred_height()[1]
            if cour and x + self.esp + l > largeur: lignes.append((hmax, cour)); cour, x, hmax = [], 0, 0
            x += (self.esp if cour else 0) + l; hmax = max(hmax, h); cour.append((w, l, h))
        if cour: lignes.append((hmax, cour))
        return lignes
    def do_get_request_mode(self): return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH
    def do_get_preferred_width(self):
        en = self._enfants()
        mini = max([w.get_preferred_width()[0] for w in en] or [0]) + 2 * self.bord
        nat = sum(w.get_preferred_width()[1] for w in en) + self.esp * max(0, len(en) - 1) + 2 * self.bord
        return mini, nat
    def do_get_preferred_height_for_width(self, largeur):
        ls = self._lignes(max(1, largeur - 2 * self.bord))
        h = sum(x[0] for x in ls) + self.esp * max(0, len(ls) - 1) + 2 * self.bord
        return h, h
    def do_get_preferred_height(self):
        return self.do_get_preferred_height_for_width(self.do_get_preferred_width()[1])
    def do_get_preferred_width_for_height(self, _h): return self.do_get_preferred_width()
    def do_size_allocate(self, a):
        self.set_allocation(a)
        larg = max(1, a.width - 2 * self.bord); y = a.y + self.bord
        for hl, ligne in self._lignes(larg):
            x = a.x + self.bord
            for w, l, h in ligne:
                r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = x, y + (hl - h) // 2, l, h
                w.size_allocate(r); x += l + self.esp
            y += hl + self.esp


def replier(win, panneau, seuil=700, bouton=None):
    """cache « panneau » sous « seuil » px de large (en direct) ; « bouton » (ToggleButton ☰) l'ouvre à la main"""
    etat = {"etroit": None, "force": False}

    def appliquer():
        visible = (not etat["etroit"]) or etat["force"]
        panneau.set_visible(visible)
        if bouton is not None:
            bouton.set_visible(bool(etat["etroit"]))
            if bouton.get_active() != visible: bouton.handler_block_by_func(bascule); bouton.set_active(visible); bouton.handler_unblock_by_func(bascule)

    def taille(_w, alloc):
        etroit = alloc.width < seuil
        if etroit != etat["etroit"]:
            etat["etroit"] = etroit
            if not etroit: etat["force"] = False
            GLib.idle_add(lambda: (appliquer(), False)[1])       # jamais pendant le calcul de la taille

    def bascule(b):
        etat["force"] = b.get_active(); appliquer()

    if bouton is not None:
        bouton.set_no_show_all(True); bouton.connect("toggled", bascule)
    win.connect("size-allocate", taille)
    return etat


def colonnes(grille, seuil, n_etroit=1):
    """📐 grille Gtk.Grid : sa disposition d'origine si elle a la place (largeur ≥ seuil), sinon n_etroit colonnes
    (ordre de lecture gardé). À appeler une fois la grille remplie ; marche aussi si la grille est reconstruite."""
    orig = [(c, grille.child_get_property(c, "left-attach"), grille.child_get_property(c, "top-attach"),
             grille.child_get_property(c, "width"), grille.child_get_property(c, "height")) for c in grille.get_children()]
    orig.sort(key=lambda x: (x[2], x[1]))
    etat = {"etroit": None}

    def poser(etroit):
        for c, *_ in orig: grille.remove(c)
        for i, (c, l, t, w, h) in enumerate(orig):
            if etroit: grille.attach(c, i % n_etroit, i // n_etroit, 1, 1)
            else: grille.attach(c, l, t, w, h)
        return False

    def taille(_w, a):
        etroit = a.width < seuil
        if etroit != etat["etroit"]:
            etat["etroit"] = etroit; GLib.idle_add(poser, etroit)
    grille.connect("size-allocate", taille)


def empiler(boite, seuil):
    """📐 Gtk.Box horizontale qui se met à la verticale (éléments l'un sous l'autre) sous « seuil » px de large"""
    etat = {"etroit": None}

    def taille(_w, a):
        etroit = a.width < seuil
        if etroit != etat["etroit"]:
            etat["etroit"] = etroit
            GLib.idle_add(lambda: (boite.set_orientation(Gtk.Orientation.VERTICAL if etroit else Gtk.Orientation.HORIZONTAL), False)[1])
    boite.connect("size-allocate", taille)
