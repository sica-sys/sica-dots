-- Menu Espace complet aussi en mode visuel (demande de Sica, 11/12).
-- Avant : en sélection (v / V), Espace n'ouvrait qu'un petit menu (formes, surligneur, presse-papier).
-- Maintenant : tous les raccourcis Espace du mode normal sont aussi proposés en visuel.
-- Ceux qui travaillent déjà sur une sélection (formes, surligner, tableaux…) gardent leur version visuelle ;
-- pour les autres, la sélection est quittée puis le module s'ouvre normalement.
local M = {}

local function copier()
  local deja = {}
  for _, m in ipairs(vim.api.nvim_get_keymap("x")) do deja[m.lhs] = true end
  for _, m in ipairs(vim.api.nvim_get_keymap("n")) do
    local lhs = m.lhs
    if lhs:sub(1, 1) == " " and #lhs > 1 and not deja[lhs] then
      vim.keymap.set("x", lhs, function()
        vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes("<Esc>", true, false, true), "nx", false)
        vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes(lhs, true, false, true), "m", false)
      end, { desc = m.desc or lhs, silent = true })
      deja[lhs] = true
    end
  end
end

function M.setup()
  -- les modules se chargent en différé (VeryLazy) : on recopie après eux, puis une 2e fois pour les retardataires
  vim.api.nvim_create_autocmd("User", { pattern = "VeryLazy", once = true, callback = function()
    vim.defer_fn(copier, 300); vim.defer_fn(copier, 2000)
  end })
end

return M
