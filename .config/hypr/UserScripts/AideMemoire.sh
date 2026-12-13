#!/usr/bin/env bash
# Aide-mémoire en français (Super+H ou clic gauche sur HINT! dans la Waybar) : la liste ci-dessous est LA source, affichée par AidePoste.py.
# Clic droit sur HINT! = chercher dans TOUS les raccourcis (KeyBinds.sh de KooL).
S="Super"   # touche Windows
L=( \
  "━━━━━━━━" "BASES" "" \
  "$S Ctrl M" "🎯 Mode mission" "briefing (cible, IP, durée) → barre Cyber, VPN, 4 terminaux, note · pastille 🎯 + chrono · fin = rangement + débriefing" \
  "$S Alt W" "🏙️ Ville néon" "tes fenêtres vues du ciel : bureau = quartier, fenêtre = immeuble · clic = plonger dedans · Échap ferme" \
  "$S Z" "💫 Menu anneau du bureau" "10 rubriques en anneau (← →), lignes à droite (↑ ↓, Entrée), tape pour chercher partout · Échap ou Super+Z ferme" \
  "$S Z → 🎨 Personnalisation…" "Tout ce qui change le look" "fonds, effets, fond animé, flou, opacité, animations, shaders Kitty, Cava, Platine, Waybar, Rofi, fiche perso, Neovim" \
  "$S H" "Cet aide-mémoire" "clic droit sur HINT! = tous les raccourcis" \
  "━━━━━━━━" "DISPOSITION DES FENÊTRES" "" \
  "$S Shift I" "Dwindle : séparation verticale ↔ horizontale" "marche seulement en Dwindle" \
  "$S Alt S" "Scrolling : défilement vertical ↔ horizontal" "marche seulement en Scrolling" \
  "━━━━━━━━" "FONDS ET COULEURS" "" \
  "$S W" "Carrousel de fonds d'écran" "fait maison" \
  "$S Shift W" "Effets + (pixel art, teinte Cava, thèmes)" "« Gérer les Effets + » pour en cacher" \
  "Ctrl Alt W" "Fond d'écran au hasard" "" \
  "$S Shift W → 🎞️ Fonds animés" "Vidéo en fond d'écran (mpvpaper)" "~/Vidéos/Fonds-animés · pause en plein écran · mode léger · 🖼️ revenir au fond fixe" \
  "Réglages Cava → 🪟" "Couleur Cava dans les applis GTK / Qt" "on/off · 🔍 liste des applis concernées · pas Electron ni Zen" \
  "Clic molette sur la Cava" "🏠 Menu principal (comme Super+Z)" "Réglages Cava… et Réglages Platine… dedans" \
  "$S Shift A" "Animations + « A Bordure Cava »" "les2 · rotation · battement · off" \
  "$S Alt O" "Niveau de flou" "désactivé → ultra, gardé au redémarrage" \
  "$S Ctrl O" "Opacité des fenêtres" "100 → 55 %, gardée au redémarrage" \
  "$S Ctrl R" "Thème Rofi" "dont Cava-Verre-violet et Cava-Verre-opaque" \
  "━━━━━━━━" "WAYBAR" "" \
  "$S Ctrl B" "Style de la Waybar" "" \
  "$S Alt B" "Disposition de la Waybar" "" \
  "$S Ctrl Alt B" "Cacher / montrer la Waybar" "" \
  "$S X" "◧ Panneau Sica (bord droit)" "boutons rapides (1…9), son / micro / lumière (Tab puis ← →), musique (Espace), ⚡ Énergie (B = batteries), Mon PC, masqués · Échap" \
  "$S Alt R" "Recharger Waybar, notifications, Rofi" "" \
  "$S Alt Y" "Bascule barre Cyber (boite a outils cybersecurite)" "" \
  "Barre Cyber → 🫧" "Bulle deb (Bubbles) + conteneurs Podman" "vif = VM allumée · pâle = éteinte · 🐳2 = conteneurs · clic = terminal deb · clic droit = menu (Pods, aide-mémoire bulle)" \
  "Barre Cyber → 🔐" "Coffres chiffrés (gocryptfs)" "pâle = fermé · 🔓 Coffre 24 min = ouvert · clic = ouvrir (mot de passe) / refermer · clic droit = menu (délai, verrouillage, mot de passe)" \
  "🟠 Bordure orange" "Fenêtre de la bulle deb (pas ton PC)" "terminal deb, Zen, Burp…" \
  "deb : zen" "🦊 Zen Browser dans la bulle" "télécharger le .ovpn TryHackMe ici (tryhackme.com → Access)" \
  "deb : thm · thm-ip · thm-off" "🎯 VPN TryHackMe DANS la bulle" "le .ovpn de ~/Downloads est rangé dans ~/thm · le 🎯 de la barre = VPN du PC" \
  "deb : burp" "🕷️ Burp Suite (dans sa propre fenêtre)" "proxy 127.0.0.1:8080 dans Zen · journal : /tmp/burp.log" \
  "Clic gauche / droit sur la Cava" "Lecteur / pause" "" \
  "Clic gauche / droit sur le profil" "Fiche perso / fiche pro" "fiche perso : touches A à G pour le style" \
  "Clic sur la date, l'heure, la météo" "Calendrier, agenda, météo" "" \
  "Super Z → ☀️ Ma journée" "Rendez-vous, tâches SP, notes épinglées, météo, santé" "notification discrète au 1er démarrage (réglable : Super Z → Agenda → 🔔) · aussi en bandeau dans l'agenda et les notes" \
  "Clic droit sur la date" "📝 Bloc-notes" "Ctrl+Z annuler · Ctrl+Maj+Z / Ctrl+Y refaire · Ctrl+N nouvelle · Ctrl+F chercher · Ctrl+P épingler · notes dans ~/Notes" \
  "Notes : Ctrl+Z" "↩️ Annuler" "efface la dernière frappe ou suppression (autant de fois que tu veux)" \
  "Notes : Ctrl+Maj+Z · Ctrl+Y" "↪️ Refaire" "remet ce que tu viens d'annuler" \
  "$S Shift Z" "🗂️ Espaces spéciaux (tiroirs)" "ouvrir / fermer un tiroir · envoyer la fenêtre active dedans · ➕ ajouter · ➖ retirer" \
  "$S O" "📝 Notes (étagère de verre)" "dock de carnets Alt+1…9 (📥 Boîte, Toutes, tes #étiquettes) · ⚡ pilule = note rapide (Entrée → 📥, / = menu) · la feuille au centre s'enregistre seule · Alt+↑↓ note · Tab écrire · Ctrl+Entrée grand éditeur · Ctrl+F chercher · Ctrl+N nouvelle" \
  "Notes : / en début de ligne" "Menu mise en forme + priorité au clavier" "flèches + Entrée · Échap = écrire un vrai /" \
  "Notes : 1! … 5! en fin de ligne" "Priorité en couleur" "🟥 1! urgent · 🟧 2! · 🟨 3! · 🟩 4! · 🟦 5! quand j'ai le temps · pastille dans la liste" \
  "Notes : ✅ → Super Productivity ▾" "Chaque case ☐ = 1 tâche" "les lignes sous une case vont dans ses notes · aussi : ligne, sélection, toute la note" \
  "Icône 😄 (à gauche du centre)" "Santé de la config" "😄 tout va bien · 🙂 12 = mises à jour · 😟 2 = problèmes · clic = page Santé · clic droit = menu Santé" \
  "━━━━━━━━" "MUSIQUE ET OUTILS" "" \
  "$S Shift M" "RofiBeats (radios)" "" \
  "Clic sur la Cava → 🤍" "❤️ J'aime sur le titre en cours" "retrouvés dans la grille ♪ Albums → ❤️ J'aime (tout jouer, retirer) · liste ~/Musique/.jaime" \
  "$S Alt A" "Mes séries" "" \
  "$S Alt G" "🎓 Apprendre (ligne de métro)" "parcours DevOps en métro (Ctrl+P) · salles Alt+1…6 · flèches + Entrée ou la lettre de la tuile (R révisions, N réseau, W web, K crypto, L logs, F CTF, E entretien…) · révisions du jour à droite" \
  "$S Alt V" "Presse-papier" "" \
  "$S Alt E" "Emojis (en français)" "tape « coeur », « mdr »…" \
  "$S Alt I" "🤖 IA locale (orbe)" "7 actions sur la sélection autour de l'orbe : Alt+1…7 ou F1…F7 · Entrée = question · Ctrl+R relire la sélection · Ctrl+Maj+C copier · Ctrl+D détails · Ctrl+L nouvelle · Ctrl+M modèle · Ctrl+E écran · Ctrl+S scan · Ctrl+J journée" \
  "$S Alt P" "📌 Épingles (frise du jour)" "épingles posées à leur heure + pile · Entrée = épingler · ↑↓ choisir · Espace = fait · Suppr = retirer · Ctrl+Suppr ×2 = tout · Alt+1…5 = tâche Super Productivity · Alt+flèches = coin de la carte · Ctrl+V afficher" \
  "Super Z → 🧰 Outils → Détourer" "✂️ Détourer (atelier)" "original | résultat côte à côte, ←→ comparer · G garder · E enlever · C cadre · clic = point (clic droit = enlever) · Ctrl+Z annuler · M méthode (au clic / auto ≈ 1 min) · Tab image suivante · Ctrl+S PNG · Ctrl+C copier" \
  "Notes → 🤖 IA ▾" "IA sur la note" "résumer (➕ ajouter) · en cases ☐ (✅ → SP) · corriger (✍️ remplacer, ancienne gardée)" \
  "♪ Albums → 🎧 / 🎵" "Playlist d'humeur · parle-moi de ce titre" "l'IA choisit des artistes de ~/Musique, mpv joue · sans les paroles" \
  "Terminal : ia …" "ia \"trouver les gros fichiers\" → commande + Exécuter ? o/N" "commande 2>&1 | ia = explique la sortie · ia -e \"texte\"" \
  "$S S" "🔎 Recherche web (DuckDuckGo)" "w … Wikipédia · yt … YouTube · gh … GitHub · map … carte · tr … traduction · g … Google" \
  "$S Shift N" "Centre de notifications" "" \
  "Ctrl Alt P" "Menu d'extinction" "wlogout" \
  "━━━━━━━━" "CAPTURES ET VIDÉOS" "" \
  "$S Impr" "Capture d'écran rapide" "$S Shift Impr = zone · $S Ctrl Impr = dans 5 s · $S Ctrl Shift Impr = dans 10 s" \
  "$S Shift S" "Capture d'une zone + annotations" "swappy : flèches, texte, cadres, puis enregistrer ou copier" \
  "$S Alt 6" "Capture de la fenêtre active seulement" "" \
  "$S Favoris (étoile)" "Enregistrer l'écran" "démarrer / arrêter · ~/Videos/Recordings" \
  "$S Alt Z" "Démos vidéo de la config" "groupes, visite complète, options" \
  "$S Alt Z → 🖼️ Diaporama" "Plusieurs photos → une vidéo" "durée, fondu / zoom / glissé, musique, format 🎬 · ~/Videos/Diaporamas" \
  "$S Z → 🎥 Mode présentation" "Cacher les infos perso pour filmer" "titre de fenêtre, musique, 👤, IP/VPN, notifications · 🔴 REC dans la barre · clic sur 🎥 = sortir · aussi dans Super+Alt+Z" \
  "$S Alt Échap" "Arrêter la démo" "la config revient comme avant" \
  "$S Maj *" "⏸ Pause de la démo" "la démo s'arrête, tu places ton flou (Super+Alt+F), réappuie pour reprendre · ce passage est coupé de la vidéo" \
  "$S Alt F" "🌫️ Flou" "pendant un enregistrement = début / fin d'un passage flouté · sinon menu : zone ou fenêtre floue EN DIRECT, ou flouter une vidéo déjà faite" \
  "━━━━━━━━" "TEXTE ET CALCULS" "" \
  "$S Alt T" "Menu Texte" "aussi dans le menu Bureau (clic molette sur la Cava)" \
  "$S Shift T" "Lire le texte d'une zone (OCR)" "encadrer → texte copié, Ctrl+V pour coller" \
  "$S Ctrl T" "🌐 Traduire la sélection" "surligner à la souris puis Super+Ctrl+T · Super+Alt+T = la même fenêtre vide · Alt+↑ ↓ langue · Ctrl+S 🎨 texte stylé" \
  "Super Z → 🍅 Pomodoro" "25/5, 50/10, 15/3 ou tes durées (ex. 40/8)" "🍅 18:42 dans la barre · clic = pause · clic droit = menu · aussi dans le menu du module SP" \
  "$S Alt C" "Calculatrice et conversions" "« 20 € en $ », « 5 km en miles », « 25 % de 1840 » · résultat copié" \
  "$S Alt C → 🧮 Carnet" "Carnet de calcul à variables" "loyer = 650 puis loyer * 12 · somme · moyenne · ans · ❓ Aide dans le carnet · carnets dans ~/Notes/Calculs" \
  "━━━━━━━━" "ENTRETIEN DE LA CONFIG" "" \
  "Santé → ⏪ Remonter le temps" "Remonter le temps" "photos de la config par date · restaurer un fichier ou tout · dans la page Santé ($S Shift D)" \
  "Santé → 🛡️ Avant la MAJ Hyprland" "Photo complète avant une mise à jour" "config entière + paquets + version Hyprland · retour : Remonter le temps (page Santé) · on garde les 5 dernières" \
  "$S Shift D" "🩺 Page Santé" "score + emoji, mises à jour, sauvegardes · répare ce qui est sans risque" \
  "━━━━━━━━" "TERMINAL ET NEOVIM" "" \
  "$S Alt K" "Effets Kitty (verre dépoli)" "curseur, fond animé, effet, rétro, tremblement 5 forces, favoris" \
  "$S Alt N" "Dashboards Neovim" "" \
  "$S Alt M" "Modules Neovim" "activer / désactiver" \
  "$S Z → Neovim" "Thème de la barre Neovim (Lualine)" "carte 5 · plus de raccourci" \
  "Neovim : Ctrl F" "Chercher dans le fichier" "Entrée pour y aller" \
  "Neovim : Espace U" "Historique d'annulation" "undotree" \
  "Neovim : :w" "Enregistrer sans quitter" ":wq = enregistrer et quitter" \
)
# --liste → les lignes « touche⇥action⇥détail » (lues par la fenêtre AidePoste.py) · sans argument → la fenêtre (style HUD, 18/11)
if [ "${1:-}" = --liste ]; then printf '%s\t%s\t%s\n' "${L[@]}"; exit 0; fi
exec python3 "$HOME/.config/hypr/UserScripts/AidePoste.py"
