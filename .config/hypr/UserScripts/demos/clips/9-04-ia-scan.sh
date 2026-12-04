# nom: IA : expliquer un scan nmap
# groupe: 9-Cyber
# duree: 28
# flou: non
clip() {
  ia_prete
  local L="$HOME/Pentest/loot" f; mkdir -p "$L"; f="$L/nmap_demo-scanme.txt"            # un scan de démo (scanme.nmap.org, l'hôte de test officiel de nmap), effacé à la fin
  cat > "$f" <<'SCAN'
# Nmap 7.94 scan initiated as: nmap -sV -oN nmap_demo-scanme.txt scanme.nmap.org
Nmap scan report for scanme.nmap.org (45.33.32.156)
Host is up (0.15s latency).
Not shown: 996 closed tcp ports (reset)
PORT      STATE SERVICE    VERSION
22/tcp    open  ssh        OpenSSH 6.6.1p1 Ubuntu 2ubuntu2.13 (Ubuntu Linux; protocol 2.0)
80/tcp    open  http       Apache httpd 2.4.7 ((Ubuntu))
9929/tcp  open  nping-echo Nping echo
31337/tcp open  tcpwrapped
Service Info: OS: Linux; CPE: cpe:/o:linux:linux_kernel
SCAN
  touch "$f"
  titre "🛡️ L'IA explique un scan" "résultats nmap / nikto en français" 2.5; sleep 2
  lance python3 "$U/IA.py" scan; sleep 2; touche Return          # le scan le plus récent = celui de la démo
  sleep 18; ferme_ia; rm -f "$f"
}
