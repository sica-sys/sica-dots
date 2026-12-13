#!/usr/bin/env bash
# 🎨 Effets Kitty (Super+Alt+K) — Sica, 07/12 : une ligne par catégorie, les choix s'additionnent.
# Curseur + Fond animé + Effet + Rétro + Tremblement (5 forces × 2 styles) → ~/.config/kitty/kitty-shader.conf
# Thème Rofi : Verre dépoli (liste verticale, suit la couleur Cava).
state="$HOME/.config/kitty/kitty-shader.conf"
memo="$HOME/.config/kitty/effets-kitty.memo"        # choix par catégorie (clé=valeur)
favs="$HOME/.config/kitty/effets-kitty.favoris"     # nom|shaders
shdir="$HOME/.config/kitty/shaders"
theme="$HOME/.config/hypr/rofi/themes/Verre-Depoli.rasi"
kitty_bin="$(readlink -f "$HOME/.local/kitty.app/bin/kitty")"

# ── catalogue : "libellé|nom du shader" ──
CURSEUR=("Aucun|" "Traînée par défaut|cursor-trail-default" "🔥 Blaze|cursor-trail-blaze" "⚡ Lightning|cursor-trail-lightning"
  "🌀 Motion Blur (traînée floutée)|cursor-trail-motion-blur" "🔫 Railgun (particules)|cursor-trail-railgun"
  "🚀 Torpedo (particules)|cursor-trail-torpedo" "🧚 Pixiedust (poussière de fée)|cursor-trail-pixiedust")
FOND=("Aucun|" "🟩 Inside the Matrix|inside-the-matrix" "🎆 Feux d'artifice|fireworks" "🌊 Water|water" "🌊 Underwater|underwater")
EFFET=("Aucun|" "💧 Pond Ripple (clic)|pond-ripple" "🔦 Spotlight|spotlight" "🎯 Focus Highlight|focus-highlight"
  "🌑 Dim Inactive|dim-inactive-windows" "🔄 Tab Change|tab-change" "✨ Bloom|bloom")
SD="$HOME/.config/kitty/shaders"
RETRO=("Aucun|" "🔵 CRT bleu|crt-blue" "📺 CRT (cyan léger)|crt" "🟢 CRT vert (vieux terminal)|$SD/crt-vert.slang"
  "🟠 CRT ambre|$SD/crt-ambre.slang" "⚪ CRT noir et blanc|$SD/crt-noir-blanc.slang" "🫧 CRT très bombé|$SD/crt-bombe.slang" "📺 TFT|tft")
NIV=("Très léger · 6 px" "Léger · 9 px" "Moyen · 14 px" "Fort · 24 px" "Séisme · 36 px, plus long")
AMP=(6 9 14 24 36); SHK=(3 4 4 5 7); DUR=(250 300 320 420 650)
STY=("gauche-droite" "aléatoire")

get() { local v; v=$(grep -m1 "^$1=" "$memo" 2>/dev/null | cut -d= -f2-); echo "${v:-$2}"; }
set_() { touch "$memo"; grep -v "^$1=" "$memo" > "$memo.tmp" 2>/dev/null; echo "$1=$2" >> "$memo.tmp"; mv "$memo.tmp" "$memo"; }

# Première fois : reprendre le shader déjà actif (ancien menu) comme curseur
if [ ! -f "$memo" ]; then
  old=$(sed -n 's/^custom_shaders //p' "$state" 2>/dev/null)
  for s in $old; do case "$s" in cursor-trail-*) set_ curseur "$s";; esac; done
  set_ shake on; set_ shake_niv 2; set_ shake_style 0
fi

# Fabrique le shader de tremblement demandé (copie de celui de Kitty avec d'autres réglages)
shake_pipeline() {  # $1 niveau, $2 style → chemin du .pipeline
  local n=$1 s=$2 nom="tremblement-$1-$2"
  mkdir -p "$shdir"
  if [ ! -f "$shdir/$nom.pipeline" ]; then
    "$kitty_bin" +runpy "from importlib.resources import files; print(files('kitty.shaders.custom').joinpath('screen-shake.slang').read_text(),end='')" \
      | sed "s/SHAKE_MODE = 0;/SHAKE_MODE = $s;/; s/AMPLITUDE_PIXELS = 12.0;/AMPLITUDE_PIXELS = ${AMP[$n]}.0;/; s/SHAKES = 4.0;/SHAKES = ${SHK[$n]}.0;/" > "$shdir/$nom.slang"
    printf 'startgroup\n    animation_start bell-in-window\n    animation_stop %s\n    animation_curve linear\n    animation_step 16\n    shaders %s\nendgroup\n' "${DUR[$n]}" "$shdir/$nom.slang" > "$shdir/$nom.pipeline"
  fi
  echo "$shdir/$nom.pipeline"
}

combinaison() {  # la ligne custom_shaders sans le tremblement
  echo "$(get curseur) $(get fond) $(get effet) $(get retro)" | xargs
}
appliquer() {
  local s; s="$(combinaison)"
  [ "$(get shake on)" = on ] && s="$s $(shake_pipeline "$(get shake_niv 2)" "$(get shake_style 0)")"
  s=$(echo "$s" | xargs)
  if [ -z "$s" ]; then echo "# aucun shader" > "$state"; else echo "custom_shaders $s" > "$state"; fi
  for p in $(pgrep -x kitty); do [ "$(readlink -f /proc/$p/exe 2>/dev/null)" = "$kitty_bin" ] && kill -SIGUSR1 "$p"; done
  return 0
}
libelle() {  # $1 nom du tableau, $2 valeur → libellé
  local -n T=$1; local e; for e in "${T[@]}"; do [ "${e#*|}" = "$2" ] && { echo "${e%%|*}"; return; }; done; echo "Aucun"
}
choisir() {  # $1 titre, $2 message, puis les lignes → numéro choisi
  local t="$1" m="$2"; shift 2
  printf '%s\n' "$@" | rofi -dmenu -i -no-custom -format i -p "$t" -mesg "$m" -theme "$theme"
}
tester() {
  setsid -f "$kitty_bin" --class kitty-test-effets -o initial_window_width=60c -o initial_window_height=8c \
    sh -c 'printf "\n   🫨  Test du tremblement…\n"; sleep 0.9; printf "\a"; sleep 1.6; printf "\a"; sleep 1.6' >/dev/null 2>&1
}

sous_menu() {  # $1 clé, $2 tableau, $3 titre
  local cle=$1 tab=$2 titre=$3; local -n T=$2
  while true; do
    local cur; cur=$(get "$cle"); local lignes=("↩  Retour") e
    for e in "${T[@]}"; do [ "${e#*|}" = "$cur" ] && lignes+=("●  ${e%%|*}") || lignes+=("○  ${e%%|*}"); done
    local i; i=$(choisir "$titre" "Entrée = appliquer tout de suite (aperçu) · Échap = revenir" "${lignes[@]}") || return
    [ -z "$i" ] || [ "$i" = 0 ] && return
    e="${T[$((i-1))]}"; set_ "$cle" "${e#*|}"; appliquer
  done
}

menu_tremblement() {
  while true; do
    local on n s; on=$(get shake on); n=$(get shake_niv 2); s=$(get shake_style 0)
    local L=("↩  Retour" "⏻  Tremblement : $([ "$on" = on ] && echo ON || echo OFF) · clic = changer") k
    for k in 0 1 2 3 4; do [ "$k" = "$n" ] && L+=("●  ${NIV[$k]}") || L+=("○  ${NIV[$k]}"); done
    for k in 0 1; do [ "$k" = "$s" ] && L+=("●  Style : ${STY[$k]}") || L+=("○  Style : ${STY[$k]}"); done
    L+=("▶  Tester maintenant (petite fenêtre qui tremble)")
    local i; i=$(choisir "🫨 Tremblement" "La fenêtre tremble quand une commande échoue (ex. ls /rien)" "${L[@]}") || return
    case "$i" in
      ""|0) return ;;
      1) [ "$on" = on ] && set_ shake off || set_ shake on; appliquer ;;
      [2-6]) set_ shake_niv $((i-2)); set_ shake on; appliquer ;;
      7|8) set_ shake_style $((i-7)); set_ shake on; appliquer ;;
      9) tester ;;
    esac
  done
}

menu_favoris() {
  while true; do
    local L=("↩  Retour") noms=() lignes=() l
    while IFS= read -r l; do [ -n "$l" ] && { noms+=("${l%%|*}"); lignes+=("${l#*|}"); L+=("★  ${l%%|*}"); }; done < <(cat "$favs" 2>/dev/null)
    [ ${#noms[@]} -gt 0 ] && L+=("🗑  Retirer un favori")
    local i; i=$(choisir "★ Mes combinaisons" "Entrée = appliquer" "${L[@]}") || return
    [ -z "$i" ] || [ "$i" = 0 ] && return
    if [ "$i" -le ${#noms[@]} ]; then
      local v="${lignes[$((i-1))]}" x; set_ curseur ""; set_ fond ""; set_ effet ""; set_ retro ""
      for x in $v; do
        case "$x" in cursor-trail-*) set_ curseur "$x";; inside-the-matrix|fireworks|water|underwater) set_ fond "$x";;
          crt|crt-blue|tft|*/crt-*.slang) set_ retro "$x";; *) set_ effet "$x";; esac
      done
      appliquer; notify-send -u low "Effets Kitty" "★ ${noms[$((i-1))]}"; return
    else
      local r; r=$(choisir "🗑 Retirer" "Quel favori retirer ?" "${noms[@]}") || continue
      [ -n "$r" ] && sed -i "$((r+1))d" "$favs"
    fi
  done
}

while true; do
  sh="OFF"; [ "$(get shake on)" = on ] && sh="${NIV[$(get shake_niv 2)]%% ·*} · ${STY[$(get shake_style 0)]}"
  L=()
  [ -n "$MENU_RETOUR" ] && L+=("↩  Retour")
  L+=("🖱️  Curseur : $(libelle CURSEUR "$(get curseur)")"
      "🌌  Fond animé : $(libelle FOND "$(get fond)")"
      "✨  Effet de fenêtre : $(libelle EFFET "$(get effet)")"
      "📺  Rétro : $(libelle RETRO "$(get retro)")"
      "🫨  Tremblement : $sh"
      "★  Mes combinaisons (favoris)"
      "＋  Enregistrer la combinaison actuelle"
      "⏻  Tout désactiver")
  i=$(choisir "🎨 Effets Kitty" "Choisis un effet par ligne : ils s'additionnent · Échap = fermer" "${L[@]}") || break
  [ -z "$i" ] && break
  [ -n "$MENU_RETOUR" ] && { [ "$i" = 0 ] && { setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; break; }; i=$((i-1)); }
  case "$i" in
    0) sous_menu curseur CURSEUR "🖱️ Curseur" ;;
    1) sous_menu fond FOND "🌌 Fond animé" ;;
    2) sous_menu effet EFFET "✨ Effet de fenêtre" ;;
    3) sous_menu retro RETRO "📺 Rétro" ;;
    4) menu_tremblement ;;
    5) menu_favoris ;;
    6) c="$(combinaison)"
       if [ -z "$c" ]; then notify-send -u low "Effets Kitty" "Rien à enregistrer (aucun effet choisi)"
       else n=$(rofi -dmenu -p "★ Nom" -mesg "Nom de cette combinaison : $c" -theme "$theme" < /dev/null)
            [ -n "$n" ] && { echo "${n//|/-}|$c" >> "$favs"; notify-send -u low "Effets Kitty" "★ $n enregistré"; }; fi ;;
    7) set_ curseur ""; set_ fond ""; set_ effet ""; set_ retro ""; set_ shake off; appliquer
       notify-send -u low "Effets Kitty" "Tous les effets sont coupés" ;;
  esac
done
