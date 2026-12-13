# nom: Atelier de code
# groupe: 8-IA locale
# duree: 10
# flou: non
clip() {
  titre "🧑‍💻 Atelier de code" "Python, JavaScript, Bash, Rust · corrigé par l'IA locale" 2.5; sleep 2
  lance python3 "$U/Atelier.py"; sleep 6; ferme_py Atelier.py
}
