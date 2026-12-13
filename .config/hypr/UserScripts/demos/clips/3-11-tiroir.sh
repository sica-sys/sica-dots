# nom: Tiroir de la Waybar
# groupe: 3-Ma déco
# duree: 9
# flou: non
clip() {
  titre "🧩 Le tiroir" "masquer ou montrer chaque élément de la barre" 2.5; sleep 2
  lance python3 "$U/Tiroir.py" tiroir; sleep 5; ferme_py Tiroir.py
}
