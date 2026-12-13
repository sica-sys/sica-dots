#!/usr/bin/env bash
# 🔬 SicaCheck : diagnostic de ta config Hyprland (Super+Z → 🩺 SANTÉ → 🔬 SicaCheck)
#   SicaCheck.sh          → ouvre le rapport dans une fenêtre (propose de réparer, ne répare rien sans ton « o »)
#   SicaCheck.sh court    → une ligne « ✓ n · ! n · ✗ n » (pour la page Santé), sans rien afficher
#   SicaCheck.sh json     → le rapport en lignes « type<TAB>rubrique<TAB>message<TAB>conseil » (lu par la fenêtre Diagnostic.py)
# Il vérifie : programmes nécessaires, droits des scripts, syntaxe des scripts, fichiers de réglages, chemins appelés
# par les raccourcis et par Super+Z, Hyprland (erreurs de config), services. Il ne lance JAMAIS sudo :
# pour les programmes manquants il te COPIE la commande d'installation.
export PATH="$HOME/.local/bin:$PATH"
H="$HOME/.config/hypr"; U="$H/UserScripts"; OUT="$HOME/.cache/sicacheck"; mkdir -p "$OUT"
KIT="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KIT" ] || KIT=kitty
MODE="${1:-}"

if [ "$MODE" != court ] && [ "$MODE" != json ] && [ "$MODE" != --tty ] && [ ! -t 1 ]; then
  setsid -f "$KIT" --class clishe -T "🔬 SicaCheck" bash "$0" --tty >/dev/null 2>&1; exit 0
fi

OK=0; AV=0; ER=0; FIX=(); INST=()
if [ "$MODE" = court ] || [ "$MODE" = json ]; then C0=""; C1=""; C2=""; C3=""; CN=""; else C0=$'\e[1m'; C1=$'\e[32m'; C2=$'\e[33m'; C3=$'\e[31m'; CN=$'\e[0m'; fi
CAT=""
titre() { CAT="$1"; [ "$MODE" = court ] || [ "$MODE" = json ] || printf '\n%s━━ %s ━━%s\n' "$C0" "$1" "$CN"; }
ok()  { OK=$((OK+1)); if [ "$MODE" = json ]; then printf 'ok\t%s\t%s\t\n' "$CAT" "$1"; elif [ "$MODE" != court ]; then printf '  %s✓%s %s\n' "$C1" "$CN" "$1"; fi; }
av()  { AV=$((AV+1)); if [ "$MODE" = json ]; then printf 'av\t%s\t%s\t%s\n' "$CAT" "$1" "$2"; elif [ "$MODE" != court ]; then printf '  %s!%s %s\n' "$C2" "$CN" "$1"; [ -n "$2" ] && printf '      → %s\n' "$2"; fi; }
er()  { ER=$((ER+1)); if [ "$MODE" = json ]; then printf 'er\t%s\t%s\t%s\n' "$CAT" "$1" "$2"; elif [ "$MODE" != court ]; then printf '  %s✗%s %s\n' "$C3" "$CN" "$1"; [ -n "$2" ] && printf '      → %s\n' "$2"; fi; }

[ "$MODE" = court ] || [ "$MODE" = json ] || printf '%s🔬 SicaCheck%s · %s\n' "$C0" "$CN" "$(date '+%d/%m/%Y %H:%M')"

# ── 1. programmes ───────────────────────────────────────────
titre "Programmes"
# nom | paquet apt | utilité | requis(1)/facultatif(0)
while IFS='|' read -r cmd pkg role req; do
  if command -v "$cmd" >/dev/null 2>&1; then ok "$cmd"
  elif [ "$req" = 1 ]; then er "$cmd manquant ($role)" "sudo apt install $pkg"; INST+=("$pkg")
  else av "$cmd absent (facultatif : $role)" "paquet « $pkg » (apt, Flatpak ou le site du projet)"; fi
done <<'LST'
hyprctl|hyprland|Hyprland lui-même|1
rofi|rofi|tous les menus (version Wayland)|1
kitty|kitty|terminal|1
python3|python3|scripts Python|1
notify-send|libnotify-bin|notifications|1
jq|jq|lecture JSON|1
wl-copy|wl-clipboard|copier / coller|1
ffmpeg|ffmpeg|vidéo, Bad Apple, GIF|0
mpv|mpv|musique, séries, sons|0
playerctl|playerctl|boutons musique|0
grim|grim|captures d'écran|0
slurp|slurp|choisir une zone|0
tesseract|tesseract-ocr|OCR (lire un texte à l'écran)|0
hyprpicker|hyprpicker|pipette à couleurs|0
cava|cava|barre Cava|0
waybar|waybar|barre du haut|0
swww|swww|fond d'écran animé|0
khal|khal|agenda|0
zenity|zenity|choisir des fichiers|0
fzf|fzf|menus terminal|0
pipx|pipx|installer clishe-fr|0
ollama|ollama|IA locale|0
LST
if python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" 2>/dev/null; then ok "python3-gi (fenêtres Notes, Guide, IA…)"
else er "python3-gi manquant (Notes, Guide, IA ne s'ouvriront pas)" "sudo apt install python3-gi gir1.2-gtk-3.0"; INST+=("python3-gi gir1.2-gtk-3.0"); fi

# ── 2. droits + syntaxe des scripts ─────────────────────────
titre "Scripts"
nb=0; sd=0; sx=0
while IFS= read -r f; do
  nb=$((nb+1))
  if [ ! -x "$f" ]; then sd=$((sd+1)); FIX+=("chmod +x '$f'"); fi
  case "$f" in
    *.sh) bash -n "$f" 2>/dev/null || { sx=$((sx+1)); er "erreur de syntaxe : ${f#$HOME/}" "bash -n '$f'   (montre la ligne)"; } ;;
    *.py) python3 -c 'import ast,sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$f" 2>/dev/null || { sx=$((sx+1)); er "erreur de syntaxe : ${f#$HOME/}" "python3 -m py_compile '$f'"; } ;;
  esac
done < <(find "$U" "$H/scripts" -maxdepth 3 -type f \( -name '*.sh' -o -name '*.py' \) ! -path '*/__pycache__/*' 2>/dev/null | sort)
[ "$sx" = 0 ] && ok "$nb scripts : aucune erreur de syntaxe"
if [ "$sd" = 0 ]; then ok "droits d'exécution : tous bons"
else av "$sd script(s) sans droit d'exécution (un menu peut ne plus s'ouvrir)" "réparable ci-dessous"; fi

# ── 3. fichiers de réglages ─────────────────────────────────
titre "Fichiers de réglages"
for f in "$U/bureau.conf" "$H/rofi/themes/Cava-Verre-opaque.rasi" "$H/UserConfigs/user_keybinds.lua" "$H/UserConfigs/user_window_rules.lua"; do
  [ -f "$f" ] && ok "${f#$HOME/}" || er "manquant : ${f#$HOME/}" ""
done
for d in "$U/guide" "$HOME/Notes"; do
  if [ -d "$d" ]; then ok "dossier ${d#$HOME/}"; else av "dossier absent : ${d#$HOME/}" "réparable ci-dessous"; FIX+=("mkdir -p '$d'"); fi
done
CJ="$HOME/.config/clishe/config.json"
if [ -f "$CJ" ]; then python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$CJ" 2>/dev/null && ok "réglages clishe (JSON valide)" || er "réglages clishe : JSON cassé" "une sauvegarde est dans ~/.local/state/clishe"; fi

# ── 4. chemins appelés (raccourcis + Super+Z) ───────────────
titre "Chemins appelés par les raccourcis et Super+Z"
manq=0
while IFS= read -r rel; do
  p="$H/$rel"; [ -e "$p" ] || { manq=$((manq+1)); er "introuvable : ~/.config/hypr/$rel" "appelé par un raccourci ou un menu"; }
done < <( { grep -hv '^[[:space:]]*--' "$H/UserConfigs/user_keybinds.lua" "$H/UserConfigs/user_startup.lua" 2>/dev/null | grep -oE '(UserScripts|scripts)/[A-Za-z0-9_./-]+\.(sh|py)'
            grep -oE '\$(U|H)/[A-Za-z0-9_./-]+\.(sh|py)' "$U/BureauMenu.sh" 2>/dev/null | sed -E 's#^\$U/#UserScripts/#; s#^\$H/#./#' ; } | sed 's#^\./##' | sort -u)
[ "$manq" = 0 ] && ok "tous les scripts appelés existent"

# ── 4b. bureau (ce que contrôlait aussi le Bilan de santé : une seule liste, un seul score) ──
get() { local v; v=$(grep -E "^$1=" "$U/bureau.conf" 2>/dev/null | tail -1 | cut -d= -f2-); echo "${v:-$2}"; }
titre "Bureau"
pgrep -x swaync >/dev/null && ok "Notifications (swaync)" || er "Notifications arrêtées (swaync)" "swaync &"
if [ "$(get cava_haut off)" = on ] || [ "$(get cava_bas off)" = on ]; then
  pgrep -f 'UserScripts/CavaLiquide.py' >/dev/null && ok "Cava liquide" || er "Cava liquide ne tourne pas" "Super+Z → Cava"
fi
if [ "$(get bordure_cava off)" != off ]; then
  pgrep -f 'UserScripts/CavaBordure.py' >/dev/null && ok "Bordure Cava" || er "Bordure Cava ne tourne pas" "Super+Z → Cava"
fi
if [ "$(get platine on)" = on ]; then
  pgrep -f 'UserScripts/Platine.py' >/dev/null && ok "Platine" || er "Platine ne tourne pas" "Super+Z → Musique"
fi
{ [ -L "$H/waybar/config" ] && [ -e "$H/waybar/config" ]; } && ok "Barre principale : $(basename "$(readlink -f "$H/waybar/config")")" || er "Le lien de la barre principale est cassé" "~/.config/hypr/waybar/config"
titre "Programmes"
if [ -f "$U/Texte.sh" ] || [ -f "$U/OCR.sh" ]; then
  { command -v tesseract >/dev/null && tesseract --list-langs 2>/dev/null | grep -qx fra; } && ok "OCR : tesseract + français" || er "OCR : tesseract ou le français manque" "sudo apt install tesseract-ocr tesseract-ocr-fra"
  command -v trans >/dev/null && ok "Traduction : translate-shell" || av "Traduction : translate-shell manque" "sudo apt install translate-shell"
fi
[ -f "$U/Calcul.sh" ] && { command -v qalc >/dev/null && ok "Calculatrice : qalc" || av "Calculatrice : qalc manque" "sudo apt install qalc"; }
[ -f "$HOME/.config/nvim/lua/mydash/wkfr.lua" ] && ok "Neovim : which-key en français" || av "Neovim : traduction which-key absente" ""
titre "Système"
ts=$("$U/SauvegardeConfig.sh" derniere 2>/dev/null)
if [ -n "$ts" ]; then
  age=$(( ($(date +%s) - ts) / 3600 ))
  [ "$age" -le 48 ] && ok "Config sauvegardée il y a $([ "$age" -eq 0 ] && echo "moins d'1 h" || echo "$age h")" || er "Dernière sauvegarde de la config : il y a $age h" "$U/SauvegardeConfig.sh photo force"
else er "Aucune sauvegarde de la config" "$U/SauvegardeConfig.sh photo force"; fi

# ── 5. Hyprland ─────────────────────────────────────────────
titre "Hyprland"
if command -v hyprctl >/dev/null 2>&1 && hyprctl version >/dev/null 2>&1; then
  ok "Hyprland répond ($(hyprctl version 2>/dev/null | head -1 | cut -c1-60))"
  ce=$(hyprctl configerrors 2>/dev/null | sed '/^$/d' | head -5)
  if [ -n "$ce" ] && ! grep -qi "no errors" <<<"$ce"; then er "erreurs dans la config Hyprland :" "$(head -3 <<<"$ce" | tr '\n' ' ' | cut -c1-200)"; else ok "aucune erreur de config"; fi
else av "Hyprland ne répond pas (test lancé hors session ?)" ""; fi

# ── 6. services ─────────────────────────────────────────────
titre "Services"
for s in waybar swww-daemon cava; do pgrep -x "$s" >/dev/null && ok "$s tourne" || av "$s ne tourne pas" "normal si tu ne l'utilises pas"; done
if command -v ollama >/dev/null 2>&1; then (curl -fs -m 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && ok "Ollama répond (IA locale)") || av "Ollama ne répond pas" "ollama serve"; fi

# ── 7. disque ───────────────────────────────────────────────
titre "Disque"
for m in / "$HOME"; do
  u=$(df -P "$m" 2>/dev/null | awk 'NR==2{gsub("%","",$5); print $5}')
  [ -n "$u" ] || continue
  if [ "$u" -ge 95 ]; then er "$m plein à $u %" "libère de la place"; elif [ "$u" -ge 85 ]; then av "$m plein à $u %" ""; else ok "$m : $u % utilisé"; fi
done

echo "$OK $AV $ER" > "$OUT/etat"
if [ "$MODE" = court ]; then echo "✓ $OK · ! $AV · ✗ $ER"; exit 0; fi
if [ "$MODE" = json ]; then
  for c in "${FIX[@]}"; do printf 'fix\t\t%s\t\n' "$c"; done
  [ "${#INST[@]}" -gt 0 ] && printf 'inst\t\tsudo apt install -y %s\t\n' "$(printf '%s\n' "${INST[@]}" | tr ' ' '\n' | sort -u | tr '\n' ' ')"
  exit 0
fi

# ── bilan + réparation ──────────────────────────────────────
printf '\n%s━━ Bilan : ✓ %s · ! %s · ✗ %s ━━%s\n' "$C0" "$OK" "$AV" "$ER" "$CN"
if [ "${#INST[@]}" -gt 0 ]; then
  cmd="sudo apt install -y $(printf '%s\n' "${INST[@]}" | tr ' ' '\n' | sort -u | tr '\n' ' ')"
  printf '\n  📦 Programmes manquants. Commande à coller (copiée) :\n      %s\n' "$cmd"
  printf '%s' "$cmd" | wl-copy 2>/dev/null
fi
if [ "${#FIX[@]}" -gt 0 ]; then
  printf '\n  🔧 Je peux réparer tout de suite (rien d'"'"'autre n'"'"'est touché) :\n'
  printf '      - %s\n' "${FIX[@]}" | cut -c1-110 | head -12
  [ "${#FIX[@]}" -gt 12 ] && printf '      … et %s autres\n' $(( ${#FIX[@]} - 12 ))
  read -r -p $'\n  Réparer maintenant ? [o/N] ' a
  if [[ "$a" =~ ^[oOyY] ]]; then for c in "${FIX[@]}"; do bash -c "$c"; done; printf '  ✓ %s réparation(s) faite(s)\n' "${#FIX[@]}"; notify-send -a SicaCheck "🔧 Réparé" "${#FIX[@]} correction(s)" 2>/dev/null; else echo "  (rien modifié)"; fi
fi
printf '\n  (une touche pour fermer)'; read -rsn1
