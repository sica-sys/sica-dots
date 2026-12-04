#!/usr/bin/env bash
# 🎯 VPN TryHackMe : connecte / coupe.
# Ton .ovpn (~/Pentest/vpn) est COPIÉ dans /etc/openvpn/client/thm.ovpn, un fichier qui appartient à root :
# la règle sudo « sans mot de passe » ne vaut que pour cette copie, jamais pour un fichier que tu peux modifier.
export DISPLAY=:0 DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus"
notif(){ notify-send "TryHackMe" "$1"; }
ROOTCFG=/etc/openvpn/client/thm.ovpn
if pgrep -x openvpn >/dev/null; then
  sudo pkill -x openvpn; sleep 1; notif "VPN coupé ❌"
else
  O=$(find ~/Pentest/vpn -iname "*.ovpn" | head -1)
  [ -z "$O" ] && { notif "Aucun .ovpn dans ~/Pentest/vpn"; exit; }
  # copie protégée : à la première fois, ou quand tu télécharges un nouveau .ovpn (mot de passe demandé dans un terminal)
  if [ ! -f "$ROOTCFG" ] || [ "$O" -nt "$ROOTCFG" ]; then
    kitty --title "VPN : copie protégée de ton .ovpn" -e bash -c \
      'sudo mkdir -p /etc/openvpn/client && sudo install -m 600 -o root -g root "$1" "$2" && echo "✓ copie protégée faite" || read -r -p "✗ échec [Entrée]"' _ "$O" "$ROOTCFG"
  fi
  [ -f "$ROOTCFG" ] || { notif "Copie du .ovpn absente : VPN non lancé"; exit; }
  sudo openvpn --config "$ROOTCFG" --daemon
  sleep 3
  ip a show tun0 >/dev/null 2>&1 && notif "VPN connecté ✅" || notif "Échec connexion"
fi
pkill -RTMIN+9 waybar 2>/dev/null
