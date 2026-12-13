vim.g.mapleader = " "
vim.opt.termguicolors = true   -- vraies couleurs dès le départ (sinon « Colorizer: &termguicolors must be set »)
-- Fichiers recents masques sur les dashboards si dashboard-recent = off (menu Super+Alt+N)
do
  local f = io.open(vim.fn.stdpath("config") .. "/dashboard-recent", "r")
  local v = f and f:read("*l"); if f then f:close() end
  if v == "off" then
    vim.api.nvim_create_autocmd("VimEnter", { once = true, callback = function() vim.v.oldfiles = {} end })
  end
end
local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
vim.opt.rtp:prepend(lazypath)
require("lazy").setup({ { import = "plugins" } }, {
  checker = { enabled = false },
  change_detection = { notify = false },
})
require("mydash.modules").setup_float_terminal()
require("mydash.windows").setup()
require("mydash.tips").setup()
-- 🖍️ Surligneur (Espace + h) : marquer des passages importants avec ta palette
do local ok, e = pcall(function() require("surligneur").setup() end); if not ok then vim.notify("Surligneur : " .. tostring(e), vim.log.levels.WARN) end end

-- ✏️ Formes (Espace + d) : cadres, bulles, flèches et lignes dessinés en caractères ; -> devient → dans les textes
do local ok, e = pcall(function() require("formes").setup() end); if not ok then vim.notify("Formes : " .. tostring(e), vim.log.levels.WARN) end end
do local ok, e = pcall(function() require("visuel").setup() end); if not ok then vim.notify("Visuel : " .. tostring(e), vim.log.levels.WARN) end end   -- menu Espace complet en sélection

-- Espace + A : ouvrir l'accueil (dashboard actif) dans un nouvel onglet
vim.keymap.set("n", "<leader>A", function()
  vim.cmd("tabnew")
  local essais = {
    function() require("snacks").dashboard() end,
    function() vim.cmd("Dashboard") end,
    function() vim.cmd("Alpha") end,
    function() require("mini.starter").open() end,
  }
  for _, f in ipairs(essais) do if pcall(f) then return end end
  vim.notify("Aucun dashboard trouvé", vim.log.levels.WARN)
end, { desc = "Accueil (nouvel onglet)" })
