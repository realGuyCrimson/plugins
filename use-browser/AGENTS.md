# Maintaining the use-browser plugin

A distributable, local-only plugin: three portable skills plus two vendored Python packages.
Everything here ships to users' agents.

## Sources of truth

| Edit | Never edit by hand |
|---|---|
| `skills/*/SKILL.md`, `skills/*/references/*`, `skills/browser-use/domains/<site>/*` | `skills/browser-use/domains/INDEX.md` |
| `.claude-plugin/plugin.json` (name, version, description) | `kimi.plugin.json`, `.kimi-plugin/**`, version fields in `.codex-plugin/plugin.json` |
| `runtime/*` | |
| `index.ts` (OpenCode entry, one re-export), `.opencode-plugin/plugin.ts` | |

After any edit run `python scripts/sync.py` then `python scripts/validate.py`.

## Skill rules

- Frontmatter is exactly `name` + `description`; the name equals the folder. Put the trigger
  words first: some hosts trim long descriptions.
- Portable text only: paths relative to the skill folder, "the plugin root" for `../..`, no
  `${CLAUDE_SKILL_DIR}`, no `/plugin:skill` routes. One tree then serves every host.
- Every default, signature and env var in a reference must match `runtime/`. Read the code,
  not old docs; the upstream docs disagreed with the code in several places (see CHANGELOG).
- Keep SKILL.md bodies short and push detail into `references/`. Do not repeat a rule in two
  files; point to the one that owns it.

## OpenCode plugin

`.opencode-plugin/plugin.ts` is a V2 plugin (`id` = the plugin name) that reads `skills/` at
setup, so new or renamed skills need no change there. It has no runtime dependencies: only
`import type` from `@opencode/plugin` and `node:` built-ins, erasable TypeScript (Bun runs it
directly). Constraints and the verification recipe: `docs/porting.md`. To type-check, install
`@opencode/plugin` (matching the OpenCode version), `typescript` and `@types/node` in a
scratch folder and run `tsc --noEmit` with `moduleResolution: "Bundler"` over both files.

## Runtime

`runtime/browser-harness` (spaces, terse, `src/` layout) and `runtime/browser-use` (tabs,
single quotes, line length 130, `ruff check` + `ruff format`). Versions carry `+local`. Both
are MIT forks of Browser Use's projects with these deliberate differences:

- **Removed everywhere:** cloud browsers and auth, hosted models, the cloud Skills API,
  telemetry (PostHog), PyPI self-update and version nags, vendor-hosted images.
- **browser-harness:** no `--update`, update banner or `skill` command (the plugin delivers the
  skill and updates). The MCP server adds `browser_exec` (persistent Python namespace) and
  inline screenshots, which replaced browser-use's separate `--cli-mcp` server.
- **browser-use:** no CLI (it was a rebrand of browser-harness), no `init` templates, no skill
  installer, no `--mcp` server (browser control over MCP is browser-harness-mcp only). The
  library, beta Agent, integrations and `MCPClient` are intact. Dependencies dropped:
  `browser-harness`, `click`, `InquirerPy`, `rich`.

Architecture in one breath. **browser-harness:** `run.py` is the CLI that execs piped Python
with `helpers.py` pre-imported; `daemon.py` holds the CDP connection to Chrome between calls;
`admin.py` handles daemon lifecycle and doctor; `_ipc.py` the local sockets; `recorder.py` and
`video*.py` recordings and videos; `src/mcp_server.py` the MCP server. **browser_use:**
`Agent` (`agent/service.py`) runs the LLM loop; `BrowserSession` (`browser/session.py`)
owns CDP via `cdp-use` and coordinates watchdogs over a `bubus` event bus; `Tools`
(`tools/service.py`) maps model actions to browser events; `dom/` serializes the page;
`llm/` wraps providers; `beta/` drives the Rust terminal runtime.

Tests are not shipped. To verify a runtime change, install both packages into a scratch venv
(`uv pip install "runtime/browser-harness[mcp]" runtime/browser-use pytest pytest-asyncio
pytest-httpserver pytest-timeout`) and run the upstream unit suites against it; failures in
tests of the removed features above are expected.

## Site playbooks

`skills/browser-use/domains/<site>/` holds field-tested notes per site. Keep them agent-written
and dated, small and focused: routes, stable selectors, internal APIs, traps, stop points. No
secrets, cookies or personal data. A host whose first label differs from the folder goes in
`ALIASES` in `scripts/index_domains.py`, not in a redirect file.

## Release

1. `python scripts/sync.py` and `python scripts/validate.py` pass.
2. `claude plugin validate --strict .` passes with no warnings.
3. Smoke: `python scripts/install.py`, then `browser-harness --version` ends in `+local` and a
   `print(page_info())` run attaches to Chrome.
4. Bump the version in `.claude-plugin/plugin.json`, run `sync.py`, and add a `CHANGELOG.md`
   entry. Installs pinned to a version do not update without a bump.
