# FileMaker dev reference (MEL2 / ADK)

Read this before touching the file. It exists because earlier work in this project had avoidable mistakes (wrong script step IDs, shapes-instead-of-parts layouts, per-object styling). Do not answer from memory when a page exists; look it up (see "Look it up first").

## Live MEL2 (fm.coyotedev.com) is read-only

- Riley approved read-only checks on live with account `AIAgentLive` (2026-12-12). Riley keeps the account Inactive and activates it for a check.
- The only way in: `.claude/live-read.py <ops.ndjson>` (read: and search: ops, dry run). Never write, run scripts, or call web APIs on live.
- `.claude/hooks/live_guard.py` blocks other routes (registered here and in `~/.claude/settings.json`). Do not weaken or work around it.
- Script and data tools go through FileMaker Pro, so they are blocked while a same-named live file is open there.
- The hosted copy `MEL2-Dev` is the hosted dev target.

## Setup and safety

- Working copy: `~/Developer/FileMakerDevelopment/Databases/MEL2.fmp12` (a 12/6 backup, open in **FileMaker Pro Beta Agentic**). Shared locally as `fmnet://localhost/MEL2`. This is a sandbox backup, never production.
- Accounts: after the 2026-12-06 restart wiped unsaved FileMaker changes, only one account exists in the backup: `AIAgent` (Full Access, password in Keychain). Use `--username=AIAgent` for reads and writes (the `AIAgentRead` split is gone). The password is never typed into chat or a command.
- Read/Write: `fm-cli --file="fmnet://localhost/MEL2" --username=AIAgent --keychain --no-prompt ...`. Write: same with `--username=AIAgent`.
- `.claude/settings.json` asks before any command that uses the `AIAgent` account, writes schema, or runs `adk script run`. Do not weaken it. Ask Riley before any edit, and say what you will change.
- The CLI is `"$HOME/Library/Application Support/ADK/fm-cli/fm-cli"` (also `filemaker` on PATH); `adk` is `"$HOME/Library/Application Support/ADK/bin/adk"`.
- Workflow for every change: write ops to a scratch file, `--dry-run`, confirm `errors:0` and read the `warnings`, apply, then verify with a **fresh** `read:` op (check the closing summary has `rolledBack:false`). Never pipe ops with `echo` for anything long; pass a file path.
- Reads need an account on `[Full Access]`; there is no read-only mode in the CLI.
- Name `--file` exactly the same way every time (`fmnet://localhost/MEL2`), or the Keychain re-prompts.
- To change an existing script, patch with `update:script` `edits` addressed by step `uuid` (from `read:script`). Use `body` only to author or fully replace; it needs the `token` from the read.
- Do not delete things you did not create. Test leftovers from this project: table `ZZ_ADK_Test` (including field `Ref.Code`), layouts `ZZ_ADK_Test Dashboard` and hidden `ZZ_ADK_AuditTest Layout`, scripts `ZZ_ADK_AuditTest` and `ZZ_ADK_AuditCheck`, plus test rows in AuditLog / AuditChanges.
- Also mine: layout `ZZ_ADK_Tickets List + Sections` (real Tickets table, `build/12_layout_tickets.ndjson`), scripts `ZZ_ADK_SelectRow`, `ZZ_ADK_SeedRows`, `ZZ_ADK_ShowLayout`.
- **Replayable build files:** every ops/script file lives in `adk-project/build/` (numbered `01_table` ... `10_audit_test`, plus `build_audit.py`); never keep them only in the scratchpad or /tmp (a restart wiped them once). If the backup loses its changes again, replay in numeric order (accounts first, by Riley). Theme internal name changes on each duplicate, so re-point layouts D and the UI Kit at the new `Sophisticated UI Kit` name.
- **Unsaved changes can be lost:** FileMaker caches edits and writes them later. After a big session ask Riley to quit FileMaker with Cmd-Q (let it finish) before any restart, and to do File > Save a Copy As to keep a safe copy of the backup.

## Screenshots of FileMaker (Riley's rule, 2026-12-07)

- Capture only while **FileMaker Pro Beta Agentic** is the only FileMaker running. Before every capture: `pgrep -fl FileMaker` must show only `/Applications/FileMaker Pro Beta Agentic.app/...`, and the window must show the MEL2 backup. Skip the capture if regular FileMaker Pro is also open, and show Riley the exact command first.
- Regular `FileMaker Pro.app` and the Beta share bundle ID `com.filemaker.client.pro12`; the computer-use `request_access` tool has resolved it to a stale "FileMaker Pro Advanced" entry. If it does not resolve to the Beta app, do not grant it. Tell Riley a restart (to refresh macOS's app list) is needed. `screencapture` from the shell fails ("could not create image from display") without Screen Recording permission.
- **Working self-screenshot routine (2026-12-07):** (1) `pgrep -fl FileMaker` shows only the Beta Agentic app and `curl 127.0.0.1:19080/fmp/listfiles` lists MEL2; (2) `request_access` with bundle ID `com.filemaker.client.pro12` (the tool labels it "FileMaker Pro Advanced"; after the old apps were archived it maps to the running Beta, pid checked via `list_apps`); (3) `app_list_windows`, then `app_screenshot` by window id (MEL has two windows; the one `adk script run` drives is the second, `MEL - 2`); (4) switch layouts with `adk script run ZZ_ADK_ShowLayout --parameter "<layout name>"` (script in `build/11_show_layout.ndjson`).
- Capture one window only, never the full screen or another app. Never touch the production server or any file other than the MEL2 backup. Delete captures after review. Riley can turn permission off in System Settings > Privacy & Security. Until this works, ask Riley for screenshots.

## Claris Agentic Development Hub (read 2026-12-07)

- Hub: https://community.claris.com/en/s/agentic-development (tabs: Requirements, Live Training, Developer Lab, Things to Try, Articles, Videos; tab content loads via `?tabset-1c84b=<id>`). ADK docs: https://help.claris.com/en/agentic-development-kit-help/content/index.html, get started: `.../start-adk-index.html`. Discussion topic: https://community.claris.com/en/s/topic/0TOVy000001DzEnOAK/filemaker-adk.
- **Requirements:** FileMaker Pro **26.1.2 or later** with Agent Access on (so regular Pro 26.1.1 is not enough; only the Beta Agentic build qualifies); FileMaker Server 26.1.1+ for hosted files; macOS only for now; Node 24+ and pnpm 11+ only for Web Viewer apps. Local files need peer-to-peer sharing on.
- Claris's guidance matches our rules: work on a copy, start small, delegate with oversight, spec/plan before build (articles "Spec it before you build it", "Effective prompting for Claris FileMaker development", "How agentic development works", "Choosing an AI model").
- Free live sessions: Community Live Wed 2026-12-09 8 a.m. PT; training series with Richard Carlton Dec 8-11; weekly Developer Lab.

## Look it up first

- Script step IDs: `fm-cli help script steps "<Step Name>"` gives the real `stepID` and keys. **`stepID` is authoritative; `step` is only advisory.** Verified example: Show All Records is 23 (21 is Unsort Records), Delete Record/Request is 9 (10 is Delete All Records), Enter Find Mode 22, New Record/Request 7, Go to Layout 6, Set Field 76, Commit Records 75, Set Variable 141, Perform Script 1, Exit Script 103, comment `#` 89, If 68, Else 69, End If 70, Loop 71, Exit Loop If 72, End Loop 73, Execute FileMaker Data API 203. When in doubt, ask the CLI; a mismatch is reported, not guessed.
- Op shapes: `fm-cli help [<catalog> [<verb> ...]]` (live and authoritative), e.g. `help layout create`, `help layout layoutObject`, `help layout localStyle`, `help theme`, `help script update`.
- Calculation functions, script steps, error codes: Claris Help mirrored at `~/Library/Application Support/ADK/claude-plugin/adk/skills/filemaker-help/pages/` (find by slug with `find pages -name 'xyz.md'`; start at `reference/functions-reference/` and `reference/script-steps-reference/`). The `claris-docs` skills give the same help by topic. Arity and parameter order are what go wrong silently.
- Standards: run `adk standards` first when naming anything new (currently: Baseline only, no pack).

## Layouts: design properly

My first attempts failed here. Rules:

1. **Use layout parts.** A header is a **header part**, content is the **body**, buttons/actions go in the **footer** (or a navigation part). Never fake a header band with a rectangle in the body. Part types: titleHeader, header, body, footer, titleFooter, topNavigation, bottomNavigation, leading/trailing grand summary and sub-summary (summary parts break on a field). Only one of each non-summary type.
2. **Use the theme, not per-object overrides.** MEL2's real layouts wear the custom theme **Sophisticated** (48 layouts) or **Enlightened** (55). Pick a theme and apply its **named styles** with the object's `style` key. Real MEL2 layouts use `Minimal Edit Box` for fields, `Accent Button 1` / `Accent Button 3` for buttons, `Body Button Bar`, `Navigation Button`, and `• Header Text` for header text. `localStyle` is a per-object override ("Inspector Appearance tab"), for exceptions only; styling everything with `localStyle` is the amateur shortcut I took before. Use `read:theme` and `read:layout ... detail` on an existing MEL2 layout to see what style names exist and how they are applied.
3. **Match MEL2's real proportions.** A real MEL2 layout (Invoice Review): header 50 pt, footer 40 pt, a body part, width 1604 pt with anchors so objects stretch. Set the width with `geometry.baseWidth` and the body depth with `bodyHeight`; set `anchors` so objects resize.
4. **Layout and context.** A layout is on a table occurrence; its name and occurrence should match. Layouts live in MEL2's folder tree (`Table Layouts`, `Consultant/...`, `Billing`, `API`, `Reports`, etc.); make new ones inside the right folder and hide utility ones (`hidden`).
5. **One blank context layout per base table** (baseline pattern), hidden, no fields, no triggers.
6. **Name only objects something refers to** (`Go to Object`, scripts, web viewers). Name by purpose, not appearance.
7. **Buttons run steps.** Put the step in `action` (e.g. `{"stepID":23,"step":"Show All Records"}`); confirm with the step help first. Fifteen steps (If, Loop, Allow User Abort, Set Error Capture, ...) cannot be a button action. For multi-step logic, make the button run `Perform Script`.
8. **Anchoring: never anchor footer (or header) objects.** Anchoring a footer object (e.g. bottom) stretches the footer part instead of pinning the object to the bottom, which makes the footer huge. To make the layout fill the window, anchor a **body-part** object (the card/main region: top, bottom, left, right) so the body grows while the footer stays its fixed height. Body fields inside the card anchor top/left; only a field meant to grow (e.g. a Note box) anchors all four.
9. **Fields need visible edges.** The theme style `Minimal Edit Box` draws no border or fill on a card; add a `localStyle` (part `self`, state `normal`: white `background-color`, all four `border-*-width/color/style`) so fields read as inputs.
10. Dry-run layouts and read the `warnings` (e.g. a field too near the left edge for its label); then read back with `detail:true` and look at the real result. Ask Riley for a screenshot, since I cannot see the rendering.

## Riley's preferred layout patterns

- **Record-list sidebar (preferred):** a portal on the left set to **Current Table** (relationship = the layout's own table occurrence) listing the found set, with the detail on the right. Each row shows the record Title plus a secondary line (e.g. Status); clicking a row goes to that record; use the portal's active-row state for the highlight. Anchor the portal top/left/bottom so it stretches with the body, and the detail card top/left/right/bottom; footer objects stay unanchored. Row click works with a transparent button in the row running a script that does `Go to Record/Request/Page [ By calculation: Get ( ActivePortalRowNumber ) ]` (row number = record number for a current-table portal). Example: layout `ZZ_ADK_Test Dashboard D - List + Sections` and script `ZZ_ADK_SelectRow`.
- **Sectioned cards (preferred over a plain single card):** group fields into titled cards ("Details", "Schedule & Notes"); the record title is the page heading.
- **UI Kit approach:** Riley's look lives in named theme styles, not per-object overrides. Theme `Sophisticated UI Kit` (a copy of Sophisticated, so the 48 production layouts are untouched) holds styles `UI Kit - Card`, `Section Heading`, `Field Label`, `Edit Box`, `Note Box`, `Header Title`, `List Row Title`, `List Row Status`, `Row Button`, `List Portal`, `Button Primary`, `Button Secondary`, `Button Destructive`. The layout `ZZ_ADK_UI Kit` shows one labelled sample of each (and says how to use it); layout `ZZ_ADK_Test Dashboard D - List + Sections` wears them with no `localStyle`. New layouts should use these style names. To change the look, edit a sample in Layout mode and Save as Style, or `update:theme` (`css` replaces the whole stylesheet, so read it, append, write it back; `namedStyleNames` also replaces whole). Custom style selectors look like `shape.ui_kit_card:normal .self` (rectangles use `shape`, labels `text_box`) with the display name in `namedStyleNames`. Never edit the production Sophisticated/Enlightened themes without asking.
- Theme CSS object-type names: pop-up menu is `pop_up`, checkbox set `checkbox_set`, radio `radio_set`, tabs `tab_control`/`tab_panel`, rectangles `shape`, labels `text_box`; a date-picker field wears `edit_box` styles (not a separate style). Custom styles added in step 1: `UI Kit - Pop-up Menu`, `UI Kit - Checkbox Set` (`calendar.ui_kit_date` is unused). Value lists `ZZ_ADK_Status`, `ZZ_ADK_Flags`. Placeholder text is a calculation: quote the literal (`"\"text\""`). Theme default tabs already match Consultant Home (dark tabs).
- **Conditional-looking rows without conditional formatting (the CLI cannot set it):** inside the portal row, put full-row rectangles wearing `UI Kit - Row Tint Blue/Yellow/Pink` with `hideCondition` (e.g. `Tickets::Status <> "Active"`), listed first so they sit behind the fields. Buttons take `builtInIcon` (e.g. `addCircle`, `find`, `list`, `info`) plus `iconPosition` (`left`, `iconOnly`); SVG file icons did not render. Other step 2-4 styles: `UI Kit - Counter`, `Button Dark`, `Icon Button`; theme styles `Navigation Button`, `Column Header Text`. Files: `build/15_*` to `build/17_*`.
- A layout write fails with `locked` (DBError 304) while Riley has a layout open in Layout mode in FileMaker; ask them to leave Layout mode and retry.

## Scripts: MEL2's template and conventions

- MEL2 script template (from `Dev - Template Script`): comment header `PURPOSE:` / `Start, End Context: Any, Any` / `date, RB, Created script.`, then sections `----------INITIALIZE-----------` (`Allow User Abort [Off]`, `Set Error Capture [On]`, `Freeze Window`), `----------HANDLE UI ERRORS-----------`, `----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------` (comments `Constants` / `Variables` / `Parameters`, then `$sp = Get ( ScriptParameter )`), `----------DO SCRIPT ACTION-----------` (`********Do sub action********`), `----------WRAP UP-----------` (optional `scriptLog` call), and a final `Exit Script`. Existing MEL2 scripts return `"1"`. Copy this template for new MEL2 scripts; the baseline standards (Purpose / Context / Parameters / Returns header, JSON parameters, JSON result with `errorCode`) apply where MEL2 has no convention.
- Do not invent return values. If nothing was asked for, return nothing; if a caller needs a result, return JSON (`errorCode`, `message`, `data`).
- Scripts are in folders (`Audits`, `Audits/New`, `Billing/Ticket Completion Billing`, `Consultant Home`, `Script Triggers`, `Tickets Layout`, ...). Put new ones in the matching folder. The `Audit Begin` and `Audit End` scripts are in `Audits/New`.
- A script that must run with full access sets `runWithFullAccess`; do that only when asked.
- Triggers should call a wrapper, not the shared script, and wrappers check `$$SCRIPT_TRIGGERS_OFF` (baseline pattern).
- A local variable is `$lowerCamelCase`; a global is `$$UPPER_CASE` (MEL2 also has mixed-case globals like `$$auditModify`; match what is there, do not rename).
- Test scripts with `adk script run "<name>"` (needs the file open in FileMaker Pro; the call times out after 60 s). The `Exit Script` result must be JSON-safe text; strip line breaks and quotes, or the run reports "HTTP 200 with something other than JSON".
- Mark, do not delete: deprecated items get `DEPRECATED_YYYY-MM-DD_` prefix.

## Data API script step (Execute FileMaker Data API, step 203)

- Request is JSON built with `JSONSetElement`; result goes in a `Target` variable. Keys: `action` (`read`, `metaData`, `create`, `update`, `delete`, `duplicate`), `layouts`, `query` (array of find objects), `recordId` (cannot be combined with `query`), `fieldData`, `portalData`, `modId`, `sort`, `offset`/`limit`, `portal`, `limit.<portal>`.
- `options`: `{"prohibitmode":"script"}` ignores a field's "prohibit modification" setting; `{"entrymode":"script"}` ignores validation. Pass them as a JSON object element.
- It runs **in its own session**, not in the current window or script context: script triggers and error dialogs are off. Privileges are the current user's (or full access if the script has it). `script` keys are ignored; use Perform Script.
- Errors: `messages[0].code` and `.message` in the result; `Get ( LastError )` and `Get ( LastErrorDetail )` return the same values.
- It only returns fields that are **on the layout named in the request** (related fields come back as `Table::Field`). Read-then-compare logic is only as complete as that layout.
- AuditLog's `PrimaryKey` is auto-entered (`Get ( UUID )`). `Audit End` lets FileMaker generate it and reads the new record back by `recordId` to get the key. Supplying your own key with `prohibitmode:script` might work but is untested here.
- Timestamps/dates in requests use US format `MM/DD/YYYY HH:MM:SS`.
- Verified working pattern: `Audit Begin` pushes a before-snapshot on `$$AUDIT_STACK`; `Audit End` pops it, re-reads, compares, and writes `AuditLog` plus one `AuditChanges` row per changed field, only if something changed.

## Calculations

- Look the function up before using it (see above). JSON: `JSONSetElement ( json ; key ; value ; type )` takes `JSONString`, `JSONNumber`, `JSONObject`, `JSONArray`, `JSONBoolean`, `JSONNull`, `JSONRaw`; multiple elements are given as `[ key ; value ; type ]` groups. `JSONListKeys`, `JSONGetElement`, `JSONDeleteElement`, `JSONFormatElements` exist. Object key order is not preserved.
- **Keys containing a period need bracket notation**: `"['layout.response']"`. `Audit End` was fixed (2026-12-06) to read `$from`/`$to` with `"['" & $key & "']"`; a key that itself contains a single quote is still unhandled.
- ExecuteSQL: a subquery in `IN ( ... )` returns `?`; query one table with simple `WHERE` conditions. Quote reserved or ambiguous column names (`"Table"`, `"From"`, `"To"`, `"By"`, `"Field"`). A SQL result of `?` is an error, not a value.
- Prefer `Let`, `Case` and `While` for clear calculations. Use `Get ( FileName )`, never a hardcoded file name.
- Do not use names FileMaker warns about (`result.warnings`): operators, leading digits, reserved words.

## MEL2's own conventions (match these in this file)

- Keys: primary key `PrimaryKey` (text, auto-enter `Get ( UUID )`, prohibit modification); foreign keys `__fk_<Thing>` (`__fk_Client`, `__fk_Facility`, `__fk_AssetID`, `__fk_TicketID`, `__fk_InvoiceID`, ...). Some older tables use `Primary Key` or `__fk_Home`. This differs from the baseline (`ID`, `ID_Table`); in MEL2, match MEL2 and say so.
- Housekeeping fields on most tables: `CreationTimestamp`, `CreatedBy`, `ModificationTimestamp`, `ModifiedBy` (older tables: `Created TS`, `Modified TS`, `Created By`, `Modified By`).
- Table occurrences: the base TO is named like the table; related ones are named by purpose (`Tickets_Service Lines`, `Invoices_Clients`, `Client_ActiveTickets`, `SL_Invoices`). Filter relations use "Active Match Field"-style globals.
- Table layouts in `Table Layouts`; Data API layouts in `API` (`AssetAPI`, `TicketAPI`, `AuditAPI`) and are read by `Execute FileMaker Data API`; use `adk layout add` for new Data API layouts in an app project.
- Audit tables: `AuditLog` (`Table`, `Layout`, `Fields`, `Data`, `Changed`, `TriggerType`, `__fk_ID`, `Match`, `Modified` auto-enter, `Processed`) and `AuditChanges` (`__fk_AuditLog`, `__fk_ID`, `Table`, `Layout`, `Field`, `From`, `To`, `By`, `TimeStamp`). `AuditLog.Modified` is an existing auto-enter calculation comparing `Data` to the previous log; do not set it.
- Business domain: a medical-physics service business. Core flow is Ticket -> Service Lines -> Invoice (see Tickets `__fk_Client/__fk_Facility/__fk_AssetID/__fk_consultantID/__fk_invoiceID`, Service Lines `__fk_TicketID/__fk_InvoiceID/__fk_RateID/__fk_ContractID`). Billing scripts (`Add Billing From Ticket`, `Add Service Lines`, `Save Invoice`, ...) run with full access; edit them with extra care. Legacy copies exist (`(OLD)`, `(DontUse)`, `(OLDAGAIN)`); leave them unless asked.
- Privilege sets: `[Full Access]`, `[Data Entry Only]`, `[Read-Only Access]`, `Consultant`, `Billing`, `Admin`, `Admin Dan`.

## Working with Riley

- Riley is the FileMaker developer; initials `RB` in script headers. Wants impressive, genuinely expert FileMaker work, not generic output. Be concise, report what changed, and say what you could not verify (e.g. how a layout renders).
- Password prompts were a major annoyance: never use `--prompt` (credentials are stored in Keychain).
- Never touch the production server; this is a local backup copy only.

## Operations dashboard (built 2026-12-07)

- Layout `ZZ_ADK_Dashboard`, scripts `ZZ_ADK_BuildDashboard` (read-only ExecuteSQL, HTML in a web viewer object `dash`, runs on layout enter) and `ZZ_ADK_DashDrill` (JS click opens the matching found set on `ZZ_ADK_Tickets List + Sections`). Source: `build/19_dashboard.html` + `19_dashboard.py` (writes `19_dashboard.ndjson`), header tweaks in `20_dashboard_header.ndjson`. No ADK components or Node needed.
- To change it: edit the HTML, run the .py, then `update:script` the body with a fresh `read:script` token (do not delete and recreate; the layout refers to the scripts).
- Gotchas hit: `Enter Find Mode` pauses unless `pause:false`; `Refresh Object` alone left the web viewer blank, `Set Web Viewer [goToUrl]` works; a global `var top` in page JS is silently ignored (it is `window.top`).
- The MCP `execute_filemaker_sql` does not work on MEL2 (no ADK components); query through a script with ExecuteSQL instead.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### When to reach for which skill

Claude: at the start of a task, if it matches one of these, say so in one line and use the skill before doing the work.

- **domain-modeling**: a new feature or screen introduces a word we have not named, two words are used for one thing, or you are about to name a table, field or script. Updates `GLOSSARY.md`.
- **grilling**: before building something big (a new module, a billing or payment change, a layout overhaul). Stress-tests the plan first.
- **diagnosing-bugs**: something is broken, wrong, or slow.

### Web viewer UI (exploration only)

`docs/web-viewer-guide.md` is a guide for exploring and testing web-viewer UI. It is not a rule that MEL must use web viewers; read it only when a task is about a web viewer.
