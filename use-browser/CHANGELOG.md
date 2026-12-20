# Changelog

## 1.1.0 (2026-10-18)

Native OpenCode 2.x plugin.

**Impact**
- New `index.ts` + `.opencode-plugin/plugin.ts`: OpenCode loads this folder as a plugin. It
  registers the three skills in place (no copies, `<plugin-root>` paths resolve), adds
  `/browser-use`, `/browser-use-python` and `/browser-use-setup` commands, optionally
  registers `browser-harness-mcp` (`"mcp": true`), and keeps uv's tool bin dir on the shell
  PATH so a runtime installed mid-session works without restarting OpenCode.
- `scripts/install.py --opencode` registers the plugin in the global OpenCode config, or with
  `--project DIR` in that project's `opencode.json(c)` (relative to `.agents/plugins/use-browser`).
  It is idempotent, keeps an existing entry's options, and will not rewrite a file with comments.
- `scripts/validate.py` checks the OpenCode entrypoint and scans `.ts` files.

**Compatibility** OpenCode 2.0.32 (Bun 1.4.2), tested on Windows; V1 plugins
(`@opencode-ai/plugin`) are not supported. No new dependencies.

**Update** Replace the folder, then `opencode reload`. OpenCode users who copied the skills
with `--skills-dir` can delete those copies; the plugin supplies them.

## 1.0.0 (2026-10-18)

First release: `browser-harness`, `browser-use` and the Browser Use docs merged into one
local-only plugin, `use-browser`.

**Impact**
- Three skills replace six overlapping sources: `browser-use` (was the harness skill, the
  identical rebranded `browser-use` CLI skill and its packaged copy, plus 17 interaction
  notes), `browser-use-python` (was the `open-source` skill, `docs/`, `AGENTS.md` and the
  examples), `browser-use-setup` (was two install guides, the MCP docs and the snap guide).
- 143 site playbooks bundled with a generated host index; eight one-line redirect files became
  index aliases.
- One browser CLI (`browser-harness`) and one MCP server (`browser-harness-mcp`, now with
  `browser_exec` and inline screenshots). Removed duplicates: the `browser-use` CLI wrapper,
  `browser-use --cli-mcp`, `browser-use --mcp`, `browser-use skill install`,
  `browser-harness skill`, `browser-use init`.
- No network calls home: removed PyPI update checks (harness and library), the `--update`
  command, and logo images loaded from vendor servers. Telemetry and cloud features were
  already stripped from both packages.

**Corrections against the code** (the old docs were wrong): `run()` defaults to
`max_steps=500`; `max_actions_per_step=5`, `max_failures=5`, `use_vision=True`,
`step_timeout=180`, `wait_between_actions=0.1`; `use_judge` is on by default;
`cross_origin_iframes=True`; `is_local=False`; `TIMEOUT_TabClosedEvent` is 3 s and
`TIMEOUT_AgentEventBusStop` does not exist; `ChatAWSBedrock` takes `aws_region`;
`ChatOCIRaw` takes `model_id`; Ollama context goes in `ollama_options`; Vercel reads
`AI_GATEWAY_API_KEY`; Actor screenshots default to PNG, `page.mouse` must be awaited, and
`Element` has no `type()`/`get_text()`.

**Compatibility** Python 3.11+, uv, Chrome/Chromium. Tested hosts: Claude Code 2.1.218,
Codex CLI 0.163.

**Update** First release: install as described in README.

**Migration** Uninstall upstream `browser-harness` / `browser-use` tools and user-level
`browser-use` or `browser-harness` skills so they cannot shadow this plugin, then run
`python scripts/install.py`.

**Delivery** Local folder; add it as a marketplace or place it in a project's
`.agents/plugins/`.
