#!/usr/bin/env bash
# Installe sica-dots par-dessus KooL's Hyprland dots.
#   ./install.sh --simulation   montre ce qui serait fait, sans rien modifier
#   ./install.sh                installe (tes fichiers actuels sont sauvegardés avant)
#   ./uninstall.sh              revient en arrière (remet tes anciens fichiers)
# Les chemins du dépôt sont écrits « /home/USER » : l'installation les remplace par ton dossier personnel.
set -e
SIM=0; if [ "${1:-}" = "--simulation" ] || [ "${1:-}" = "-n" ]; then SIM=1; fi
D="$(cd "$(dirname "$0")" && pwd)"
[ -d "$HOME/.config/hypr/UserScripts" ] || { echo "Installe d'abord KooL's Hyprland dots (JaKooLit) : https://github.com/JaKooLit/Hyprland-Dots"; exit 1; }
ST="$HOME/.local/state"; B="$ST/sica-dots-sauvegarde-$(date +%Y%m%d-%H%M%S)"; MAN="$ST/sica-dots-manifest"
cd "$D"

# 1) dépendances (ne bloque pas : on te dit seulement ce qui manque)
manque=()
for c in python3 cava ffmpeg wf-recorder grim slurp hyprpicker playerctl mpv jq kitty rofi waybar pactl nmcli btop; do command -v "$c" >/dev/null || manque+=("$c"); done
command -v magick >/dev/null || command -v convert >/dev/null || manque+=("imagemagick")
python3 -c "import gi; gi.require_version('Gtk','3.0'); gi.require_version('GtkLayerShell','0.1')" 2>/dev/null || manque+=("python3-gi + gtk-layer-shell")
if [ ${#manque[@]} -gt 0 ]; then echo "⚠️  Dépendances manquantes (installe-les avec ton gestionnaire de paquets) : ${manque[*]}"; else echo "✓ Dépendances principales présentes"; fi
echo "   (facultatif : bluez (bluetoothctl) pour le Bluetooth, gocryptfs pour les coffres, fastfetch et pokemon-colorscripts pour le terminal, les outils de la barre Cyber)"

# 2) fichiers concernés
mapfile -t L < <(find .config FichePerso -type f 2>/dev/null | sort)
nv=0; rp=0
for f in "${L[@]}"; do if [ -e "$HOME/$f" ]; then rp=$((rp+1)); else nv=$((nv+1)); fi; done
echo "📦 ${#L[@]} fichiers : $nv nouveaux, $rp qui remplacent un des tiens (sauvegardés avant)."

if [ "$SIM" = 1 ]; then
  echo; echo "── SIMULATION : rien n'est modifié ──"
  echo "Sauvegarde prévue dans : $B"
  echo "Fichiers qui seraient remplacés (20 premiers) :"
  n=0; for f in "${L[@]}"; do [ -e "$HOME/$f" ] && { echo "   ~/$f"; n=$((n+1)); [ $n -ge 20 ] && break; }; done
  echo "Retour en arrière après installation : ./uninstall.sh"
  exit 0
fi

# 3) installation
mkdir -p "$ST" "$B"; : > "$MAN"; echo "$B" > "$ST/sica-dots-derniere-sauvegarde"
for f in "${L[@]}"; do
  if [ -e "$HOME/$f" ]; then mkdir -p "$B/$(dirname "$f")"; cp -a "$HOME/$f" "$B/$f"; echo "R $f" >> "$MAN"; else echo "N $f" >> "$MAN"; fi
  mkdir -p "$HOME/$(dirname "$f")"; cp -a "$f" "$HOME/$f"
  if grep -qI '/home/USER' "$HOME/$f" 2>/dev/null; then sed -i "s#/home/USER#$HOME#g" "$HOME/$f"; fi
done
find "$HOME/.config/hypr/UserScripts" "$HOME/.config/hypr/scripts" "$HOME/FichePerso" -type f \( -name '*.sh' -o -name '*.py' \) -exec chmod +x {} + 2>/dev/null || true
[ -f "$HOME/FichePerso/textes.conf" ] || cp "$HOME/FichePerso/textes.exemple.conf" "$HOME/FichePerso/textes.conf" 2>/dev/null || true
echo "✓ sica-dots installé. Ancienne config sauvegardée dans : $B"
echo "  Pour revenir en arrière : ./uninstall.sh"
command -v hyprctl >/dev/null && hyprctl reload >/dev/null 2>&1 || true
