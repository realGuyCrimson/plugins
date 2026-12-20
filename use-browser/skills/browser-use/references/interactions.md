# Browser mechanics

Recipes for the mechanics that trip agents up. All code runs inside `browser-harness`.

## Dialogs (alert, confirm, prompt, beforeunload)

A dialog freezes the page's JS thread. `page_info()` returns `{"dialog": {...}}` while one is
open; handle it first.

Reactive (preferred: works while JS is frozen, injects nothing, covers `beforeunload`):

```python
cdp("Page.handleJavaScriptDialog", accept=True)    # OK / Leave
cdp("Page.handleJavaScriptDialog", accept=False)   # Cancel / Stay
for e in drain_events():                            # what it said
    if e["method"] == "Page.javascriptDialogOpening":
        print(e["params"]["type"], e["params"]["message"])
```

Proactive stub, when many dialogs are expected (lost on navigation, `confirm()` always true,
detectable by anti-bot, no `beforeunload`):

```python
js("""window.__dialogs__=[];
window.alert=m=>window.__dialogs__.push(String(m));
window.confirm=m=>{window.__dialogs__.push(String(m));return true;};
window.prompt=(m,d)=>{window.__dialogs__.push(String(m));return d||'';};""")
```

Leaving a page with unsaved state: navigate, then try `Page.handleJavaScriptDialog(accept=True)`
in a `try` block; or clear `window.onbeforeunload=null` first (detectable).

## Screenshots

- `capture_screenshot()` writes a PNG of the viewport in device pixels. On a 2x display a
  1148x572 CSS viewport gives a 2296x1144 image. `click_at_xy` takes CSS pixels: divide
  image coordinates by `js("window.devicePixelRatio")`.
- Many models reject images over ~2000 px a side. Pass `max_dim=1800`; it only downscales
  when needed, so it is safe on every call.
- `full=True` captures below the fold; it is larger and slower. Use only when needed.

## Scrolling

- Find which element consumes the wheel before scrolling: the page, a nested container, a
  virtualized list or a dropdown menu. `scroll(x, y, dy)` scrolls whatever sits under (x, y).
- Hidden tabs on Windows can leave a wheel event unanswered. If `scroll` times out: enable
  `cdp("Emulation.setFocusEmulationEnabled", enabled=True)`, retry once, re-read the scroll
  position, and disable focus emulation in `finally`. Still stuck: report it. Do not replace
  wheel input with `Runtime.evaluate` scrolling or a cross-frame JS walker, and do not
  activate the tab unless the user asked to see it.
- Virtualized lists render only visible rows: scroll in steps and collect as you go.

## Tabs

```python
tabs = list_tabs(include_chrome=False)   # real pages only
tid = new_tab("https://example.com")     # created and attached in the background
switch_tab(tid)                          # attach, visible tab unchanged
print(current_tab(), page_info())
```

- CDP target order is not the tab-strip order the user sees. For "the second tab" use the
  platform: AppleScript on macOS (`tell application "Google Chrome" to ... every tab of front
  window`), `xdotool`/`wmctrl` on Linux.
- `chrome://omnibox-popup.top-chrome/` can appear as a fake 1 px page target; ignore it. A page
  with `w=0 h=0` means you are attached to the wrong target.
- On a fresh Chrome the only targets may be internal; the daemon creates `about:blank` when
  no real page exists. `ensure_real_tab()` moves you to a real one.
- Bring Chrome to the front only on explicit request (macOS: `osascript -e 'tell
  application "Google Chrome" to activate'`).

## Iframes and shadow DOM

- Same-origin iframe: reach in with `js("document.querySelector('iframe').contentDocument...")`.
- Cross-origin iframe: `tid = iframe_target("part-of-frame-url")`, then `js(expr, target_id=tid)`.
- Coordinates inside a frame are frame-local. Add the iframe element's own box offset in the
  page before `click_at_xy`. Coordinate clicks then reach any frame depth.
- Shadow DOM: the accessibility tree already pierces shadow roots, so AX node, box model,
  coordinate click is usually simpler than walking `element.shadowRoot` recursively in JS.

## Forms and dropdowns

- Native `<select>`: set `el.value = ...` in `js()` and dispatch
  `new Event('change', {bubbles: true})`, or click it and use the keyboard.
- Custom overlay, searchable combobox, virtualized menu: click to open, then re-measure,
  because option geometry often appears late; type to filter where supported; scroll the menu
  container for virtualized options. Re-read element boxes after any modal or menu opens.
- Framework inputs (React, Polaris and similar) may ignore programmatic `value` writes. Focus
  the field and use `type_text` or `cdp("Input.insertText", text=...)`, then verify.

## Uploads and drag and drop

- `upload_file(selector, path)` sets files on an `<input type=file>` through
  `DOM.setFileInputFiles`; `path` must be absolute (a list uploads several files). Drop zones
  usually hide such an input: find it and use it rather than simulating a file drag.
- Pointer drags (sliders, sortable lists, canvas): `cdp("Input.dispatchMouseEvent", ...)` with
  `mousePressed` at the start, several `mouseMoved` steps, then `mouseReleased`.

## Downloads

- A direct file URL needs no browser download: `http_get(url)` (text), or `urllib` for
  binary data. Add the browser's cookies when the file is behind a login (see Cookies).
- Browser-triggered downloads: set a folder first with
  `cdp("Browser.setDownloadBehavior", behavior="allow", downloadPath="/abs/dir", eventsEnabled=True)`,
  trigger the download, then confirm the file exists and has stopped growing. The file on
  disk is the proof; a clicked button is not.

## Cookies and storage

- Browser cookie jar, including HttpOnly: `cdp("Network.getCookies", urls=["https://site"])`.
  Set with `cdp("Network.setCookie", name=..., value=..., domain=..., path="/")`; delete with
  `Network.deleteCookies`. `document.cookie` in `js()` shows only non-HttpOnly cookies of
  the current page.
- `localStorage` and `sessionStorage` are page state: read them with `js()`.
- Reusing a logged-in session for plain HTTP: copy the relevant cookies into a `Cookie`
  header for `http_get`.

## Network activity

When a submit or SPA action changes nothing visible, confirm it through the network:
`cdp("Network.enable")`, perform the action, then filter `drain_events()` for
`Network.responseReceived` / `Network.loadingFinished` on the expected URL.
`wait_for_network_idle()` waits for quiet. Many sites expose JSON endpoints this way that are
faster to call directly.

## PDF

- Save the current page: `data = cdp("Page.printToPDF", printBackground=True)["data"]`, then
  write `base64.b64decode(data)` to a file.
- Sites that only offer a visible Print button open the print flow; prefer `printToPDF` on
  the content page, or the site's own export link.

## Viewport and touch

- Changing the viewport reflows the page: re-measure before coordinate clicks.
- Touch emulation: `cdp("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)`;
  disable with `enabled=False` and no `maxTouchPoints` (Chrome rejects `0`).
