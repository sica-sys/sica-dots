#!/usr/bin/env bash
# 🩺 Bilan de santé de la config (Super+Shift+D, icône 😄 de la barre, menu Bureau)
#   BilanSante.sh          → page « Santé » (Sante.py) : score, emoji, mises à jour, sauvegardes
#   BilanSante.sh tsv      → (pour la page) une ligne par vérification : catégorie⇥état⇥texte⇥détail⇥commande
#   BilanSante.sh score    → recalcule le score en silence (~/.cache/sante/score), utilisé par l'icône de la barre
#   BilanSante.sh terminal → l'ancienne fenêtre Kitty
#   BilanSante.sh rapide   → au démarrage : silencieux, une notification seulement s'il y a un problème
#   BilanSante.sh _fenetre → (interne) contenu de la fenêtre
# Ne lance JAMAIS sudo : donne la commande à copier.
H="$HOME/.config/hypr"; U="$H/UserScripts"; CONF="$U/bureau.conf"
get() { local v; v=$(grep -E "^$1=" "$CONF" 2>/dev/null | tail -1 | cut -d= -f2-); echo "${v:-$2}"; }
KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
OK=0; REP=0; PB=0; CMDS=(); CAT=""; TSV=()
S="$HOME/.cache/sante"; mkdir -p "$S"
t1() { printf '%s' "$1" | tr '\t\n' '  '; }
ajoute() { [ "$MODE" = tsv ] && TSV+=("$CAT"$'\t'"$1"$'\t'"$(t1 "$2")"$'\t'"$(t1 "$3")"$'\t'"$(t1 "$4")"); }
B=$'\e[1m'; D=$'\e[2m'; N=$'\e[0m'; V=$'\e[32m'; J=$'\e[33m'; R=$'\e[31m'; C=$'\e[36m'
ok()   { OK=$((OK+1)); ajoute ok "$1"; [ "$MODE" = fenetre ] && printf ' %s✅%s %s\n' "$V" "$N" "$1"; return 0; }
repare(){ REP=$((REP+1)); ajoute repare "$1"; printf '%s\t%s\t%s\n' "$(date +%s)" "$CAT" "$(t1 "$1")" >> "$S/reparations.log"; [ "$MODE" = fenetre ] && printf ' %s🔧%s %s %s→ réparé ✔%s\n' "$J" "$N" "$1" "$V" "$N"; return 0; }
pb()   { PB=$((PB+1)); ajoute pb "$1" "$2" "$3"; [ "$MODE" = fenetre ] && { printf ' %s❌%s %s%s%s\n' "$R" "$N" "$B" "$1" "$N"; [ -n "$2" ] && printf '    %s%s%s\n' "$D" "$2" "$N"; [ -n "$3" ] && { printf '    %s→ %s%s\n' "$C" "$3" "$N"; CMDS+=("$3"); }; }; return 0; }
info() { ajoute info "$1"; [ "$MODE" = fenetre ] && printf ' %sℹ️  %s%s\n' "$D" "$1" "$N"; return 0; }
titre(){ CAT="$1"; [ "$MODE" = fenetre ] && printf '\n %s%s%s\n' "$B" "$1" "$N"; return 0; }
tourne(){ pgrep -f "$1" >/dev/null; }

verifier() {
  titre "Bureau"
  # [Sica 12/11] seulement dans Hyprland : sous COSMIC (ou une autre session) la Waybar ne doit PAS être relancée (sinon double barre)
  if ! pgrep -x Hyprland >/dev/null; then info "Pas dans Hyprland : la Waybar n'est pas vérifiée"
  elif pgrep -x waybar >/dev/null; then ok "Waybar"
  elif [ "$MODE" != vue ]; then setsid -f "$H/scripts/Refresh.sh" >/dev/null 2>&1; sleep 2; pgrep -x waybar >/dev/null && repare "Waybar était arrêtée" || pb "Waybar ne démarre pas" "souvent une erreur dans un fichier de modules" "waybar -c ~/.config/hypr/waybar/config 2>&1 | head -20"
  fi
  if [ "$(get cava_haut off)" = on ] || [ "$(get cava_bas off)" = on ]; then
    if tourne 'UserScripts/CavaLiquide.py'; then ok "Cava liquide"; else setsid -f python3 "$U/CavaLiquide.py" >/dev/null 2>&1; sleep 1; tourne 'UserScripts/CavaLiquide.py' && repare "Cava liquide était arrêtée" || pb "Cava liquide ne démarre pas" "" "python3 ~/.config/hypr/UserScripts/CavaLiquide.py"; fi
  fi
  if [ "$(get bordure_cava off)" != off ]; then
    if tourne 'UserScripts/CavaBordure.py'; then ok "Bordure Cava ($(get bordure_cava))"; else setsid -f python3 "$U/CavaBordure.py" >/dev/null 2>&1; sleep 1; tourne 'UserScripts/CavaBordure.py' && repare "Bordure Cava était arrêtée" || pb "Bordure Cava ne démarre pas" "voir ~/.cache/cava-bordure.log" "tail -20 ~/.cache/cava-bordure.log"; fi
  fi
  if [ "$(get platine on)" = on ]; then
    if tourne 'UserScripts/Platine.py'; then ok "Platine ($(get platine_style neon))"; else setsid -f python3 "$U/Platine.py" >/dev/null 2>&1; sleep 1; tourne 'UserScripts/Platine.py' && repare "Platine était arrêtée" || pb "Platine ne démarre pas" "" "python3 ~/.config/hypr/UserScripts/Platine.py"; fi
  fi
  pgrep -x swaync >/dev/null && ok "Notifications (swaync)" || pb "Notifications arrêtées" "" "swaync &"
  e=$(hyprctl configerrors 2>/dev/null | grep -v '^\s*$' | head -3)
  [ -z "$e" ] && ok "Config Hyprland sans erreur" || pb "Erreur dans la config Hyprland" "$e" "hyprctl configerrors"

  titre "Scripts"
  local nx=0 f
  while IFS= read -r f; do chmod +x "$f" && nx=$((nx+1)) && [ "$MODE" = fenetre ] && printf '    %s%s%s\n' "$D" "${f#$H/}" "$N"; done < <(find "$U" "$H/scripts" -maxdepth 3 -type f \( -name '*.sh' -o -name '*.py' \) ! -perm -u+x ! -path '*__pycache__*' 2>/dev/null)
  local tot; tot=$(find "$U" "$H/scripts" -maxdepth 3 -type f \( -name '*.sh' -o -name '*.py' \) 2>/dev/null | wc -l)
  [ $nx -eq 0 ] && ok "$tot scripts exécutables" || repare "$nx script(s) n'étaient pas exécutables (réparé tout seul)"
  [ -L "$H/waybar/config" ] && [ -e "$H/waybar/config" ] && ok "Barre principale : $(basename "$(readlink -f "$H/waybar/config")")" || pb "Le lien de la barre principale est cassé" "~/.config/hypr/waybar/config ne pointe plus sur un fichier" "ls -l ~/.config/hypr/waybar/config"

  titre "Programmes"
  local p manquants=()
  for p in cava magick ffmpeg wf-recorder grim slurp hyprpicker playerctl mpv jq rofi rsync git; do command -v "$p" >/dev/null || manquants+=("$p"); done
  [ ${#manquants[@]} -eq 0 ] && ok "Programmes de base (cava, ffmpeg, rofi, rsync…)" || pb "Programmes manquants : ${manquants[*]}" "" "sudo apt install ${manquants[*]/magick/imagemagick}"
  python3 -c 'import gi; gi.require_version("Gtk","3.0"); gi.require_version("GtkLayerShell","0.1")' 2>/dev/null && ok "Python GTK + layer-shell (Cava, Platine, fenêtres)" || pb "Python GTK ou gtk-layer-shell manquant" "la Cava, la Platine et les fenêtres flottantes ne peuvent pas s'afficher" "sudo apt install python3-gi gir1.2-gtklayershell-0.1"
  [ -x "$HOME/.local/kitty.app/bin/kitty" ] && ok "Kitty $("$HOME/.local/kitty.app/bin/kitty" --version | awk '{print $2}') (shaders)" || info "Kitty récent absent : shaders indisponibles"
  if [ -f "$U/OCR.sh" ] || [ -f "$U/Texte.sh" ]; then
    command -v tesseract >/dev/null && tesseract --list-langs 2>/dev/null | grep -qx fra && ok "OCR : tesseract + français" || pb "OCR : tesseract ou le français manque" "" "sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng"
    command -v trans >/dev/null && ok "Traduction : translate-shell" || pb "Traduction : translate-shell manque" "Super+Ctrl+T ne peut pas traduire" "sudo apt install translate-shell"
  fi

  [ -f "$U/Calcul.sh" ] && { command -v qalc >/dev/null && ok "Calculatrice : qalc" || pb "Calculatrice : qalc manque" "Super+Ctrl+C ne peut pas calculer" "sudo apt install qalc"; }

  titre "Services"
  if flatpak list 2>/dev/null | grep -q super_productivity; then
    if pgrep -f super-productivity >/dev/null || pgrep -f superProductivity >/dev/null || ss -ltn 2>/dev/null | grep -q ':3876 '; then
      c=$(curl -s -m 3 -o /dev/null -w '%{http_code}' --noproxy '*' http://127.0.0.1:3876/task-control/current 2>/dev/null); [ -n "$c" ] && [ "$c" != 000 ] && ok "Super Productivity : API locale OK" || pb "Super Productivity : l'API locale ne répond pas" "Paramètres → Divers → activer l'API REST locale" ""
    else info "Super Productivity fermé (normal s'il n'est pas lancé)"; fi
  fi
  [ -f "$HOME/.config/nvim/lua/mydash/wkfr.lua" ] && ok "Neovim : which-key en français" || pb "Neovim : traduction which-key absente" "" ""
  local ts; ts=$("$U/SauvegardeConfig.sh" derniere 2>/dev/null)
  if [ -n "$ts" ]; then
    local age=$(( ($(date +%s) - ts) / 3600 ))
    [ $age -le 48 ] && ok "Config sauvegardée il y a $( [ $age -eq 0 ] && echo "moins d'1 h" || echo "$age h") (remonter le temps)" || pb "Dernière sauvegarde de la config : il y a $age h" "le minuteur horaire est peut-être arrêté" "systemctl --user enable --now sauvegarde-config.timer"
  else pb "Aucune sauvegarde de la config" "la machine à remonter le temps n'a encore rien pris" "$U/SauvegardeConfig.sh photo force"; fi

  titre "Système"
  local libre; libre=$(df --output=pcent "$HOME" | tail -1 | tr -dc 0-9)
  [ "$libre" -lt 90 ] && ok "Disque : ${libre}% utilisé" || pb "Disque presque plein (${libre}%)" "Timeshift prend souvent beaucoup de place" "ncdu ~ ou baobab"
  local bt; bt=$(python3 "$U/Batteries.py" court 2>/dev/null); [ -n "$bt" ] && info "Batteries : $bt"
}

score() {   # le score est CELUI de SicaCheck (une seule source) · écrit pour l'icône de la barre
  "$U/SicaCheck.sh" court >/dev/null 2>&1
  local o w e; read -r o w e < "$HOME/.cache/sicacheck/etat" 2>/dev/null || { o=1; w=0; e=0; }
  local t=$((o + w + e)); [ $t -gt 0 ] || t=1; PB=$((w + e))
  echo "$(( o * 100 / t )) $PB $(date +%s)" > "$S/score"
}

case "${1:-}" in
  tsv)   MODE=tsv; verifier; score; printf '%s\n' "${TSV[@]}" ;;
  score) MODE=score; verifier; score; pkill -RTMIN+11 waybar 2>/dev/null ;;
  rapide)
    MODE=rapide; verifier; score; pkill -RTMIN+11 waybar 2>/dev/null
    if [ $PB -gt 0 ]; then
      a=$(timeout 120 notify-send -a "Bilan de santé" -A ouvrir="Voir" "⚠️ $PB problème$([ $PB -gt 1 ] && echo s) trouvé$([ $PB -gt 1 ] && echo s)" "Clique pour voir quoi faire${REP:+ · $REP réparé(s) tout seul}" 2>/dev/null)
      [ "$a" = ouvrir ] && exec "$0"
    fi ;;
  _fenetre)
    MODE=fenetre
    printf '\n %s🩺 Bilan de santé%s %s— %s%s\n' "$B" "$N" "$D" "$(date '+%d/%m %H:%M')" "$N"
    verifier
    printf '\n %s%d OK · %d réparé(s) · %d à faire%s\n' "$B" "$OK" "$REP" "$PB" "$N"
    if [ ${#CMDS[@]} -gt 0 ]; then
      printf '\n %s[c]%s copier toutes les commandes à faire   %s[Entrée]%s fermer\n' "$C" "$N" "$C" "$N"
      read -rsn1 k; [ "$k" = c ] && printf '%s\n' "${CMDS[@]}" | wl-copy && printf '\n %s✔ commandes copiées : colle-les dans un terminal%s\n' "$V" "$N" && sleep 2
    else printf '\n %s(Entrée pour fermer)%s' "$D" "$N"; read -rsn1; fi ;;
  terminal)
    pkill -f 'class bilan-sante' 2>/dev/null && exit 0
    exec setsid -f "$KB" --class bilan-sante -o initial_window_width=100c -o initial_window_height=42c -e "$0" _fenetre >/dev/null 2>&1 ;;
  *)  # la page Santé (ferme-la si elle est déjà ouverte)
    pkill -f 'UserScripts/Sante.py' && exit 0
    exec setsid -f python3 "$U/Sante.py" >/dev/null 2>&1 ;;
esac
