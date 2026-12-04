#!/usr/bin/env python3
"""Petit pont vers mpv (socket /tmp/mpv-sica.sock) : file d'attente, ajout, retrait.
   Utilisé par Lecteur.py et NowPlaying.py. mpv doit avoir été lancé avec --input-ipc-server (AlbumPicker, J'aime, IA le font)."""
import socket, json, subprocess
SOCK = '/tmp/mpv-sica.sock'
MPV = ['mpv', '--no-video', '--title=AlbumPicker', '--input-ipc-server=' + SOCK]

def commande(*cmd, timeout=0.5):
    """→ (réussi, données). (False, None) si mpv n'est pas lancé avec le socket."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(timeout); s.connect(SOCK)
    except OSError:
        return False, None
    try:
        s.sendall((json.dumps({'command': list(cmd)}) + '\n').encode()); buf = b''
        while True:
            try: chunk = s.recv(65536)
            except OSError: return False, None
            if not chunk: return False, None
            buf += chunk
            while b'\n' in buf:
                ligne, buf = buf.split(b'\n', 1)
                try: d = json.loads(ligne)
                except ValueError: continue
                if 'error' in d: return d['error'] == 'success', d.get('data')
    finally:
        s.close()

def playlist():
    """liste des entrées de la file (dicts filename / current / title…) ou None si mpv n'est pas là"""
    ok, d = commande('get_property', 'playlist')
    return d if ok and isinstance(d, list) else None

def nb_titres():
    ok, n = commande('get_property', 'playlist-count')
    return n if ok and isinstance(n, int) else 0

def lancer_mpv(*args):
    subprocess.Popen(['setsid', '-f'] + MPV + list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def ajouter(chemins):
    """ajoute des fichiers à la file ; si mpv ne tourne pas, le lance avec eux"""
    chemins = list(chemins)
    if not chemins: return
    if commande('get_property', 'pid')[0]:
        for i, c in enumerate(chemins):
            commande('loadfile', c, 'append-play' if i == 0 else 'append')
    else:
        lancer_mpv(*chemins)

def charger_liste(m3u, remplacer=True):
    if commande('get_property', 'pid')[0]: commande('loadlist', m3u, 'replace' if remplacer else 'append')
    else: lancer_mpv('--playlist=' + m3u)

def nom_piste(e):
    import os
    t = e.get('title')
    return t if t else os.path.splitext(os.path.basename(e.get('filename', '')))[0]

def album_piste(e):
    import os
    f = e.get('filename', '')
    return os.path.basename(os.path.dirname(f)) if f.startswith('/') else ''
