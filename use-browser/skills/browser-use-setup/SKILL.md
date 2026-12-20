---
name: browser-use-setup
description: >-
  Install and connect the use-browser plugin: the local browser-harness CLI and MCP server, Chrome
  remote debugging, the Allow prompt, recording consent, MCP client config, the browser_use Python
  library, placing the plugin in a project's .agents/plugins, and registering it with OpenCode.
  Use when browser-harness is
  missing, will not connect, doctor fails, or the user says "set up browser-use".
---

# browser-use-setup: install once, connect, verify

The plugin carries its own runtime in `runtime/`, two folders above this skill's folder (the
plugin root). Install from there, not from PyPI: the PyPI packages are the upstream builds
with cloud features and telemetry; the plugin builds report a `+local` version.

## 1. Install the CLI and MCP server

```bash
python <plugin-root>/scripts/install.py
```

This runs `uv tool install` on `runtime/browser-harness` and prints the version. It needs
[uv](https://docs.astral.sh/uv/); if uv is missing, ask the user before installing it. If
`browser-harness` is then not on PATH, run `uv tool update-shell` and start a new shell.
`python <plugin-root>/scripts/install.py --check` reports the state without changing it.

Done when `browser-harness --version` ends in `+local`. Rerun the installer after every
plugin update; there is no self-update command.

## 2. Connect a browser

```bash
browser-harness <<'PY'
print(page_info())
PY
```

If it prints page info, go to step 3. Otherwise pick a connection mode:

- **The user's everyday Chrome** (logins, extensions, open tabs). In Chrome open
  `chrome://inspect/#remote-debugging` and tick "Allow remote debugging for this browser
  instance". The harness opens that page itself when debugging is off, and launches Chrome
  when it is not running. Chrome 144+ then shows an "Allow" prompt on the first attach: leave
  the waiting command running. On macOS run `browser-harness mac-approve` in a second call
  (same `BU_NAME` if one is set); if it answers `accessibility-required`, ask the user once to
  grant the launching app (Terminal, iTerm, Codex, the IDE) Accessibility access in System
  Settings, then run it again. On Linux and Windows ask the user to click Allow. The original
  command resumes by itself; never start it again.
- **An isolated profile, no prompts** (unattended runs). Launch Chrome with
  `--remote-debugging-port=9222 --user-data-dir=<a non-default folder>`, then run with
  `BU_CDP_URL=http://127.0.0.1:9222`. Any other CDP endpoint works the same way, or pass a
  WebSocket URL in `BU_CDP_WS`.

Still failing: `browser-harness --doctor`, then `references/troubleshooting.md`.

## 3. Recording consent

Run `browser-harness recordings`. If it reports `(default)`, ask once:

> Enable local browser recordings? This saves screenshots and action traces on this machine,
> which may include sensitive page content, so you can later ask "show me what you did" or
> request a video. Videos are never generated automatically. [y/N]

Default to no. Run `browser-harness recordings enable` only after a yes, otherwise
`browser-harness recordings disable`. Keep an existing `(config)` or `(BH_RECORD)` setting.

## Optional

- **MCP-only clients** (Cursor, Claude Desktop, Windsurf, any client without a shell): register
  `browser-harness-mcp`; configs in `references/mcp.md`. Agents that can run shell commands
  should use the CLI with the browser-use skill instead.
- **Python library** for writing browser agents: `python <plugin-root>/scripts/install.py
  --no-cli --library <path-to-project-python-or-venv>`, then follow the browser-use-python
  skill.
- **A project's `.agents/plugins/`**: `python <plugin-root>/scripts/install.py --no-cli --project
  <project-dir>` copies the plugin to `<project>/.agents/plugins/use-browser` and registers it
  in `<project>/.agents/plugins/marketplace.json`, which Codex reads as the repo marketplace.
  Add `--opencode` to also register it in the project's `opencode.json(c)`. For agents that
  only read skills, add `--skills-dir <project>/.agents/skills`.
- **OpenCode** (2.x): `python <plugin-root>/scripts/install.py --no-cli --opencode` registers
  the plugin in the global OpenCode config; `opencode reload` loads it. Plugin options and the
  opt-in MCP server: the plugin README.

Environment variables, doctor output and platform fixes: `references/troubleshooting.md`.
