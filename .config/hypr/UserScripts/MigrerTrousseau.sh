#!/usr/bin/env bash
# 🔑 Bascule du coffre à secrets : gnome-keyring → KeePassXC (une seule fois, dans un terminal)
#   MigrerTrousseau.sh          → copie tout dans KeePassXC puis coupe gnome-keyring
#   MigrerTrousseau.sh annuler  → remet gnome-keyring comme avant
# Ton fichier ~/.local/share/keyrings/login.keyring n'est JAMAIS modifié ni supprimé.
set -u
B=$'\e[1m'; V=$'\e[32m'; J=$'\e[33m'; R=$'\e[31m'; N=$'\e[0m'
DBUS="$HOME/.local/share/dbus-1/services/org.freedesktop.secrets.service"
EXP="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/trousseau-export.json"     # en mémoire vive, effacé à la fin
qui() { busctl --user status org.freedesktop.secrets 2>/dev/null | sed -n 's/^Comm=//p'; }

if [ "${1:-}" = annuler ]; then
  rm -f "$DBUS"; systemctl --user unmask gnome-keyring-daemon.service gnome-keyring-daemon.socket
  systemctl --user start gnome-keyring-daemon.socket gnome-keyring-daemon.service
  echo "${V}✔ gnome-keyring est revenu. Désactive l'intégration Secret Service dans KeePassXC.${N}"; exit 0
fi

python3 -c 'import secretstorage' 2>/dev/null || { echo "${R}Installe d'abord : sudo apt install python3-secretstorage${N}"; exit 1; }
echo "${B}1/4 · Copie du trousseau « Connexion » (en mémoire vive)${N}"
[ "$(qui)" = gnome-keyring-d ] || [[ "$(qui)" == gnome-keyring* ]] || { echo "${J}Le coffre actuel est « $(qui) », pas gnome-keyring : rien à faire.${N}"; exit 1; }
umask 077
python3 - "$EXP" <<'PY' || exit 1
import sys, json, base64, secretstorage
b = secretstorage.dbus_init(); out = []
for c in secretstorage.get_all_collections(b):
    if c.is_locked(): c.unlock()
    if c.is_locked(): continue
    for it in c.get_all_items():
        out.append({"label": it.get_label(), "attr": it.get_attributes(), "secret": base64.b64encode(it.get_secret()).decode(),
                    "type": it.get_secret_content_type() if hasattr(it, "get_secret_content_type") else "text/plain"})
json.dump(out, open(sys.argv[1], "w")); print(f"   {len(out)} entrées copiées")
PY

echo "${B}2/4 · Arrêt de gnome-keyring${N}"
systemctl --user mask --now gnome-keyring-daemon.service gnome-keyring-daemon.socket >/dev/null 2>&1
if command -v keepassxc >/dev/null; then K=$(command -v keepassxc); else K="/usr/bin/flatpak run org.keepassxc.KeePassXC"; fi
mkdir -p "${DBUS%/*}"; printf '[D-BUS Service]\nName=org.freedesktop.secrets\nExec=%s\n' "$K" > "$DBUS"   # une appli demande un secret → KeePassXC se lance
busctl --user call org.freedesktop.DBus / org.freedesktop.DBus ReloadConfig >/dev/null 2>&1   # prendre en compte le fichier ci-dessus tout de suite
for i in 1 2 3 4 5; do pkill -f gnome-keyring-daemon; sleep 1; [[ "$(qui)" == gnome-keyring* ]] || break; done   # une appli ouverte peut le relancer
[[ "$(qui)" == gnome-keyring* ]] && { echo "${R}gnome-keyring revient tout seul : ferme les applis ouvertes (Zen, Obsidian…) et relance le script.${N}"; exit 1; }
echo "   ${V}✔${N} arrêté (il ne reviendra plus au démarrage)"
echo "   ${J}Dans KeePassXC : si la page Paramètres était déjà ouverte, ferme-la (Annuler) et rouvre-la.${N}"

echo "${B}3/4 · Dans KeePassXC, maintenant :${N}"
echo "   a) Outils → Paramètres → Intégration à « Secret Service » → cocher ${B}Activer${N}"
echo "   b) Dans le tableau en dessous, ligne secu.kdbx → crayon ✎ → choisir le groupe ${B}Racine${N} → OK"
echo "   c) (conseillé) décocher « Confirmer si des mots de passe sont récupérés », sinon chaque appli demandera la permission"
echo -n "   J'attends que KeePassXC prenne la place"
for i in $(seq 1 600); do [[ "$(qui)" == *keepassxc* ]] && break; echo -n "."; sleep 1; done; echo
[[ "$(qui)" == *keepassxc* ]] || { echo "${R}KeePassXC n'a pas pris la place. Rien n'est perdu : relance ce script, ou « annuler ».${N}"; exit 1; }

echo "${B}4/4 · Remise des entrées dans KeePassXC${N}"
python3 - "$EXP" <<'PY'
import sys, json, base64, time, secretstorage
b = secretstorage.dbus_init(); data = json.load(open(sys.argv[1]))
for _ in range(120):
    try:
        c = secretstorage.get_default_collection(b)
        if c.is_locked(): c.unlock()
        if not c.is_locked(): break
    except Exception: pass
    time.sleep(1)
ok = 0
for e in data:
    try:
        c.create_item(e["label"] or "(sans nom)", e["attr"], base64.b64decode(e["secret"]), replace=True, content_type=e.get("type") or "text/plain"); ok += 1
    except Exception as x: print("   ✗", e["label"], ":", x)
print(f"   {ok}/{len(data)} entrées dans KeePassXC")
PY
shred -u "$EXP" 2>/dev/null || rm -f "$EXP"
echo
echo "${V}${B}✔ Terminé.${N} Les entrées sont dans KeePassXC (groupe Racine). Pense à ${B}Enregistrer${N} la base (Ctrl+S)."
echo "   Super+Ctrl+P marche dès que KeePassXC est déverrouillé · retour en arrière : $0 annuler"
