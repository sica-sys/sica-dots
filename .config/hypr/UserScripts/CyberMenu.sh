#!/usr/bin/env bash
# 🛡️ Boîte à outils Cyber (menu Rofi).
#  • Chaque outil se lance dans Kitty par « CyberMenu.sh run <outil> » (une fonction par outil, pas de texte collé dans une commande).
#  • Ce que tu tapes (cible, URL, pseudo…) est toujours entre guillemets, et refusé s'il est vide, commence par « - »
#    (l'outil le prendrait pour une option) ou contient un caractère de contrôle.
#  • Les résultats vont dans ~/Pentest/loot, avec un nom lisible : outil_cible_jj-mm_HHhMM.txt
#    (ex. nmap_192.168.1.0-24_16-10_02h20.txt) : la cible est « nettoyée » (« / » devient « - », etc.).
#  • nmap : sans mot de passe si nmap a la capacité réseau (setcap, voir le Guide) ; sinon il demande sudo.
export PATH="$HOME/.local/bin:$HOME/go/bin:$PATH"
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
L="$HOME/Pentest/loot"; mkdir -p "$L"
SELF=$(readlink -f "$0")

# ───────────── mode « outil » : lancé dans Kitty par le menu ─────────────
if [ "${1:-}" = run ]; then
  stamp()   { date +%d-%m_%Hh%M; }
  slug()    { printf '%s' "$1" | sed 's/\*/x/g' | tr -c 'A-Za-z0-9._' '-' | sed -E 's/-+/-/g; s/^-+//; s/-+$//' | cut -c1-60; }
  fichier() { echo "$L/$1_$(slug "$2")_$(stamp).txt"; }          # fichier OUTIL CIBLE
  ask() {        # ask "Libellé" → la saisie est dans $REP ; code 1 si refusée
    local p; read -r -e -p "$1 : " p
    p="${p#"${p%%[![:space:]]*}"}"; p="${p%"${p##*[![:space:]]}"}"
    case "$p" in
      "") echo "✗ Saisie vide"; return 1 ;;
      -*) echo "✗ Une saisie ne peut pas commencer par « - » (elle serait prise pour une option de l'outil)"; return 1 ;;
    esac
    if [[ "$p" =~ [[:cntrl:]] ]]; then echo "✗ Caractères non valides"; return 1; fi
    REP=$p; }
  pseudo_ok() { [[ "$REP" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "✗ Pseudo : lettres, chiffres, . _ - seulement"; return 1; }; }
  ask_opt() {    # ask_opt "Libellé" "valeur par défaut" → Entrée seule = la valeur par défaut (peut être vide)
    local p; read -r -e -p "$1 [$2] : " p
    p="${p#"${p%%[![:space:]]*}"}"; p="${p%"${p##*[![:space:]]}"}"
    if [ -n "$p" ] && [[ "$p" == -* ]]; then echo "✗ Une saisie ne peut pas commencer par « - »"; return 1; fi
    REP="${p:-$2}"; }
  liste_ok() {   # liste_ok CHEMIN → le fichier (liste de mots) existe
    [ -f "$1" ] || { echo "✗ Liste introuvable : $1 (installe-la, ou donne un autre chemin)"; return 1; }; }
  choisir_liste() {   # menu Rofi pour choisir une liste de mots → résultat dans $REP ; code 1 si annulé
    local SL="/usr/share/seclists" c
    c=$(printf '%s\n' "❓  Comment ça marche ?" "🌐  Dossiers web (courant)" "🌐  Dossiers web (plus complet)" \
        "🔑  Mots de passe (rockyou)" "👤  Noms d'utilisateurs" "📂  Ouvrir le dossier seclists" "✍️  Coller un chemin" \
        | rofi -dmenu -i -p "Liste de mots" -theme "$TH")
    case "$c" in
      "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" cyber >/dev/null 2>&1; return 1 ;;
      *"courant"*)      REP="$SL/Discovery/Web-Content/common.txt" ;;
      *"plus complet"*) REP="$SL/Discovery/Web-Content/raft-medium-directories.txt" ;;
      *"rockyou"*)
        REP="$SL/Passwords/Leaked-Databases/rockyou.txt"
        if [ ! -f "$REP" ] && [ -f "$REP.tar.gz" ]; then
          notify-send -u low "🔑 rockyou" "Décompression (une seule fois)…"
          tar -xzf "$REP.tar.gz" -C "$(dirname "$REP")"
        fi ;;
      *"utilisateurs"*) REP="$SL/Usernames/Names/names.txt" ;;
      *"Ouvrir"*) xdg-open "$SL" >/dev/null 2>&1 & return 1 ;;
      *"chemin"*) ask "Chemin de la liste" || return 1 ;;
      *) return 1 ;;
    esac
    liste_ok "$REP"; }
  nmap_run() {   # sans sudo si nmap a la capacité réseau ; sinon sudo
    local n; n=$(readlink -f "$(command -v nmap)")
    if command -v getcap >/dev/null && getcap "$n" 2>/dev/null | grep -q cap_net_raw; then NMAP_PRIVILEGED=1 nmap "$@"; else sudo nmap "$@"; fi; }

  lancer() {
    local f
    case "${2:-}" in
      reseau)  r=$(ip -4 a | awk '/inet /&&!/127/{print $2; exit}'); [ -n "$r" ] || { echo "✗ Réseau local introuvable"; return 1; }
               f=$(fichier nmap "$r"); nmap_run -sn -oN "$f" "$r"; echo "→ $f" ;;
      nmap)    ask "Cible (IP, réseau ou nom ; plusieurs : séparées par un espace)" || return 1
               read -r -a cibles <<< "$REP"
               for t in "${cibles[@]}"; do case "$t" in -*) echo "✗ « $t » commence par « - »"; return 1;; esac; done
               f=$(fichier nmap "$REP"); nmap_run -sV -oN "$f" "${cibles[@]}"; echo "→ $f" ;;
      nuclei)  ask "URL" || return 1; f=$(fichier nuclei "$REP"); nuclei -u "$REP" -o "$f"; echo "→ $f" ;;
      whatweb) ask "URL" || return 1; f=$(fichier whatweb "$REP"); whatweb -v "$REP" | tee "$f" ;;
      waf)     ask "URL" || return 1; f=$(fichier waf "$REP"); wafw00f "$REP" | tee "$f" ;;
      nikto)   ask "URL" || return 1; f=$(fichier nikto "$REP"); nikto -h "$REP" -o "$f"; echo "→ $f" ;;
      sherlock) ask "Pseudo" || return 1; pseudo_ok || return 1
               ( cd "$L" && sherlock "$REP" --txt ); echo "→ $L/$REP.txt" ;;
      holehe)  ask "E-mail" || return 1
               [[ "$REP" =~ ^[^[:space:]@]+@[^[:space:]@]+$ ]] || { echo "✗ Ça ne ressemble pas à une adresse e-mail"; return 1; }
               ( cd "$L" && holehe "$REP" --only-used ) ;;
      exif)    ask "Fichier" || return 1; x="${REP/#\~/$HOME}"
               [ -f "$x" ] || { echo "✗ Fichier introuvable : $x"; return 1; }
               f=$(fichier exif "$(basename "$x")"); exiftool "$x" | tee "$f" ;;
      harvest) ask "Domaine" || return 1; theHarvester -d "$REP" -b all -f "$L/harvest_$(slug "$REP")_$(stamp)"; echo "→ $L" ;;
      ffuf)    ask "URL avec FUZZ (ex. http://10.10.10.10/FUZZ)" || return 1; u="$REP"
               [[ "$u" == *FUZZ* ]] || { echo "✗ L'URL doit contenir le mot FUZZ à l'endroit à tester"; return 1; }
               choisir_liste || return 1
               f=$(fichier ffuf "$u"); ffuf -u "$u" -w "$REP" -o "$f"; echo "→ $f" ;;
      hydra)   ask "Cible (IP ou nom)" || return 1; t="$REP"
               ask_opt "Service (ssh, ftp, http-post-form…)" "ssh" || return 1; s="$REP"
               ask "Utilisateur (ex. admin, root)" || return 1; u="$REP"
               choisir_liste || return 1
               f=$(fichier hydra "$t"); hydra -l "$u" -P "$REP" -o "$f" "$t" "$s"; echo "→ $f" ;;
      john)    ask "Fichier de hachages (chemin)" || return 1; x="${REP/#\~/$HOME}"
               [ -f "$x" ] || { echo "✗ Fichier introuvable : $x"; return 1; }
               choisir_liste || return 1
               f=$(fichier john "$(basename "$x")"); john --wordlist="$REP" "$x" | tee "$f"; echo; john --show "$x" ;;
      hashcat) ask "Fichier de hachages (chemin)" || return 1; x="${REP/#\~/$HOME}"
               [ -f "$x" ] || { echo "✗ Fichier introuvable : $x"; return 1; }
               ask_opt "Type de hachage (-m ; 0=MD5, 1000=NTLM, 1800=sha512crypt…)" "0" || return 1; m="$REP"
               choisir_liste || return 1
               f=$(fichier hashcat "$(basename "$x")"); hashcat -m "$m" "$x" "$REP" -o "$f"; echo "→ $f (ou : hashcat -m $m \"$x\" --show)" ;;
      enum4linux) ask "Cible (IP)" || return 1; f=$(fichier enum4linux "$REP"); enum4linux-ng -A "$REP" | tee "$f" ;;
      smb)     ask "Cible (IP)" || return 1; f=$(fichier smbclient "$REP")
               smbclient -L "//$REP" -N 2>&1 | tee "$f"
               echo; echo "Pour ouvrir un partage trouvé : smbclient //$REP/NOM_PARTAGE -N" ;;
      searchsploit) ask "Mot-clé (ex. apache 2.4.49)" || return 1; f=$(fichier searchsploit "$REP"); searchsploit "$REP" | tee "$f" ;;
      *) echo "Outil inconnu : ${2:-}"; return 1 ;;
    esac
  }
  lancer "$@"; echo; read -r -p "[Entrée pour fermer]"; exit 0
fi

# ───────────── menu ─────────────
k() { kitty -e bash "$SELF" run "$1"; }
O="❓ Comment ça marche ?
🔐 Coffres chiffrés
🫧 Bulle deb · conteneurs Podman
🤖 IA locale : expliquer la selection
🛡️ IA : expliquer ce scan (nmap / nikto)
Scan reseau local
Scan cible (nmap)
Nuclei (vulns web)
WhatWeb (technos)
ffuf (fuzzing web)
wafw00f (detecte WAF)
Nikto (scan web)
smbclient (partages SMB)
enum4linux (enumeration SMB)
hydra (mots de passe en ligne)
john (casser des hachages)
hashcat (casser des hachages)
searchsploit (exploits connus)
airgeddon (audit Wi-Fi)
Pseudo (sherlock)
Email (holehe)
SpiderFoot (web)
Metadonnees (exiftool)
Metasploit (exploitation)
recon-ng (OSINT)
theHarvester (emails/domaine)
Wireshark
Notes de pentest"
# « CyberMenu.sh choix "<ligne>" » : lance directement une ligne (utilisé par la console CyberConsole.py, 10/12)
if [ "${1:-}" = choix ]; then C="${2:-}"; else C=$(echo "$O" | rofi -dmenu -i -p "Cyber" -theme "$TH"); fi
case "$C" in
 *"Comment ça marche"*) exec python3 "$HOME/.config/hypr/UserScripts/Guide.py" cyber;;
 *"Coffres chiffr"*) MENU_RETOUR="$0" exec bash "$HOME/.config/hypr/UserScripts/Coffre.sh" menu;;
 *"Bulle deb"*) MENU_RETOUR="$0" exec "$HOME/.config/hypr/UserScripts/Bulle.sh" menu;;
 *"expliquer ce scan"*) MENU_RETOUR="$0" exec python3 "$HOME/.config/hypr/UserScripts/IA.py" scan;;
 *"IA locale"*) exec python3 "$HOME/.config/hypr/UserScripts/IA.py" expliquer;;
 *"reseau local"*) k reseau;;
 *"cible (nmap)"*) k nmap;;
 *Nuclei*)   k nuclei;;
 *WhatWeb*)  k whatweb;;
 *ffuf*)     k ffuf;;
 *wafw00f*)  k waf;;
 *smbclient*) k smb;;
 *enum4linux*) k enum4linux;;
 *hydra*)    k hydra;;
 "john"*)    k john;;
 *hashcat*)  k hashcat;;
 *searchsploit*) k searchsploit;;
 *airgeddon*)
   xhost +SI:localuser:root >/dev/null 2>&1   # évite l'avertissement résolution Wayland au lancement
   if command -v airgeddon >/dev/null; then kitty -e sudo airgeddon
   elif [ -f "$HOME/airgeddon/airgeddon.sh" ]; then kitty --directory "$HOME/airgeddon" -e sudo bash airgeddon.sh
   else notify-send "📡 airgeddon" "non installé — voir le Guide (❓ Comment ça marche ?)"; fi ;;
 *sherlock*) k sherlock;;
 *holehe*)   k holehe;;
 *SpiderFoot*) "$HOME/.config/hypr/UserScripts/CyberSpiderfoot.sh" & ;;
 *Metadonnees*) k exif;;
 *Nikto*)    k nikto;;
 *Metasploit*) kitty -e msfconsole;;
 *recon-ng*) kitty -e recon-ng;;
 *theHarvester*) k harvest;;
 *Wireshark*) wireshark & ;;
 *Notes*) kitty -e nvim "$HOME/Pentest/notes";;
esac
