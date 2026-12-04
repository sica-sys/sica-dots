#!/usr/bin/env bash
# 🔐 Coffres chiffrés (gocryptfs, sans sudo) — module de la barre Cyber
#   Sur le disque (toujours) : le dossier chiffré, ex. ~/.coffre-chiffre/  ← illisible : noms et contenus chiffrés
#   Ouvert                   : le dossier en clair, ex. ~/Coffre/  ← fichiers utilisables normalement
#   Fermé                    : ce dossier est vide
#   Plusieurs coffres possibles (liste dans ~/.config/coffre-osint/coffres : nom|chiffré|clair|espace|fermeture)
#   Par coffre (clic droit sur 🔐 → clic sur le nom du coffre) : 🗂️ espace spécial où son dossier s'ouvre (vide = n'importe où)
#   et ⏱️ fermeture (vide = réglage général · 15 · 30 · 60 · jamais · espace = dès que l'espace se ferme)
#
#   Coffre.sh etat    → JSON pour Waybar (+ fermeture auto : délai, écran verrouillé)
#   Coffre.sh clic    → aucun ouvert : choisir / mot de passe puis dossier · sinon : referme tout
#   Coffre.sh menu    → menu Rofi (clic droit, et menu 🛡️ Cyber)
#   Coffre.sh verrou  → appelé au verrouillage de l'écran (hypridle)
CONF="$HOME/.config/coffre-osint"; mkdir -p "$CONF"
LISTE="$CONF/coffres"
[ -s "$LISTE" ] || echo "Coffre|$HOME/.coffre-chiffre|$HOME/Coffre" > "$LISTE"
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
ICO="dialog-password"
ESP="$HOME/.config/hypr/UserScripts/especes.txt"

r()        { rofi -dmenu -i -p "$1" -theme "$TH" "${@:2}"; }
mdp()      {   # entrée vide = colle le presse-papiers (Ctrl+V ne passe pas toujours dans Rofi)
  local p; p=$(rofi -dmenu -password -p "$1" -theme "$TH" -theme-str 'listview { enabled: false; }' \
        -mesg "tape le mot de passe · ou laisse vide + Entrée pour coller le presse-papiers" </dev/null) || return 1
  [ -z "$p" ] && p=$(wl-paste -n 2>/dev/null)
  printf '%s' "$p"; }
saisie()   { rofi -dmenu -p "$1" -theme "$TH" -theme-str 'listview { enabled: false; }' </dev/null; }
info()     { rofi -e "$1" -theme "$TH"; }
note()     { notify-send -i "$ICO" "🔐 Coffres" "$1"; }
rafraichir(){ pkill -RTMIN+13 waybar 2>/dev/null; }
delai()    { local d; d=$(cat "$CONF/delai" 2>/dev/null)          # minutes, ou « jamais » ; fichier vide ou abîmé → 30
             case "$d" in jamais|[0-9]*) echo "$d";; *) echo 30;; esac; }
verrou()   { cat "$CONF/verrou" 2>/dev/null || echo oui; }
gestion()  { cat "$CONF/gestionnaire" 2>/dev/null || echo thunar; }   # thunar ou yazi
libelle_delai(){ case "$(delai)" in jamais) echo jamais;; 60) echo "1 h";; *) echo "$(delai) min";; esac; }
noms()     { cut -d'|' -f1 "$LISTE"; }

# charge le coffre $1 : N (nom), C (chiffré), M (clair), FIN (heure de fermeture)
charger()  { N=; C=; M=; E=; D=; IFS='|' read -r N C M E D < <(grep -m1 "^$1|" "$LISTE"); FIN="$CONF/fin-$N"
             [ "$D" = espace ] && [ -z "$E" ] && D=; [ -n "$N" ]; }
maj()      { awk -F'|' -v OFS='|' -v n="$1" -v i="$2" -v v="$3" '$1==n{$i=v}1' "$LISTE" > "$LISTE.t" && mv "$LISTE.t" "$LISTE"; }
duree()    { echo "${D:-$(delai)}"; }                                  # réglage de CE coffre, sinon le général
libelle_c(){ case "$(duree)" in jamais) echo jamais;; espace) echo "dès que l'espace « $E » se ferme";; 60) echo "1 h";; *) echo "$(duree) min";; esac; }
espace_visible() { hyprctl -j monitors 2>/dev/null | jq -r '.[].specialWorkspace.name' 2>/dev/null | grep -qx "special:$1"; }
ouvrir_espace()  { espace_visible "$1" || { hyprctl dispatch "hl.dsp.workspace.toggle_special(\"$1\")" >/dev/null 2>&1; sleep 0.35; }; }
ouvert()   { mountpoint -q "$M" 2>/dev/null; }
existe()   { [ -f "$C/gocryptfs.conf" ]; }
demontage(){ fusermount3 -u "$@" "$M" 2>/dev/null || fusermount -u "$@" "$M" 2>/dev/null; }
utilise()  { fuser -m "$M" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' \
               | xargs -r ps -o comm= -p 2>/dev/null | sort -u | paste -sd ', '; }
armer()    { d=$(duree); date +%s > "$CONF/debut-$N"
             case "$d" in [0-9]*) echo $(( $(date +%s) + d*60 )) > "$FIN";; *) rm -f "$FIN";; esac; }
reste()    { [ -f "$FIN" ] && echo $(( ( $(cat "$FIN") - $(date +%s) + 59 ) / 60 )); }
montrer()  { [ -n "$E" ] && ouvrir_espace "$E"
             if [ "$(gestion)" = yazi ]; then setsid -f kitty --title "🔓 $N" -e yazi "$M" >/dev/null 2>&1
             else setsid -f thunar "$M" >/dev/null 2>&1; fi; }
ouverts()  { for n in $(noms); do charger "$n" && ouvert && echo "$n"; done; }

installe() {
  command -v gocryptfs >/dev/null && return 0
  printf '%s' "sudo apt install -y gocryptfs fuse3 psmisc" | wl-copy
  info "gocryptfs n'est pas installé.
La commande est copiée : colle-la dans un terminal, puis reclique sur 🔐.

sudo apt install -y gocryptfs fuse3 psmisc"
  return 1
}

dossier_vide() {
  mkdir -p "$M"
  [ -z "$(ls -A "$M" 2>/dev/null)" ] && return 0
  info "~/${M#"$HOME"/} contient déjà des fichiers alors que le coffre « $N » est fermé.
Déplace-les ailleurs, puis réessaie (ils seraient cachés par le coffre)."
  return 1
}

ouvrir() {          # ouvrir NOM
  charger "$1" || return
  ouvert && { montrer; return; }
  installe || return
  existe || { creer "$N"; return; }
  dossier_vide || return
  p=$(mdp "🔐 $N · mot de passe") || return; [ -z "$p" ] && return
  err=$(printf '%s\n' "$p" | gocryptfs -q "$C" "$M" 2>&1); code=$?; unset p
  if [ $code -ne 0 ]; then
    [ $code -eq 12 ] && note "❌ $N : mot de passe incorrect" || note "❌ $N : impossible d'ouvrir : $err"
    return
  fi
  armer; rafraichir
  note "🔓 $N ouvert · se referme tout seul : $(libelle_c)"
  montrer
}

fermer() {          # fermer NOM [force]
  charger "$1" || return
  ouvert || return 0
  if ! demontage; then
    q=$(utilise)
    if [ "$2" != force ]; then
      c=$(printf "Fermer quand même\nAnnuler" | r "$N encore utilisé par : ${q:-?}")
      [[ "$c" == Fermer* ]] || return 1
    fi
    pkill -f "yazi $M" 2>/dev/null; sleep 0.3
    demontage || demontage -z
  fi
  rm -f "$FIN"; rafraichir; note "🔐 $N fermé · ~/${M#"$HOME"/} est vide"
}

creer() {           # creer [NOM] — sans nom : demande un nom (nouveau coffre)
  if [ -z "$1" ]; then
    n=$(saisie "🆕 Nom du coffre (ex. Perso, THM)") || return
    n=$(printf '%s' "$n" | tr -cd 'A-Za-z0-9_-'); [ -z "$n" ] && return
    grep -qi "^$n|" "$LISTE" && { info "Un coffre « $n » existe déjà"; return; }
    bas=$(printf '%s' "$n" | tr 'A-Z' 'a-z')
    echo "$n|$HOME/.$bas-coffre|$HOME/$n" >> "$LISTE"
    set -- "$n"
  fi
  charger "$1" || return
  existe && { info "Le coffre « $N » existe déjà"; return; }
  installe || return
  dossier_vide || return
  info "🆕 Création du coffre « $N »
Chiffré : ~/${C#"$HOME"/}   ·   ouvert : ~/${M#"$HOME"/}
Choisis un mot de passe solide (garde-le aussi dans Bitwarden).
⚠️ Sans lui (ni la clé de secours affichée ensuite), les fichiers sont perdus."
  p1=$(mdp "🆕 $N · nouveau mot de passe") || return; [ -z "$p1" ] && return
  p2=$(mdp "🆕 $N · encore une fois") || return
  [ "$p1" = "$p2" ] || { note "❌ Les deux mots de passe sont différents"; return; }
  mkdir -p "$C"
  out=$(printf '%s\n' "$p1" | gocryptfs -init "$C" 2>&1) || { note "❌ Création impossible : $out"; rmdir "$C" 2>/dev/null; unset p1 p2; return; }
  cle=$(printf '%s\n' "$out" | extraire_cle)
  if [ -n "$cle" ]; then printf '%s' "$cle" | wl-copy 2>/dev/null
  else cle="(non lue automatiquement : ouvre le menu du coffre → 🗝️ Afficher la clé de secours)
$(printf '%s\n' "$out" | tail -n 8)"; fi
  info "✅ Coffre « $N » créé.

🔑 Clé de secours (si tu oublies le mot de passe) :
$cle

Elle est aussi copiée dans le presse-papiers : colle-la dans Bitwarden.
Note-la MAINTENANT dans Bitwarden ou sur papier.
Elle ne sera plus jamais affichée."
  printf '%s\n' "$p1" | gocryptfs -q "$C" "$M" && { armer; rafraichir; montrer; }
  unset p1 p2 out cle
}

extraire_cle() { grep -oE '[0-9a-f]{8}(-[0-9a-f]{8}){7}|[0-9a-f]{64}' | head -1; }

cle_secours() {     # cle_secours NOM : réaffiche la clé de secours (mot de passe demandé)
  charger "$1" || return
  existe || return
  command -v gocryptfs-xray >/dev/null || { info "gocryptfs-xray est introuvable.
Réinstalle : sudo apt install --reinstall gocryptfs"; return; }
  p=$(mdp "🗝️ $N · mot de passe") || return; [ -z "$p" ] && return
  out=$(printf '%s\n' "$p" | gocryptfs-xray -dumpmasterkey "$C/gocryptfs.conf" 2>&1); unset p
  cle=$(printf '%s\n' "$out" | extraire_cle)
  if [ -z "$cle" ]; then info "Clé non lue (mot de passe incorrect ?).
$(printf '%s\n' "$out" | tail -n 4)"; return; fi
  printf '%s' "$cle" | wl-copy 2>/dev/null
  info "🗝️ Clé de secours de « $N »

$cle

Copiée dans le presse-papiers : colle-la dans Bitwarden.
Avec elle (et gocryptfs -masterkey) tu peux rouvrir le coffre sans le mot de passe."
  unset cle out
}

changer_mdp() {     # changer_mdp NOM
  charger "$1" || return
  existe || { info "Crée d'abord le coffre « $N »"; return; }
  ouvert && { info "Ferme d'abord « $N » pour changer son mot de passe"; return; }
  a=$(mdp "🔑 $N · mot de passe actuel") || return; [ -z "$a" ] && return
  n1=$(mdp "🔑 $N · nouveau mot de passe") || return; [ -z "$n1" ] && return
  n2=$(mdp "🔑 $N · encore une fois") || return
  [ "$n1" = "$n2" ] || { note "❌ Les deux nouveaux mots de passe sont différents"; return; }
  if printf '%s\n%s\n' "$a" "$n1" | gocryptfs -passwd -q "$C" >/dev/null 2>&1
  then note "✅ $N : mot de passe changé (la clé de secours reste la même)"
  else note "❌ $N : mot de passe actuel incorrect"; fi
  unset a n1 n2
}

etat() {
  now=$(date +%s); txt=""; tip=""; mini=""
  for n in $(noms); do
    charger "$n" || continue
    if ouvert; then
      if [ "$(verrou)" = oui ] && pidof hyprlock >/dev/null; then fermer "$N" force >/dev/null; continue; fi
      if [ "$D" = espace ] && ! espace_visible "$E" && [ $(( now - $(cat "$CONF/debut-$N" 2>/dev/null || echo 0) )) -gt 8 ]; then
        q=$(utilise)   # l'espace est refermé : le coffre se ferme, sauf si un programme s'en sert encore
        if [ -z "$q" ] || { [[ "$q" == thunar* ]] && [[ "$q" != *,* ]]; }; then fermer "$N" force >/dev/null; continue; fi
      fi
      if [ -f "$FIN" ] && [ "$now" -ge "$(cat "$FIN")" ]; then
        q=$(utilise)
        if [ -n "$q" ] && [[ "$q" != thunar* || "$q" == *,* ]]; then
          echo $(( now + 300 )) > "$FIN"; note "⏳ $N encore utilisé ($q) : fermeture repoussée de 5 min"
        else fermer "$N" force >/dev/null; continue; fi
      fi
      m=$(reste)
      txt+="${txt:+ · }$N"; [ -n "$m" ] && { [ -z "$mini" ] || [ "$m" -lt "$mini" ]; } && mini=$m
      tip+="🔓 $N : ouvert${E:+ · espace $E}${m:+ · se referme dans $m min}\n"
    elif existe; then tip+="🔐 $N : fermé\n"
    else tip+="🆕 $N : pas encore créé\n"; fi
  done
  if [ -n "$txt" ]; then t="🔓 $txt${mini:+ $mini min}"; c=on; aide="clic = tout refermer · clic droit = menu"
  else t="<span alpha='40%'>🔐</span>"; c=off; aide="clic = ouvrir (mot de passe) · clic droit = menu"; fi
  printf '{"text":"%s","tooltip":"%s\\n%s","class":"%s"}\n' "$t" "$tip" "$aide" "$c"
}

choisir() {         # choisir un coffre (fermé de préférence) pour le clic
  l=$(noms); [ "$(echo "$l" | wc -l)" -eq 1 ] && { echo "$l"; return; }
  for n in $l; do charger "$n"; existe && echo "🔐 $n" || echo "🆕 $n"; done \
    | r "🔐 Quel coffre ?" | sed 's/^[^ ]* //'
}

clic() {
  o=$(ouverts)
  if [ -n "$o" ]; then for n in $o; do fermer "$n"; done
  else n=$(choisir); [ -n "$n" ] && ouvrir "$n"; fi
}

choix_espace() {    # où le dossier du coffre $1 s'ouvre
  charger "$1" || return
  l="🚫 Aucun (s'ouvre là où je suis)\n"
  while read -r e; do [ -n "$e" ] && l+="🗂️ $e\n"; done < <(grep -E '^[a-z0-9_-]+$' "$ESP" 2>/dev/null)
  grep -qx coffre "$ESP" 2>/dev/null || l+="🆕 Créer l'espace « coffre »\n"
  c=$(printf "%b" "$l" | sed '/^$/d' | r "🗂️ Où ouvrir « $N » ?") || return
  case "$c" in
    🚫*) maj "$N" 4 ""; [ "$D" = espace ] && maj "$N" 5 "" ;;
    🆕*) echo coffre >> "$ESP"; maj "$N" 4 coffre ;;
    🗂️*) maj "$N" 4 "${c#🗂️ }" ;;
  esac
}

choix_fermeture() { # quand le coffre $1 se referme tout seul
  charger "$1" || return
  l="↩️ Comme le réglage général ($(libelle_delai))\n"
  [ -n "$E" ] && l+="🗂️ Dès que l'espace « $E » se ferme\n"
  l+="15 min\n30 min\n1 h\njamais"
  c=$(printf "%b" "$l" | r "⏱️ $N se referme") || return
  case "$c" in
    ↩️*) v="" ;; 🗂️*) v=espace ;; "15 min") v=15 ;; "30 min") v=30 ;; "1 h") v=60 ;; jamais) v=jamais ;; *) return ;;
  esac
  maj "$N" 5 "$v"; charger "$N"; ouvert && armer; rafraichir
}

menu_coffre() {     # sous-menu d'un coffre
  charger "$1" || return
  if ! existe; then O="🆕 Créer ce coffre\n"
  elif ouvert; then O="🔐 Fermer\n📂 Ouvrir le dossier ($(gestion))\n"
  else O="🔓 Ouvrir\n🔑 Changer le mot de passe\n🗝️ Afficher la clé de secours\n"; fi
  existe && ouvert && O+="🗝️ Afficher la clé de secours\n"
  O+="🗂️ Espace spécial : ${E:-aucun (là où je suis)}\n⏱️ Fermeture : $(libelle_c)\n"
  O="❓  Comment ça marche ?\n↩️  Retour\n$O"
  c=$(printf "%b" "$O" | r "$N · ~/${M#"$HOME"/}")
  case "$c" in
    "❓"*)      setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" coffre >/dev/null 2>&1 ;;
    *clé\ de\ secours*) cle_secours "$N"; menu_coffre "$N" ;;
    *Espace\ spécial*) choix_espace "$N"; menu_coffre "$N" ;;
    *Fermeture*)        choix_fermeture "$N"; menu_coffre "$N" ;;
    *Créer*)    creer "$N" ;;
    "🔓 Ouvrir") ouvrir "$N" ;;
    "🔐 Fermer") fermer "$N" ;;
    *dossier*)  montrer ;;
    *mot\ de\ passe*) changer_mdp "$N" ;;
    *Retour*)   menu ;;
  esac
}

menu() {
  O="❓  Comment ça marche ?\n"
  O+="↩️  Retour\n"
  for n in $(noms); do
    charger "$n"
    if ! existe; then O+="🆕 $N · pas encore créé\n"
    elif ouvert; then m=$(reste); O+="🔓 $N · ouvert${m:+ · $m min}${E:+ · 🗂️ $E}\n"
    else O+="🔐 $N · fermé${E:+ · 🗂️ $E}\n"; fi
  done
  O+="➕ Nouveau coffre\n"
  O+="📂 Ouvrir avec : $(gestion)\n"
  O+="⏱️ Fermeture auto (réglage général) : $(libelle_delai)\n"
  O+="🔒 Fermer aussi quand l'écran se verrouille : $(verrou)\n"
  c=$(printf "%b" "$O" | sed '/^$/d' | r "🔐 Coffres" -mesg "clique sur un coffre pour régler son 🗂️ espace spécial et son ⏱️ fermeture")
  case "$c" in
    "➕ Nouveau coffre") creer ;;
    *Ouvrir\ avec*)
      [ "$(gestion)" = thunar ] && echo yazi > "$CONF/gestionnaire" || echo thunar > "$CONF/gestionnaire"; menu ;;
    *Fermer\ aussi*)
      [ "$(verrou)" = oui ] && echo non > "$CONF/verrou" || echo oui > "$CONF/verrou"; menu ;;
    *Fermeture\ auto*)
      d=$(printf "15 min\n30 min\n1 h\njamais" | r "⏱️ Se refermer tout seul après"); v=
      case "$d" in "15 min") v=15;; "30 min") v=30;; "1 h") v=60;; jamais) v=jamais;; esac
      [ -z "$v" ] && { menu; exit; }; echo "$v" > "$CONF/delai"
      for n in $(ouverts); do charger "$n"; armer; done; rafraichir; menu ;;
    *Comment\ ça\ marche*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" coffre >/dev/null 2>&1 ;;
    *Retour*)  setsid -f bash -c "${MENU_RETOUR:-bash $HOME/.config/hypr/UserScripts/CyberMenu.sh}" >/dev/null 2>&1 ;;
    ?*" · "*)  n=$(printf '%s' "$c" | sed 's/^[^ ]* //; s/ · .*//'); menu_coffre "$n" ;;
  esac
}

case "${1:-}" in
  etat)   etat ;;
  clic)   clic ;;
  menu)   menu ;;
  verrou) [ "$(verrou)" = oui ] && for n in $(ouverts); do fermer "$n" force; done ;;
  ouvrir) ouvrir "${2:-$(noms | head -1)}" ;;
  fermer) fermer "${2:-$(noms | head -1)}" ;;
  *)      sed -n '2,12p' "$0" ;;
esac
