# MEL Project — Exploring FileMaker UI in Web Viewers

> **This is an exploration, not a rule.** MEL does not have to use web viewers. This guide supports testing the idea of web-viewer UI next to our native layouts, and nothing here changes how existing MEL screens are built. Use it when a task is specifically about a web viewer. Compiled December 2026 from Claris documentation, Claris release notes, and established FileMaker developers (Soliant, Beezwax, SeedCode, DB Services, Proof/ProofKit, 360Works, FileMaker Magazine). Version-specific claims are tagged. Anything marked **[verify]** is a community report or my inference; test it on our clients before relying on it.

---

## 1. Your role and how to work

You are helping build and maintain MEL, a Claris FileMaker solution. MEL's screens are native layouts today. We are exploring and testing whether some UI could instead be rendered as HTML/CSS/JS inside **web viewer** objects, with FileMaker acting as the data store, security layer, and script engine. Treat web viewers as an experiment to evaluate, and say so when native layouts would be the better choice.

When you work on this project:

- Treat FileMaker as the **source of truth and the security boundary**. The web viewer is a view layer. It never holds data that FileMaker has not handed it, and every write goes back through a FileMaker script that validates it.
- Give FileMaker script steps in the standard notation (`Set Variable [ $x ; Value: ... ]`), and give complete HTML/JS files rather than fragments when you change the web code.
- Before you suggest a feature, check that it works on every platform listed in section 2. If it doesn't, say so.
- If something depends on a FileMaker version, name the version.
- Keep responses practical. When you aren't sure how FileMaker behaves, say that, and suggest a quick test.

## 2. Project specifics (fill in / keep current)

- FileMaker Pro version on clients: FileMaker Pro, native app, **Mac only**. Dev client is FileMaker Pro Beta Agentic 26.1.2. The users' exact versions are not recorded yet (**[verify]**, check what the users run).
- FileMaker Server version: 26.1.1.62
- FileMaker Go in use? Not yet, planned soon. Treat Go (WebKit on iOS/iPadOS) as a target to design for.
- WebDirect in use? No
- Offline / local files needed? TBD, exploring
- Front-end stack: TBD, exploring
- Where web code lives: TBD, exploring
- Main web viewer object name(s): TBD, exploring
- Router script name: TBD, exploring

Because clients are Mac only, the rendering engine is WebKit today (Windows/WebView2 notes below apply only if that changes). Go adds iOS WebKit. If any item above is TBD, ask before making assumptions that depend on it.

---

## 3. Platform facts you must design around

### Rendering engines
- **macOS FileMaker Pro:** WebKit (the Safari engine).
- **Windows FileMaker Pro 19.3 and later:** Microsoft Edge WebView2 (Chromium). Before 19.3 it was Internet Explorer. The switch caused breaking changes (section 9).
- **FileMaker Go (iOS/iPadOS):** WebKit.
- **WebDirect:** the user's own browser, with the web viewer rendered inside an **iframe**, so iframe restrictions apply.
- Write standards-based JS and CSS that runs on both WebKit and Chromium. Test on **both** Mac and Windows clients; behavior differs.

### The JavaScript bridge (FileMaker 19+)
**JS to FileMaker:**
```js
FileMaker.PerformScript(scriptName, parameter);                 // same as option "0"
FileMaker.PerformScriptWithOption(scriptName, parameter, option);
```
- Script names aren't case-sensitive. The parameter is a **string** that the script reads with `Get ( ScriptParameter )`. Send JSON with `JSON.stringify()`.
- The call is **asynchronous and fire-and-forget**. It doesn't wait for the script to finish, and the script **can't return a value** to the JS caller. To get a response back, the FileMaker script has to call into the page with Perform JavaScript in Web Viewer.
- The script runs in the **context that is current when it starts**, not when JS made the call. If the user or another script changes the layout or record in between, the script runs in the new context. **Always pass the target record's primary key (and the layout or table if relevant) in the payload. Never rely on "current record."**
- The web viewer must have **"Allow JavaScript to perform FileMaker scripts"** turned on. Without it, the calls silently do nothing. Turn on "Allow interaction with web viewer content" too.
- Only call `FileMaker.*` after the page has loaded and the `FileMaker` object has been injected (see the ready handshake in section 6).

**Option values for `PerformScriptWithOption`** (the same values work in fmp URLs):
| Value | Name | Effect |
|---|---|---|
| `0` | Continue | Default. The call is queued and runs after the current script finishes. |
| `1` | Halt | Halts the running script and cancels all pending scripts, then runs. |
| `2` | Exit | Exits the current script (control returns up the call stack), then runs. |
| `3` | Resume | Resumes a paused script, then runs after it completes. |
| `4` | Pause | A paused script stays paused; the new script runs only after it resumes and finishes. |
| `5` | Suspend and Resume | Interrupts the running script, runs the new one, then resumes the original. |

Options 0–4 are **queued** and may not start right away. Option 5 can resume the original script in a **changed context** (a different layout, record, or globals), which gives unexpected results, so use it sparingly. Default to `"0"`.

**FileMaker to JS:** the `Perform JavaScript in Web Viewer` script step.
- Targets a **named** web viewer object. If no name is given, it uses the active web viewer. **Always name it.**
- The function name is **case-sensitive**. Parameters are **text only**, so pass JSON strings and `JSON.parse()` them in JS.
- While the JS runs, the user **can't cancel or do anything else**. Keep these functions fast. For long JS work, show a progress indicator.
- The step **doesn't change focus**. Use `Go to Object` if the web viewer needs focus.
- **The web viewer must be visible on the current layout** for the step to work. Not on a hidden tab or slide panel, and not hidden by a hide condition. **[verify]** whether positioning off-screen still works on our clients before using a "hidden worker" viewer.
- **Not server-side.** It doesn't run in Perform Script on Server, server schedules, the Data API, XML, or PHP. Any script that calls it must be client-side.
- There's no native return value. If you need a request/response pattern, use a library (section 8) or the requestId pattern (section 6).

### Web viewer object settings that matter
- **Name** it in the Inspector's Position tab (required for Set Web Viewer and Perform JavaScript).
- **Allow interaction with web viewer content:** on.
- **Allow JavaScript to perform FileMaker scripts:** on (this is a security setting, see section 10).
- **Automatically encode URL:** see section 5. FileMaker's encoding rules can mangle data URLs.
- **Display content in Find mode:** off unless needed. If it's on and the URL is based on a field, the viewer recalculates and reloads each time the user enters a value in that field and leaves it in Find mode.
- Turn off the progress bar and status messages for app-style UI. Anchor all four sides for a full-window UI.
- `Set Web Viewer` actions are Reset, Reload, Go Forward, Go Back, and Go to URL. It works only on named objects. WebDirect doesn't support Go Forward or Go Back. Set Web Viewer **can't** change the interaction, progress bar, Find-mode, or encoding settings; those are Layout-mode only.
- Popovers render correctly over web viewers (fixed in FileMaker 14), so native popovers and card windows can sit on top of a web-viewer UI.

---

## 4. Getting the web code into the viewer (deployment options)

| Method | How | Pros | Cons |
|---|---|---|---|
| **Data URL (embedded)** | URL calc = `"data:text/html," & <html source>` | Works offline, no server, simplest, required for WebDirect bridge | Code doesn't survive data migrations; encoding gotchas (section 5); possible size limits **[verify]**; web devs need access to the FM file |
| **Exported file** | Export HTML from a field to `Get ( TemporaryPath )`, then point the viewer at the `file://` path | Real document URL, avoids data-URL encoding and size issues, works offline | Extra export step per session; on Windows, `file://` origins trigger fmp-URL permission prompts (section 9); **not usable in WebDirect** |
| **Hosted** | Viewer points at `https://yourserver/app?...` | Update code without touching the FM file; survives migrations; server-side libraries work | Needs a web server and a live connection; code can drift from the FM schema; **in WebDirect the `FileMaker` object isn't injected into a hosted page**, so there's no bridge there |
| **Downloaded (hybrid)** | Embedded copy plus a hosted copy; the file checks for and downloads updates | Self-updating and works offline after download | Most complex to build and maintain |

Rules for MEL:
- **If WebDirect matters, the bridge only works when the HTML is a data URL starting exactly with `data:text/html,`.** Claris documents this, and SeedCode confirmed that hosted pages don't get `FileMaker.PerformScript` in WebDirect. In WebDirect, the page must also share the WebDirect page's origin (scheme, host, port) for scripts and JS to call each other.
- **Store web code in fields, not in script steps.** Soliant's best practice is one field per file a library needs (HTML, CSS, each JS lib), assembled by a calc. Storing code in scripts runs into character limits and can't be automated.
- Before FileMaker 2025, `Insert Text` was capped at **30,000 characters**, so developers chunked large source. **FileMaker 2025 (22.0.1) raised it to 250 million characters.**
- **FileMaker 2026 (26.0.1)** adds the **persistent data store**, named values saved in the file's **schema** (not record data) and set with `Configure Persistent Data`. Read them with `GetPersistentData ( name ; instanceID )` and list them with `ListPersistentDataIDs ( name )`. Claris lists "JavaScript libraries for web viewers" as an intended use. Values are cached on the client after the first read and are slower than variables, so use them for values that rarely change. They **appear in Save a Copy as XML, so never store secrets there.** This solves the "code doesn't survive data migration" problem.
- For a framework build (Vue/React/Svelte), bundle into **one self-contained HTML file** (for Vite, `vite-plugin-singlefile`; ProofKit uses this approach) so it can live in one field.

---

## 5. Data-URL encoding gotchas

FileMaker URL-encodes the web address by default. Its rules:
- **Always encoded:** `\` and `%`, and any character not on the never-encoded list.
- `&` is encoded **only when followed by a space**.
- `#` is encoded **only when followed by a digit**.
- **Never encoded:** `A–Z a–z 0–9 - _ . ~ ! * ' ( ) ; : @ = + $ , / ? [ ]`
- Multi-byte Unicode characters are encoded byte by byte.

Implications:
- In a non-base64 data URL, an unencoded `#` can be treated as the start of a URL fragment, which truncates everything after it. FileMaker only encodes `#` when a digit follows it, so CSS like `#fff`, `#header`, or `color:#abc` and JS like `#privateField` or `querySelector('#id')` pass through raw. **[verify]** on Windows/WebView2, where this is the most common cause of a viewer rendering half a page. Safe options:
  - Turn **off** "Automatically encode URL" and encode the two risky characters yourself, `%` first: `"data:text/html," & Substitute ( html ; [ "%" ; "%25" ] ; [ "#" ; "%23" ] )`. Don't do this with auto-encode **on**: FileMaker always encodes `%`, so your `%23` would become `%2523` and show up in the page as the literal text `%23`. Or
  - Base64-encode: `"data:text/html;base64," & Base64EncodeRFC ( 4648 ; html )` (avoids every character problem; WebDirect requires the plain `data:text/html,` prefix for the bridge, so **[verify]** base64 in WebDirect before using it there), or
  - Avoid `#` in source: use `rgb()` colors and class/attribute selectors.
- Never concatenate raw field data into the HTML. Pass data **after load** with Perform JavaScript (section 6). This avoids encoding bugs, avoids reloads, and prevents HTML/JS injection.
- **Size [verify]:** WebView2's navigate-to-string API documents a limit of roughly 2 MB. It's not confirmed which API FileMaker uses on Windows, but if a large data URL fails only on Windows, switch to the exported-file method or move data out of the HTML.

---

## 6. Recommended MEL architecture

### 6.1 One shell, one bridge, one router
- **Shell layout:** a single layout, one web viewer named `wv.app`, anchored on all sides, filling the window. Base the layout on a small utility table, so record navigation never reloads the viewer.
- **Static URL calc:** the web viewer's address references **only** the stored HTML (field, global, or persistent data). **Never reference record fields in the URL calc.** FileMaker re-evaluates the URL whenever a referenced field changes or the record changes, and that **reloads the whole page**: it flickers, loses scroll position, and destroys JS state.
- **Push data, don't rebuild pages:** after load, FileMaker sends JSON into the page with Perform JavaScript. The page re-renders in place.
- **One router script** (`WV.Router`) is the only script JS calls. It takes a JSON envelope, dispatches on `action`, validates, does the work, and replies.

### 6.2 Message envelope
```json
{ "action": "record.save", "requestId": "r-1734540000000-42", "payload": { "id": "UUID...", "fields": { "Name": "..." } } }
```
Replies from FileMaker:
```json
{ "requestId": "r-1734540000000-42", "ok": true, "data": { }, "error": null }
```

### 6.3 Page-side bridge (vanilla JS template)
```html
<script>
  // ---- MEL bridge ----
  const ROUTER = "WV.Router";
  const pending = new Map();           // requestId -> {resolve, reject, timer}
  const outbox = [];                   // messages sent before FileMaker object exists
  let seq = 0;

  function sendRaw(msg) {
    if (window.FileMaker && typeof window.FileMaker.PerformScriptWithOption === "function") {
      window.FileMaker.PerformScriptWithOption(ROUTER, msg, "0");
    } else {
      outbox.push(msg);
    }
  }

  // Promise-based call. FileMaker answers by calling fmReceive with the same requestId.
  function fm(action, payload = {}, timeoutMs = 15000) {
    const requestId = "r-" + Date.now() + "-" + (++seq);   // avoid crypto.randomUUID: needs a secure context
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(requestId);
        reject(new Error("FileMaker timeout: " + action));
      }, timeoutMs);
      pending.set(requestId, { resolve, reject, timer });
      sendRaw(JSON.stringify({ action, requestId, payload }));
    });
  }

  // Entry point for: Perform JavaScript in Web Viewer [ "wv.app" ; "fmReceive" ; $json ]
  window.fmReceive = function (json) {
    let msg;
    try { msg = JSON.parse(json); } catch (e) { console.error("Bad JSON from FM", e); return; }
    if (msg.requestId && pending.has(msg.requestId)) {
      const p = pending.get(msg.requestId);
      clearTimeout(p.timer);
      pending.delete(msg.requestId);
      msg.ok ? p.resolve(msg.data) : p.reject(new Error(msg.error || "FileMaker error"));
    } else if (msg.push) {
      // Unsolicited update from FileMaker (record loaded, data refreshed, etc.)
      window.dispatchEvent(new CustomEvent("fm:push", { detail: msg }));
    }
    return "ok";
  };

  // Ready handshake: wait for the injected FileMaker object, flush the outbox, then tell FM we're ready.
  (function waitForFM() {
    if (window.FileMaker) {
      while (outbox.length) window.FileMaker.PerformScriptWithOption(ROUTER, outbox.shift(), "0");
      sendRaw(JSON.stringify({ action: "app.ready", requestId: null, payload: { href: location.protocol } }));
    } else {
      setTimeout(waitForFM, 50);
    }
  })();
</script>
```
Why the handshake: if FileMaker sets the viewer and immediately runs Perform JavaScript, the page may not have loaded yet, so the call is lost. Claris's own WebDirect example works around this with `Pause/Resume Script [ Duration: .001 ]`. A ready handshake is more reliable: the page tells FileMaker when it's ready, and only then does FileMaker push initial data.

### 6.4 FileMaker router script (outline)
```
# WV.Router  — the ONLY script the web viewer may call
Set Variable [ $msg ; Value: Get ( ScriptParameter ) ]
Set Variable [ $action ; Value: JSONGetElement ( $msg ; "action" ) ]
Set Variable [ $rid ; Value: JSONGetElement ( $msg ; "requestId" ) ]
Set Variable [ $p ; Value: JSONGetElement ( $msg ; "payload" ) ]
Set Variable [ $ok ; Value: True ]
Set Variable [ $data ; Value: "{}" ]

If [ Left ( $msg ; 1 ) ≠ "{" ]
  Exit Script [ Text Result: "" ]          # reject anything that isn't our envelope
End If

If [ $action = "app.ready" ]
  Perform Script [ "WV.Push Initial State" ]   # sends {push:true,...} to fmReceive
  Exit Script [ Text Result: "" ]

Else If [ $action = "record.save" ]
  # validate $p, find record by primary key (never rely on current record),
  # open a transaction if your version supports Open Transaction, set fields, commit
  # on failure: Set Variable [ $ok ; False ] and set $err

Else If [ $action = "list.fetch" ]
  # Execute FileMaker Data API [ Select ; Target: $data ; <request JSON> ]
  # or ExecuteSQL + JSON assembly

Else
  Set Variable [ $ok ; Value: False ]
  Set Variable [ $err ; Value: "Unknown action: " & $action ]
End If

Set Variable [ $reply ; Value:
  JSONSetElement ( "{}" ;
    [ "requestId" ; $rid ; JSONString ] ;
    [ "ok" ; $ok ; JSONBoolean ] ;
    [ "data" ; $data ; JSONObject ] ;
    [ "error" ; $err ; JSONString ] ) ]
Perform JavaScript in Web Viewer [ Object Name: "wv.app" ; Function Name: "fmReceive" ; Parameters: $reply ]
```
Notes:
- Because calls use option `"0"`, they queue behind any running script. Expect latency when other scripts are busy.
- The router must be able to run on the **shell layout context**. If it needs to change layouts to do work, return to the shell layout before calling Perform JavaScript, because the web viewer has to be visible.
- Use `Get ( WindowUUID )` (FileMaker 2026) if MEL opens several windows with viewers and needs to target the right one.

### 6.5 Getting data out of FileMaker as JSON
- **`Execute FileMaker Data API`** (FileMaker 19+) runs a Data API-style request **locally**, with no web service call and no need for the Data API to be enabled, and returns the same JSON a hosted Data API would. It works in every client, so it's ideal for feeding a web viewer. Base the request on a lean, purpose-built layout, since the layout determines which fields come back. Newer versions also support write operations **[verify our version]**.
- **`ExecuteSQL`** can be faster for single-table reads (one developer measured about 2×), but you have to assemble the JSON yourself.
- FileMaker 2025 (22) improved JSON parsing performance. Prefer building JSON with as few `JSONSetElement` passes as possible (multiple key/value pairs in one call).

---

## 7. Trade-offs: what you lose by leaving native layouts

Plan for these up front, and tell the user when a request runs into one:

1. **Printing and PDF:** web viewer content **doesn't appear in Save Records as PDF output**, and FileMaker 16 removed printing web viewer content on Mac. Options: keep **native print layouts** for reports (recommended); render to an image or PDF through a plugin (for example, MBS `WebView.PrintToFile`); or capture a screenshot into a container field and print that.
2. **Find mode, sorting, and native field features:** native Find mode, Quick Find, spell check, field validation dialogs, value lists, auto-complete, and insert menus don't apply inside the viewer. Rebuild what you need in JS, backed by scripts.
3. **Record locking, commit, and undo:** you own the edit lifecycle. Load, edit locally, send one save, and handle "record is locked by another user" errors (error 301) in the router and show them in the UI.
4. **Security display:** privilege sets still protect the data, because scripts run under the user's account unless "Run with full access" is set, but the UI won't automatically hide fields the user can't see. Only send fields the account may view; check `Get ( AccountPrivilegeSetName )` or the extended privileges in the router.
5. **Server-side work:** Perform JavaScript doesn't run on the server, so a PSoS script can't update the UI. Return results to a client script and push from there.
6. **Accessibility and keyboard:** you're responsible for focus order, keyboard handling, and screen-reader support inside the viewer. Edit-menu Cut/Copy/Paste/Select All didn't work in Windows web viewers until 22.0.1, and Esc inside a Windows web viewer showed a FileMaker alert until 26.0.1. Keep clients updated.
7. **WebDirect performance:** every bridge call is a round trip to the server. Batch actions and avoid per-keystroke calls.

---

## 8. Proven libraries and tools (don't reinvent these without a reason)

- **fmPromise** (360Works): wraps `PerformScript` in Promises, has "worker" FM scripts that just exit with a JSON result, rejects the promise if a script returns `"Error …"`, and adds helpers like `executeSql` and `setFieldByName`. It needs a web viewer named `fmPromiseWebViewer` with Allow JavaScript on. Async scripts don't return results through it.
- **bzBond / FMBond** (Beezwax): Promise-based `PerformScript`; lets `Perform JavaScript in Web Viewer` return the JS function's result to `Get ( ScriptResult )` in the normal script flow; waits safely for the `FileMaker` object. Needs FileMaker 19.3+ and a named viewer.
- **OnFMReady.js:** a small utility that fires once the injected `FileMaker` object is available.
- **ProofKit WebViewer** (Proof): a React/Vite starter for web viewer apps, with documented embedded, hosted, and downloaded deployment modes.
- **Soliant Web Viewer Integrations Library:** an open FileMaker file of prebuilt integrations (charts, calendars, pickers) that's good as a reference for code-in-fields structure.
- **Deprecated:** **fm-webviewer-bridge** (Proof) was a pre-19 workaround, and its authors say to stop using it in FileMaker 19+. It also doesn't work with data URLs.
- **MBS FileMaker Plugin:** extras such as evaluating JS with a return value, printing web viewers, and web viewer preferences. Use it if MEL already licenses MBS; otherwise prefer the native bridge.

---

## 9. Windows (WebView2) specifics and breaking changes

Since 19.3, Windows web viewers use Edge WebView2. SeedCode documented these changes in June 2021; recheck them against current versions:
- **fmp:// URLs trigger a permission prompt.** For data-URL viewers the prompt appears every time the viewer loads (the origin is `localfm.assets`); for local files the origin is `file://`. A registry policy (`HKLM\SOFTWARE\Policies\Microsoft\Edge\WebView2\AutoLaunchProtocolsFromOrigins` = `[{"allowed_origins":["*"],"protocol":"fmp"}]`) suppresses it, but reports conflict on whether it covers `file:///` and later builds. **Fix: don't use fmp:// URLs from web viewers. Use `FileMaker.PerformScript`.**
- **fmp:// calls must come from a user gesture** (a click). Calls from timers or async callbacks are blocked, except during layout load. This is another reason to use `FileMaker.PerformScript`.
- **Site data is cleared when the file closes:** localStorage, cookies, and "always allow" choices, even if FileMaker stays open. **Don't use localStorage or cookies for anything that must persist. Store UI state (last tab, filters, column widths) in FileMaker** (a user-preferences record or JSON field) and push it in on `app.ready`.
- Permission dialogs can hide behind the window, so the viewer looks frozen.
- **FileMaker 2024 (21.0.1)** unified the WebView2 runtime references and updated the bundled WebView2 Runtime installer, and fixed Windows web viewers always using an English UI.
- **FileMaker 2025 (22.0.1):** if Windows users are already signed in to **Entra ID** in their default browser, the web viewer recognizes that and doesn't ask them to sign in again. This is useful for embedding internal Microsoft-authenticated web apps.

---

## 10. Security rules

- With "Allow JavaScript to perform FileMaker scripts" on, **any JS running in that viewer can call any script by name**. So:
  - Never load third-party or remote pages into a viewer that has Allow JavaScript turned on.
  - Bundle libraries locally (in fields or the persistent store) instead of pulling them from a CDN at runtime, which also makes MEL work offline.
  - Route everything through **one router script** that whitelists actions and validates every payload. Treat the payload as untrusted input.
  - Don't give the router "Run with full access privileges" unless a specific action requires it. Check privileges per action.
- **Never put secrets** (API keys, passwords, tokens) in HTML, JS, data URLs, or the persistent data store, which shows up in Save as XML. Make external API calls from FileMaker with `Insert from URL`, so the credentials stay in FileMaker.
- Render data with `textContent` or the framework's escaping, never `innerHTML` with raw values, to prevent script injection from field data.
- **FileMaker 2026 (26.0.1)** adds the `Flush Web Viewer Cookies` script step. Run it on logout or user switch on shared or kiosk machines, so one user's web sessions don't leak to the next.
- **FileMaker 26.1.1** asks for permission before a web viewer downloads a file and applies macOS quarantine to downloaded files.

---

## 11. Debugging

- **macOS:** quit FileMaker, run `defaults write com.filemaker.client.pro12 WebKitDebugDeveloperExtrasEnabled -bool YES` in Terminal (it's still `pro12` in newer versions), and relaunch. Then right-click the viewer in Browse mode (interaction allowed) and choose **Inspect Element** to get Safari's Web Inspector. Hiding the viewer closes the inspector and clears its breakpoints; breakpoints set with `debugger;` statements survive reloads.
- **Windows:** WebView2 hosts *can* expose Edge DevTools (F12, Ctrl+Shift+I, or right-click > Inspect) if the host app allows it. **[verify]** whether our FileMaker build does. If not, use the browser workflow below. MBS offers a Windows debug helper.
- **Browser-first development:** develop the UI in Chrome or Safari with a **mock `FileMaker` object**, then test inside FileMaker. Example:
  ```js
  if (!window.FileMaker) {
    window.FileMaker = {
      PerformScriptWithOption(name, param) {
        const m = JSON.parse(param);
        console.log("[mock FM]", name, m);
        setTimeout(() => window.fmReceive(JSON.stringify({ requestId: m.requestId, ok: true, data: MOCK[m.action] || {} })), 100);
      },
      PerformScript(name, param) { this.PerformScriptWithOption(name, param, "0"); }
    };
  }
  ```
  Only inject the mock when you're outside FileMaker (for example, gated by a `?dev=1` query or `location.protocol === "http:"` on the dev server), so it never shadows the real object.
- If `FileMaker.PerformScript` seems to do nothing, check, in this order: the Allow JavaScript checkbox; that the `FileMaker` object exists yet (the call came too early); the script name (it must exist in the **current file**, because PerformScript can't target another file); and whether another script is running and your call is queued.
- If Perform JavaScript seems to do nothing, check: the object name; whether the viewer is visible on the current layout; the function name's capitalization; whether the function is global (on `window`) and not trapped inside a module scope (`<script type="module">` and bundlers don't create globals, so assign `window.fmReceive = …` explicitly); and whether the page has finished loading.

---

## 12. Version notes worth knowing (newest first)

- **26.1.1 (Nov 2026):** macOS: fixed dragging text from FileMaker into a web viewer and a stray box character when pressing navigation keys at the end of a web form field; web viewer downloads now ask for permission and get the quarantine attribute.
- **26.0.3 (Sep 2026):** fixed an issue when an OnObjectModify trigger ran Perform JavaScript in Web Viewer.
- **26.0.1 (Jun 2026, FileMaker 2026):** `Flush Web Viewer Cookies`; persistent data store (usable for JS libraries); `Get ( WindowUUID )`; fixed BLOB-URL downloads started from web viewer JS; fixed duplicated text in Find mode after a web-viewer script changed layouts (Windows); fixed Esc in a web viewer showing an alert (Windows); FileMaker Go `Set Web Viewer` no longer leaves the viewer blank; WebDirect web-viewer flash fixes.
- **22.0.1 (Jul 2025, FileMaker 2025):** Insert Text limit raised to 250M characters; Entra ID sign-in carries into Windows web viewers; Edit-menu commands fixed in Windows web viewers; JSON performance work.
- **21.1.1 (Nov 2024):** macOS fix for file inputs with the `multiple` attribute.
- **21.0.1 (Jun 2024, FileMaker 2024):** **WebRTC** in web viewers (FileMaker Pro only, **not Go**); WebView2 runtime alignment on Windows; fixed slow JS when custom functions ran recursively.
- **20.1.1 (Apr 2023):** JS can now run in web viewers in Find mode; macOS web viewers register clicks in Find mode.
- Also fixed in a recent release: memory grew over time when updating web viewers containing JS charts. **Keep clients current** if MEL renders charts.
- **19.3 (2021):** Windows switched from IE to Edge WebView2 (section 9).
- **19.0 (2020):** `FileMaker.PerformScript` and `Perform JavaScript in Web Viewer` introduced. JS integration doesn't work with older clients or hosts.

---

## 13. Tips and tricks checklist

- [ ] Name every web viewer; turn on both Allow checkboxes.
- [ ] The URL calc references only stored code, never record fields.
- [ ] A ready handshake runs before any FileMaker-to-JS push.
- [ ] Pass the primary key in every payload; never assume the current record.
- [ ] One router script, an action whitelist, and payload validation.
- [ ] Data goes in after load via Perform JavaScript, not into the HTML.
- [ ] No `#` or `%` problems in data URLs (base64, Substitute, or auto-encode off), tested on Windows.
- [ ] No fmp:// URLs; use `FileMaker.PerformScript`.
- [ ] No localStorage or cookies for persistent state; state lives in FileMaker.
- [ ] Libraries bundled locally; nothing loaded from a CDN in a viewer that has Allow JavaScript on.
- [ ] Native layouts kept for printing and PDF.
- [ ] Router replies with JSON `{requestId, ok, data, error}`; JS times out unanswered calls.
- [ ] Long JS work shows a progress indicator (the user can't cancel Perform JavaScript).
- [ ] Global functions are explicitly assigned to `window` when you bundle.
- [ ] Tested on Mac, Windows, and (if used) Go and WebDirect, after each FileMaker update.
- [ ] Shared machines: `Flush Web Viewer Cookies` on logout (FileMaker 2026+).
- [ ] Source code is stored so it survives data migrations (persistent data store on 2026+, or a sidecar/UI file copied during migrations).

---

## 14. Sources

- Claris Help: Scripting with JavaScript in web viewers — https://help.claris.com/en/pro-help/content/scripting-javascript-in-web-viewers.html
- Claris Help: Perform JavaScript in Web Viewer — https://help.claris.com/en/pro-help/content/perform-javascript-in-web-viewer.html
- Claris Help: Options for handling the current script — https://help.claris.com/en/pro-help/content/options-for-starting-scripts.html
- Claris Help: Set Web Viewer — https://help.claris.com/en/pro-help/content/set-web-viewer.html
- Claris Help: About URL encoding in web viewers — https://help.claris.com/en/pro-help/content/url-encoding.html
- Claris Help: Execute FileMaker Data API — https://help.claris.com/en/pro-help/content/execute-filemaker-data-api.html
- Claris WebDirect Guide: Web viewers — https://help.claris.com/en/webdirect-guide/content/web-viewers.html
- Claris FileMaker Pro Release Notes — https://help.claris.com/en/pro-release-notes/content/index.html
- Soliant: FileMaker 2026 Executive Summary — https://www.soliantconsulting.com/blog/filemaker-2026-executive-summary/
- Soliant: FileMaker 2025 Executive Summary — https://www.soliantconsulting.com/blog/filemaker-2025-executive-summary/
- Soliant: JavaScript Integration Best Practice (FM 19) — https://www.soliantconsulting.com/blog/javascript-integration-filemaker-19/
- Soliant: Display Complex Web Viewers in WebDirect — https://www.soliantconsulting.com/blog/display-complex-webviewer-webdirect/
- SeedCode: FileMaker 19.3 Web Viewers on Windows — https://seedcode.com/filemaker-19-3-web-viewers-on-windows/
- SeedCode: Hosting your web viewer add-on — https://seedcode.com/filemaker-19-hosted-webviewer-add-on/
- SeedCode: Printing web viewers in FileMaker 16 — https://seedcode.com/printing-web-viewers-filemaker-16/
- Beezwax: Enable WebKit debugging in FileMaker web viewers — https://www.beezwax.net/blog/how-to-enable-webkit-and-javascript-debugging-in-filemaker-web-viewers
- Beezwax bzBond / FMBond — https://www.npmjs.com/package/@beezwax/fmbond
- 360Works fmPromise — https://github.com/shmert/fmPromise
- ProofKit: WebViewer deployment methods — https://proofkit.dev/webviewer/deployment-methods
- Proof: fm-webviewer-bridge (deprecated for FM 19+) — https://github.com/proofgeist/fm-webviewer-bridge
- DB Services: FileMaker JavaScript Web Viewer Integration — https://dbservices.com/blog/filemaker-javascript-web-viewer-integration
- MBS: Allow FMP URL for WebView2 — https://mbsplugins.de/archive/2021-06-24/Allow_FMP_URL_for_WebView2_and
