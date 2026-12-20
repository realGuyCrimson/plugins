# use-browser

Give any coding agent a real browser, fully local. One plugin carries everything:

- **browser-use**: drive the user's own Chrome over CDP through the `browser-harness` CLI
  (or its MCP server), logged in as the user, with 140+ field-tested site playbooks.
- **browser-use-python**: build autonomous LLM browser agents with the `browser_use` library.
- **browser-use-setup**: install the bundled runtime, connect Chrome, configure MCP clients.

The runtime ships inside the plugin as local-only builds of `browser-harness` and
`browser-use`: no cloud browsers, hosted models, telemetry, self-update checks or
vendor-hosted assets. Both report a `+local` version.

## Requirements

Python 3.11+, [uv](https://docs.astral.sh/uv/), and Chrome or another Chromium browser.
Agents install the runtime themselves on first use (the setup skill runs
`python scripts/install.py`).

## Install

Pick the line for your agent. `<plugin>` is this folder (a local path or a git URL).

| Agent | Install |
|---|---|
| Claude Code | `claude plugin marketplace add <plugin>` then `claude plugin install use-browser@realguycrimson`; start a new session |
| Codex CLI | `codex plugin marketplace add <plugin>`, open `/plugins`, install use-browser, start a new session. Skills run as `$browser-use` etc. |
| Kimi Code | `/plugins install <plugin>` in the TUI, confirm trust, `/reload` |
| Grok Build | Nothing: it discovers installed Claude Code plugins (`grok inspect`) |
| OpenCode 2.x (CLI, desktop, VS Code) | `python <plugin>/scripts/install.py --opencode` (all projects) or `--no-cli --project <project-dir> --opencode` (one project); then `opencode reload` (details below) |
| Any project, via `.agents/plugins/` | `python <plugin>/scripts/install.py --project <project-dir>` (details below) |
| Agents that only read skill folders (Cursor, Gemini CLI, Hermes, ...) | `python <plugin>/scripts/install.py --skills-dir <their skills dir>`, e.g. `<project>/.agents/skills` or `~/.hermes/skills/browser` |
| MCP-only clients (Claude Desktop, Cursor chat, Windsurf) | Run `python <plugin>/scripts/install.py`, then register `browser-harness-mcp`; see `skills/browser-use-setup/references/mcp.md` |

Then say **"set up browser-use"**. The setup skill installs the runtime, connects Chrome and
asks once about local recordings.

### Inside a project's `.agents/plugins/`

```bash
python <plugin>/scripts/install.py --no-cli --project my-project
```

This copies the plugin to `my-project/.agents/plugins/use-browser/` and adds this entry to
`my-project/.agents/plugins/marketplace.json` (created if missing). That file is the project's
Codex marketplace; paths in it are relative to the project root. Register it once with
`codex plugin marketplace add my-project`, then `codex plugin add use-browser@my-project`
(the marketplace takes the project folder's name):

```json
{ "name": "use-browser", "source": { "source": "local", "path": "./.agents/plugins/use-browser" },
  "policy": { "installation": "AVAILABLE", "authentication": "ON_INSTALL" }, "category": "Developer Tools" }
```

Add `--opencode` to the same command to also register the copy in the project's OpenCode
config (next section).

Copying the folder by hand works the same. The plugin also keeps its own
`.agents/plugins/marketplace.json` and `.claude-plugin/marketplace.json`, so it can be added as
a marketplace from wherever it sits: `claude plugin marketplace add ./.agents/plugins/use-browser`.

### OpenCode

OpenCode 2.x loads this folder as a native plugin through its root `index.ts`
(implementation in `.opencode-plugin/plugin.ts`). `--opencode` adds the folder to the
`plugins` array of the project's `opencode.json(c)` (with `--project`) or of the global
config, and refuses to rewrite a file that has comments. By hand:

```jsonc
{
  "plugins": [
    "./.agents/plugins/use-browser",          // relative to this config file
    { "package": "/abs/path/to/use-browser", "options": { "mcp": true } }
  ]
}
```

The plugin registers the three skills straight from `skills/` (load one with `@browser-use`,
or let the model pick it), adds `/browser-use`, `/browser-use-python` and
`/browser-use-setup` commands that attach their skill to your prompt, and keeps uv's tool bin
dir on the shell's PATH so a runtime installed mid-session works without restarting OpenCode.
Options, all optional:

| Option | Default | Effect |
|---|---|---|
| `skills` | `true` | Register the skills |
| `commands` | `true` | Register one `/<skill>` command per skill |
| `mcp` | `false` | Also register `browser-harness-mcp` as MCP server `browser-harness`; an object adds server fields such as `{ "codemode": false }` |
| `path` | `true` | Append uv's tool bin dir to PATH for shell commands |

Check it with `opencode plugin list` (shows `use-browser`). Skill folders installed by
`--skills-dir` are not needed alongside it.

## Update

Replace the folder (or pull), refresh the marketplace (`claude plugin marketplace update
use-browser`, `codex plugin marketplace upgrade`), update the plugin, then rerun
`python scripts/install.py` so the runtime matches. OpenCode reads the folder in place: run
`opencode reload` (or restart it) after replacing it. Nothing updates itself.

## Layout

```text
.claude-plugin/       Claude Code manifest + marketplace
.codex-plugin/        Codex manifest            (skills: ./skills/)
.agents/plugins/      Codex-style marketplace   (this folder as ./)
kimi.plugin.json, .kimi-plugin/   Kimi manifest + commands (generated)
index.ts, .opencode-plugin/       OpenCode entrypoint + plugin (skills, commands, MCP, PATH)
skills/
  browser-use/            drive Chrome; references/, domains/ (site playbooks + INDEX.md)
  browser-use-python/     browser_use library; references/
  browser-use-setup/      install, connect, MCP, troubleshooting; references/
runtime/
  browser-harness/        CLI, daemon, helpers, MCP server (Python package)
  browser-use/            browser_use library (Python package)
scripts/              install.py, sync.py, validate.py, index_domains.py
docs/porting.md       per-agent notes for maintainers
```

One skill tree serves every agent: the skills use plain relative paths and no host-specific
syntax, so there are no per-host copies to keep in sync.

## Maintainers

See `AGENTS.md`. Before a release: `python scripts/sync.py`, `python scripts/validate.py`,
`claude plugin validate --strict .`, bump the version in `.claude-plugin/plugin.json` and add a
`CHANGELOG.md` entry.

## License

MIT. The runtime is derived from Browser Use's MIT-licensed `browser-use` and
`browser-harness`; see `LICENSE`.
