-- User keybind overrides.
-- Add, override, or rebind keybinds here.
--
-- =============================================================================
-- KEYBIND RULES & SYNTAX
-- =============================================================================
-- • bind("MODS", "KEY", action, [options])
-- • unbind("MODS", "KEY")
--
-- Supported modifiers:
--   "SUPER", "SHIFT", "CTRL", "ALT", or combinations like "SUPER SHIFT", "SUPER ALT"
--
-- Actions:
--   • exec_cmd("command")       -> launches a terminal command or script
--   • dispatch("dispatcher", [arg]) -> triggers a Hyprland dispatcher (e.g. killactive, togglefloating)
--
-- =============================================================================
-- EXAMPLES
-- =============================================================================
--
-- NOTE ON LUA REBINDS:
--   Yes — same rule as Hyprlang applies in practice: if a key combo is already bound,
--   unbind("MODS", "KEY") first, then bind(...) it to the new action.
--   This keeps behavior explicit and avoids duplicate/conflicting binds.
--
-- 1. ADDING A BRAND NEW KEYBIND (combo not used by default):
--    bind("SUPER", "Z", exec_cmd("ghostty"), { description = "Launch Ghostty" })
--    bind("SUPER SHIFT", "V", exec_cmd("pavucontrol"), { description = "Audio Control" })
--    bind("SUPER", "X", dispatch("killactive"), { description = "Close active window" })
--
-- 2. OVERRIDING AN EXISTING COMBO WITH A DIFFERENT APP/COMMAND:
--    -- To replace what SUPER+Return opens (default: kitty):
--    unbind("SUPER", "Return")
--    bind("SUPER", "Return", exec_cmd("ghostty"), { description = "Launch Ghostty" })
--
-- 3. REBINDING / MOVING AN ACTION TO A NEW KEY COMBINATION:
--    -- Example: Move File Manager from SUPER+E to SUPER+F, and use SUPER+E for Emacs:
--    unbind("SUPER", "E")       -- unbind default file manager from SUPER+E
--    unbind("SUPER", "F")       -- unbind whatever SUPER+F was doing (default: fake fullscreen)
--    bind("SUPER", "F", exec_cmd("$HOME/.config/hypr/scripts/LaunchFileManager.sh '$files' '$term'"), { description = "File manager" })
--    bind("SUPER", "E", exec_cmd("emacsclient -c -a 'emacs'"), { description = "Launch Emacs" })
--
-- 4. REBINDING COMPOSITOR DISPATCHERS (e.g. workspace, fullscreen, floating):
--    unbind("SUPER", "Q")
--    bind("SUPER", "Q", dispatch("killactive"), { description = "Close active window" })
--    unbind("SUPER", "F") -- default fakefullscreen
--    bind("SUPER SHIFT", "F", dispatch("fullscreen", "0"), { description = "Toggle fullscreen" })
--    bind("SUPER ALT", "W", dispatch("workspace", "special:scratchpad"), { description = "Toggle scratchpad" })
--
-- 5. BIND OPTIONS (locked, repeating):
--    -- locked = true     -> runs even when lockscreen is active (e.g. media keys)
--    -- repeating = true  -> repeats when key is held down (e.g. volume / brightness)
--    bind("CTRL ALT", "bracketright", exec_cmd("$HOME/.config/hypr/scripts/Brightness.sh --inc"), { description = "Brightness up", repeating = true })
--    bind("", "XF86AudioMute", exec_cmd("$HOME/.config/hypr/scripts/Volume.sh --toggle"), { description = "Mute audio", locked = true })
--
-- =============================================================================
local user_keybinds_helper = nil
local submap_helper = nil
do
  local source = (debug.getinfo(1, "S") or {}).source or ""
  local source_path = source:match("^@(.+)$")
  local source_dir = source_path and source_path:match("^(.*)/[^/]+$") or nil
  local home = os.getenv("HOME") or ""

  -- Load a helper module from the first candidate path that defines what we
  -- expect. Each helper is loaded exactly once, so a local copy always wins
  -- over the shipped template and no module is executed twice.
  local function load_helper(file_name, validate)
    local candidate_paths = {
      source_dir and (source_dir .. "/../lua/" .. file_name) or nil,
      home ~= "" and (home .. "/.config/hypr/lua/" .. file_name) or nil,
      home ~= "" and (home .. "/.config/hypr/" .. file_name) or nil,
    }

    local tried_paths = {}
    for _, helper_path in ipairs(candidate_paths) do
      if helper_path then
        table.insert(tried_paths, helper_path)
        local f = io.open(helper_path, "r")
        if f then
          f:close()
          local loaded_ok, loaded_helpers = pcall(dofile, helper_path)
          if loaded_ok and type(loaded_helpers) == "table" and validate(loaded_helpers) then
            return loaded_helpers
          end
        end
      end
    end

    return nil, tried_paths
  end

  local tried_paths
  user_keybinds_helper, tried_paths = load_helper("user_keybinds_helper.lua", function(helpers)
    return helpers.bind ~= nil
  end)
  if not user_keybinds_helper then
    error("Failed to load user_keybinds_helper.lua from: " .. table.concat(tried_paths or {}, ", "))
  end

  -- submap_helper is optional: a missing or broken file must not take down all
  -- user keybinds, so it degrades to a warning and the keybinds below still load.
  submap_helper = load_helper("submap_helper.lua", function(helpers)
    return helpers.submap ~= nil
  end)
end

local exec_cmd = user_keybinds_helper.exec_cmd
local dispatch = user_keybinds_helper.dispatch
local bind = user_keybinds_helper.bind
local unbind = user_keybinds_helper.unbind
local submap = submap_helper and submap_helper.submap or nil
if not submap then
  print("[WARN] submap_helper.lua was not found; the submap.* helpers are unavailable. "
    .. "Copy config/hypr/lua/submap_helper.lua to ~/.config/hypr/lua/ to enable them.")
end

-- === Mes personnalisations restaurées après KoolDots 2.3.27.3 ===

-- Super+A : utiliser le même Hyprview que Super+Ctrl+Tab
unbind("SUPER", "A")
bind(
    "SUPER",
    "A",
    exec_cmd("$HOME/.config/hypr/scripts/toggle-qs-hyprview.sh"),
    { description = "basculer Hyprview" }
)

-- Super+Ctrl+A : ancien overview AGS supprimé
unbind("SUPER CTRL", "A")

-- Super+Alt+L : sélecteur de layout Hyprview
unbind("SUPER ALT", "L")
bind(
    "SUPER ALT",
    "L",
    exec_cmd("$HOME/.config/hypr/scripts/select-hyprview-layout.sh"),
    { description = "choisir le layout Hyprview" }
)

-- Super+Alt+K : sélecteur de shaders Kitty
unbind("SUPER ALT", "K")
bind(
    "SUPER ALT",
    "K",
    exec_cmd("$HOME/.config/hypr/scripts/Kitty_shaders.sh"),
    { description = "effets Kitty (verre dépoli)" }
)
-- Super+Alt+N : sélecteur de dashboard Neovim
unbind("SUPER ALT", "N")
bind(
    "SUPER ALT",
    "N",
    exec_cmd("$HOME/.config/hypr/scripts/DashboardNvim.sh"),
    { description = "sélecteur de dashboard Neovim" }
)

-- Défilement (layout Scrolling) : on garde seulement Super+Alt+S (bascule V/H) · Super+Alt+H et Super+Ctrl+V libérés (12/11)
unbind("SUPER ALT", "H")
unbind("SUPER CTRL", "V")

-- === Workspaces AZERTY ===
unbind("SUPER", "ampersand")
bind("SUPER", "ampersand", dispatch("workspace", "1"), { description = "Workspace 1" })

unbind("SUPER", "eacute")
bind("SUPER", "eacute", dispatch("workspace", "2"), { description = "Workspace 2" })

unbind("SUPER", "quotedbl")
bind("SUPER", "quotedbl", dispatch("workspace", "3"), { description = "Workspace 3" })

unbind("SUPER", "apostrophe")
bind("SUPER", "apostrophe", dispatch("workspace", "4"), { description = "Workspace 4" })

unbind("SUPER", "parenleft")
bind("SUPER", "parenleft", dispatch("workspace", "5"), { description = "Workspace 5" })

unbind("SUPER", "minus")
bind("SUPER", "minus", dispatch("workspace", "6"), { description = "Workspace 6" })

unbind("SUPER", "egrave")
bind("SUPER", "egrave", dispatch("workspace", "7"), { description = "Workspace 7" })

unbind("SUPER", "underscore")
bind("SUPER", "underscore", dispatch("workspace", "8"), { description = "Workspace 8" })

unbind("SUPER", "ccedilla")
bind("SUPER", "ccedilla", dispatch("workspace", "9"), { description = "Workspace 9" })

unbind("SUPER", "agrave")
bind("SUPER", "agrave", dispatch("workspace", "10"), { description = "Workspace 10" })

-- Super + Shift + touche physique 1..0 -> déplacer la fenêtre
unbind("SUPER SHIFT", "ampersand")
bind("SUPER SHIFT", "ampersand", dispatch("movetoworkspace", "1"), { description = "Déplacer vers workspace 1" })

unbind("SUPER SHIFT", "eacute")
bind("SUPER SHIFT", "eacute", dispatch("movetoworkspace", "2"), { description = "Déplacer vers workspace 2" })

unbind("SUPER SHIFT", "quotedbl")
bind("SUPER SHIFT", "quotedbl", dispatch("movetoworkspace", "3"), { description = "Déplacer vers workspace 3" })

unbind("SUPER SHIFT", "apostrophe")
bind("SUPER SHIFT", "apostrophe", dispatch("movetoworkspace", "4"), { description = "Déplacer vers workspace 4" })

unbind("SUPER SHIFT", "parenleft")
bind("SUPER SHIFT", "parenleft", dispatch("movetoworkspace", "5"), { description = "Déplacer vers workspace 5" })

unbind("SUPER SHIFT", "minus")
bind("SUPER SHIFT", "minus", dispatch("movetoworkspace", "6"), { description = "Déplacer vers workspace 6" })

unbind("SUPER SHIFT", "egrave")
bind("SUPER SHIFT", "egrave", dispatch("movetoworkspace", "7"), { description = "Déplacer vers workspace 7" })

unbind("SUPER SHIFT", "underscore")
bind("SUPER SHIFT", "underscore", dispatch("movetoworkspace", "8"), { description = "Déplacer vers workspace 8" })

unbind("SUPER SHIFT", "ccedilla")
bind("SUPER SHIFT", "ccedilla", dispatch("movetoworkspace", "9"), { description = "Déplacer vers workspace 9" })

unbind("SUPER SHIFT", "agrave")
bind("SUPER SHIFT", "agrave", dispatch("movetoworkspace", "10"), { description = "Déplacer vers workspace 10" })

-- === Screen recorder ===
unbind("SUPER", "XF86Favorites")
bind(
  "SUPER",
  "XF86Favorites",
  exec_cmd("$HOME/.config/hypr/scripts/ToggleScreenRecording.sh"),
  { description = "🎥 Enregistrement vidéo : démarrer / arrêter" }
)
-- ⏪ Remonter le temps (sauvegardes de la config) et 🩺 bilan de santé
unbind("SUPER CTRL", "Z")
-- Super+Ctrl+Z retiré : « Remonter le temps » est dans la page 🩺 Santé (Super+Shift+D)
-- 🎮 Mode jeu retiré (inutile) : Super+Maj+G est libre
unbind("SUPER SHIFT", "G")
unbind("SUPER SHIFT", "D")
bind("SUPER SHIFT", "D", exec_cmd("$HOME/.config/hypr/UserScripts/BilanSante.sh"), { description = "🩺 Bilan de santé de la config" })
-- 🔤 Texte : OCR d'une zone + traduction (Texte.sh)
unbind("SUPER ALT", "T")
bind("SUPER ALT", "T", exec_cmd("$HOME/.config/hypr/UserScripts/Texte.sh menu"), { description = "🔤 Menu Texte (OCR + traduction)" })
unbind("SUPER SHIFT", "T")
bind("SUPER SHIFT", "T", exec_cmd("$HOME/.config/hypr/UserScripts/Texte.sh ocr"), { description = "🔤 Lire le texte d'une zone (OCR)" })
unbind("SUPER CTRL", "T")
bind("SUPER CTRL", "T", exec_cmd("$HOME/.config/hypr/UserScripts/Texte.sh traduire"), { description = "🌐 Traduire la sélection" })
-- 🏠 Menu principal du bureau (catégories : santé, apparence, musique, outils, vidéo, barres, aide)
unbind("SUPER", "Z")
bind("SUPER", "Z", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Anneau.py"), { description = "💫 Menu anneau (rubriques en anneau, recherche partout)" })
bind("SUPER ALT", "W", exec_cmd("python3 $HOME/.config/hypr/UserScripts/VilleNeon.py"), { description = "🏙️ Ville néon : toutes les fenêtres vues du ciel" })
bind("SUPER CTRL", "M", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Mission.py"), { description = "🎯 Mode mission : briefing / en mission / fin" })
-- 🔎 Recherche web : DuckDuckGo par défaut (w / yt / gh / map / tr / g devant = autre site)
unbind("SUPER", "S")
bind("SUPER", "S", exec_cmd("$HOME/.config/hypr/UserScripts/Recherche.sh"), { description = "🔎 Recherche web (DuckDuckGo)" })
-- 🧮 Calculatrice et convertisseur malin (Calcul.sh, moteur qalc)
unbind("SUPER ALT", "C")
bind("SUPER ALT", "C", exec_cmd("$HOME/.config/hypr/UserScripts/Calcul.sh"), { description = "🧮 Calculatrice et conversions" })

unbind("SUPER SHIFT", "XF86Favorites")
-- Super+Shift+★ (menu du format vidéo) retiré le 18/11 : le format se choisit dans Super+Z → 🎬 Studio vidéo

-- Sélecteur des thèmes de la statusline Neovim
-- 23/11 : Super+Alt+X (thème Lualine) retiré à la demande de Sica → Super+Z → Neovim, carte « Thème de la barre »
-- bind("SUPER ALT", "X", exec_cmd("/home/USER/.config/hypr/scripts/LualineThemes.sh"), {description = "Choisir le thème de la statusline Neovim"})

-- Super+Alt+M : menu des modules Neovim
unbind("SUPER ALT", "M")
bind(
    "SUPER ALT",
    "M",
    exec_cmd("$HOME/.config/hypr/scripts/NvimModules.sh"),
    { description = "modules Neovim" }
)

-- Mes séries (grille d'affiches)
unbind("SUPER ALT", "A")
bind("SUPER ALT", "A", exec_cmd("$HOME/.config/hypr/UserScripts/series/MesSeries.sh"), { description = "Mes séries" })

-- Espaces spéciaux (tiroirs de fenêtres) : menu pour ouvrir / envoyer / ajouter / retirer
unbind("SUPER SHIFT", "Z")
bind("SUPER SHIFT", "Z", exec_cmd("$HOME/.config/hypr/UserScripts/Especes.sh"), { description = "🗂️ Espaces spéciaux (tiroirs de fenêtres)" })

-- Démos vidéo de la config (menu, arrêt, passages floutés)
unbind("SUPER ALT", "Z")
bind("SUPER ALT", "Z", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Anneau.py video"), { description = "🎬 Bureau → Vidéo (démos, enregistrer, intros, télécharger)" })
unbind("SUPER ALT", "Escape")
bind("SUPER ALT", "Escape", exec_cmd("pkill -f demos/Demo.sh; pkill -f VisiteGuidee.sh"), { description = "Arrêter la démo vidéo" })
-- ⏸ touche * (à droite de ù) : code:51, pour marcher sur le clavier AZERTY avec Maj
bind("SUPER SHIFT", "code:51", exec_cmd("$HOME/.config/hypr/UserScripts/demos/DemoPause.sh"), { description = "⏸ Pause / reprise de la démo vidéo" })
unbind("SUPER ALT", "F")
bind("SUPER ALT", "F", exec_cmd("$HOME/.config/hypr/UserScripts/Flou.sh raccourci"), { description = "🌫️ Flou : pendant un enregistrement = début / fin d'un passage flouté, sinon menu du flou" })

-- Emojis en français (copie de RofiEmoji.sh avec noms CLDR français)
unbind("SUPER ALT", "E")
bind("SUPER ALT", "E", exec_cmd("$HOME/.config/hypr/UserScripts/RofiEmojiFR.sh"), { description = "menu des emojis (français)" })

-- Flou / opacité mémorisés (UserScripts/DecoNiveau.sh) 
unbind("SUPER ALT", "O")
bind("SUPER ALT", "O", exec_cmd("$HOME/.config/hypr/UserScripts/DecoNiveau.sh flou"), { description = "flou (mémorisé)" })
unbind("SUPER CTRL", "O")
bind("SUPER CTRL", "O", exec_cmd("$HOME/.config/hypr/UserScripts/DecoNiveau.sh opacite"), { description = "opacité (mémorisée)" })
-- (le flou et l'opacité mémorisés sont réappliqués à la fin de user_decorations.lua, chargé après ce fichier)

-- Aide-mémoire en français (remplace KeyHints.sh de KooL)
unbind("SUPER", "H")
bind("SUPER", "H", exec_cmd("$HOME/.config/hypr/UserScripts/AideMemoire.sh"), { description = "aide-mémoire (français)" })

-- Super+Alt+Y : bascule barre Cyber
bind(
    "SUPER ALT",
    "Y",
    exec_cmd("/home/USER/.config/hypr/UserScripts/CyberBar.sh"),
    { description = "Bascule Waybar Cyber" }
)

-- 📝 Notes : Super+O = petit menu (mes notes, nouvelle note, ⚡ note rapide, 📥 boîte de réception)
bind("SUPER", "O", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Notes.py menu"), { description = "📝 menu des notes" })

-- 🤖 IA locale (Ollama) : UserScripts/IA.py — Super+I et Super+Shift+I restent ceux de KooL (master / split)
bind("SUPER ALT", "I", exec_cmd("python3 $HOME/.config/hypr/UserScripts/IAPoste.py"), { description = "🤖 IA locale : la fenêtre (question, sélection, écran, outils, réglages)" })
-- Super+Ctrl+I retiré le 18/11 : tout est dans la fenêtre IA (Super+Alt+I → carte 02 « Sur le texte sélectionné »)

-- 🎓 Menu Apprendre (Atelier de code, Clishe, Arc Academy, GameShell, TryHackMe…) : Apprendre.sh + BureauMenu.sh apprendre
bind("SUPER ALT", "G", exec_cmd("python3 $HOME/.config/hypr/UserScripts/ApprendrePoste.py"), { description = "🎓 Apprendre (ligne de métro)" })

-- (centre de contrôle abandonné : Super+Shift+C remis au comportement par défaut ;
--  l'accès à la température/ventilo se fait maintenant via Super+Z → Outils → 🌡️ Ventilo)

-- Terminal déroulant (Super+Shift+Entrée) retiré : il ne marchait pas et prenait un raccourci pour rien
unbind("SUPER SHIFT", "Return")

-- 📌 Super+Alt+P : menu « tâche épinglée » (épingler / liste / afficher la carte)
bind("SUPER ALT", "P", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Epingle.py menu"), { description = "📌 tâche épinglée" })

-- ◧ Super+X : le panneau (boutons rapides, son, musique, éléments masqués du tiroir, état du PC)
bind("SUPER", "X", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Panneau.py"), { description = "◧ panneau" })

-- 📸 Captures (16/11) : famille F6 retirée (doublon de Impr, Sica ne s'en sert pas) · Gradia retiré (Swappy fait pareil)
unbind("SUPER", "F6"); unbind("SUPER SHIFT", "F6"); unbind("SUPER CTRL", "F6"); unbind("SUPER ALT", "F6"); unbind("ALT", "F6")
unbind("ALT", "Print"); unbind("ALT SHIFT", "S")   -- Hyprshot retiré : doublon de Super+Maj+Impr, rangeait dans un autre dossier
bind("SUPER ALT", "6", exec_cmd("$HOME/.config/hypr/scripts/ScreenShot.sh --active"), { description = "📸 capture de la fenêtre active uniquement" })

-- 🚀 Super+D : lanceur d'applis en accordéon (01/12, remplace « rofi -show drun »)
unbind("SUPER", "D")
bind("SUPER", "D", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Lanceur.py"), { description = "🚀 lanceur d'applis (accordéon)" })

-- 📻 Super+Maj+M : radio (01/12, fenêtre style Super+Z, stations gratuites Radio Browser) — remplace RofiBeats.sh
unbind("SUPER SHIFT", "M")
bind("SUPER SHIFT", "M", exec_cmd("python3 $HOME/.config/hypr/UserScripts/Radio.py"), { description = "📻 radio" })
