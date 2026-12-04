-- ✨ Autocomplétion (module « autocompletion », on/off dans Bureau → Neovim)
-- mason       : installe les « assistants de langage » (serveurs LSP) dans ~/.local/share/nvim/mason
-- lspconfig   : les branche sur Neovim (erreurs soulignées, aide, aller à la définition…)
-- blink.cmp   : la petite liste de propositions pendant que tu tapes
-- Emmet       : h1 puis Tab → <h1></h1> · nav>a*5 puis Tab → une nav avec 5 liens
local on = require("mydash.modules").on

-- un assistant par langage : HTML, CSS, Emmet, PHP, SQL, Python, JavaScript, Bash
local SERVEURS = { "html", "cssls", "emmet_language_server", "intelephense", "sqls", "pyright", "ts_ls", "bashls" }

return {
  { "mason-org/mason.nvim", enabled = on("autocompletion"), cmd = { "Mason", "MasonInstall", "MasonUpdate" },
    opts = { ui = { border = "rounded" } } },

  { "mason-org/mason-lspconfig.nvim", enabled = on("autocompletion"), event = { "BufReadPre", "BufNewFile", "FileType" },  -- FileType : aussi quand une page sans nom devient .html
    dependencies = { "mason-org/mason.nvim", "neovim/nvim-lspconfig", "saghen/blink.cmp" },
    config = function()
      -- dire aux assistants que blink sait afficher leurs propositions (snippets compris)
      vim.lsp.config("*", { capabilities = require("blink.cmp").get_lsp_capabilities() })
      -- Emmet aussi dans le PHP (souvent du HTML dedans)
      vim.lsp.config("emmet_language_server", {
        filetypes = { "html", "css", "scss", "php", "javascriptreact", "typescriptreact" } })
      require("mason").setup({ ui = { border = "rounded" } })
      require("mason-lspconfig").setup({ ensure_installed = SERVEURS, automatic_enable = true })
      vim.diagnostic.config({ virtual_text = true, float = { border = "rounded" } })
    end },

  { "saghen/blink.cmp", version = "1.*", enabled = on("autocompletion"), event = { "InsertEnter", "CmdlineEnter" },
    dependencies = { "rafamadriz/friendly-snippets" },
    keys = { { "<leader>ua", function()
        vim.g.autocompletion_off = not vim.g.autocompletion_off
        vim.notify(vim.g.autocompletion_off and "Autocomplétion coupée" or "Autocomplétion allumée")
      end, desc = "Autocomplétion on/off" } },
    opts = {
      enabled = function() return not vim.g.autocompletion_off end,   -- Espace u a = couper / rallumer
      -- Tab = accepter la proposition (ou sauter au champ suivant d'un snippet)
      -- ↑ ↓ = choisir · Ctrl+Espace = ouvrir la liste · Ctrl+e = fermer
      keymap = { preset = "super-tab" },
      completion = {
        documentation = { auto_show = true, auto_show_delay_ms = 300, window = { border = "rounded" } },
        menu = { border = "rounded" },
      },
      signature = { enabled = true, window = { border = "rounded" } },
      sources = { default = { "lsp", "path", "snippets", "buffer" } },
    } },
}
