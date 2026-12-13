#!/usr/bin/env bash
# 🖥️ Clishe : parler à ton terminal en langage normal (Super+Z → 🎨 Personnalisation → 🖥️ TERMINAL)
#   Clishe.sh        → le menu en français (❓ en 1re ligne)
# clishe (github.com/Sym-jay/clishe, MIT) : tu écris une phrase, il propose la vraie commande et montre ce qu'elle fera
# AVANT de la lancer. Ses textes sont en anglais, ce menu et la page du Guide sont en français.
# Ce script ne lance jamais sudo : l'installation = une commande à copier (📦).
export PATH="$HOME/.local/bin:$PATH"
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; TO=(); [ -f "$TH" ] && TO=(-theme "$TH")
U="$HOME/.config/hypr/UserScripts"
KIT="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KIT" ] || KIT=kitty
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/clishe/config.json"
SAUV="$HOME/.local/state/clishe"; mkdir -p "$SAUV"
ZLIGNE='eval "$(clishe --init zsh)"   # clishe : Ctrl+G = phrase -> commande (jamais exécutée toute seule)'
INSTALL='bash -c '"'"'command -v pipx >/dev/null || sudo apt install -y pipx; pipx ensurepath; pipx install ~/Projet-sica/clishe-fr || pipx upgrade clishe-fr; ln -sf clishe-fr ~/.local/bin/clishe; ~/.local/bin/clishe doctor'"'"
r() { rofi -dmenu -i -p "$1" "${TO[@]}" "${@:2}"; }
notif() { notify-send -a "Clishe" "$1" "$2"; }
term() { setsid -f "$KIT" --class clishe -T "🖥️ clishe" "$@" >/dev/null 2>&1; }
demande() { r "$1" -mesg "$2" < /dev/null | sed 's/^[-[:space:]]*//'; }          # pas de - au début (ce serait pris pour une option)
ia_actif() { python3 - "$CONF" <<'PY' 2>/dev/null
import json,sys
try:
    c=json.load(open(sys.argv[1])); p=c.get("provider_priority",["ollama","local","anthropic"])
    print("on" if ("ollama" in p or "local" in p) else "off")
except Exception: print("on")
PY
}
zsh_actif() { grep -q 'clishe --init zsh' "$HOME/.zshrc" 2>/dev/null; }
ia_modele() { python3 - "$CONF" <<'PY' 2>/dev/null
import json,sys
try:
    c=json.load(open(sys.argv[1])); o=c.get("ollama",{})
    print(o.get("model","") if "11434" in o.get("host","") else "")
except Exception: print("")
PY
}

bascule_ia() {   # 🔌 IA de clishe : on ↔ off (off = aucun fournisseur : dictionnaire + teach seulement)
  [ -f "$CONF" ] || { notif "🔌 Lance clishe une fois d'abord" "Le fichier de réglages est créé au premier lancement (🗣️ Session clishe)"; return; }
  cp "$CONF" "$SAUV/config.$(date +%F_%H%M%S).json"
  python3 - "$CONF" "$SAUV/priorite.json" "$(ia_actif)" <<'PY'
import json,sys
p,s,etat=sys.argv[1:4]; c=json.load(open(p))
if etat=="on":
    json.dump(c.get("provider_priority",["ollama","local"]),open(s,"w")); c["provider_priority"]=["anthropic"]; c.setdefault("anthropic",{})["enabled"]=False
else:
    try: pr=json.load(open(s))
    except Exception: pr=[]
    c["provider_priority"]=[x for x in pr if x!="anthropic"] or ["ollama","local"]
json.dump(c,open(p,"w"),indent=2)
PY
  chmod 600 "$CONF"
  [ "$(ia_actif)" = on ] && notif "🔌 IA de clishe activée" "Les phrases inconnues passent par ton IA locale" || notif "🔌 IA de clishe coupée" "Dictionnaire + ce que tu lui apprends (teach) seulement"
}
# ❓ Comment ça marche ? : chaque module expliqué avec un exemple (et un bouton pour l'essayer)
mod_info() {   # $1 = clé → imprime : TITRE|explication|exemple|action d'essai (vide = pas d'essai)
  case "$1" in
    demander) echo "💬 Demander une commande|Tu écris ce que tu veux faire, avec tes mots. Clishe cherche dans son dictionnaire, puis dans l'IA si elle est activée, et te MONTRE la commande. Tu peux la modifier ; elle ne part qu'après Entrée (OUI à écrire si elle est risquée).|Tu tapes : voir l'espace disque libre  →  df -h|ask:voir l'espace disque libre" ;;
    session) echo "🗣️ Session clishe|Une vraie conversation dans un terminal : tu écris, il répond, tu enchaînes. Utile pour apprendre (explain, teach, learned…). exit pour sortir.|Tu tapes : show me disk usage  puis  explain tar  puis  exit|term:clishe" ;;
    expliquer) echo "🧠 Expliquer une commande|Tu donnes une commande, clishe explique chaque morceau en langage simple, sans rien lancer.|Tu tapes : tar -xzvf archive.tar.gz  →  x = extraire · z = décompresser gzip · v = afficher · f = fichier|term:clishe explain 'tar -xzvf archive.tar.gz'" ;;
    verifier) echo "🛡️ Vérifier une commande|Dit ce qu'une commande ferait et signale les dangers, sans la lancer. À faire avant de coller une commande trouvée sur internet.|Tu tapes : rm -rf ~/test  →  « supprime le dossier et tout son contenu, sans corbeille »|term:clishe check 'rm -rf ~/test'" ;;
    entrainer) echo "🏋️ S'entraîner|Exercices guidés dans un dossier jetable : tu ne peux rien casser. Il te donne un but, tu tapes la commande, il corrige.|Ex. : « crée un dossier puis entre dedans » → mkdir essai puis cd essai|term:clishe practice" ;;
    visite) echo "🗺️ Visite de mon système|Clishe te fait visiter TON ordinateur (dossiers, disque, mémoire, processus) en te montrant la commande derrière chaque info.|Ex. : « ton disque est plein à 40 % : df -h »|term:clishe tour" ;;
    fiche) echo "📄 Ma fiche mémo|La liste de ce que tu as appris et des phrases que tu lui as enseignées, à relire ou imprimer.|Ex. : après avoir appris df -h, la fiche contient « espace disque → df -h »|term:bash -c 'clishe sheet | less -R'" ;;
    doctor) echo "🩺 Vérifier l'installation|Teste que tout marche : python, bash, le chemin de clishe, Ollama, tes réglages. ✓ = ok, ! = à savoir, ✗ = problème avec la ligne « Fix ». Ne modifie rien.|Ex. : ✗ Ollama ne répond pas — Fix : ollama serve|term:clishe doctor" ;;
    ctrlg) echo "⌨️ Ctrl+G sur le prompt zsh|Ajoute une ligne à ton ~/.zshrc (après confirmation, ancien fichier sauvegardé). Dans un NOUVEAU terminal : écris une phrase puis Ctrl+G, elle devient la commande ; tu fais Entrée toi-même.|Tu écris : trouver les gros fichiers  puis Ctrl+G  →  la commande find apparaît sur la ligne|" ;;
    ia) echo "🔌 IA de clishe (activée / coupée)|Un clic coupe l'IA : clishe ne connaît plus que son dictionnaire et ce que tu lui apprends avec teach. Un clic la remet. Rien ne sort jamais de ton PC.|Ex. : IA coupée + « voir l'espace disque » → trouvé dans le dictionnaire quand même|" ;;
    modele) echo "🤖 IA locale pour clishe|Choisis le modèle Ollama utilisé (qwen2.5-coder est le meilleur pour les commandes), ou 🚫 Sans IA. Avec une IA, tu peux écrire en français.|Ex. : « trouve les fichiers de plus de 100 Mo » → find ~ -size +100M|" ;;
    installer) echo "📦 Installer / mettre à jour|Copie la commande d'installation (pipx) : tu la colles dans un terminal. Le script ne lance jamais sudo tout seul.|Ex. : pipx install clishe|" ;;
  esac
}
aide_clishe() {
  local cles=(demander session expliquer verifier entrainer visite fiche doctor ctrlg ia modele installer) lignes=("📖  Guide complet (page Clishe)" "↩️  Retour au menu Clishe") k i c
  for k in "${cles[@]}"; do lignes+=("$(mod_info "$k" | cut -d'|' -f1)"); done
  while :; do
    c=$(printf '%s\n' "${lignes[@]}" | r "❓ Clishe : quel module ?" -format i -mesg "Choisis un module : explication + exemple + bouton « Essayer »") || return
    [ -n "$c" ] || return
    case "$c" in 0) setsid -f python3 "$U/Guide.py" clishe >/dev/null 2>&1; return ;; 1) return ;; esac
    k="${cles[$((c-2))]}"; IFS='|' read -r titre expl exemple essai <<<"$(mod_info "$k")"
    local act=("↩️  Retour à la liste"); [ -n "$essai" ] && act+=("▶️  Essayer l'exemple")
    i=$(printf '%s\n' "${act[@]}" | r "$titre" -format i -mesg "<b>Comment ça marche</b>
$expl

<b>Exemple</b>
$exemple") || continue
    [ "$i" = 1 ] || continue
    case "$essai" in
      ask:*)  term --hold bash "$U/Clishe.sh" ask "${essai#ask:}"; return ;;
      term:*) eval "term --hold ${essai#term:}"; return ;;
    esac
  done
}
# 💬 « ask » : dictionnaire de clishe d'abord, puis son IA si elle est activée (même moteur que Ctrl+G) → la commande est MONTRÉE, modifiable, lancée seulement après Entrée
ask() {
  local phrase="$1" out k v MODE="" COMMAND="" NOTE="" REASON="" EXPLANATION="" PROVIDER="" c ok rc
  eval "$(clishe --init zsh 2>/dev/null | sed -n '1p')"
  [ -f "${__CLISHE_BRAIN:-}" ] || { printf '\n  ⚠️ clishe est introuvable : Super+Z → Clishe → 🩺 Vérifier l'"'"'installation\n'; return 1; }
  printf '\n  💬  %s\n\n  ⏳ je cherche : dictionnaire d'"'"'abord, puis l'"'"'IA si elle est activée…\n' "$phrase"
  out=$(python3 "$__CLISHE_BRAIN" --action line --phrase "$phrase" 2>/dev/null)
  while IFS='=' read -r k v; do
    case "$k" in MODE) MODE=$v ;; COMMAND) COMMAND=$v ;; NOTE) NOTE=$v ;; REASON) REASON=$v ;; EXPLANATION) EXPLANATION=$v ;; PROVIDER) PROVIDER=$v ;; esac
  done <<<"$out"
  case "$MODE" in
    command)
      printf '\n  ✅ Commande proposée%s :\n\n      \033[1;32m%s\033[0m\n\n' "${PROVIDER:+ (via $PROVIDER)}" "$COMMAND"
      [ -n "$NOTE" ] && printf '  ℹ️  %b\n\n' "$NOTE"
      [ -n "$REASON" ] && { printf '  ⚠️  Attention, cette commande :\n'; printf '%b\n' "$REASON" | sed 's/^/       - /'; echo; }
      printf '  Entrée = la lancer · tu peux la modifier avant · Ctrl+C = annuler\n\n'
      read -e -i "$COMMAND" -p '  $ ' c || return 0
      [ -n "$c" ] || return 0
      if [ -n "$REASON" ]; then read -r -p '  Commande risquée : écris OUI pour la lancer > ' ok; [ "$ok" = OUI ] || { echo "  annulé"; return 0; }; fi
      echo; bash -c "$c"; rc=$?; printf '\n  (terminé, code %s)\n' "$rc" ;;
    explain) printf '\n%b\n' "$EXPLANATION" ;;
    *) printf '\n  🤷 clishe ne connaît pas cette phrase%s.\n' "$([ "$(ia_actif)" = on ] && echo " et l'IA n'a pas répondu (Ollama lancé ? modèle réglé ?)" || echo " et son IA est coupée")"
       printf '  → 🗣️ Session clishe, puis tape  teach  pour lui apprendre ta phrase et sa commande.\n'
       printf '  → ou 🔌 IA de clishe pour la remettre, 🩺 pour vérifier.\n'
       [ -n "$NOTE" ] && printf '\n  %b\n' "$NOTE" ;;
  esac
  printf '\n  (une touche pour fermer)'; read -rsn1
}
[ "${1:-}" = ask ] && { ask "${2:-}"; exit 0; }

while :; do
  if ! command -v clishe >/dev/null 2>&1; then
    L=("❓  Comment ça marche ?" "📦  Installer clishe (la commande est copiée)")
    mesg="clishe n'est pas encore installé (il vient de github.com/Sym-jay/clishe)"
  else
    zsh_actif && z="activé" || z="désactivé"; m=$(ia_modele)
    L=("❓  Comment ça marche ?"
       "💬  Demander une commande (j'écris une phrase)"
       "🗣️  Session clishe (discuter, apprendre)"
       "🧠  Expliquer une commande"
       "🛡️  Vérifier une commande avant de la lancer"
       "🏋️  S'entraîner (exercices dans un dossier jetable)"
       "🗺️  Visite de mon système"
       "📄  Ma fiche mémo (ce que j'ai appris)"
       "🩺  Vérifier l'installation"
       "⌨️  Ctrl+G sur le prompt zsh : $z"
       "🔌  IA de clishe : $([ "$(ia_actif)" = on ] && echo "ACTIVÉE (clic = la couper)" || echo "COUPÉE (clic = la remettre)")"
       "🤖  IA locale pour clishe : ${m:-pas réglée}"
       "📦  Installer / mettre à jour (la commande est copiée)")
    mesg="IA coupée = clishe ne connaît que son dictionnaire et ce que tu lui apprends · Écris en français si l'IA locale est réglée · rien n'est lancé sans que tu le voies avant"
  fi
  [ -n "$MENU_RETOUR" ] && L=("${L[0]}" "↩️  Retour au menu" "${L[@]:1}")
  c=$(printf '%s\n' "${L[@]}" | r "🖥️ Clishe" -mesg "$mesg") || exit 0
  [ -n "$c" ] || exit 0
  case "$c" in
    *"Comment ça marche"*) if command -v clishe >/dev/null 2>&1; then aide_clishe; else setsid -f python3 "$U/Guide.py" clishe >/dev/null 2>&1; exit 0; fi; continue ;;
    *"Installer clishe"*|*"Installer / mettre"*)
      printf '%s' "$INSTALL" | wl-copy; notif "📦 Commande copiée" "Colle-la dans un terminal (Ctrl+Shift+V) · elle demande ton mot de passe pour installer pipx si besoin" ; exit 0 ;;
    *"Demander une commande"*)
      p=$(demande "💬 Que veux-tu faire ?" "ex. : voir l'espace disque · trouver les gros fichiers · la commande est montrée AVANT d'être lancée"); [ -n "$p" ] || continue
      term --hold bash "$U/Clishe.sh" ask "$p"; exit 0 ;;
    *"Session clishe"*) term clishe; exit 0 ;;
    *"Expliquer une commande"*)
      p=$(demande "🧠 Quelle commande ?" "ex. : tar -xzvf · chmod +x · grep -rn"); [ -n "$p" ] || continue
      term --hold clishe explain "$p"; exit 0 ;;
    *"Vérifier une commande"*)
      p=$(demande "🛡️ Quelle commande ?" "clishe dit ce qu'elle ferait, sans la lancer"); [ -n "$p" ] || continue
      term --hold clishe check "$p"; exit 0 ;;
    *"S'entraîner"*) term --hold clishe practice; exit 0 ;;
    *"Visite de mon système"*) term --hold clishe tour; exit 0 ;;
    *"fiche mémo"*) term bash -c 'clishe sheet | less -R'; exit 0 ;;
    *"Vérifier l'installation"*) term --hold clishe doctor; exit 0 ;;
    *"Ctrl+G"*)
      if zsh_actif; then
        cp "$HOME/.zshrc" "$SAUV/zshrc.$(date +%F_%H%M%S)"; sed -i '/clishe --init zsh/d' "$HOME/.zshrc"
        notif "⌨️ Ctrl+G désactivé" "Ouvre un nouveau terminal · ancien .zshrc gardé dans ~/.local/state/clishe"
      else
        ok=$(printf '%s\n' "✅  Oui, ajouter la ligne à la fin de ~/.zshrc" "❌  Non" | r "⌨️ Activer Ctrl+G ?" -mesg "Ctrl+G sur le prompt transforme ta phrase en commande SANS la lancer · ton .zshrc est sauvegardé avant · retirable ici")
        case "$ok" in ✅*) cp "$HOME/.zshrc" "$SAUV/zshrc.$(date +%F_%H%M%S)"; printf '\n%s\n' "$ZLIGNE" >> "$HOME/.zshrc"
                           notif "⌨️ Ctrl+G activé" "Ouvre un NOUVEAU terminal, tape une phrase puis Ctrl+G" ;; esac
      fi
      continue ;;
    *"IA de clishe"*) bascule_ia; continue ;;
    *"IA locale pour clishe"*)
      [ -f "$CONF" ] || { notif "🤖 Lance clishe une fois d'abord" "Le fichier de réglages est créé au premier lancement (💬 ou 🗣️)"; continue; }
      mod=$({ echo "🚫  Sans IA (couper l'IA de clishe)"; ollama list 2>/dev/null | awk 'NR>1{print $1}'; } | r "🤖 Quel modèle ?" -mesg "Ollama local (rien ne sort du PC) · qwen2.5-coder est le meilleur pour les commandes · 🚫 = sans IA")
      [ -n "$mod" ] || continue
      if [[ "$mod" == 🚫* ]]; then [ "$(ia_actif)" = on ] && bascule_ia; continue; fi
      cp "$CONF" "$SAUV/config.$(date +%F_%H%M%S).json"
      python3 - "$CONF" "$mod" <<'PY'
import json,sys
p,m=sys.argv[1],sys.argv[2]; c=json.load(open(p))
c.setdefault("ollama",{}).update({"host":"http://127.0.0.1:11434","model":m})
c["provider_priority"]=["ollama","local"]; c["allow_remote_ai"]=False
c.setdefault("anthropic",{})["enabled"]=False
json.dump(c,open(p,"w"),indent=2)
PY
      chmod 600 "$CONF"; notif "🤖 IA locale réglée" "clishe utilise $mod (Ollama, sur ton PC) · IA distante coupée"; continue ;;
    "↩️  Retour au menu") setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0 ;;
  esac
done
