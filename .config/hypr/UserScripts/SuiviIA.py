#!/usr/bin/env python3
"""💬 Questions de suivi à l'IA locale, sous l'explication ou la vérification (module partagé).
Utilisé par Revisions.py, Reseau.py, Web.py, Logs.py, CryptoAtelier.py. Rien ne quitte ton PC (Ollama).
La zone apparaît quand le bouton « Expliquer avec mon IA locale » apparaît, et se vide quand on change de question.
Entrée = envoyer · l'IA se souvient de l'exercice, de l'explication et de tes questions précédentes."""
import threading


def creer(at, Gtk, GLib, contexte, explication, suivre):
    """contexte() : texte de l'exercice · explication() : texte déjà donné par l'IA (ou "") · suivre : bouton dont la visibilité commande la zone"""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    rep = Gtk.Label(xalign=0); rep.set_line_wrap(True); rep.set_selectable(True); rep.set_no_show_all(True)
    ligne = Gtk.Box(spacing=8)
    ent = Gtk.Entry(); ent.set_placeholder_text("💬 Pose une question à l'IA sur cet exercice (Entrée)…")
    btn = Gtk.Button(label="💬 Demander")
    ligne.pack_start(ent, True, True, 0); ligne.pack_start(btn, False, False, 0)
    box.pack_start(rep, False, False, 0); box.pack_start(ligne, False, False, 0)
    ent.show(); btn.show(); ligne.show()
    box.set_no_show_all(True); box.set_visible(False)
    st = {"hist": [], "flux": None}

    def reset():
        if st["flux"]: st["flux"]["stop"] = True
        st["flux"] = None; st["hist"] = []
        rep.set_text(""); rep.hide(); ent.set_text(""); btn.set_label("💬 Demander")

    def sync(*_):
        voir = suivre.get_visible()
        if not voir: reset()
        box.set_visible(voir)
    suivre.connect("notify::visible", sync)

    def morceau(f, q, x):
        if st["flux"] is f: rep.set_text("💬 " + q + "\n\n🧠 " + x)
        return False

    def fin(f, t, err, q=""):
        if st["flux"] is not f: return False
        st["flux"] = None; btn.set_label("💬 Demander")
        if err: rep.set_text("⚠️ " + err)
        elif t.strip():
            st["hist"] = (st["hist"] + [{"role": "user", "content": q}, {"role": "assistant", "content": t.strip()}])[-8:]
            rep.set_text("💬 " + q + "\n\n🧠 " + t.strip())
        return False

    def envoyer(*_):
        if st["flux"]: st["flux"]["stop"] = True; return
        q = ent.get_text().strip()
        if not q: return
        msgs = [{"role": "user", "content": contexte() + "\n(Je vais te poser des questions de suivi : réponds simplement, en français, en 8 lignes maximum.)"}]
        e = (explication() or "").strip()
        msgs.append({"role": "assistant", "content": e or "D'accord, pose-moi tes questions."})
        msgs += st["hist"]; msgs.append({"role": "user", "content": q})
        f = {"stop": False}; st["flux"] = f
        ent.set_text(""); rep.set_text("💬 " + q + "\n\n🧠 L'IA réfléchit… (quelques secondes sur le processeur)"); rep.show(); btn.set_label("⏹ Arrêter")

        def travail():
            if not at.ollama_pret(): GLib.idle_add(fin, f, "", "Ollama ne répond pas. Lance-le avec :  ollama serve", q); return
            try:
                t = at.discuter(msgs, at.modele_ia(), lambda x: GLib.idle_add(morceau, f, q, x), lambda: f["stop"])
                GLib.idle_add(fin, f, t, "", q)
            except Exception as ex:
                GLib.idle_add(fin, f, "", str(ex), q)
        threading.Thread(target=travail, daemon=True).start()

    ent.connect("activate", envoyer); btn.connect("clicked", envoyer)
    box.reset = reset
    sync()
    return box
