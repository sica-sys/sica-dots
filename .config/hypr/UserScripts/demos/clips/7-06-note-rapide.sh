# nom: Note rapide (Super+O)
# groupe: 7-Mes outils
# duree: 12
# flou: non
clip() {
  local B="$HOME/Notes/Boite-de-reception.md"; garde "$B"           # la boîte de réception est remise comme avant
  titre "⚡ Note rapide" "Super+O → une idée notée sans la souris" 2.5; sleep 2
  vu 3 python3 "$U/Notes.py" menu
  lance python3 "$U/Notes.py" rapide; sleep 2
  tape "Idée : un fond animé pour l'écran de verrouillage"; sleep 1.5; touche Return; sleep 1.5
  titre "📥 Boîte de réception" "rangée avec la date" 2; sleep 2
  rend
}
