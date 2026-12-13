#!/usr/bin/env bash
# ⏪ Machine à remonter le temps de la config (page Santé : Super+Shift+D)
#   SauvegardeConfig.sh photo      → prend une photo SI quelque chose a changé (lancé toutes les heures)
#   SauvegardeConfig.sh menu       → menu Rofi : voir, comparer, restaurer
#   SauvegardeConfig.sh archiver   → compresse les photos de plus de 30 jours (fait aussi après chaque photo)
#   SauvegardeConfig.sh derniere   → date de la dernière photo (utilisé par le bilan de santé)
#   SauvegardeConfig.sh avantmaj   → 🛡️ photo complète « Avant la MAJ Hyprland » (+ liste des paquets, version de Hyprland)
#   SauvegardeConfig.sh etat-maj   → « date|version d'avant|version actuelle » de la dernière photo avant MAJ (page Santé)
# Photos « avant MAJ » : ~/Sauvegardes-config/avant-maj/2026-10-15_01h40/ (jamais archivées, on garde les 5 dernières)
# Rangement : ~/Sauvegardes-config/2026/10-octobre/13-10_22h50/  ·  archives : ~/Sauvegardes-config/__archives__/config__2026-09.tar.gz
# Léger : un fichier qui n'a pas changé n'est pas recopié (lien vers la photo précédente).
ROOT="$HOME/Sauvegardes-config"; ARCH="$ROOT/__archives__"; JOURS=30
SOURCES=(.config/hypr .config/nvim .config/kitty .config/cava .config/swaync .config/fastfetch .config/profil-card
         .config/superprod .zshrc)
# Recap_perso et FichePerso changent souvent (recap) ou presque jamais (fiche) : une photo PAR SEMAINE suffit (12/12, demande de Sica)
HEBDO=(Recap_perso FichePerso); HEBDO_DIR="$ROOT/hebdo"; GARDER_HEBDO=8
EXCLUS=(--exclude='wallpaper_effects/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.mp4' --exclude='*.mkv'
        --exclude='*.png' --exclude='*.jpg' --exclude='*.jpeg' --exclude='*.webp' --exclude='*.gif' --exclude='dots-tui*')
AVM="$ROOT/avant-maj"; GARDER_AVM=5
SOURCES_MAJ=(.config/rofi .config/waybar .config/quickshell .config/swaync .config/wallust .config/wlogout .config/btop
             .config/starship.toml .config/Kvantum .config/qt5ct .config/qt6ct .config/gtk-3.0 .config/gtk-4.0)
MOIS=(janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre)
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
menu() { rofi -dmenu -i -no-custom -p "$1" "${O[@]}" -theme-str 'window { width: 820px; } listview { lines: 12; } element-icon { enabled: false; }' ${2:+-mesg "$2"}; }
notif() { notify-send -a "Remonter le temps" "$@"; }
mkdir -p "$ROOT" "$ARCH" "$AVM"

presents() { local s; for s in "${SOURCES[@]}"; do [ -e "$HOME/$s" ] && printf '%s\n' "$s"; done; }
derniere() { find "$ROOT" -mindepth 3 -maxdepth 3 -type d -path "$ROOT/2*" -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -1 | cut -f2; }

photo() {
  local last dest tmp n force="${1:-}"
  last=$(derniere)
  mapfile -t S < <(presents)
  cd "$HOME" || return 1
  if [ -n "$last" ] && [ "$force" != force ]; then          # rien de changé ? on ne fait rien
    n=$(rsync -aRni --delete "${EXCLUS[@]}" "${S[@]}" "$last/" 2>/dev/null | grep -cvE '^\.d|^cd\+\+|^$')
    [ "$n" -eq 0 ] && return 0
  fi
  local m; m=$(date +%-m)
  dest="$ROOT/$(date +%Y)/$(date +%m)-${MOIS[$((m-1))]}/$(date +%d-%m_%Hh%M)"
  [ -e "$dest" ] && dest="${dest}_$(date +%S)"
  mkdir -p "$dest"
  tmp=$(mktemp)
  rsync -aR --delete "${EXCLUS[@]}" ${last:+--link-dest="$last"} --itemize-changes "${S[@]}" "$dest/" > "$tmp" 2>/dev/null
  # liste lisible des fichiers changés (pour le menu)
  grep -E '^[<>c.]f' "$tmp" | awk '{ $1=""; sub(/^ /,""); print }' > "$dest/.changements.txt"
  [ -z "$last" ] && echo "(première photo)" > "$dest/.changements.txt"
  rm -f "$tmp"
  archiver
}

hebdo() {   # 📅 une photo de Recap_perso + FichePerso par semaine (au premier passage de la semaine), on garde les 8 dernières
  local d="$HEBDO_DIR/$(date +%G-semaine-%V)"; [ -d "$d" ] && return 0
  mkdir -p "$d"; cd "$HOME" || return 1
  for x in "${HEBDO[@]}"; do [ -e "$x" ] && rsync -aR "${EXCLUS[@]}" "$x" "$d/"; done
  ls -1d "$HEBDO_DIR"/*-semaine-* 2>/dev/null | sort | head -n -"$GARDER_HEBDO" | xargs -r rm -rf
}

archiver() {
  local garder d an mdir cle tgz; garder=$(derniere)
  find "$ROOT" -mindepth 3 -maxdepth 3 -type d -path "$ROOT/2*" -mtime +$JOURS -printf '%p\n' 2>/dev/null | sort | while read -r d; do
    [ "$d" = "$garder" ] && continue                         # la plus récente reste toujours en place
    mdir=$(dirname "$d"); an=$(basename "$(dirname "$mdir")")
    cle="config__${an}-$(basename "$mdir" | cut -d- -f1)"; tgz="$ARCH/$cle.tar.gz"
    [ -e "$tgz" ] && tgz="$ARCH/${cle}__$(basename "$d").tar.gz"
    tar -czf "$tgz" -C "$ROOT" "${d#$ROOT/}" && rm -rf "$d"
    rmdir "$mdir" "$(dirname "$mdir")" 2>/dev/null
  done
}

version_hypr() { hyprctl version -j 2>/dev/null | jq -r '.tag // .version // empty' 2>/dev/null | sed 's/^v//' | head -1; }

avantmaj() {   # 🛡️ photo complète juste avant une mise à jour de Hyprland / KooL
  local dest s S=() last
  for s in "${SOURCES[@]}" "${SOURCES_MAJ[@]}"; do [ -e "$HOME/$s" ] && S+=("$s"); done
  dest="$AVM/$(date +%Y-%m-%d_%Hh%M)"; [ -e "$dest" ] && dest="${dest}_$(date +%S)"
  last=$(derniere); mkdir -p "$dest/.avant-maj"
  cd "$HOME" || return 1
  rsync -aR "${EXCLUS[@]}" ${last:+--link-dest="$last"} "${S[@]}" "$dest/" 2>/dev/null
  { echo "date=$(date '+%d/%m/%Y %H:%M')"; echo "hyprland=$(version_hypr)"
    echo "paquets_apt=$(dpkg-query -W -f='.\n' 2>/dev/null | wc -l)"; echo "flatpak=$(flatpak list --app --columns=application 2>/dev/null | wc -l)"; } > "$dest/.avant-maj/infos"
  dpkg-query -W -f='${Package} ${Version}\n' 2>/dev/null | sort > "$dest/.avant-maj/paquets-apt.txt"
  flatpak list --app --columns=application,version 2>/dev/null | sort > "$dest/.avant-maj/paquets-flatpak.txt"
  echo "(avant MAJ Hyprland)" > "$dest/.changements.txt"
  ls -1d "$AVM"/*/ 2>/dev/null | sort | head -n -$GARDER_AVM | xargs -r rm -rf      # on garde les 5 dernières
  notif "🛡️ Prêt pour la mise à jour" "Config complète + $(grep -c . "$dest/.avant-maj/paquets-apt.txt") paquets gardés · Hyprland $(version_hypr) · retour : Remonter le temps"
}

etat_maj() {
  local d; d=$(ls -1d "$AVM"/*/ 2>/dev/null | sort | tail -1); [ -n "$d" ] || return 0
  printf '%s|%s|%s\n' "$(stat -c %Y "$d")" "$(sed -n 's/^hyprland=//p' "$d/.avant-maj/infos")" "$(version_hypr)"
}

paquets_diff() {   # paquets ajoutés / retirés depuis une photo avant MAJ
  local d="$1" t; t=$(mktemp)
  { echo "📦 Paquets depuis la photo du $(sed -n 's/^date=//p' "$d/.avant-maj/infos") (Hyprland $(sed -n 's/^hyprland=//p' "$d/.avant-maj/infos") → $(version_hypr))"; echo
    echo "── apt : ajoutés (+) / retirés (-) / versions changées ──"
    diff <(awk '{print $1, $2}' "$d/.avant-maj/paquets-apt.txt") <(dpkg-query -W -f='${Package} ${Version}\n' 2>/dev/null | sort) | grep '^[<>]' | sed 's/^</-/; s/^>/+/'
    echo; echo "── Flatpak ──"
    diff "$d/.avant-maj/paquets-flatpak.txt" <(flatpak list --app --columns=application,version 2>/dev/null | sort) | grep '^[<>]' | sed 's/^</-/; s/^>/+/'
  } > "$t"
  setsid -f kitty --class remonter-temps -e bash -c "less -R '$t'; rm -f '$t'" >/dev/null 2>&1
}

archive_action() {   # 📦 archive complète sauvegarde-rice-*.tar.gz (commande de la section 0 du récap)
  local a="$1" c
  c=$(printf '%s\n' "❓ Comment ça marche ?" "←  Retour" "🔍 Voir ce qu'elle contient" "⏪ Tout remettre depuis cette archive" "📂 Ouvrir son dossier" | menu "📦 $(basename "$a")")
  case "$c" in
    "←  Retour") [ -n "${POINT:-}" ] && return; menu_principal ;;
    "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" sante >/dev/null 2>&1 ;;
    "🔍"*) setsid -f kitty --class remonter-temps -e bash -c "tar tzvf '$a' | less" >/dev/null 2>&1 ;;
    "⏪"*) [ "$(printf '%s\n' "Non, annuler" "Oui, tout remettre depuis $(basename "$a")" | menu "Sûr ?")" = "Oui, tout remettre depuis $(basename "$a")" ] || return
          photo force; tar xzf "$a" -C "$HOME" && notif "⏪ Config remise depuis $(basename "$a")" "L'état d'avant est gardé dans une nouvelle photo"; hyprctl reload >/dev/null 2>&1 ;;
    "📂"*) setsid -f xdg-open "$(dirname "$a")" >/dev/null 2>&1 ;;
  esac
}

ETC="$HOME/.cache/remonter-etiquettes2"; mkdir -p "$HOME/.cache"; declare -A ETQ
[ -f "$ETC" ] && while IFS=$'\t' read -r _k _v; do ETQ["$_k"]="$_v"; done < "$ETC"      # étiquettes déjà calculées (une photo ne change plus)
etiquette() {   # avec mémoire : le calcul n'est fait qu'une fois par photo → le menu s'ouvre vite
  local d="$1" l="${ETQ[$1]:-}"
  [ -n "$l" ] && { echo "$l"; return; }
  l=$(etiquette_calc "$d"); [ -f "$d/.changements.txt" ] || [ -d "$d/.avant-maj" ] && printf '%s\t%s\n' "$d" "$l" >> "$ETC"; echo "$l"
}
etiquette_calc() {   # « 13-10 22h50 · 3 fichiers : user_keybinds.lua, ModulesCustom… »
  local d="$1" n noms nm; nm=$(basename "$d"); nm=${nm/-//}; nm=${nm/_/ }      # 21-10_23h04 → 21/10 23h04
  n=$(grep -vc '^(première' "$d/.changements.txt" 2>/dev/null)
  n=${n:-0}
  noms=$(grep -v '^(première' "$d/.changements.txt" 2>/dev/null | xargs -r -n1 basename 2>/dev/null | head -3 | paste -sd, | sed 's/,/, /g')
  if [ -d "$d/.avant-maj" ]; then echo "🛡️ Avant MAJ Hyprland · $(sed -n 's/^date=//p' "$d/.avant-maj/infos") · Hyprland $(sed -n 's/^hyprland=//p' "$d/.avant-maj/infos") · $(grep -c . "$d/.avant-maj/paquets-apt.txt") paquets"; return; fi
  if grep -q '^(première' "$d/.changements.txt" 2>/dev/null; then echo "⏪ $nm · première photo"
  elif [ "$n" -eq 0 ]; then echo "⏪ $nm · photo manuelle (rien n'avait changé)"
  else echo "⏪ $nm · $n fichier$([ "$n" -gt 1 ] && echo s) : $noms$([ "$n" -gt 3 ] && echo '…')"; fi
}

taille() {   # taille totale : lue dans une mémoire (recalculée en arrière-plan toutes les heures) → plus d'attente
  local f="$HOME/.cache/remonter-taille"
  [ -n "$(find "$f" -mmin -60 2>/dev/null)" ] || setsid -f bash -c "du -sh '$ROOT' 2>/dev/null | cut -f1 > '$f.tmp' && mv '$f.tmp' '$f'" >/dev/null 2>&1
  cat "$f" 2>/dev/null || echo "?"
}
menu_principal() {
  local L=() P=() d c a
  while read -r d; do L+=("$(etiquette "${d%/}")"); P+=("${d%/}"); done < <(ls -1d "$AVM"/*/ 2>/dev/null | sort -r)
  while read -r a; do L+=("📦 Archive complète · $(basename "$a") · $(du -h "$a" | cut -f1)"); P+=("$a"); done < <(ls -1t "$HOME"/Téléchargements/sauvegarde-rice-*.tar.gz 2>/dev/null)
  while read -r d; do L+=("$(etiquette "$d")"); P+=("$d"); done < <(find "$ROOT" -mindepth 3 -maxdepth 3 -type d -path "$ROOT/2*" -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -60 | cut -f2)
  c=$(printf '%s\n' "❓ Comment ça marche ?" ${MENU_RETOUR:+"↩️  Retour au menu"} "📸 Prendre une photo maintenant" "🛡️ Avant la MAJ Hyprland : photo complète maintenant" "📂 Ouvrir le dossier des sauvegardes" "${L[@]}" | menu "⏪ Remonter le temps" "$(taille) au total · une photo par heure si quelque chose change · archives après $JOURS jours")
  case "$c" in
    "") return ;;
    "↩️  Retour au menu") setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0 ;;
    "📸"*) photo force; notif "📸 Photo prise" "$(basename "$(derniere)")"; return ;;
    "🛡️ Avant la MAJ Hyprland : photo"*) avantmaj; return ;;
    "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" sante >/dev/null 2>&1; return ;;
    "📂"*) ouvrir_dossier "$ROOT"; return ;;
  esac
  for i in "${!L[@]}"; do
    [ "${L[$i]}" = "$c" ] || continue
    if [[ "${P[$i]}" == *.tar.gz ]]; then archive_action "${P[$i]}"; else action "${P[$i]}"; fi
  done
}

ouvrir_dossier() {   # ouvre un dossier dans yazi (terminal) ou, à défaut, dans le gestionnaire de fichiers
  local KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
  if command -v yazi >/dev/null; then setsid -f "$KB" --class sauvegardes -e yazi "$1" >/dev/null 2>&1; else setsid -f xdg-open "$1" >/dev/null 2>&1; fi
}
liste() {   # les 10 dernières photos (dont « Avant MAJ ») : « dossier<TAB>étiquette » · lu par la page Santé
  { find "$ROOT" -mindepth 3 -maxdepth 3 -type d -path "$ROOT/2*" -printf '%T@\t%p\n' 2>/dev/null
    local d; for d in "$AVM"/*/; do [ -d "$d" ] && printf '%s\t%s\n' "$(stat -c %Y "$d")" "${d%/}"; done
  } | sort -rn | head -10 | cut -f2 | while read -r d; do printf '%s\t%s\n' "$d" "$(etiquette "$d")"; done
}
action() {
  local d="$1" c f
  local plus=(); [ -d "$d/.avant-maj" ] && plus=("📦 Paquets ajoutés / retirés depuis")
  c=$(printf '%s\n' "❓ Comment ça marche ?" "←  Retour" "🔍 Voir ce qui a changé depuis ce moment" "${plus[@]}" "↩️  Restaurer un seul fichier" "⏪ Tout remettre comme à ce moment" "📂 Ouvrir cette photo" | menu "$(basename "$d")")
  case "$c" in
    "←  Retour") [ -n "${POINT:-}" ] && return; menu_principal ;;
    "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" sante >/dev/null 2>&1 ;;
    "📦"*) paquets_diff "$d" ;;
    "🔍"*) setsid -f kitty --class remonter-temps -e bash -c "cd \"$d\" && for s in \$(ls -A | grep -vxE '\\.changements\\.txt|\\.avant-maj'); do diff -ruN --color=always \"$d/\$s\" \"\$HOME/\$s\" 2>/dev/null; done | less -R; " >/dev/null 2>&1 ;;
    "↩️"*)
      f=$(cd "$d" && find . -type f ! -name '.changements.txt' ! -path './.avant-maj/*' | sed 's#^\./##' | sort | menu "Fichier à restaurer")
      [ -n "$f" ] || return
      photo force                                              # on garde l'état actuel avant de toucher
      mkdir -p "$HOME/$(dirname "$f")" && cp -a "$d/$f" "$HOME/$f" && notif "↩️ Restauré" "$f · état d'avant gardé dans une nouvelle photo" ;;
    "⏪"*)
      [ "$(printf '%s\n' "Non, annuler" "Oui, tout remettre comme le $(basename "$d")" | menu "Sûr ?")" = "Oui, tout remettre comme le $(basename "$d")" ] || return
      photo force
      (cd "$d" && rsync -a --exclude='.changements.txt' --exclude='.avant-maj/' ./ "$HOME/") && notif "⏪ Config remise au $(basename "$d")" "L'état d'avant est gardé dans une nouvelle photo · recharge : Super+Alt+R"
      hyprctl reload >/dev/null 2>&1 ;;
    "📂"*) ouvrir_dossier "$d" ;;
  esac
}

case "${1:-menu}" in
  photo) photo "${2:-}"; hebdo ;;
  menu) menu_principal ;;
  archiver) archiver ;;
  derniere) d=$(derniere); [ -n "$d" ] && stat -c %Y "$d" ;;
  avantmaj) avantmaj ;;
  etat-maj) etat_maj ;;
  liste) liste ;;
  point) POINT=1; [ -d "${2:-}" ] && action "${2%/}" ;;
esac
