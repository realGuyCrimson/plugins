# engineering-skills

A plugin of 30 portable engineering skills for coding agents: design, debugging, code
review, TDD, verification, research, documentation, retrospectives, and more. One shared
`skills/` tree serves Claude Code, OpenCode 2.x and Antigravity. The per-tool files only
register that tree, so a skill is written and maintained once.

## Install

Claude Code, from this folder:

```sh
claude plugin marketplace add <path-to-this-folder>
claude plugin install engineering-skills@realguycrimson
```

Restart Claude Code after installing. Skills are listed as `engineering-skills:<name>`, and the
short form `/<name>` works too. Use the full form if another command has the same name.

Antigravity:

```sh
agy plugin install <path-to-this-folder>
```

Skills land in `~/.gemini/config/plugins/engineering-skills` and the plugin is enabled
immediately. Restart Antigravity to pick it up.

OpenCode 2.x: add this folder's absolute path to the `plugins` array of a project or global
`opencode.jsonc`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["<path-to-this-folder>"]
}
```

OpenCode reloads config on save. The plugin registers the skills in place and one
`/<skill-name>` command per skill.

## Licenses

The skills come from three MIT-licensed sources, and the license text for each ships next
to this README:

- `LICENSE-pstack` — pstack skills, Copyright (c) 2026 Lauren Tan
- `LICENSE-tstack` — tstack skills, Copyright (c) 2026 Theo Browne
- `LICENSE-mattpocock` — Matt Pocock's skills, Copyright (c) 2026 Matt Pocock

The plugin manifests declare MIT.
