# 🛡️ Cyber : barre, bulle, coffres
<!-- ouvrir: 🛡️ Boîte à outils | ~/.config/hypr/UserScripts/CyberMenu.sh -->
<!-- ouvrir: 🫧 Menu de la bulle | ~/.config/hypr/UserScripts/Bulle.sh menu -->
<!-- ouvrir: 🎯 Menu cyber | ~/.config/hypr/UserScripts/CyberHub.sh -->
<!-- ouvrir: 🆕 Nouvelle note de machine | python3 ~/.config/hypr/UserScripts/Notes.py machine -->

- **Super+Alt+Y** : la barre Cyber ↔ la barre normale.
- **🛡️ Boîte à outils** : scans (nmap, nuclei, whatweb, nikto…), OSINT (sherlock, maigret, holehe…), notes de pentest. Les résultats vont dans `~/Pentest/loot`, nommés `outil_cible_jj-mm_HHhMM.txt` · 🤖 l'IA peut expliquer un scan. Ce que tu tapes (cible, URL, pseudo…) est refusé s'il commence par « - ».
- **🎯 Menu cyber** : clic sur 🎯 THM dans la barre Cyber, ou Super+O → 🎯 Cyber. Notes de machines, modèles, VPN, espaces spéciaux, boîte à outils. **Clic droit** sur 🎯 = connecter / couper le VPN d'un coup.
- **🫧 Bulle deb** (VM Bubbles isolée) : clic = terminal deb · clic droit = menu (Bubbles, 🐳 conteneurs Podman, Pods, aide-mémoire). Les fenêtres de la bulle ont une **bordure orange**.
  - Dans deb : `zen` · `burp` · `thm` (VPN TryHackMe dans la bulle) · `thm-ip` · `thm-off`.
- **🔐 Coffres chiffrés** : clic = ouvrir / fermer · se referment tout seuls et quand l'écran se verrouille (Ctrl+Alt+L).

- **VPN TryHackMe** : ton `.ovpn` (dans `~/Pentest/vpn`) est copié une fois dans `/etc/openvpn/client/thm.ovpn`, propriété de root (mot de passe demandé dans un terminal). La règle sudo sans mot de passe ne vaut que pour cette copie. Si tu télécharges un nouveau `.ovpn`, la copie se refait toute seule.
- **Scans nmap sans mot de passe** : si tu as donné à nmap la capacité réseau (`sudo setcap cap_net_raw,cap_net_admin,cap_net_bind_service+eip "$(readlink -f "$(command -v nmap)")"`), le menu n'utilise plus `sudo`. Sinon il demande `sudo`.

## 🎯 Notes cyber
- Dans Notes, le bouton **🎯 Cyber** (en bas) bascule dans le module cyber, **🗒️ Normal** revient. Les notes sont dans `~/Notes/cyber/thm/`, `htb/`, `labo/` (et tes propres sources), séparées des notes normales.
- **➕** (en mode cyber) = nouvelle machine : source, nom, IP facultative, modèle. La note est prête avec Reconnaissance, Énumération web, Accès, Élévation, Flags, Commandes, Leçons. Le pourcentage d'avancement suit les cases cochées.
- **🧩** = tes modèles : ✏️ modifier · ⭐ par défaut · 🏷 renommer · 🗑️ retirer · ➕ nouveau · 📋 depuis la note ouverte · ↺ remettre celui de départ. Mots remplacés : `{{nom}} {{ip}} {{source}} {{date}}`.
- **Espaces `cyber` et `demo`** (Super+Shift+Z) : ouvrir / fermer depuis le menu 🎯, ou envoyer la fenêtre active dans « cyber ».

## 🔐 Coffres en détail
- **Sur le disque** : le dossier chiffré (par défaut `~/.coffre-chiffre/`) est illisible (noms et contenus chiffrés, gocryptfs) · **ouvert** : le dossier en clair (par défaut `~/Coffre/`) · **fermé** : ce dossier est vide. Le nom « Coffre » est celui d'une installation neuve : tu peux créer d'autres coffres avec le nom que tu veux.
- **Barre** : 🔐 pâle = tout fermé · `🔓 Coffre 24 min` = ouvert, se referme dans 24 min.
- **Clic** : ouvrir (mot de passe) puis le dossier · si un coffre est ouvert : tout refermer.
- **Clic droit** : chaque coffre (ouvrir / fermer / dossier / 🔑 changer le mot de passe) · ➕ Nouveau coffre (ex. Perso → `~/Perso`) · 📂 Thunar ⇄ Yazi · ⏱️ fermeture auto 15 min · 30 min · 1 h · jamais · 🔒 fermer au verrouillage oui / non.
- **Par coffre** (clic droit sur 🔐, puis clique sur le **nom du coffre** dans la liste ; la ligne du coffre affiche 🗂️ son espace s'il en a un) : **🗂️ Espace spécial** = l'espace où son dossier s'ouvre (l'espace s'affiche tout seul, le dossier y apparaît ; « aucun » = là où tu es) · **⏱️ Fermeture** = 15 min · 30 min · 1 h · jamais · « dès que l'espace se ferme » · ou le réglage général. Chaque coffre a ses propres choix ; ceux que tu ne règles pas gardent le comportement normal.
- « Dès que l'espace se ferme » : la barre le vérifie toutes les 10 secondes environ, compte donc jusqu'à 10 s de retard. Un coffre encore utilisé par un programme reste ouvert jusqu'à ce qu'il le lâche.
- **Création** : mot de passe 2 fois → **🔑 clé de secours affichée une seule fois** : note-la dans Bitwarden avec le nom du coffre. Une clé différente par coffre.
- Réglages gardés dans `~/.config/coffre-osint/`.

## ⚠️ Pièges
- 🖥️ ton PC (l'hôte) · 🐧 deb = la bulle : regarde toujours l'invite (`user@deb:~`) avant de taper.
- Le 🎯 de la barre = VPN du PC · `thm` dans deb = VPN de la bulle.
- **Deux VPN, deux machines** : la page THM affiche « connecté » dès que **l'un des deux** est monté. Pour travailler dans deb (Zen, nmap), lance `thm` **dans deb** (le `.ovpn` se télécharge avec `zen` dans deb, sur tryhackme.com/access), pas seulement le 🎯 de la barre.
- **Tester la cible THM** : pas de `ping` (ICMP bloqué dans la bulle, même vers internet). Une fois la machine démarrée : `curl -sI -m 5 http://IP | head -3` ou `nmap -Pn -p 22,80 IP`. Une réponse (ligne HTTP, port open/closed) = la connexion marche ; « filtered » partout ou rien = VPN pas monté dans deb.
- Un coffre ne se ferme pas si un fichier ou un terminal est encore ouvert dedans.
  - en détail : la fermeture auto est **repoussée de 5 min** (notification) · la fermeture à la main demande « Fermer quand même ? » · au **verrouillage** il est fermé de force.
- Sans mot de passe **ni** clé de secours, les fichiers d'un coffre sont perdus pour de bon.
