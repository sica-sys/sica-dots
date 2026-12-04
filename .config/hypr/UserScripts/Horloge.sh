#!/usr/bin/env bash
# 🕒 Horloge peaclock aux couleurs de la Cava.  Horloge.sh [menu|normal|binaire|robot|trois|minuteur|chrono]
# Modèles : normal (chiffres) · binaire (blocs) · robot (Octobanana). « trois » = grand | binaire | normale dans une seule fenêtre. Relancer = fermer.
U="$HOME/.config/hypr/UserScripts"; D="$HOME/.config/peaclock-sica"; KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
ACT=$(python3 -c "import sys; sys.path.insert(0,'$U'); import CouleurCava as c; print('#%02x%02x%02x' % tuple(c.accent()))" 2>/dev/null); ACT=${ACT:-#c678dd}

gen() {  # gen <modèle> <mode>  → écrit $D/<modèle>-<mode>/config avec la couleur Cava du moment
  local m="$1" mode="${2:-clock}" d="$D/$1-${2:-clock}"; mkdir -p "$d"
  { echo "# généré par Horloge.sh (couleur Cava $ACT) — ne pas modifier à la main"
    case "$m" in
      normal)  echo "block 2 1"; echo "padding 0 0"; echo "margin 1 0"; echo "ratio 2 1"; echo "view digital"
               echo "date '%a %d %b'"; echo "set hour-24 on"; echo "set seconds on"
               echo "style active-bg $ACT"; echo "style date $ACT"; echo "style inactive-bg clear"; echo "style colon-bg #6c7a96" ;;
      binaire) echo "block 2 1"; echo "padding 2 1"; echo "margin 2 1"; echo "ratio 2 1"; echo "view binary"
               echo "date '%a %d %b - %H:%M:%S'"; echo "set hour-24 on"; echo "set seconds on"
               echo "style active-bg $ACT"; echo "style inactive-bg #2c323c"; echo "style date white"; echo "style colon-bg clear" ;;
      grand)   echo "block 2 1"; echo "padding 0 0"; echo "margin 1 0"; echo "ratio 2 1"; echo "view digital"; echo "date-padding 1"
               echo "date 'octobanana - peaclock'"; echo "set hour-24 on"; echo "set seconds off"
               echo "style active-bg $ACT"; echo "style inactive-bg clear"; echo "style colon-bg #6c7a96"; echo "style date #c0c0c0" ;;
      robot)   echo "block 1 1"; echo "padding 0 0"; echo "margin 0 0"; echo "ratio 1 1"; echo "view icon"; echo "date-padding 1"
               echo "date 'OCTOBANANA\n%a %d %b - %H:%M:%S'"; echo "set hour-24 on"; echo "set seconds off"
               echo "style active-bg $ACT"; echo "style inactive-bg clear"; echo "style date #c0c0c0"; echo "style colon-bg #424957" ;;
    esac
    echo "mode $mode"; echo "set date on"; echo "set auto-size on"; echo "set auto-ratio on"
    echo "style active-fg clear"; echo "style inactive-fg clear"; echo "style colon-fg clear"
    echo "style text $ACT"; echo "style background clear"; echo "style success green"; echo "style error red"
    echo "rate-refresh 250"; echo "stopwatch start"; echo "timer 10m:0s"
    echo "timer-exec 'notify-send -a peaclock \"minuteur terminé\"'"
  } > "$d/config"; echo "$d"
}

[ "$1" = dir ] && { gen "${2:-normal}" "${3:-clock}"; exit 0; }      # Horloge.sh dir [modèle] → dossier de config aux couleurs Cava (utilisé par la commande « peaclock »)
if pgrep -f -- '--class horloge' >/dev/null && [ "${1:-menu}" != menu ]; then pkill -f -- '--class horloge'; exit 0; fi   # relancer = fermer
command -v peaclock >/dev/null || { notify-send -a Horloge "🕒 peaclock introuvable" "Il doit être dans le PATH (commande : peaclock)"; exit 1; }

un() {  # un <modèle> <mode>
  setsid -f "$KB" --class horloge -o background_opacity=0.85 -e peaclock --config-dir="$(gen "$1" "${2:-clock}")" >/dev/null 2>&1; }
trois() {   # UNE seule fenêtre, sans cadres : le robot Octobanana à gauche | binaire (en haut) + heure normale (en bas) à droite
  local s; s=$(mktemp "${TMPDIR:-/tmp}/horloge-XXXX.session")
  { echo "layout splits"
    echo "launch peaclock --config-dir=$(gen robot clock)"
    echo "launch --location=vsplit peaclock --config-dir=$(gen binaire clock)"
    echo "launch --location=hsplit peaclock --config-dir=$(gen normal clock)"; } > "$s"
  setsid -f "$KB" --class horloge -o background_opacity=0.85 -o window_border_width=0 -o window_margin_width=0 -o window_padding_width=6 \
    --session "$s" >/dev/null 2>&1; }

case "${1:-menu}" in
  normal) un normal ;;  binaire) un binaire ;;  robot) un robot ;;  trois) trois ;;
  minuteur) un normal timer ;;  chrono) un normal stopwatch ;;
  menu)
    TH=$(bash "$U/RofiMenus.sh")
    L=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour au menu"} "🕒  Normale (chiffres)" "🔢  Binaire (blocs)" "🤖  Robot (Octobanana)" "🪟  Les 3 dans une fenêtre (grand · binaire · normale)" "⏳  Minuteur 10 min" "⏱️  Chronomètre")
    r=$(printf '%s\n' "$L" | rofi -dmenu -i -p "🕒 Horloge" -theme "$TH" -theme-str 'window { width: 820px; } listview { lines: 8; columns: 1; } element-icon { enabled: false; }')
    case "$r" in
      "❓"*) rofi -e "🕒 Horloge : choisis un modèle, il s'ouvre en petite fenêtre aux couleurs de ta Cava.
Relancer la commande = fermer.  Dans la fenêtre : q quitter · m changer de mode · v changer de vue." -theme "$TH" ; exec "$0" menu ;;
      "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1 ;;
      "🕒"*) exec "$0" normal ;;  "🔢"*) exec "$0" binaire ;;  "🤖"*) exec "$0" robot ;;
      "🪟"*) exec "$0" trois ;;   "⏳"*) exec "$0" minuteur ;;  "⏱️"*) exec "$0" chrono ;;
    esac ;;
esac
