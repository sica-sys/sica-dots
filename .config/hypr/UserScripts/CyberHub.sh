#!/usr/bin/env bash
# 🎯 Menu Cyber : clic sur 🎯 THM (barre Cyber) · Super+O → 🎯 Cyber
#   notes de machines (THM / HTB / labo), modèles, VPN TryHackMe, espaces spéciaux « cyber » et « demo », boîte à outils.
#   Le clic droit sur 🎯 THM garde l'ancien réflexe : connecter / couper le VPN d'un coup.
U="$HOME/.config/hypr/UserScripts"; LISTE="$U/especes.txt"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
for n in cyber demo; do grep -qx "$n" "$LISTE" 2>/dev/null || echo "$n" >> "$LISTE"; done   # les deux tiroirs existent pour Super+Shift+Z
vpn_ip() { ip -4 a show tun0 2>/dev/null | awk '/inet /{print $2}' | cut -d/ -f1; }
nfen() { hyprctl -j clients 2>/dev/null | jq "[.[] | select(.workspace.name == \"special:$1\")] | length" 2>/dev/null || echo 0; }

L=("❓  Comment ça marche ?")
[ -n "${MENU_RETOUR:-}" ] && L+=("↩️  Retour")
L+=("🆕  Nouvelle note de machine…" "📂  Notes cyber" "🧩  Modèles…")
IP=$(vpn_ip)
[ -n "$IP" ] && L+=("🔌  VPN THM : couper  (connecté $IP)") || L+=("🔌  VPN THM : connecter")
L+=("🗂️  Espace cyber : ouvrir / fermer  ·  $(nfen cyber) fenêtre(s)" "🧪  Espace demo : ouvrir / fermer  ·  $(nfen demo) fenêtre(s)"
    "📤  Envoyer la fenêtre active dans un espace…" "🛠️  Boîte à outils (nmap, nuclei…)")
r=$(printf '%s\n' "${L[@]}" | rofi -dmenu -i -no-custom -p "🎯 Cyber" "${O[@]}" -theme-str 'listview { lines: 10; } element-icon { enabled: false; }') || exit 0
case "$r" in
  "❓"*) exec python3 "$U/Guide.py" cyber ;;
  "↩️"*) exec bash -c "$MENU_RETOUR" ;;
  "🆕"*) exec python3 "$U/Notes.py" machine ;;
  "📂"*) exec python3 "$U/Notes.py" cyber ;;
  "🧩"*) exec python3 "$U/Notes.py" modeles ;;
  "🔌"*) exec bash "$U/CyberTHM.sh" ;;
  "🗂️"*) exec bash "$U/Especes.sh" ouvrir cyber ;;
  "🧪"*) exec bash "$U/Especes.sh" ouvrir demo ;;
  "📤"*) n=$(grep -E '^[a-z0-9_-]+$' "$LISTE" | awk '!v[$0]++' | rofi -dmenu -i -no-custom -p "📤 Envoyer la fenêtre dans quel espace ?" "${O[@]}" ) || exit 0
         [ -z "$n" ] && exit 0
         hyprctl dispatch "hl.dsp.window.move({ workspace = \"special:$n\", follow = false })" >/dev/null 2>&1
         notify-send -a "Cyber" "📤 Fenêtre envoyée dans l'espace « $n »" "Ouvre-le avec Super+Shift+Z" ;;
  "🛠️"*) MENU_RETOUR="$0" exec bash "$U/CyberMenu.sh" ;;
esac
