# MCP server

`browser-harness-mcp` (installed with the CLI) speaks MCP over stdio and drives the same
daemon and Chrome as `browser-harness`. The daemon starts on the first tool call. It is for
clients without a shell; agents with a shell should prefer the CLI, which costs no context
until used.

## Tools

| Tool | Does |
|---|---|
| `browser_exec(code)` | Run Python with every helper pre-imported; variables persist between calls; returns printed output and tracebacks. Full CLI power |
| `browser_screenshot(path, full, max_dim, inline=True)` | Save a PNG and return it inline plus `{path, width, height, size_bytes}` |
| `browser_new_tab`, `browser_goto`, `browser_page_info`, `browser_wait_for_load`, `browser_wait`, `browser_wait_for_element` | Navigation and waiting |
| `browser_click(x, y)`, `browser_type(text)`, `browser_fill(selector, text)`, `browser_press(key, modifiers)`, `browser_scroll`, `browser_upload_file` | Input |
| `browser_list_tabs`, `browser_current_tab`, `browser_switch_tab`, `browser_close_tab`, `browser_ensure_real_tab` | Tabs |
| `browser_js(expression)`, `browser_cdp(method, params)`, `browser_http_get(url)` | Escape hatches |
| `browser_start_recording`, `browser_stop_recording` | Recordings |

Results are JSON text; failures come back as MCP tool errors and the server keeps running.
The browser-use skill's workflow and rules apply unchanged.

## Client configuration

The command is `browser-harness-mcp` with no arguments. GUI apps may not inherit your shell
PATH: use the absolute path (`which browser-harness-mcp`, or `where browser-harness-mcp` on
Windows), usually under `~/.local/bin`.

Claude Code: `claude mcp add browser-harness -- browser-harness-mcp`

Codex: `codex mcp add browser-harness -- browser-harness-mcp`

OpenCode: set the plugin option `"mcp": true` (it registers the same server), or
`opencode mcp add browser-harness -- browser-harness-mcp`. Its tools are reached through
Code Mode as `tools.browser_harness.*` unless the server sets `"codemode": false`.

Cursor (`.cursor/mcp.json` or `~/.cursor/mcp.json`), Claude Desktop
(`claude_desktop_config.json`), Windsurf (`~/.codeium/windsurf/mcp_config.json`) and most
other clients:

```json
{
  "mcpServers": {
    "browser-harness": { "command": "browser-harness-mcp" }
  }
}
```

Debug with the MCP Inspector: `npx @modelcontextprotocol/inspector browser-harness-mcp`.

## Security

The server controls the user's real browser and its logged-in sessions. Connect only trusted
clients, and keep the same stop rules: no purchases, submissions or account changes the user
did not authorize.
