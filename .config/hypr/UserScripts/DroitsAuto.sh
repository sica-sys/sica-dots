#!/usr/bin/env bash
# 🔧 Remet TOUT SEUL le droit d'exécution sur les scripts neufs ou renvoyés sans « +x ».
# Avec inotify-tools : réagit seulement quand un fichier arrive ou change (0 % de processeur le reste du temps).
# Sans inotify-tools : vérifie toutes les 15 s comme avant. Installer : sudo apt install inotify-tools
# Lancé au démarrage de Hyprland (UserConfigs/user_startup.lua). Chaque réparation est notée dans le journal de la page Santé.
H="$HOME/.config/hypr"; LOCK="$HOME/.cache/droits-auto.pid"; LOG="$HOME/.cache/sante/reparations.log"
DOSSIERS=("$H/UserScripts" "$H/scripts" "$H/UserConfigs")
mkdir -p "$HOME/.cache/sante"
if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK" 2>/dev/null)" 2>/dev/null && [ "$(cat "$LOCK")" != "$$" ]; then exit 0; fi   # déjà en route
echo $$ > "$LOCK"

reparer() {   # remet +x sur tout ce qui l'a perdu, note le nombre dans le journal
  local n
  n=$(find "${DOSSIERS[@]}" -type f \( -name '*.sh' -o -name '*.py' -o -path '*/UserScripts/bin/*' \) ! -path '*/__pycache__/*' ! -perm -u+x -print -exec chmod +x {} + 2>/dev/null | wc -l)
  [ "${n:-0}" -gt 0 ] && printf '%s\t%s\t%s\n' "$(date +%s)" "Scripts" "$n script(s) remis exécutables (automatique)" >> "$LOG"
}

reparer
if command -v inotifywait >/dev/null 2>&1; then
  # attend un événement, puis répare ; les rafales (plusieurs fichiers d'un coup) sont regroupées
  while inotifywait -qq -r -e create,moved_to,close_write,attrib --exclude '__pycache__' "${DOSSIERS[@]}"; do
    sleep 1; reparer
  done
else
  while :; do sleep 15; reparer; done
fi
