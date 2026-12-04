#!/usr/bin/env bash
# 🔤 Texte : lire le texte d'une zone de l'écran (OCR) et traduire
#   Texte.sh menu       → Super+Alt+T ou menu Bureau : la fenêtre 🔤 Texte / 🌐 Traduire (TraduirePoste.py)
#   Texte.sh ocr        → Super+Shift+T : encadrer une zone → le texte est copié
#   Texte.sh traduire   → Super+Ctrl+T : le texte surligné s'ouvre dans la fenêtre 🌐 Traduire (TraduirePoste.py) → traduction copiée
#   Texte.sh ocr-traduire → encadrer une zone → texte lu puis traduit
# Le français est traduit en anglais, tout le reste en français.
# Besoin : tesseract-ocr (+ -fra -eng), translate-shell (commande trans), grim, slurp, wl-clipboard, jq
# Tout s'affiche dans la fenêtre TraduirePoste.py (style HUD, 18/11) ; ce script garde la lecture de la sélection et l'OCR → copié.
notif() { notify-send -a "Texte" "$@"; }
court() { local t; t=$(printf '%s' "$1" | tr '\n' ' ' | sed 's/  */ /g'); [ ${#t} -gt 220 ] && t="${t:0:220}…"; printf '%s' "$t"; }
manque() { command -v "$1" >/dev/null || { notif "❌ $1 manquant" "À installer : sudo apt install $2"; echo "sudo apt install $2" | wl-copy; exit 1; }; }

deps_ocr() { manque tesseract "tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng"; manque slurp slurp; manque grim grim; }
lire_zone() {   # écrit le texte reconnu sur la sortie
  local z img; z=$(slurp 2>/dev/null) || exit 0; [ -n "$z" ] || exit 0
  img=$(mktemp --suffix=.png); grim -g "$z" -s 2 "$img" 2>/dev/null || grim -g "$z" "$img"
  local langs=eng; tesseract --list-langs 2>/dev/null | grep -qx fra && langs=fra+eng
  tesseract "$img" - -l "$langs" --psm 6 2>/dev/null | sed -e 's/[[:space:]]*$//' | cat -s | sed -e '/./,$!d'
  rm -f "$img"
}

selection() {   # le texte surligné : on fait copier la fenêtre active (Ctrl+C, ou Ctrl+Shift+C dans un terminal)
  local avant apres cls
  avant=$(wl-paste -n 2>/dev/null | md5sum)
  cls=$(hyprctl activewindow -j 2>/dev/null | jq -r '.class // ""' 2>/dev/null)
  sleep 0.25                                        # le temps de relâcher Super+Ctrl+T
  case "$cls" in
    *kitty*|*Alacritty*|*foot*|*wezterm*|*terminal*|*Terminal*) hyprctl dispatch sendshortcut "CTRL SHIFT, C, activewindow" >/dev/null 2>&1 ;;
    *) hyprctl dispatch sendshortcut "CTRL, C, activewindow" >/dev/null 2>&1 ;;
  esac
  sleep 0.25
  apres=$(wl-paste -n 2>/dev/null | md5sum)
  if [ "$avant" = "$apres" ] && command -v wtype >/dev/null; then   # 2e essai : touches simulées
    case "$cls" in *kitty*|*Alacritty*|*foot*|*wezterm*|*erminal*) wtype -M ctrl -M shift c -m shift -m ctrl ;; *) wtype -M ctrl c -m ctrl ;; esac
    sleep 0.25; apres=$(wl-paste -n 2>/dev/null | md5sum)
  fi
  if [ "$avant" != "$apres" ]; then wl-paste -n 2>/dev/null; return; fi
  wl-paste -p -n 2>/dev/null                        # sinon : la sélection « souris » (peut être ancienne)
}

ocr() {
  deps_ocr; local t; t=$(lire_zone)
  [ -n "$t" ] || { notif "🔤 Aucun texte trouvé" "Essaie une zone plus grande ou un texte plus net"; exit 1; }
  printf '%s' "$t" | wl-copy
  local a; a=$(timeout 60 notify-send -a "Texte" -A traduire="🌐 Traduire" "🔤 Texte copié ($(wc -w <<<"$t") mots)" "$(court "$t")")
  [ "$a" = traduire ] && traduire "$t"
}

traduire() {   # $1 = texte (sinon le texte surligné) → la fenêtre 🌐 Traduire (TraduirePoste.py, 18/11)
  local t="${1:-}"
  [ -n "$t" ] || t=$(selection)
  exec python3 "$HOME/.config/hypr/UserScripts/TraduirePoste.py" "${t:---vide}"
}

case "${1:-menu}" in
  ocr) ocr ;;
  traduire) traduire ;;
  ocr-traduire) exec python3 "$HOME/.config/hypr/UserScripts/TraduirePoste.py" --ocr ;;
  menu) exec python3 "$HOME/.config/hypr/UserScripts/TraduirePoste.py" --vide ;;   # Super+Alt+T : la fenêtre 🔤 Texte / 🌐 Traduire (18/11)
esac
