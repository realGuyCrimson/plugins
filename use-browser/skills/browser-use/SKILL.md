---
name: browser-use
description: >-
  Drive the user's real Chrome over CDP with the browser-harness CLI: navigate, click, type, read,
  screenshot, download and upload, logged in as the user. Use for any web task that needs
  interaction, a logged-in session, JS rendering or a bot-protected page, and for site-specific
  playbooks (domains/INDEX.md). Not for plain public fetches (use curl) or for writing Python
  agents with the browser_use library (use browser-use-python).
---

# browser-use: drive a real browser

The `browser-harness` CLI runs Python against a persistent CDP connection to the user's
running Chrome. Helpers are pre-imported; you write the steps. Paths below are relative to
this skill's folder.

## Before anything

1. Fetch first. A public page, API or doc that a plain HTTP request can read needs no
   browser: use `curl` or your fetch tool, or `http_get(url)` inside the harness. Escalate to
   the browser for clicks, typing, logins, JS-rendered pages or bot walls.
2. Check the site playbooks: search `domains/INDEX.md` for the host and read every listed
   file before inventing an approach. Many sites document a JSON API that beats the DOM.
3. `browser-harness --version` must print a version. If the command is missing or the browser
   will not connect, run the **browser-use-setup** skill first and come back.

## Run code

```bash
browser-harness <<'PY'
new_tab("https://example.com")
wait_for_load()
print(page_info())
PY
```

PowerShell has no heredoc; pipe a here-string instead:

```powershell
@'
print(page_info())
'@ | browser-harness
```

The daemon starts on demand and survives between calls: the attached tab persists, Python
variables do not. If you only have MCP tools, `browser_exec(code)` is the same thing with a
persistent namespace, and `browser_screenshot()` returns the image inline.

## Helpers

| Area | Helpers |
|---|---|
| Navigate | `new_tab(url)`, `goto_url(url)`, `wait_for_load(timeout=15)`, `wait_for_network_idle()`, `wait_for_element(selector, visible=False)`, `wait(seconds)` |
| Read | `page_info()`, `js(expression, target_id=None)`, `cdp("Domain.method", **params)`, `drain_events()`, `http_get(url, headers=None)` |
| Act | `click_at_xy(x, y, button="left", clicks=1)`, `type_text(text)`, `fill_input(selector, text)`, `press_key(key, modifiers=0)`, `dispatch_key(selector, key)`, `scroll(x, y, dy=-300, dx=0)`, `upload_file(selector, path)` |
| Tabs | `list_tabs(include_chrome=True)`, `current_tab()`, `switch_tab(target)`, `close_tab(target=None)`, `ensure_real_tab()`, `iframe_target(url_substr)`, `activate_tab(target)` |
| Capture | `capture_screenshot(path=None, full=False, max_dim=None)`, `start_recording(name, title=...)`, `stop_recording()` |

`cdp()` takes CDP parameters as keywords (`cdp("Input.insertText", text="hi")`); its second
positional argument is a session id. `modifiers` is a bitfield: 1 Alt, 2 Ctrl, 4 Meta, 8 Shift.

## Page workflow

- Find elements through the accessibility tree, not screenshots:
  `cdp("Accessibility.getFullAXTree")["nodes"]` gives role, name and `backendDOMNodeId`. Filter
  in Python before printing; there are thousands of nodes.
- Box center for a click: `q = cdp("DOM.getBoxModel", backendNodeId=n)["model"]["content"]`,
  then `x, y = sum(q[0::2])/4, sum(q[1::2])/4`. Coordinates are CSS pixels in the viewport;
  negative or oversized values mean scroll first.
- Click with `click_at_xy(x, y)`, then verify with a targeted `js(...)` or `page_info()`.
  Coordinate clicks pass through iframes, shadow DOM and cross-origin frames at the
  compositor level, so they are the default.
- Use `js(...)` for extraction or when the AX tree lacks the element (canvas, exotic
  widgets). Screenshot when layout or imagery matters.
- After navigation call `wait_for_load()`. If the tab is stale or internal, `ensure_real_tab()`.
- `page_info()` returns `{"dialog": ...}` while an alert, confirm or beforeunload is open:
  handle it before anything else (`references/interactions.md`).
- Long text: avoid per-character typing; use `cdp("Input.insertText", text=...)` or a page
  API, then verify the field holds the exact value.
- Login walls: stop and ask. Use SSO that Chrome is already signed in to; still stop for
  passwords, MFA, consent or an ambiguous account choice. Stop before any purchase or
  submission the user has not explicitly authorized.

## Tabs and the daemon

- First navigation of a task is `new_tab(url)`; after that reuse the tab with `goto_url`. Do
  not call `new_tab()` in every script.
- Keep one working tab per task or site. Check `current_tab()` and `list_tabs()` and
  `switch_tab()` to an existing match. Never close tabs you did not open. At the end, close
  your tabs unless the user needs them or closing would lose state.
- `new_tab()` and `switch_tab()` work in the background without changing the visible tab.
  Call `activate_tab()` only when the user asks to see a tab. A timeout or a page that stalls
  while hidden is not permission to foreground Chrome: temporarily enable
  `cdp("Emulation.setFocusEmulationEnabled", enabled=True)`, verify, and disable it in a
  `finally` block. If background control still fails, report the limitation.
- One daemon is one connection to the whole browser, not to one site, task or agent. Reuse
  the default daemon for all sequential work; do not invent `BU_NAME` values per job, since
  every new daemon can trigger another Chrome Allow prompt. Several agents may share it if
  their browser calls are serialized. A named daemon is a last resort for simultaneous,
  isolated control.
- A stale daemon recovers on its own. Timeouts, truncated output, a closed tab or a new task
  are not reasons to replace it; run `browser-harness --doctor` and use `--reload` only if it
  is actually dead.
- To drive a browser already exposing CDP, set `BU_CDP_URL=http://127.0.0.1:9222` (HTTP
  endpoint) or `BU_CDP_WS=ws://...` before the daemon starts; combine with `BU_NAME` to keep
  one daemon per endpoint.
- First connection to local Chrome may show an "Allow remote debugging?" prompt. Leave the
  waiting command running. On macOS call `browser-harness mac-approve` (same `BU_NAME`) in a
  second call; elsewhere ask the user to click Allow. Never rerun the original command.
  Details: browser-use-setup skill.

## Site playbooks

`domains/INDEX.md` maps hosts to field-tested playbooks: routes, selectors, internal APIs,
anti-bot notes and stop points. Older playbooks may use pre-rename helper names: read
`goto` as `goto_url`, `click(x, y)` as `click_at_xy`, `type_` as `type_text`, `screenshot`
as `capture_screenshot`.

Learned playbooks live in the user's workspace, `$BH_AGENT_WORKSPACE/domain-skills/<site>/`
(default `~/.config/browser-harness/agent-workspace`). With `BH_DOMAIN_SKILLS=1`,
`goto_url()` lists up to 10 of them for the host in its result; read them. When you discover
something durable about a site (a stable selector, an API, a trap), write it there as
markdown: what worked, with a date. Put reusable task helpers in
`$BH_AGENT_WORKSPACE/agent_helpers.py`; the harness loads them into every run. Never edit
the installed package.

## Recordings and videos

Recording is off unless the user enabled it (`browser-harness recordings`). A request to
record, show, demo or make a video opts the current task in: call `start_recording(name,
title=...)` before the work, keep the exact returned directory, and `stop_recording()` after
verifying the result. For a request made after the fact, `browser-harness recordings
--latest` is usable only if its timestamps and pages match; otherwise say it was not
captured. Never reenact finished work. Videos: `references/video.md`.

## References

| Need | Read |
|---|---|
| Dialogs, iframes, shadow DOM, dropdowns, scrolling, uploads, downloads, cookies, PDFs, tabs order, viewport, network | `references/interactions.md` |
| Turning a recording into a reviewed video | `references/video.md` |
| Site playbooks | `domains/INDEX.md` |
| Install, connect, MCP clients, env vars, doctor output | browser-use-setup skill |
