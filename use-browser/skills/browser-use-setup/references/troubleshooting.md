# Troubleshooting

## Doctor

`browser-harness --doctor` is read-only and exits 0 when Chrome and the daemon are healthy.

| Row | FAIL means | Fix |
|---|---|---|
| `chrome running` | No Chromium-family browser found | Ask the user to open Chrome, or start one with `--remote-debugging-port` and set `BU_CDP_URL` |
| `daemon alive` | Remote debugging not allowed, Chrome closed, or the CDP endpoint unreachable | Tick the box in `chrome://inspect/#remote-debugging`, answer the Allow prompt, check `BU_CDP_URL` |
| `active browser connections` | No daemon holds a live page | Run any `browser-harness` command; it attaches |

`version` should end in `+local` (the plugin build) with install mode `package`. Anything
else means a PyPI build shadows it: rerun `python <plugin-root>/scripts/install.py`.

For orchestrators: `BU_NAME=<daemon> browser-harness doctor --json --require-existing-daemon`
prints a versioned JSON report and exits nonzero unless that exact daemon has a live browser.
It never starts or discovers another browser. Setting `BH_REQUIRE_EXISTING_DAEMON=1` makes
every CLI call behave the same way: reuse the provisioned daemon or fail.

## Daemon problems

- The daemon reattaches on its own. Timeouts, closed tabs or a new task do not justify a new
  daemon.
- Truly dead or running old code after an update: `browser-harness --reload` stops it; the
  next call starts a fresh one.
- Several daemons exist only when someone set different `BU_NAME` values. Each holds its own
  CDP connection and may trigger another Allow prompt; go back to the default daemon.

## The Allow prompt

Chrome 144+ asks once per new CDP connection. The browser command waits for it.

- When your shell tool can yield a running process, give the first browser command a short
  3-5 s initial wait, not 30 s. If it yields with the Allow hint, leave it running.
- macOS: call `browser-harness mac-approve` (with the waiting command's `BU_NAME`, if any) in a
  separate call. It clicks Allow without bringing Chrome forward and answers `ready`, also
  when the daemon is already connected. On `accessibility-required`, ask the user to grant
  Accessibility to the app that launched the CLI, then call it once more. It is only for
  local Chrome, never for `BU_CDP_URL`/`BU_CDP_WS`.
- Linux and Windows: ask the user to click Allow. Their click completes the same handshake.
- Never rerun the original command; resume or poll it. Builds without a prompt just connect.

## Linux: Snap Chromium

Snap confinement usually stops Chromium from exposing a DevTools port the daemon can reach:
doctor shows Chrome running but the daemon never attaches, and on Linux it prints a
`[snap-detect]` warning. `browser-harness doctor --fix-snap` prints the fix:

```bash
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install ./google-chrome-stable_current_amd64.deb
export BH_CHROME_PATH=/usr/bin/google-chrome-stable   # CHROME_PATH also works
```

Other architectures: download the matching package from Google's Chrome for Linux page.

## Windows

- PowerShell has no heredoc: pipe a here-string (`@' ... '@ | browser-harness`). Git Bash and
  WSL accept the `<<'PY'` form.
- Output is forced to UTF-8, so page titles with emoji print safely.
- Scrolling a hidden tab can time out; the browser-use skill's interactions reference
  (Scrolling) has the focus-emulation fix.

## The wrong skill answers

An older user-installed `browser-use` or `browser-harness` skill (from the upstream PyPI
tools) can shadow this plugin's skills. Remove that stale user skill folder, for example
`~/.claude/skills/browser-use` or `~/.codex/skills/browser-harness`. Never edit plugin or
vendor caches.

## Environment variables

| Variable | Effect |
|---|---|
| `BU_NAME` | Named daemon (default `default`). Use only for simultaneous isolated control |
| `BU_CDP_URL` / `BU_CDP_WS` | Attach to an existing CDP endpoint (HTTP / WebSocket) instead of local Chrome |
| `BH_REQUIRE_EXISTING_DAEMON=1` | Reuse the provisioned daemon or fail; never auto-start |
| `BH_CHROME_PATH` / `CHROME_PATH` | Browser binary to launch and probe |
| `BH_TAB_MARKER=0` | Leave page titles unchanged (no horse marker); set before the daemon starts |
| `BH_DOMAIN_SKILLS=1` | `goto_url()` lists learned playbooks from the workspace |
| `BH_RECORD=1` / `0` | Force recording on or off for one process |
| `BH_RECORD_IDLE` | Seconds of inactivity that split auto-recordings (default 180) |
| `BH_DEBUG_CLICKS=1` | Click debugging (also `browser-harness --debug-clicks`) |
| `BH_HOME` / `BROWSER_HARNESS_HOME` | State root (default `${XDG_CONFIG_HOME:-~/.config}/browser-harness`) |
| `BH_AGENT_WORKSPACE` | Workspace for `agent_helpers.py` and `domain-skills/` (default `<state>/agent-workspace`) |
| `BH_CONFIG_DIR`, `BH_RUNTIME_DIR`, `BH_TMP_DIR` | Override the config, socket and temp folders |

The harness also reads `KEY=value` lines from `<workspace>/.env` without overriding variables
already set.
