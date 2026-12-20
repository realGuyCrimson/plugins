# Browser

`Browser` is `BrowserSession`. Pass settings as keywords, or build a reusable
`BrowserProfile(...)` and pass `browser_profile=profile`.

```python
from browser_use import Agent, Browser, ChatOpenAI

browser = Browser(headless=False, window_size={'width': 1280, 'height': 900})
agent = Agent(task='...', llm=ChatOpenAI(model='gpt-4.1-mini'), browser=browser)
```

Lifecycle: `await browser.start()`, `await browser.stop()` (graceful), `await browser.kill()`
(force). The agent starts the browser it is given and closes it afterwards unless
`keep_alive=True`.

## Parameters

Defaults are those of the shipped code.

**Connection:** `cdp_url` (attach to a running browser, e.g. `http://localhost:9222`),
`headers` (sent with remote connect requests), `is_local` (default `False`; set `True` for a
CDP browser on this machine so downloads resolve locally; implied by `executable_path`).

**Display:** `headless` (default `None`: headful when a display exists; env
`BROWSER_USE_HEADLESS`), `window_size`, `window_position` (`{'width': 0, 'height': 0}`),
`viewport`, `no_viewport`, `device_scale_factor`, `screen`, `user_agent`.

**Launch:** `executable_path`, `channel` (`'chromium'`, `'chrome'`, `'chrome-beta'`,
`'msedge'`), `args` (extra flags), `ignore_default_args` (list or `True`), `env`,
`chromium_sandbox` (`True` outside Docker), `devtools` (needs `headless=False`).

**Profile and state:** `user_data_dir` (default: a fresh temp dir; `None` also gives a temp
dir), `profile_directory` (`'Default'`), `storage_state` (file path or dict of cookies and
localStorage).

**Safety:** `allowed_domains`, `prohibited_domains`, `block_ip_addresses` (`False`; blocks
IP-literal URLs incl. localhost), `disable_security` (`False`, not recommended),
`permissions` (`['clipboardReadWrite', 'notifications']`), `proxy=ProxySettings(server=...,
bypass=..., username=..., password=...)`.

Domain patterns: `'example.com'` matches `https://example.com/*` only; `'*.example.com'`
adds subdomains; `'http*://example.com'` both schemes; `'chrome-extension://*'` extensions.
Wildcard TLDs (`example.*`) are rejected. `allowed_domains` wins over `prohibited_domains`.
Lists of 100+ entries become sets: exact hosts only, no patterns, `www.` variants checked
automatically (fast enough for 400k-domain blocklists).

**Page handling:** `cross_origin_iframes` (`True`), `max_iframes` (`100`), `max_iframe_depth`
(`5`), `minimum_wait_page_load_time` (`0.25`), `wait_for_network_idle_page_load_time`
(`0.5`), `wait_between_actions` (`0.1`), `highlight_elements` (`True`),
`paint_order_filtering` (`True`), `enable_default_extensions` (`True`: uBlock Origin, "I still
don't care about cookies", ClearURLs, downloaded on first use; env
`BROWSER_USE_DISABLE_EXTENSIONS=1`), `cookie_whitelist_domains`, `demo_mode` (`False`),
`keep_alive` (`None`).

**Downloads:** `accept_downloads` (`True`), `downloads_path` (default: a unique temp folder),
`auto_download_pdfs` (`True`).

**Recording:** `record_video_dir` (MP4; needs the `[video]` extra, otherwise silently
skipped), `record_video_size`, `record_video_framerate` (`30`), `record_har_path`,
`record_har_content` (`'embed'`), `record_har_mode` (`'full'`), `traces_dir`.

## The user's real Chrome

```python
browser = Browser.from_system_chrome()                              # first profile
browser = Browser.from_system_chrome(profile_directory='Profile 1') # specific profile
print(Browser.list_chrome_profiles())  # [{'directory': 'Default', 'name': 'Person 1'}, ...]
```

Close Chrome completely first; two processes cannot share a profile. It raises
`RuntimeError` when Chrome is missing. Manual equivalent:

| OS | `executable_path` | `user_data_dir` |
|---|---|---|
| macOS | `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` | `~/Library/Application Support/Google/Chrome` |
| Windows | `C:\Program Files\Google\Chrome\Application\chrome.exe` | `%LocalAppData%\Google\Chrome\User Data` |
| Linux | `/usr/bin/google-chrome` | `~/.config/google-chrome` |

If Google blocks the automated profile, search with DuckDuckGo instead.

## Existing or remote browsers (CDP)

```python
browser = Browser(cdp_url='http://localhost:9222')                    # Chrome started with --remote-debugging-port=9222
browser = Browser(cdp_url='http://remote:9222', proxy=ProxySettings(server='http://proxy:8080'))
```

Uploads and downloads use the browser host's filesystem: a remote browser cannot see local
files unless you stage them there.

## Authentication

| Approach | Use for |
|---|---|
| Real Chrome profile | Personal automation with existing logins |
| `storage_state` | Headless, CI, production |
| TOTP secret in `sensitive_data` | Authenticator-app 2FA |
| Custom tool (AgentMail, 1Password SDK, Gmail API) | Email or SMS codes |

Export and reuse a session:

```python
browser = Browser.from_system_chrome()
await browser.start(); await browser.export_storage_state('auth.json'); await browser.stop()

browser = Browser(storage_state='auth.json')  # loads on start, re-saves periodically and on shutdown (merged)
```

The file uses Playwright's format: `{"cookies": [...], "origins": [{"origin": ..., "localStorage": [...]}]}`.

TOTP: store the setup secret (not a 6-digit code) under a key ending in `bu_2fa_code`; the
agent generates a fresh code whenever it types that placeholder.

```python
Agent(task='Log in with x_user / x_pass; enter bu_2fa_code when asked',
      sensitive_data={'x_user': 'me', 'x_pass': '...', 'bu_2fa_code': 'JBSWY3DPEHPK3PXP'}, llm=llm)
```

Find the secret under "can't scan it?" or "manual entry" while enrolling, or in 1Password
(edit item, one-time password).

Email and SMS codes: register a tool that fetches them; see `tools.md` and the Gmail helper
in `integrations.md`.

## Custom headers on every request

`set_extra_headers` replaces (not merges) the extra headers of one target:

```python
await browser.start()
await browser.set_extra_headers({'X-Trace': 'abc'})                    # current tab
await browser.set_extra_headers({'X-Trace': 'abc'}, target_id=tab_id)  # a specific tab
```

Headers are bound to a CDP session; to cover new tabs, subclass
`browser_use.browser.watchdog_base.BaseWatchdog` with `LISTENS_TO = [TabCreatedEvent,
AgentFocusChangedEvent]`, call `set_extra_headers` in `on_TabCreatedEvent` /
`on_AgentFocusChangedEvent`, then `Watchdog(event_bus=browser.event_bus,
browser_session=browser).attach_to_session()` after `start()`.

## Direct CDP

```python
cdp = await browser.get_or_create_cdp_session()
await cdp.cdp_client.send.Runtime.evaluate(params={'expression': 'location.href', 'returnByValue': True}, session_id=cdp.session_id)
```

`cdp-use` exposes typed methods as `cdp_client.send.<Domain>.<method>(params=..., session_id=...)`;
register events with `cdp_client.register.<Domain>.<event>(callback)`.
