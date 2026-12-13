#!/usr/bin/env bash
# 🏠 Menu principal du bureau (Super+Z · clic molette sur la Cava) + réglages Platine / Cava
U="$HOME/.config/hypr/UserScripts"; CONF="$U/bureau.conf"
rasi="$HOME/.config/hypr/rofi/config-kitty-theme.rasi"
SOUS="${1:-}"; NIV=1     # NIV=1 : liste des réglages · NIV=2 : un réglage précis (style, couleur…)
menu() {  # chaque liste a « ← Retour » : niveau 1 → menu principal · niveau 2 → réglages Cava / Platine
  local o=(-dmenu -i -p "$1") r; o+=("${TO[@]}" -theme-str 'window { width: 820px; } listview { lines: 14; columns: 1; } element-icon { enabled: false; }')   # même présentation que Super+Z
  r=$({ echo "↩️  Retour"; cat; } | rofi "${o[@]}")
  case "$r" in "❓"*) setsid -f python3 "$U/Guide.py" perso >/dev/null 2>&1; kill $$; exit 0 ;; esac
  if [ "$r" = "↩️  Retour" ]; then
    if [ "$NIV" = 1 ]; then if [ -n "${BUREAU_RETOUR:-}" ]; then setsid -f bash -c "$BUREAU_RETOUR" >/dev/null 2>&1; else setsid -f "$0" >/dev/null 2>&1; fi; else setsid -f "$0" "$SOUS" >/dev/null 2>&1; fi
    kill $$; exit 0
  fi
  printf '%s\n' "$r"; }
get() { local v; v=$(grep -E "^$1=" "$CONF" 2>/dev/null | tail -1 | cut -d= -f2-); echo "${v:-$2}"; }
set_() { touch "$CONF"; sed -i "/^$1=/d" "$CONF"; echo "$1=$2" >> "$CONF"; }
restart_platine() {
  pkill -f 'UserScripts/Platine.py' 2>/dev/null; sleep 0.3
  [ "$(get platine on)" = on ] && setsid -f python3 "$U/Platine.py" >/dev/null 2>&1
}
restart_cava() {
  pkill -f 'UserScripts/CavaLiquide.py' 2>/dev/null; sleep 0.4
  { [ "$(get cava_haut off)" = on ] || [ "$(get cava_bas off)" = on ]; } && setsid -f python3 "$U/CavaLiquide.py" >/dev/null 2>&1
}
pipette() { sleep 0.3; hyprpicker -f hex 2>/dev/null | grep -oE '#[0-9a-fA-F]{6}' | tail -1; }
favori() {   # ajoute une couleur à « Mes couleurs » (8 max, la plus récente en premier)
  local f; f=$(get cava_favoris ""); f=$(printf '%s\n' "$1" ${f//,/ } | awk '!v[tolower($0)]++' | head -8 | paste -sd,)
  set_ cava_favoris "$f"; }
[ "${1:-}" = liste ] || { pkill -x rofi && exit 0; }      # « liste » = lu par la fenêtre Bureau (Bureau.py) : ne ferme pas Rofi

# ─────────────── 🏠 Menu principal (Super+Z · clic molette sur la Cava) ───────────────
#   BureauMenu.sh          → tout, rangé par catégories (comme Super+H)
#   BureauMenu.sh sante    → seulement « Santé du système » (clic droit sur 😄 dans la barre)
#   BureauMenu.sh cava | platine → les réglages détaillés
#   BureauMenu.sh perso    → 🎨 Personnalisation : tout ce qui change le look (fonds, flou, shaders Kitty, Cava, Rofi, Neovim…)
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; TO=(); [ -f "$T" ] && TO=(-theme "$T")
H="$HOME/.config/hypr"
esc() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
LIG=(); CLE=()
cat_() { LIG+=("<b>━━━━  $(esc "$1")  ━━━━</b>"); CLE+=("--"); }
it()   { local pad=$(( 44 - ${#1} )); [ $pad -lt 2 ] && pad=2
         LIG+=("$(esc "$1")$(printf '%*s' $pad '')<span alpha='50%'>$(esc "$3")</span>"); CLE+=("$2"); }
sante_une_ligne() {   # tout ce qui touche à la santé est dans UNE page (Super+Shift+D) : état, mises à jour, SicaCheck, sauvegardes, mise à jour KooL…
  local pct e="🩺" n x y
  [ -f "$HOME/.cache/sante/score" ] && read -r pct _ < "$HOME/.cache/sante/score"
  if [ -n "$pct" ]; then if [ "$pct" -ge 95 ]; then e="😄"; elif [ "$pct" -ge 80 ]; then e="🙂"; elif [ "$pct" -ge 60 ]; then e="😐"; else e="😟"; fi; fi
  x=$(grep -c . "$HOME/.cache/mises-a-jour/apt" 2>/dev/null); y=$(grep -c . "$HOME/.cache/mises-a-jour/flatpak" 2>/dev/null); n=$(( ${x:-0} + ${y:-0} ))
  it "$e  Santé et sauvegardes${pct:+ : $pct %}$([ $n -gt 0 ] && echo " · $n mises à jour")" sante "Super+Shift+D · tout y est : SicaCheck, maj, photos, KooL"
}
sante_items() {
  local pct pb e="🩺" n
  [ -f "$HOME/.cache/sante/score" ] && read -r pct pb _ < "$HOME/.cache/sante/score"
  if [ -n "$pct" ]; then if [ "$pct" -ge 95 ]; then e="😄"; elif [ "$pct" -ge 80 ]; then e="🙂"; elif [ "$pct" -ge 60 ]; then e="😐"; else e="😟"; fi; fi
  local x y; x=$(grep -c . "$HOME/.cache/mises-a-jour/apt" 2>/dev/null); y=$(grep -c . "$HOME/.cache/mises-a-jour/flatpak" 2>/dev/null)
  n=$(( ${x:-0} + ${y:-0} ))
  cat_ "🩺 SANTÉ DU SYSTÈME"
  it "$e  État de santé${pct:+ : $pct %}" sante "Super+Shift+D"
  it "🔄  Mises à jour$([ $n -gt 0 ] && echo " ($n)" || echo " · tout est à jour")" maj "clic sur l'icône $e"
  it "🛡️  Mise à jour KooL : avant / après" avantmaj "photo avant · réparation après · comparer · nettoyer"
  local bt; bt=$(python3 "$U/Batteries.py" court 2>/dev/null)
  it "🔋  Batteries${bt:+ : $bt}" batteries "interne · amovible · usure, cycles, temps restant"
  local sm; sm=$(python3 "$U/Session.py" etat 2>/dev/null)
  it "$([ "$sm" = oui ] && echo "☑️" || echo "⬜")  Se souvenir de la session (rouvrir mes applis à la connexion)" session "coché = sauvegardé toutes les 2 min et à la déconnexion · clic pour cocher/décocher"
}
perso_items() {   # 🎨 tout ce qu'on peut personnaliser, regroupé (Super+Z → 🎨 Personnalisation…)
  
  it "↩️  Retour" @tout "Super+Z"
  cat_ "🖼️ FOND D'ÉCRAN"
  it "🖼️  Carrousel de fonds" carrousel "Super+W"
  it "✨  Effets + (pixel art, teinte Cava…)" effets "Super+Shift+W"
  it "🎞️  Fond d'écran animé" anime "Super+Shift+W → Fonds animés"
  cat_ "🪟 FENÊTRES"
  it "🎬  Animations" panim "Super+Shift+A"
  it "🪄  Effets : gouttes, wobble, glow, flou de mouvement" peffets "style du flou · intensité · couleurs"
  cat_ "🎵 COULEURS ET MUSIQUE"
  it "🎚️  Réglages Cava (style, couleur, ★ mes couleurs…)" @cava "goutte, barre, transparence"
  it "🪟  Couleur Cava dans les applis : $(get cava_applis off)" pcavapp "clic = on / off"
  it "🔍  Quelles applis prennent la couleur ?" pcavliste "liste de tes applis"
  it "💿  Réglages Platine" @platine "style, position, taille"
  cat_ "🖥️ TERMINAL"
  it "🖥️  Shaders Kitty" pshaders "Super+Alt+K"
  it "🦊  Fastfetch : éditeur de thème (logo, Pokémon…)" pfastfetch ""
  cat_ "👤 FICHE PERSO"
  it "👤  Fiche perso (styles A à G dedans)" pfiche "clic sur le profil"
  cat_ "📝 NEOVIM"
  it "📊  Dashboard Neovim" pnvdash "Super+Alt+N"
  it "🎨  Thème de la barre Lualine" plualine "Super+Z → Neovim"
  it "🧩  Modules Neovim" pnvmod "Super+Alt+M"
}
principal_complet() {   # l'ancienne liste complète (🔎 Tout chercher) : recherche au clavier dans TOUT
  it "↩️  Retour" @tout "Super+Z"
  cat_ "❓ AIDE"
  it "🔧  Réparer les droits des scripts (si un menu ne s'ouvre plus)" droits "chmod +x · aussi dans le Guide, 1re page"
  it "📖  Guide complet (tout expliqué + dépannage)" guide "Super+H → 1re ligne"
  it "❓  Aide-mémoire (tous mes raccourcis)" aide "Super+H"
  sante_une_ligne
  cat_ "🎨 PERSONNALISATION"
  it "🎨  Personnalisation… (fonds, flou, Cava, Rofi, Neovim…)" @perso "tout ce qui change le look"
  cat_ "🖥️ TERMINAL"
  it "🍎  Bad Apple : une vidéo en caractères dans le terminal" badapple "Super+Alt+Z → 🍎"
  cat_ "🎓 APPRENDRE"; SANS_REPERES=1 apprendre_liste
  cat_ "💼 PRO"; pro_liste
  cat_ "🎵 MUSIQUE ET SÉRIES"
  it "♪   Albums / Tous les titres" albums ""
  it "🎧  En lecture (selon le style de fenêtre musique)" enlecture "clic sur la Cava"
  it "🎼  Lecteur : file d'attente, playlists" lecteur "bouton 📋 de « En lecture »"
  it "📻  Radios en ligne" radios "Super+Shift+M"
  it "🎞️  Mes séries" series "Super+Alt+A"
  cat_ "🧰 OUTILS"
  it "🔎  Recherche web (DuckDuckGo, Wikipédia, YouTube…)" recherche "Super+S"
  it "🔤  Texte : lire une zone · traduire" texte "Super+Alt+T"
  it "🤖  IA locale… (question, sélection, capture, notes, scan, musique)" ia "Super+Alt+I"
  it "🍅  Pomodoro" pomodoro "clic droit sur 🍅 / module Super Productivity"
  it "🕒  Horloge (normale · binaire · robot · les 3)" horloge "peaclock aux couleurs de la Cava"
  it "🧮  Calculatrice et conversions · carnet de calcul" calcul "Super+Alt+C"
  it "🗂️  Espaces spéciaux (tiroirs de fenêtres)" especes "Super+Shift+Z"
  it "🎲  Générer un mot de passe (genpass)" genpass "terminal : genpass"
  it "🔳  Créer un QR code (lien ou texte → image)" qrcode "~/Images/QR · copié aussi"
  it "🔐  Coffres chiffrés" coffre "barre Cyber → 🔐"
  cat_ "📅 AGENDA"
  it "☀️  Ma journée : rendez-vous, tâches, objectif du jour, défi (ouvrir la fenêtre)" resume "Super+O → ☀️"
  it "🔔  Résumé au démarrage : $(case "$(get resume_auto notif)" in notif) echo "notification discrète";; fenetre) echo "fenêtre qui s'ouvre";; *) echo "rien";; esac)" resauto "clic = changer (notification → fenêtre → rien)"
  it "📅  Agenda du mois (+ tâches Super Productivity)" agenda "clic sur la date"
  it "🗓️  Petit calendrier" mini "clic sur l'heure"
  it "📆  Les 7 prochains jours" semaine "clic droit sur l'heure"
  it "➕  Ajouter un rendez-vous ou une tâche" ajout ""
  it "📝  Bloc-notes" notes "Super+O · clic droit sur la date"
  it "⚡  Note rapide" noterapide "Super+O → ⚡"
  it "☁️  Météo" meteo ""
  cat_ "🎬 VIDÉO"
  it "🎬  Vidéo : démos, flou, enregistrer, intros, téléchargement…" demos "Super+Alt+Z"
  cat_ "🧭 BARRES"
  it "🛡️  Barre Cyber ↔ barre normale" cyber "Super+Alt+Y"
  it "↻   Recharger la barre et les menus" refresh "Super+Alt+R"
}
musique_items() {
  it "↩️  Retour" @tout "Super+Z"
  it "♪   Albums / Tous les titres" albums ""
  it "🎧  En lecture (selon le style de fenêtre musique)" enlecture "clic sur la Cava"
  it "🎼  Lecteur : file d'attente, playlists" lecteur "bouton 📋 de « En lecture »"
  it "📻  Radios en ligne" radios "Super+Shift+M"
  it "🎞️  Mes séries" series "Super+Alt+A"
}
outils_items() {
  it "↩️  Retour" @tout "Super+Z"
  it "🔎  Recherche web (DuckDuckGo, Wikipédia, YouTube…)" recherche "Super+S"
  it "🔤  Texte : lire une zone · traduire" texte "Super+Alt+T"
  it "🤖  IA locale… (question, sélection, capture, notes, scan, musique)" ia "Super+Alt+I"
  it "🧑‍🤝‍🧑  Équipe Sica : agents Claude (cartes, coach cyber, relecteur) · à la demande" equipe "jamais automatique · compte ton forfait"
  it "🍅  Pomodoro" pomodoro "clic droit sur 🍅 / module Super Productivity"
  it "🕒  Horloge (normale · binaire · robot · les 3)" horloge "peaclock aux couleurs de la Cava"
  it "🧮  Calculatrice et conversions · carnet de calcul" calcul "Super+Alt+C"
  it "🗂️  Espaces spéciaux (tiroirs de fenêtres)" especes "Super+Shift+Z"
  it "🎲  Générer un mot de passe (genpass)" genpass "terminal : genpass"
  it "🔳  Créer un QR code (lien ou texte → image)" qrcode "~/Images/QR · copié aussi"
  it "🔐  Coffres chiffrés" coffre "barre Cyber → 🔐"
  it "🍎  Bad Apple : une vidéo en caractères dans le terminal" badapple "Super+Alt+Z → 🍎"
}
apprendre_liste() {   # 🎓 tout ce qui sert à apprendre, au même endroit (Super+Z → 🎓 Apprendre · Super+Alt+G)
  cat_ "🗺️ MON PARCOURS"
  it "🗺️  Mon parcours DevOps : la tâche du jour, les 13 étapes, cours et certificats" devops "aussi dans Ma journée (Super+O)"
  cat_ "🧠 RÉVISER"
  it "🎯  Objectif du jour : ma barre, ma série et par quoi commencer (dans Ma journée)" objectif "Super+O aussi"
  it "🃏  Révisions : mes cartes à répétition espacée (remplace Anki)" revisions "Super+Alt+G → 🎓 Apprendre"
  cat_ "💻 CODER"
  it "🧑‍💻  Atelier de code (Python · JavaScript · Bash · Rust : recettes, défis, IA locale)" atelier "Super+Alt+G → 🎓 Apprendre"
  cat_ "🤖 IA LOCALE"
  it "⚡  Modèles d'IA : en choisir un plus rapide, télécharger, mesurer la vitesse" modelesia "aussi dans Super+Alt+I"
  cat_ "🖥️ TERMINAL"
  it "🖥️  Clishe : parler à ton terminal en langage normal" clishe "Ctrl+G sur le prompt (à activer)"
  it "🐧  Arc Academy : apprendre les commandes dans un dossier sans danger" arct "commande : arct · dossier ~/ArcAcademy"
  it "🎮  GameShell : apprendre le shell en jouant (reprendre ma partie)" gshell "~/gameshell-save.sh"
  it "🆕  GameShell : nouvelle partie" gshellnew "~/gameshell.sh"
  cat_ "🛡️ CYBER"
  it "🌐  Atelier réseau : sous-réseaux, ports, OSI, nmap (exercices corrigés + examen)" reseau "Super+Alt+G → 🎓 Apprendre"
  it "🕸️  Atelier web (OWASP) : injection SQL, XSS, cookies, en-têtes (exercices corrigés + examen)" webatelier "Super+Alt+G → 🎓 Apprendre"
  it "🔐  Atelier crypto : base64, hex, César, XOR, hachage (exercices corrigés + examen)" cryptoatelier "Super+Alt+G → 🎓 Apprendre"
  it "🔍  Atelier logs / SOC : lire auth.log, access.log, pare-feu, repérer l'attaque (+ examen)" logs "Super+Alt+G → 🎓 Apprendre"
  it "🏴  CTF maison : 25 défis « trouve le flag » (crypto, logs, web local, Linux), flags différents à chaque fois" ctf "Super+Alt+G → 🎓 Apprendre"
  it "🎤  Simulateur d'entretien : SOC, réseau, Linux, logs, pentest, RH, formation, anglais (correction par points clés)" entretien "Super+Alt+G → 🎓 Apprendre"
  it "🎯  TryHackMe : connecter / couper le VPN" thm "aussi dans la barre Cyber"
  it "📚  Nouvelle salle TryHackMe : note prête (ton IP VPN remplie, cartes → Révisions)" thmsalle "Super+Alt+G → 🎓 Apprendre"
  [ -n "${SANS_REPERES:-}" ] && return
  cat_ "📖 SE REPÉRER"
  it "📖  Guide complet (tout expliqué + dépannage)" guide "Super+H → 1re ligne"
  it "❓  Aide-mémoire (tous mes raccourcis)" aide "Super+H"
}
apprendre_items() {
  it "↩️  Retour" @tout "Super+Z"
  apprendre_liste
}
agenda_items() {
  it "↩️  Retour" @tout "Super+Z"
  it "☀️  Ma journée : rendez-vous, tâches, objectif du jour, défi (ouvrir la fenêtre)" resume "Super+O → ☀️"
  it "🔔  Résumé au démarrage : $(case "$(get resume_auto notif)" in notif) echo "notification discrète";; fenetre) echo "fenêtre qui s'ouvre";; *) echo "rien";; esac)" resauto "clic = changer (notification → fenêtre → rien)"
  it "📅  Agenda du mois (+ tâches Super Productivity)" agenda "clic sur la date"
  it "🗓️  Petit calendrier" mini "clic sur l'heure"
  it "📆  Les 7 prochains jours" semaine "clic droit sur l'heure"
  it "➕  Ajouter un rendez-vous ou une tâche" ajout ""
  it "📝  Bloc-notes" notes "Super+O · clic droit sur la date"
  it "⚡  Note rapide" noterapide "Super+O → ⚡"
  it "☁️  Météo" meteo ""
}
barres_items() {
  it "↩️  Retour" @tout "Super+Z"
  it "🛡️  Barre Cyber ↔ barre normale" cyber "Super+Alt+Y"
  it "↻   Recharger la barre et les menus" refresh "Super+Alt+R"
  it "🙈  Éléments de la barre : masquer / montrer" tiroir "flèche ▾ dans la barre"
  it "⏳  Temps d'écran" ecran "sablier dans la barre"
  it "✳  Consommation Claude" usage "pastille ✳ dans la barre"
  it "🎙️  Dictée vocale : lancer / arrêter" dictee "micro dans la barre · clic droit = réglages"
}
pro_liste() {   # 💼 outils pour les candidatures (Super+Z → 💼 Pro…)
  it "🧾  CV classique : photo, 2 colonnes (PDF, 1 page)" cvclassique "~/Documents/CV · tout vient de ta fiche pro"
  it "📏  CV sobre : 1 colonne, sans photo (le plus sûr pour les sites d'offres)" cvsobre "lu par les logiciels de tri (ATS)"
  it "🛡️  CV cyber : comme le classique + « Projets & labs » et GitHub" cvcyber "pour les formations et postes cyber"
  it "🎯  Candidatures : mon tableau$(r=$(python3 "$U/Candidatures.py" resume 2>/dev/null); [ -n "$r" ] && echo " · $r")" candid "statuts, relances à J+7 · Super+O → Aujourd'hui"
  it "➕  Ajouter une candidature" candidajout "organisme, poste, lien, date"
  it "✉️  Lettre de motivation : brouillon depuis ta fiche (IA locale facultative)" lettre "type de poste → offre → lettre à retoucher, PDF"
  it "🎤  Pitch 30 secondes : cybersécurité (chrono pour s'entraîner)" pitchcyber "« Parlez-moi de vous »"
  it "📦  Pitch 30 secondes : logistique" pitchlogi "même fenêtre, autre texte"
  it "🕐  Pitch d'une minute (version longue)" pitchlong "50 à 70 secondes"
  it "🏆  Certificats et projets : mes 12 PDF par thème, choix pour le CV" certifs "formation Colombbus · dates lues sur les PDF"
  it "📄  Ouvrir un certificat (liste)" certifopen "~/Documents/Certificats"
  it "🎙️  Simulateur d'entretien : questions + correction (comme dans Apprendre)" entretien "SOC, réseau, RH, anglais…"
  it "🎯  Entretien complet chronométré (8 questions)" entretiencomplet "SOC · bilan à la fin"
  it "🪪  Carte de visite sobre : fond blanc, impression (PDF + image)" cartesobre "~/Pictures/Convertis · QR code vers ton lien"
  it "🌙  Carte de visite sombre : aux couleurs Cava du moment" cartesombre "PDF + image"
  it "🛡️  Carte de visite cyber : style terminal" cartecyber "PDF + image"
  it "🔗  Lien du QR code de la carte (GitHub · LinkedIn · site)" cartelien "choisis où mène le QR"
  it "✏️  Modifier mes infos (pro.conf)" cvedit "même fichier que la fiche pro (clic droit sur le profil)"
  it "📂  Ouvrir le dossier des CV" cvdossier "~/Documents/CV"
}
pro_items() {   # 💼 Pro regroupé (demande de Sica, 10/12) : un « … » par famille, le détail s'ouvre dans une liste
  it "↩️  Retour" @tout "Super+Z"
  it "🎯  Candidatures…$(r=$(python3 "$U/Candidatures.py" resume 2>/dev/null); [ -n "$r" ] && echo " · $r")" g_candid "mon tableau · ajouter"
  it "🧾  CV…" g_cv "classique · sobre · cyber · mes infos · dossier"
  it "✉️  Lettre de motivation" lettre "brouillon depuis ta fiche, PDF"
  it "🎤  Pitch…" g_pitch "cyber · logistique · 1 minute"
  it "🎙️  Entretien…" g_entretien "simulateur · chronométré"
  it "🏆  Certificats…" g_certif "par thème · ouvrir un PDF"
  it "🪪  Carte de visite…" g_carte "sobre · sombre · cyber · lien du QR"
}
# groupes Pro : clé du groupe → titre et lignes de pro_liste (une seule définition, lue aussi par l'anneau via « liste »)
declare -A GRP_TITRE=([g_candid]="🎯 Candidatures" [g_cv]="🧾 CV" [g_pitch]="🎤 Pitch" [g_entretien]="🎙️ Entretien" [g_certif]="🏆 Certificats" [g_carte]="🪪 Carte de visite")
declare -A GRP_CLES=([g_candid]="candid candidajout" [g_cv]="cvclassique cvsobre cvcyber cvedit cvdossier" [g_pitch]="pitchcyber pitchlogi pitchlong"
                     [g_entretien]="entretien entretiencomplet" [g_certif]="certifs certifopen" [g_carte]="cartesobre cartesombre cartecyber cartelien")
# sous-liste d'un groupe Pro : les lignes de pro_liste dont la clé est donnée, en liste Verre dépoli (pas d'accordéon)
pro_groupe() {   # $1 = titre · $2… = clés
  local titre=$1; shift; local LIG=() CLE=() k i
  it() { LIG+=("$1"); CLE+=("$2"); }
  pro_liste
  local L2=() C2=(); for k in "$@"; do for i in "${!CLE[@]}"; do [ "${CLE[$i]}" = "$k" ] && { L2+=("${LIG[$i]}"); C2+=("$k"); }; done; done
  local VRAI=/usr/local/bin/rofi; [ -x "$VRAI" ] || VRAI=/usr/bin/rofi
  i=$(printf '%s\n' "${L2[@]}" | "$VRAI" -dmenu -i -no-custom -format i -p "$titre" -theme "$HOME/.config/hypr/rofi/themes/Verre-Depoli.rasi" \
      -theme-str "window { width: 720px; } listview { lines: ${#L2[@]}; } element-icon { enabled: false; }")
  [ -n "$i" ] && exec "$0" "@@${C2[$i]}"; exit 0
}
principal() {   # 🏠 le menu Super+Z : court, chaque « … » ouvre un sous-menu
  it "📖  Guide" guide "📖 le guide, 1re page"
  it "📖  Guide complet (tout expliqué + dépannage)" guide "Super+H → 1re ligne"
  it "❓  Aide-mémoire (tous mes raccourcis)" aide "Super+H"
  it "🔧  Réparer les droits des scripts (si un menu ne s'ouvre plus)" droits "chmod +x"
  sante_une_ligne
  it "🧭  Barres et bureau…" @barres "barre Cyber · recharger"
  it "🎨  Personnalisation… (fonds, flou, Cava, Rofi, Neovim…)" @perso "tout ce qui change le look"
  it "🎵  Musique et séries…" @musique "albums · lecture · radios · séries"
  it "🧰  Outils…" @outils "centre de contrôle · IA · recherche · mots de passe…"
  it "🎓  Apprendre… (atelier de code, terminal, jeux, cyber)" @apprendre "Super+Alt+G"
  it "📅  Agenda, notes et météo…" @agenda "agenda · notes · météo · résumé du jour"
  it "💼  Pro… (CV, candidatures, carte de visite)" @pro "CV en PDF · suivi des candidatures · carte"
  it "🎬  Vidéo…" @video "démos · enregistrer · flou · intros · téléchargement"
  it "🔎  Tout chercher (liste complète)" @complet "recherche au clavier dans tous les menus"
}
ouvrir() {  # $1 = titre · $2 = message
  local i; i=$(printf '%s\n' "${LIG[@]}" | rofi -dmenu -i -markup-rows -no-custom -format i -p "$1" "${TO[@]}" -mesg "$2" \
    -theme-str 'window { width: 820px; } listview { lines: 16; } element-icon { enabled: false; } textbox { text-color: #9a94b8; } entry { placeholder: "Tape pour chercher (ex. cava, vidéo, mot de passe)…"; }')
  [ -n "$i" ] && echo "${CLE[$i]}"; }

case "${1:-}" in
  cava)
    choice=$(printf '%s\n' "🪟  Couleur Cava dans les applis (GTK / Qt) : $(get cava_applis off)" "🔍  Quelles applis prennent la couleur ?" \
      "󰺢  Style Cava (haut + bas) : $(get cava_style blocs)" "󰏘  Couleur Cava (haut + bas) : $(get cava_couleur wallust)" \
      "󰽰  Cava liquide (haut) : $(get cava_haut off)" "󰕾  Barre Cava (bas) : $(get cava_bas off)" \
      "󰘖  Hauteur de la barre du bas : $(get cava_bas_hauteur moyenne)" "󰂵  Transparence Cava : $(get cava_opacite 90) %" "󰹑  Bordure Cava (fenêtres) : $(get bordure_cava off)" "🖼️  Contour Cava des fenêtres (Séries, Centre…) : $(get contour_cava on)" | menu "🎚️ Réglages Cava"); NIV=2 ;;
  platine)
    choice=$(printf '%s\n' "󰎆  Platine : $(get platine on)" \
      "󰁌  Position de la platine : $(get platine_pos bas-droite)" "󰩨  Taille de la platine : $(get platine_taille moyenne)" | menu "💿 Réglages Platine"); NIV=2 ;;
  perso)
    perso_items
    k=$(ouvrir "🎨 Personnalisation" "Tout ce qui change le look, au même endroit · ← Retour dans chaque outil revient ici") ;;
  sante)
    it "↩️  Retour" @tout "Super+Z"; sante_items
    k=$(ouvrir "🩺 Santé" "Clic sur 😄 dans la barre = la page Santé · Super+Z = tout le menu") ;;
  musique) musique_items; k=$(ouvrir "🎵 Musique et séries" "Tout ce qui touche à la musique et aux séries · ← Retour dans chaque outil revient ici") ;;
  outils)  outils_items;  k=$(ouvrir "🧰 Outils" "Les outils du bureau · ← Retour dans chaque outil revient ici") ;;
  apprendre) apprendre_items; k=$(ouvrir "🎓 Apprendre" "Tout pour apprendre, au même endroit · ← Retour dans chaque outil revient ici") ;;
  pro)     pro_items;     k=$(ouvrir "💼 Pro" "Tout vient de ta fiche pro · ← Retour dans chaque outil revient ici") ;;
  agenda)  agenda_items;  k=$(ouvrir "📅 Agenda" "Agenda, notes, météo · ← Retour dans chaque outil revient ici") ;;
  video)   exec python3 "$U/Anneau.py" video ;;     # 🎬 Vidéo = la rubrique Vidéo de l'anneau (13/12 ; avant : fenêtre Bureau (= Super+Alt+Z)
  barres)  barres_items;  k=$(ouvrir "🧭 Barres et bureau" "Barre Cyber et rechargement · ← Retour dans chaque outil revient ici") ;;
  liste)   # 🏠 pour la fenêtre Bureau (Bureau.py) : rubrique ⇥ type ⇥ texte ⇥ clé ⇥ aide (mêmes lignes que ce menu : une seule source)
    it()   { printf '%s\t%s\t%s\t%s\t%s\n' "$RUB" it "$1" "$2" "$3"; }
    cat_() { printf '%s\t%s\t%s\t\t\n' "$RUB" cat "$1"; }
    RUB=accueil; principal
    for RUB in perso musique outils apprendre agenda pro barres sante; do "${RUB}_items"; done
    RUB=prodetail; pro_liste                                          # le détail des groupes Pro (pour les ouvrir sur place)
    for g in "${!GRP_CLES[@]}"; do printf 'grp\tgrp\t%s\t%s\t\n' "$g" "${GRP_CLES[$g]}"; done
    exit 0 ;;
  @@*)     k="${1#@@}" ;;     # lancer directement une ligne du menu par sa clé (ex. « BureauMenu.sh @@cvcyber », utilisé par Ma journée → priorités)
  tout)    principal_complet; k=$(ouvrir "🔎 Tout" "Tape pour chercher dans TOUT le bureau · chaque ligne montre son raccourci") ;;
  *)
    principal
    k=$(ouvrir "🏠 Bureau" "Super+Z ou clic molette sur la Cava · les « … » ouvrent un sous-menu · 🔎 pour tout chercher") ;;
esac
export MENU_RETOUR="${BUREAU_RETOUR:-$0${1:+ $1}}"   # ouvert depuis la fenêtre Bureau → « Retour » y revient     # les menus ouverts d'ici ont « ← Retour au menu »
if [ -n "${k:-}" ]; then
  case "$k" in
    g_*)         pro_groupe "${GRP_TITRE[$k]}" ${GRP_CLES[$k]} ;;
    --) exec "$0" "${1:-}" ;;                       # un titre de catégorie : on rouvre
    pcavapp) [ "$(get cava_applis off)" = on ] && set_ cava_applis off || set_ cava_applis on
             python3 "$U/CouleurApplis.py"
             notify-send "🪟 Couleur Cava dans les applis : $(get cava_applis off)" "$( [ "$(get cava_applis off)" = on ] && echo "les applis la prennent à leur prochain lancement" || echo "thèmes d'origine remis")"
             exec "$0" perso ;;
    pcavliste) python3 "$U/CouleurApplis.py" liste; exit 0 ;;
    sicacheck) exec python3 "$U/Diagnostic.py" ;;
    droits) find "$U" "$H/scripts" "$HOME/.config/fastfetch" "$HOME/simple-fastfetch-theme-manager" -type f \( -name "*.sh" -o -name "*.py" \) -exec chmod +x {} + 2>/dev/null; notify-send "🔧 Droits réparés" "Tous les scripts sont de nouveau exécutables"; exit 0 ;;
    pguide) exec python3 "$U/Guide.py" perso ;;  sguide) exec python3 "$U/Guide.py" sante ;;
    gd:*) exec python3 "$U/Guide.py" "${k#gd:}" ;;
    @musique) exec "$0" musique ;;  @outils) exec "$0" outils ;;  @apprendre) exec "$0" apprendre ;;  @agenda) exec "$0" agenda ;;  @pro) exec "$0" pro ;;  @video) exec "$0" video ;;  @barres) exec "$0" barres ;;  @complet) exec "$0" tout ;;
    @tout) exec "$0" ;;  @cava) exec "$0" cava ;;  @platine) exec "$0" platine ;;  @perso) exec "$0" perso ;;
    peffets) exec bash "$U/Effets.sh" ;;
    pflou) exec "$U/DecoNiveau.sh" flou ;;  popacite) exec "$U/DecoNiveau.sh" opacite ;;  panim) exec "$H/scripts/Animations.sh" ;;
    pshaders) exec "$H/scripts/Kitty_shaders.sh" ;;  pfastfetch) setsid -f bash "$HOME/simple-fastfetch-theme-manager/run.sh" >/dev/null 2>&1 ;;  profi) exec "$H/scripts/RofiThemeSelector.sh" ;;  pfiche) exec "$H/scripts/ProfilCard.sh" ;;
    pnvdash) exec "$H/scripts/DashboardNvim.sh" ;;  plualine) exec "$H/scripts/LualineThemes.sh" ;;  pnvmod) exec "$H/scripts/NvimModules.sh" ;;
    session) python3 "$U/Session.py" bascule; exec "$0" sante ;;
    sante) exec "$U/BilanSante.sh" ;;      maj) exec "$U/MisesAJour.sh" menu ;;   temps) exec "$U/BilanSante.sh" ;;  avantmaj) exec "$U/MajKool.sh" menu ;;
    carrousel) choice="carrousel" ;;       jakoolit) choice="JaKooLit" ;;
    effets) exec "$U/EffetsPlus.sh" ;;  anime) exec "$U/FondAnime.sh" ;;
    albums) exec python3 "$U/Lecteur.py" albums ;;    enlecture) exec python3 "$U/NowPlaying.py" ;;    lecteur) exec python3 "$U/Lecteur.py" ;;
    cavamini) exec bash "$U/CavaMini.sh" ;;
    cmatrix) exec bash "$U/TerminalAnime.sh" ;;
    radios) exec "$U/RofiBeats.sh" ;;      series) exec "$U/series/MesSeries.sh" ;;
    texte) exec "$U/Texte.sh" menu ;;  recherche) exec "$U/Recherche.sh" ;;      calcul) exec "$U/Calcul.sh" ;;  horloge) exec "$U/Horloge.sh" menu ;;  qrcode) exec python3 "$U/QrCode.py" ;;  genpass) KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty; exec "$KB" --class genpass -e "$HOME/.local/bin/genpass" ;;  pomodoro) exec python3 "$U/Pomodoro.py" menu ;;  ia) exec python3 "$U/IAPoste.py" ;;  equipe) exec python3 "$U/Equipe.py" ;;  atelier) exec bash "$U/Atelier.sh" menu ;;  revisions) exec python3 "$U/Revisions.py" ;;  devops) exec python3 "$U/ParcoursDevops.py" ;;  reseau) exec python3 "$U/Reseau.py" ;;  logs) exec python3 "$U/Logs.py" ;;  webatelier) exec python3 "$U/Web.py" ;;  cryptoatelier) exec python3 "$U/CryptoAtelier.py" ;;  progres) exec python3 "$U/Resume.py" progres ;;  objectif) exec python3 "$U/Resume.py" objectif ;;  defi) exec python3 "$U/Resume.py" defi ;;  entretien) exec python3 "$U/Entretien.py" ;;  ctf) exec python3 "$U/CTF.py" ;;  thmsalle) exec python3 "$U/Notes.py" salle ;;  modelesia) exec bash "$U/ModelesIA.sh" ;;
    arct) exec bash "$U/Apprendre.sh" arct ;;  gshell) exec bash "$U/Apprendre.sh" gameshell ;;  gshellnew) exec bash "$U/Apprendre.sh" gameshell-neuf ;;
    thm) exec bash "$U/CyberTHM.sh" ;;
    cvclassique) setsid -f python3 "$U/Cv.py" classique >/dev/null 2>&1; exit 0 ;;  cvsobre) setsid -f python3 "$U/Cv.py" sobre >/dev/null 2>&1; exit 0 ;;  cvcyber) setsid -f python3 "$U/Cv.py" cyber >/dev/null 2>&1; exit 0 ;;
    cvedit) KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty; setsid -f "$KB" -e "${EDITOR:-nvim}" "$HOME/FichePerso/pro/pro.conf" >/dev/null 2>&1; exit 0 ;;
    candid) setsid -f python3 "$U/Candidatures.py" >/dev/null 2>&1; exit 0 ;;  candidajout) setsid -f python3 "$U/Candidatures.py" ajouter >/dev/null 2>&1; exit 0 ;;
    cartesobre) setsid -f python3 "$U/Carte.py" sobre >/dev/null 2>&1; exit 0 ;;  cartesombre) setsid -f python3 "$U/Carte.py" sombre >/dev/null 2>&1; exit 0 ;;  cartecyber) setsid -f python3 "$U/Carte.py" cyber >/dev/null 2>&1; exit 0 ;;
    cartelien) l=$(python3 "$U/Carte.py" liens | rofi -dmenu -i -p "🔗 Lien du QR" -mesg "Le QR code de la carte mènera à ce lien (✔ = celui d'aujourd'hui)" "${TO[@]}" -theme-str 'window { width: 640px; } listview { lines: 5; } element-icon { enabled: false; }')
                [ -n "$l" ] && python3 "$U/Carte.py" lien "$(echo "$l" | awk '{print $2}')"; exit 0 ;;
    batteries) setsid -f python3 "$U/Batteries.py" >/dev/null 2>&1; exit 0 ;;
    certifs) setsid -f python3 "$U/Certificats.py" >/dev/null 2>&1; exit 0 ;;  certifopen) setsid -f python3 "$U/Certificats.py" choisir >/dev/null 2>&1; exit 0 ;;
    lettre) setsid -f python3 "$U/Lettre.py" >/dev/null 2>&1; exit 0 ;;
    pitchcyber) setsid -f python3 "$U/Pitch.py" cyber >/dev/null 2>&1; exit 0 ;;  pitchlogi) setsid -f python3 "$U/Pitch.py" logistique >/dev/null 2>&1; exit 0 ;;  pitchlong) setsid -f python3 "$U/Pitch.py" long >/dev/null 2>&1; exit 0 ;;
    entretiencomplet) exec python3 "$U/Entretien.py" complet ;;
    cvdossier) mkdir -p "$HOME/Documents/CV"; setsid -f xdg-open "$HOME/Documents/CV" >/dev/null 2>&1; exit 0 ;;
    prohelp) rofi -e "💼 Pro : tes outils de candidature.
📄 Les trois CV sont fabriqués depuis ta fiche pro (le fichier pro.conf, celui du clic droit sur le profil) : tu changes une ligne, tu relances, le PDF est à jour. Ils tiennent sur une page A4 et sont rangés dans ~/Documents/CV.
🧾 Classique : photo ronde, deux colonnes. 📏 Sobre : une seule colonne, sans photo, le plus sûr pour les sites d'offres. 🛡️ Cyber : comme le classique, avec une section « Projets & labs » (lignes PROJET= dans pro.conf) et ton GitHub.
Si aucun outil PDF n'est installé, le CV s'ouvre dans le navigateur : Ctrl+P puis « Enregistrer au format PDF ».
🎯 Candidatures : un tableau (organisme, poste, date, statut). Un clic sur le statut passe au suivant ; une candidature envoyée depuis 7 jours est signalée « à relancer », aussi dans Ma journée. Les données restent dans un fichier chez toi (~/.local/share/candidatures).
✉️ Lettre de motivation : tu choisis le type de poste (et tu peux coller l'offre), une lettre s'ouvre, écrite avec les faits de ta fiche pro ; les [crochets] sont à écrire toi-même ; copie, PDF (dans ~/Documents/CV/Lettres) ou ajout à tes candidatures. L'IA locale peut l'adapter ou la raccourcir, mais elle est refusée si elle ajoute un chiffre ou change tes faits.
🏆 Certificats : une page avec tes certificats rangés par thème (cyber, développement, maintenance), tes projets GitHub, et ➕ pour choisir ceux à mettre sur le CV (ta fiche pro est réécrite après une copie de sécurité).
🎤 Pitch : ton « Parlez-moi de vous » en 30 secondes (cyber ou logistique) ou 1 minute, écrit depuis ta fiche ; une fenêtre avec chrono et bilan, et un bouton pour cacher le texte et le dire par cœur. Le texte est à toi : ✏️ le modifie (~/FichePerso/pro/pitch-*.txt).
🎙️ Entretien : le même simulateur que dans Apprendre (questions, points clés, entretien complet chronométré).
🪪 Carte de visite : trois styles (85 × 55 mm) avec un QR code vers ton GitHub, LinkedIn ou site, enregistrées dans ~/Pictures/Convertis." "${TO[@]}"; exec "$0" pro ;;
    apprhelp) rofi -e "🎓 Apprendre : tout ce qui sert à apprendre, au même endroit.
🃏 Révisions : tes cartes à revoir chaque jour (répétition espacée), avec correction tolérante.
💻 Atelier de code : recettes en Python, JavaScript, Bash et Rust, que tu modifies et lances pour de vrai.
🖥️ Clishe : tu écris une phrase, il te montre la vraie commande. 🐧 Arc Academy : tu apprends les commandes dans un dossier sans danger (arct). 🎮 GameShell : tu apprends le shell en jouant, ta partie est sauvegardée.
🌐 Atelier réseau : sous-réseaux, masques, ports, modèle OSI et nmap, avec exercices au hasard corrigés et un mode examen. 🔍 Atelier logs : de faux journaux (SSH, web, pare-feu, sudo) avec une attaque cachée à repérer, corrigés par le programme. 🕸️ Atelier web : injection SQL, XSS, traversée de chemins, cookies, en-têtes et Top 10 OWASP, avec la bonne correction à chaque fois. 🔐 Atelier crypto : base64, hexadécimal, César, Vigenère, XOR, empreintes et mots de passe, pour ne plus confondre encoder, chiffrer et hacher. 📚 Nouvelle salle TryHackMe : tu tapes le nom de la salle, la note se crée avec ton IP du VPN déjà remplie ; le bouton 🃏 envoie ensuite tes « question ; réponse » dans les Révisions. 🏴 CTF maison : 25 défis où il faut trouver un flag caché (crypto, logs, web sur ton PC, Linux), avec indices, points et un flag différent à chaque version. 🎤 Simulateur d'entretien : des questions de SOC, réseau, Linux, logs, pentest, parcours, RH, formation et anglais ; tu écris ta réponse et le programme te dit quels points clés tu as dits ou oubliés, avec la réponse modèle et un entretien complet chronométré. 🤖 Modèles d'IA : choisis un modèle plus rapide, télécharge-en un, mesure la vitesse. 🎯 TryHackMe : branche ou coupe le VPN pour tes salles. 🎯 Objectif du jour : ouvre Ma journée (ex-Résumé du jour) avec ta barre d'exercices, ta série et les priorités (aussi sur Super+O). 📊 Ma progression : une page avec une barre par outil, ta série de jours et les thèmes à revoir. D'autres outils d'apprentissage viendront s'ajouter ici." "${TO[@]}"; exec "$0" apprendre ;;  iaexp) exec python3 "$U/IA.py" expliquer ;;  coffre) exec bash "$U/Coffre.sh" menu ;;
    agenda) exec "$U/AgendaMeteo.sh" agenda ;;  ajout) exec "$U/AgendaMeteo.sh" ajout ;;  meteo) exec "$U/AgendaMeteo.sh" meteo ;;
    resume) exec python3 "$U/Resume.py" ;;
    especes) exec "$U/Especes.sh" ;;
    resauto) case "$(get resume_auto notif)" in notif) set_ resume_auto fenetre ;; fenetre) set_ resume_auto off ;; *) set_ resume_auto notif ;; esac
             notify-send "🔔 Résumé au démarrage" "$(case "$(get resume_auto notif)" in notif) echo "notification discrète";; fenetre) echo "fenêtre qui s'ouvre";; *) echo "rien (ouvre-le à la main)";; esac)"; exec "$0" ;;
    mini) exec "$U/AgendaMeteo.sh" mini ;;      semaine) exec "$U/AgendaMeteo.sh" semaine ;;  notes) exec python3 "$U/Notes.py" ;;  noterapide) exec python3 "$U/Notes.py" rapide ;;
    demos) exec python3 "$U/Anneau.py" video ;;  badapple) exec python3 "$U/BadApple.py" ;;  clishe) exec "$U/Clishe.sh" ;;  presentation) exec "$U/Presentation.sh" menu ;;  flou) exec "$U/Flou.sh" ;;  rec) exec "$U/FormatVideo.sh" menu ;;
    intros) exec bash "$U/intros/IntrosMenu.sh" ;;
    diapo) exec "$U/Diaporama.sh" ;;  telecharger) exec python3 "$U/Telecharger.py" ;;       outilsvideo) exec "$U/Outils.sh" ;;
    tiroir) exec python3 "$U/Tiroir.py" tiroir ;;
    ecran) exec python3 "$U/TempsEcran.py" panneau ;;
    usage) exec python3 "$U/UsageClaude.py" fenetre ;;
    dictee) exec python3 "$U/Dictee.py" basculer ;;
    cyber) exec "$U/CyberBar.sh" ;;        wstyle) exec "$H/scripts/WaybarStyles.sh" ;;  wlayout) exec "$H/scripts/WaybarLayout.sh" ;;
    refresh) exec "$H/scripts/Refresh.sh" ;;  aide) exec "$U/AideMemoire.sh" ;;  guide) exec python3 "$U/Guide.py" ;;
  esac
fi
[ -z "$choice" ] && exit 0

case "$choice" in
  *"Mises à jour"*) exec "$U/MisesAJour.sh" menu ;;
  *"Calculatrice et conversions"*) exec "$U/Calcul.sh" ;;
  *"Texte : lire"*) exec "$U/Texte.sh" menu ;;
  *"Bilan de santé"*) exec "$U/BilanSante.sh" ;;
  *"Remonter le temps"*) exec "$U/BilanSante.sh" ;;
  *carrousel*) setsid -f python3 "$U/WallCarousel.py" >/dev/null 2>&1 ;;
  *JaKooLit*)  setsid -f "$HOME/.config/hypr/scripts/WallpaperSelect.sh" >/dev/null 2>&1 ;;
  *"Platine :"*)
    [ "$(get platine on)" = on ] && set_ platine off || set_ platine on
    restart_platine; notify-send "Platine" "$(get platine on)" ;;
  *"Position de la platine"*)
    p=$(printf '%s\n' bas-droite bas-gauche bas-centre haut-droite haut-gauche centre | menu "Position de la platine")
    [ -n "$p" ] && { set_ platine_pos "$p"; restart_platine; } ;;
  *"Taille de la platine"*)
    t=$(printf '%s\n' petite moyenne grande | menu "Taille de la platine")
    [ -n "$t" ] && { set_ platine_taille "$t"; restart_platine; } ;;
  *"Style Cava"*)
    s=$(printf '%s\n' \
      "blocs      ▂▄▆█▆▄▂▃▅▇" "braille    ⡀⣄⣦⣿⣦⣄⡀⣀⣤⣶" "ondes      _‗⁻‾⁻‗_‗⁻‾" "fines      ▎▌▊█▊▌▎▍▋▉" \
      "ombre      ░▒▓█▓▒░▒▓█" "liquide    ▁▂▃▅▆▅▃▂▁▂" "bulles     ∘ ○ ◯ ∘  ○" "sica       ⠶⠃⠇⠧ (SICA en points)" \
      "collines   ⣀⣤⣶⣤⣀ ⠁ ⣀⣤" "pluie      ⠁ ⡀ ⠂⠈ ⢀ ⠄" | menu "Style Cava (haut + bas)")
    [ -n "$s" ] && { set_ cava_style "${s%% *}"; notify-send "Style Cava" "${s%% *}"; } ;;
  *"Couleur Cava (haut"*)
    FAV=(); for x in $(get cava_favoris "" | tr ',' ' '); do FAV+=("★ ma couleur $x"); done
    c=$(printf '%s\n' "${FAV[@]}" "✎ taper un code couleur (#…)" "vert terminal #39ff6a" "rose #c678dd" "bleu #4f9cf9" "turquoise #56d6c0" "corail #f0997b" \
      "or #f5c66d" "blanc #e8e6f0" "dégradé (bleu → rose → corail)" "sombre (comme le cadre du post)" \
      "wallust (suit le fond d'écran)" "pipette (une couleur à l'écran, gardée dans ★)" "pipette dégradé (2 couleurs à l'écran)" \
      $( [ ${#FAV[@]} -gt 0 ] && echo "✕ retirer une de mes couleurs" ) | menu "Couleur Cava (haut + bas)")
    case "$c" in
      "pipette dégradé"*)
        notify-send "Pipette dégradé" "Clique la 1re couleur"; h1=$(pipette)
        [ -n "$h1" ] && { notify-send "Pipette dégradé" "1re : $h1 — clique la 2e couleur"; h2=$(pipette); }
        [ -n "$h1" ] && [ -n "$h2" ] && set_ cava_couleur "grad:$h1,$h2" ;;
      pipette*) h=$(pipette); [ -n "$h" ] && { set_ cava_couleur "$h"; favori "$h"; } ;;
      "✎ taper"*)
        h=$(printf '' | menu "Code couleur (ex. #001612)" | grep -oE '#?[0-9a-fA-F]{6}' | head -1)
        [ -n "$h" ] && { h="#${h#\#}"; set_ cava_couleur "$h"; favori "$h"; } || c="" ;;
      "✕ retirer"*)
        r=$(printf '%s\n' "${FAV[@]}" | menu "Retirer de mes couleurs")
        [ -n "$r" ] && set_ cava_favoris "$(get cava_favoris "" | tr ',' '\n' | grep -vix "${r##* }" | paste -sd,)"
        c="" ;;
      dégradé*) set_ cava_couleur degrade ;;
      sombre*)  set_ cava_couleur sombre ;;
      wallust*) set_ cava_couleur wallust ;;
      *'#'*)    set_ cava_couleur "#${c##*#}" ;;
    esac
    [ -n "$c" ] && { notify-send "Couleur Cava" "$(get cava_couleur wallust)"; setsid -f python3 "$U/ChorusTheme.py" >/dev/null 2>&1;  setsid -f "$U/EffetsPlus.sh" --appliquer teinte >/dev/null 2>&1; } ;;
  *"Cava liquide (haut)"*)
    [ "$(get cava_haut off)" = on ] && set_ cava_haut off || set_ cava_haut on
    restart_cava; notify-send "Cava liquide (haut)" "$(get cava_haut off)" ;;
  *"Barre Cava (bas)"*)
    [ "$(get cava_bas off)" = on ] && set_ cava_bas off || set_ cava_bas on
    restart_cava; notify-send "Barre Cava (bas)" "$(get cava_bas off)" ;;
  *"Hauteur de la barre du bas"*)
    h=$(printf '%s\n' petite moyenne grande | menu "Hauteur de la barre du bas")
    [ -n "$h" ] && { set_ cava_bas_hauteur "$h"; restart_cava; } ;;
  *"Couleur Cava dans les applis"*)
    [ "$(get cava_applis off)" = on ] && set_ cava_applis off || set_ cava_applis on
    python3 "$U/CouleurApplis.py"
    notify-send "🪟 Couleur Cava dans les applis" "$( [ "$(get cava_applis off)" = on ] && echo "activée · les applis la prennent à leur prochain lancement" || echo "retirée · thèmes d'origine remis")" ;;
  *"Quelles applis prennent"*) python3 "$U/CouleurApplis.py" liste ;;
  *"Contour Cava des fenêtres"*)
    [ "$(get contour_cava on)" = on ] && set_ contour_cava off || set_ contour_cava on
    notify-send "🖼️ Contour Cava des fenêtres" "$(get contour_cava on) · pris en compte à la prochaine ouverture (Séries, Centre…)" ;;
  *"Bordure Cava"*) exec "$U/BordureMenu.sh" ;;
  *"Transparence Cava"*)
    o=$(printf '%s\n' 100 90 75 60 45 | menu "Opacité Cava (%)")
    [ -n "$o" ] && set_ cava_opacite "$o" ;;
esac
# un réglage Cava / Platine appliqué → on rouvre ses réglages pour continuer (Échap pour sortir)
case "$SOUS" in cava|platine) [ -n "$choice" ] && exec "$0" "$SOUS" ;; esac
