#!/usr/bin/env python3
"""🌦️ Météo de la Waybar (module custom/weather2) : texte court « ⛅ 5° » + infobulle en français
(maintenant · la journée toutes les 3 h · les 4 prochains jours en colonnes). Données Open-Meteo, sans clé.
   Meteo.py waybar   → JSON pour la Waybar (lancé toutes les 15 min)
   Meteo.py texte    → l'infobulle en texte simple (terminal)
Ville : ~/.config/meteo/lieu, une ligne « Nom|latitude|longitude » (Paris par défaut ; plus de devinette par IP, que le VPN fausse).
Dernière météo gardée dans ~/.cache/meteo/derniere.json : sans internet, elle reste affichée avec son heure."""
import os, sys, json, time, html, urllib.request, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from notes_syntaxe import largeur

LIEU = os.path.expanduser("~/.config/meteo/lieu")
CACHE = os.path.expanduser("~/.cache/meteo/derniere.json")
PARIS = ("Paris", 48.8566, 2.3522)
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
COL = 9                                     # largeur d'une colonne (en cases)
CODES = {0: ("☀️", "ciel dégagé"), 1: ("🌤️", "plutôt dégagé"), 2: ("⛅", "peu nuageux"), 3: ("☁️", "couvert"),
         45: ("🌫️", "brouillard"), 48: ("🌫️", "brouillard givrant"), 51: ("🌦️", "bruine légère"), 53: ("🌦️", "bruine"),
         55: ("🌦️", "forte bruine"), 56: ("🌧️", "bruine verglaçante"), 57: ("🌧️", "bruine verglaçante"), 61: ("🌧️", "pluie faible"),
         63: ("🌧️", "pluie"), 65: ("🌧️", "forte pluie"), 66: ("🌧️", "pluie verglaçante"), 67: ("🌧️", "pluie verglaçante"),
         71: ("🌨️", "neige faible"), 73: ("🌨️", "neige"), 75: ("❄️", "forte neige"), 77: ("🌨️", "grains de neige"),
         80: ("🌦️", "averses"), 81: ("🌦️", "averses"), 82: ("⛈️", "fortes averses"), 85: ("🌨️", "averses de neige"),
         86: ("🌨️", "averses de neige"), 95: ("⛈️", "orage"), 96: ("⛈️", "orage avec grêle"), 99: ("⛈️", "orage avec grêle")}
NUIT = {0: "🌙", 1: "🌙", 2: "☁️"}          # la nuit, pas de soleil


def lieu():
    """(nom, latitude, longitude) depuis ~/.config/meteo/lieu (créé avec Paris la première fois)"""
    try:
        for l in open(LIEU, encoding="utf8"):
            l = l.strip()
            if l and not l.startswith("#"):
                n, la, lo = l.split("|"); return n.strip(), float(la), float(lo)
    except (OSError, ValueError): pass
    os.makedirs(os.path.dirname(LIEU), exist_ok=True)
    with open(LIEU, "w", encoding="utf8") as f:
        f.write("# Ville de la météo : Nom|latitude|longitude (coordonnées : clic droit sur la ville dans une carte en ligne)\n"
                f"{PARIS[0]}|{PARIS[1]}|{PARIS[2]}\n")
    return PARIS


def telecharger(la, lo):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&timezone=auto&forecast_days=7"
           "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,wind_direction_10m,relative_humidity_2m,is_day,pressure_msl,uv_index"
           "&hourly=temperature_2m,weather_code,precipitation_probability"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max") % (la, lo)
    with urllib.request.urlopen(url, timeout=8) as r: return json.load(r)


def reessayer():
    """27/11 : internet pas encore là (réveil du PC, Wi-Fi qui se reconnecte) → nouvel essai dans 1 min, pas dans 15
    (signal 21 de la pastille météo ; un seul essai en attente à la fois)"""
    if len(sys.argv) < 2 or sys.argv[1] != "waybar": return
    import subprocess
    verrou = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "meteo-reessai")
    if os.path.exists(verrou) and time.time() - os.path.getmtime(verrou) < 70: return
    open(verrou, "w").close()
    subprocess.Popen(["sh", "-c", f"sleep 60; rm -f {verrou}; pkill -RTMIN+21 -x waybar"], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def donnees():
    """(données, nom de la ville, vieille = vrai si internet n'a pas répondu) · None si jamais rien reçu"""
    nom, la, lo = lieu()
    try:
        d = telecharger(la, lo); d["_lieu"] = nom
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE + ".t", "w", encoding="utf8") as f: json.dump(d, f)
        os.replace(CACHE + ".t", CACHE)
        return d, nom, False
    except Exception:
        reessayer()
        try:
            with open(CACHE, encoding="utf8") as f: d = json.load(f)
            return d, d.get("_lieu", nom), True
        except (OSError, ValueError): return None


# ── pour la fenêtre MeteoPoste.py (27/11) : changer de ville, favoris, qualité de l'air ──
FAVORIS = os.path.expanduser("~/.config/meteo/favoris")


def choisir_lieu(nom, la, lo):
    os.makedirs(os.path.dirname(LIEU), exist_ok=True)
    with open(LIEU, "w", encoding="utf8") as f: f.write(f"{nom}|{la}|{lo}\n")


def favoris():
    try: return [tuple([p[0], float(p[1]), float(p[2])]) for p in (l.strip().split("|") for l in open(FAVORIS, encoding="utf8")) if len(p) == 3]
    except (OSError, ValueError): return []


def garder_favoris(liste):
    os.makedirs(os.path.dirname(FAVORIS), exist_ok=True)
    with open(FAVORIS, "w", encoding="utf8") as f: f.writelines(f"{n}|{a}|{o}\n" for n, a, o in liste)


def chercher_ville(texte):
    """→ [(nom affiché, latitude, longitude)] (géocodage Open-Meteo, en français)"""
    import urllib.parse
    url = "https://geocoding-api.open-meteo.com/v1/search?count=8&language=fr&name=" + urllib.parse.quote(texte)
    with urllib.request.urlopen(url, timeout=8) as r: res = json.load(r).get("results") or []
    return [(", ".join(x for x in (v.get("name"), v.get("admin1"), v.get("country")) if x), v["latitude"], v["longitude"]) for v in res]


def air(la, lo):
    """qualité de l'air (Open-Meteo) : indice européen, particules, ozone, NO₂, UV"""
    url = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%s&longitude=%s&timezone=auto"
           "&current=european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone,uv_index") % (la, lo)
    with urllib.request.urlopen(url, timeout=8) as r: return json.load(r).get("current") or {}


def icone(code, jour=True):
    if not jour and code in NUIT: return NUIT[code]
    return CODES.get(code, ("🌡️", "?"))[0]


def direction(deg):
    return ["N", "NE", "E", "SE", "S", "SO", "O", "NO"][int((deg % 360) + 22.5) // 45 % 8]


def soleil(j, t):
    """vrai si l'heure t (« AAAA-MM-JJTHH:MM ») est entre le lever et le coucher du soleil de ce jour-là"""
    k = next((k for k, x in enumerate(j["time"]) if x == t[:10]), None)
    return True if k is None else j["sunrise"][k] <= t <= j["sunset"][k]


def colonnes(cases):
    """une ligne de colonnes alignées (un emoji compte pour 2 cases) · cases = [(texte, couleur ou None)]"""
    out = "  "
    for t, c in cases:
        pad = " " * max(1, COL - largeur(t)); t = html.escape(t)
        out += (f"<span foreground='{c}'>{t}</span>" if c else t) + pad
    return out.rstrip()


def infobulle(d, nom, vieille=False, maintenant=None):
    """texte Pango de l'infobulle (même chose que la maquette validée le 08/11/2026)"""
    now = maintenant or dt.datetime.fromisoformat(d["current"]["time"])
    c = d["current"]; jour = bool(c.get("is_day", 1)); h = d["hourly"]; j = d["daily"]
    ic, desc = icone(c["weather_code"], jour), CODES.get(c["weather_code"], ("", "?"))[1]
    l = [f"<b>📍 {html.escape(nom)}</b> · <b>{ic} {round(c['temperature_2m'])}°</b>  {desc}",
         f"<span foreground='#a9a3bd'>ressenti {round(c['apparent_temperature'])}° · humidité {c['relative_humidity_2m']} % · "
         f"vent {round(c['wind_speed_10m'])} km/h {direction(c['wind_direction_10m'])}",
         f"🌅 {j['sunrise'][0][11:16]} · 🌇 {j['sunset'][0][11:16]}</span>", ""]
    heures = [i for i, t in enumerate(h["time"]) if dt.datetime.fromisoformat(t) > now and int(t[11:13]) % 3 == 0][:4]
    if heures:
        auj = all(h["time"][i][:10] == now.date().isoformat() for i in heures)
        l.append("<b>Aujourd'hui</b>" if auj else "<b>Prochaines heures</b>")
        l.append("<tt>" + "\n".join([
            colonnes([(f"{int(h['time'][i][11:13])}h", None) for i in heures]),
            colonnes([(icone(h["weather_code"][i], soleil(j, h["time"][i])), None) for i in heures]),
            colonnes([(f"{round(h['temperature_2m'][i])}°", None) for i in heures]),
            colonnes([((f"💧{h['precipitation_probability'][i]} %" if (h['precipitation_probability'][i] or 0) >= 20 else "—"),
                       "#7aa2f7" if (h['precipitation_probability'][i] or 0) >= 20 else "#a9a3bd") for i in heures])]) + "</tt>")
        l.append("")
    js = list(range(1, len(j["time"])))[:4]
    if js:
        dates = [dt.date.fromisoformat(j["time"][k]) for k in js]
        l.append("<b>Prochains jours</b>")
        l.append("<tt>" + "\n".join([
            colonnes([(f"{JOURS[x.weekday()]} {x.day}", None) for x in dates]),
            colonnes([(icone(j["weather_code"][k]), None) for k in js]),
            colonnes([(f"{round(j['temperature_2m_max'][k])}°", "#f5c66d") for k in js]),
            colonnes([(f"{round(j['temperature_2m_min'][k])}°", "#8fd3ff") for k in js]),
            colonnes([(f"💧{j['precipitation_probability_max'][k] or 0} %", "#7aa2f7") for k in js])]) + "</tt>")
        l.append("")
    maj = d["current"]["time"][11:16]
    l.append(f"<span foreground='#a9a3bd'>{'⚠️ pas de connexion · météo de ' if vieille else 'mis à jour '}{maj} · Open-Meteo</span>")
    return "\n".join(l)


def waybar():
    r = donnees()
    if not r: print(json.dumps({"text": "", "tooltip": "Météo : pas de connexion"})); return
    d, nom, vieille = r; c = d["current"]; t = c["temperature_2m"]
    classe = "cold" if t < 2 else "hot" if t > 30 else "normal"
    print(json.dumps({"text": f"{icone(c['weather_code'], bool(c.get('is_day', 1)))} {round(t)}°", "tooltip": infobulle(d, nom, vieille),
                      "class": [classe] + (["vieille"] if vieille else [])}, ensure_ascii=False))


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "waybar"
    if a == "waybar": waybar()
    elif a == "texte":
        r = donnees()
        if r:
            import re
            print(html.unescape(re.sub(r"<[^>]+>", "", infobulle(*r))))
    else: print(__doc__)
