# nom: Tâches épinglées
# groupe: 7-Mes outils
# duree: 9
# flou: non
clip() {
  titre "📌 Tâches épinglées" "Super+Alt+P · la liste sort de la pastille 📌" 2.5; sleep 2
  lance python3 "$U/Epingle.py" liste; sleep 5; ferme_py 'Epingle.py liste'
}
