# nom: Barre Cyber + boîte à outils
# groupe: 9-Cyber
# duree: 22
# flou: non
clip() {
  titre "🛡️ Barre Cyber" "Super+Alt+Y · une barre rien que pour la cybersécurité" 2.5; sleep 1.5
  local deja; deja=$("$U/Presentation.sh" etat)
  waybar_style "[TOP] Cyber"; [ "$deja" = oui ] || "$U/Presentation.sh" _on >/dev/null 2>&1; sleep 3      # mode présentation : IP / VPN cachés
  titre "Boîte à outils" "nmap, nuclei, whatweb, sherlock, nikto… résultats rangés dans loot" 2.5; sleep 1
  vu 6 "$U/CyberMenu.sh"
  titre "🫧 Bulle · 🔐 coffres · 📡 réseau · 🎯 TryHackMe" "tout dans la barre" 2.5; sleep 3.5
  [ "$deja" = oui ] || "$U/Presentation.sh" _off >/dev/null 2>&1; sleep 1
}
