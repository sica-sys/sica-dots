# nom: Bulle deb (VM isolée) + conteneurs Podman
# groupe: 9-Cyber
# duree: 20
# flou: non
clip() {
  titre "🫧 Une bulle pour les tests" "VM Debian isolée (Bubbles) · bordure orange" 2.5; sleep 2
  vu 6 "$U/Bulle.sh" menu
  if hyprctl clients -j | jq -e 'any(.[]; .class | test("guest_os"))' >/dev/null 2>&1; then   # la bulle est ouverte : on la montre
    titre "Fenêtres de la bulle" "terminal, Zen, Burp Suite… avec la bordure orange" 2.5
    hyprctl dispatch focuswindow 'class:^(org\.chromium\.guest_os\..*)$' >/dev/null 2>&1; sleep 6
  else
    titre "Zen, Burp Suite, VPN TryHackMe" "tout reste dans la bulle, jamais sur le PC" 3; sleep 4
  fi
  titre "🐳 Conteneurs Podman" "terminal, journaux, démarrer / arrêter" 2; sleep 1
  vu 4 "$U/Bulle.sh" podman
}
