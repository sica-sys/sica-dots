-- ==================================================
--  KoolDots (2026)
--  Project URL: https://github.com/LinuxBeginnings
--  License: GNU GPLv3
--  SPDX-License-Identifier: GPL-3.0-or-later
-- ==================================================
-- User startup overrides template.
-- Add personal exec-once commands here.
--
-- =============================================================================
-- USER STARTUP RULES & SYNTAX
-- =============================================================================
-- In KoolDots Lua configuration, user autostart commands are defined in this file.
--
-- How it works:
-- 1. Add command strings to the `startup_commands` table below (or call `exec_once("command")`).
-- 2. `exec_once` ensures commands run once per Hyprland session and prevents re-execution on config reload.
-- 3. Startup logs for each command are written to /tmp/hypr-lua-user-startup-<cmd>.log for easy debugging.
--
-- =============================================================================
-- EXAMPLES OF COMMON STARTUP APPS & DAEMONS
-- =============================================================================
--
-- 1. TRAY APPLET & SYSTEM UTILITIES:
--    "blueman-applet",                -- Bluetooth manager tray applet
--    "nm-applet --indicator",         -- NetworkManager tray icon
--    "pasystray",                     -- PulseAudio / PipeWire volume tray applet
--    "udiskie --tray",                -- Auto-mount removable media with tray icon
--    "cbatticon",                     -- Battery icon for laptops
--
-- 2. BACKGROUND APPS / MESSENGERS / DAEMONS:
--    "kdeconnect-app",                -- KDE Connect (or "kdeconnect-indicator")
--    "flatpak run com.discordapp.Discord --start-minimized",
--    "flatpak run org.telegram.desktop -startintray",
--    "spotify --minimized",
--    "1password --silent",
--    "copyq --start-server",
--
-- 3. CLOUD SYNC & BACKUP:
--    "nextcloud --background",
--    "insync start",
--    "megasync",
--
-- 4. CUSTOM SCRIPTS & WALLPAPER ENHANCEMENTS:
--    "$HOME/.config/hypr/UserScripts/RainbowBorders.sh",
--    "$HOME/.config/hypr/UserScripts/WallpaperAutoChange.sh $HOME/Pictures/wallpapers",
--    "sleep 3; notify-send 'Welcome' 'Hyprland session started successfully!'",
--
-- 5. IDLE / NIGHT LIGHT / RGB:
--    "wlsunset -l 37.77 -l -122.41 -t 4000 -T 6500", -- Custom color temperature
--    "openrgb --startminimized --profile 'MyProfile'",
--
-- =============================================================================

local user_startup_helper = nil
do
  local source = (debug.getinfo(1, "S") or {}).source or ""
  local source_path = source:match("^@(.+)$")
  local source_dir = source_path and source_path:match("^(.*)/[^/]+$") or nil
  local home = os.getenv("HOME") or ""
  local candidate_paths = {
    source_dir and (source_dir .. "/../lua/user_startup_helper.lua") or nil,
    home ~= "" and (home .. "/.config/hypr/lua/user_startup_helper.lua") or nil,
    home ~= "" and (home .. "/.config/hypr/user_startup_helper.lua") or nil,
  }

  local tried_paths = {}
  for _, helper_path in ipairs(candidate_paths) do
    if helper_path then
      table.insert(tried_paths, helper_path)
      local f = io.open(helper_path, "r")
      if f then
        f:close()
        local loaded_ok, loaded_helpers = pcall(dofile, helper_path)
        if loaded_ok and type(loaded_helpers) == "table" and loaded_helpers.exec_once then
          user_startup_helper = loaded_helpers
          break
        end
      end
    end
  end

  if not user_startup_helper then
    error("Failed to load user_startup_helper.lua from: " .. table.concat(tried_paths, ", "))
  end
end

local exec_once = user_startup_helper.exec_once

-- Add custom startup commands:
local startup_commands = {
  "ags",
  -- "kdeconnect-app",
"blueman-applet",
  -- 🔧 droits d'exécution remis tout seuls sur les scripts neufs (noté dans le journal de la page Santé)
  "bash $HOME/.config/hypr/UserScripts/DroitsAuto.sh",
  -- "$HOME/.config/hypr/UserScripts/RainbowBorders.sh",
  -- 🔍 contrôle des raccourcis : seulement si Hyprland / KooL a changé depuis la dernière fois
  "bash -c 'sleep 50; python3 $HOME/.config/hypr/UserScripts/ControleRaccourcis.py --auto'",
  -- 🩺 bilan de santé silencieux 1 min après le démarrage (notification seulement s'il y a un problème)
  "bash -c 'sleep 60; $HOME/.config/hypr/UserScripts/BilanSante.sh rapide'",
  -- 🎞️ fond d'écran animé : relance le dernier s'il y en avait un
  "bash -c 'sleep 6; $HOME/.config/hypr/UserScripts/FondAnime.sh restaurer'",
  -- ☀️ résumé du jour : au 1er démarrage du jour, puis vérifié toutes les 15 min (si le PC reste allumé la nuit)
  "bash -c 'sleep 75; while :; do python3 $HOME/.config/hypr/UserScripts/Resume.py --auto; sleep 900; done'",
  -- 🧠 session : rouvre les applis de la dernière session si « Se souvenir de la session » est coché (menu Santé), puis la sauvegarde toutes les 2 min
  "bash -c 'python3 $HOME/.config/hypr/UserScripts/Session.py restaurer; exec python3 $HOME/.config/hypr/UserScripts/Session.py boucle'",
  -- 🤖 IA locale : charge le modèle en mémoire si « ⚡ Démarrage instantané » est sur oui (sinon ne fait rien)
  "bash -c 'sleep 90; python3 $HOME/.config/hypr/UserScripts/IA.py prechauffer'",
  -- 🕐 horloge du bureau en haut à gauche (01/12)
  "bash -c 'sleep 4; exec python3 $HOME/.config/hypr/UserScripts/Horloge.py'",
}

local function run_startup_commands()
  for _, cmd in ipairs(startup_commands) do
    exec_once(cmd)
  end
end

if hl and hl.on then
  hl.on("hyprland.start", run_startup_commands)
else
  run_startup_commands()
end
