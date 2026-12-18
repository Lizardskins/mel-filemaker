#!/usr/bin/env python3
"""Adds Screen Use: how often each person opens each screen, and which Home tabs they click.

  python3 screen_use.py <file> --username="Riley Barlow"            check, change nothing
  python3 screen_use.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal, after a backup. Safe to run again: it only adds what is missing.
To see the totals, run the script Screen Use Report in MEL2 (full access accounts only).
Counts are held in memory and saved every 10 screens and when the file closes, so opening a screen stays instant.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "audit"))
import audit_build as b
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
TABLE, THEME = "ScreenUse", b.THEME
FOLDERS = ("Consultant", "Billing")
PRINT_LAYOUTS = {"Invoice Print", "Contract Invoice Print", "Contract Invoice Print Copy", "TicketListPDF"}
TEXT = ["SaveID", "UserName", "Screen"]
ALL = ["CreationTimestamp", "SaveID", "UseDate", "UserName", "Screen", "Opens"]

# ---------- scripts ----------
def head(purpose, param): return [b.c("PURPOSE: " + purpose), b.c("Start, End Context: Any, Any"), b.c("2026-12-13, RB, Created script."), b.c("Parameter: " + param), b.c(), *b.INIT]

ROW = [("SaveID", "$saveId"), ("UseDate", "$day"), ("UserName", "Get ( AccountName )"), ("Screen", "$name"), ("Opens", "ValueCount ( FilterValues ( $list ; $name ) )")]
WRITE = [
    b.sv("$list", "$$SCREEN_USE"), b.sv("$i", "0"), b.sv("$w", "0"), b.sv("$seen", '""'), b.sv("$more", '""'), b.sv("$saveId", "Get ( UUID )"),
    b.sv("$day", 'Right ( "0" & Month ( $$SCREEN_DAY ) ; 2 ) & "/" & Right ( "0" & Day ( $$SCREEN_DAY ) ; 2 ) & "/" & Year ( $$SCREEN_DAY )'),
    b.LOOP, b.xl("$i ≥ ValueCount ( $list )"), b.sv("$i", "$i + 1"), b.sv("$name", "GetValue ( $list ; $i )"),
    b.iff("IsEmpty ( FilterValues ( $seen ; $name ) )"), b.sv("$seen", "List ( $seen ; $name )"), b.sv("$w", "$w + 1"),
    b.iff("$w = 1"), b.sv("$first", b.js([(f'"{k}"', v, b.S) for k, v in ROW])), b.ELSE,
    b.sv("$more", '$more & If ( $w > 2 ; "," ) & ' + b.js([(f'"ScreenUse_Save::{k}"', v, b.S) for k, v in ROW])), b.END,
    b.END, b.ENDLOOP,
    b.iff("$w > 0"),
    b.api("$saved", b.js([('"action"', '"create"', b.S), ('"layouts"', '"Screen Use"', b.S), ('"fieldData"', "$first", b.O), ('"portalData.more"', '"[" & $more & "]"', b.A)])),
    b.sv("$error", 'JSONGetElement ( $saved ; "messages[0].code" )'),
    b.iff('$error <> "0"'), b.perform("scriptLog", '"Log Screen" & ¶ & "Not saved, error " & $error & ¶ & "Client"'), b.END, b.END]

LOG = head("Count a screen being opened. Held in memory, saved every 10 and when the file closes.", 'none for the current layout, a name to count, or "flush" to save now') + [
    b.iff('PatternCount ( Get ( ApplicationVersion ) ; "Server" )'), b.ex('"0"'), b.END,
    b.sv("$sp", "Get ( ScriptParameter )"), b.sv("$new", '$sp ≠ "flush"'), b.sv("$screen", "If ( IsEmpty ( $sp ) ; Get ( LayoutName ) ; $sp )"),
    b.iff("IsEmpty ( $$SCREEN_DAY )"), b.sv("$$SCREEN_DAY", "Get ( CurrentDate )"), b.END,
    b.sv("$today", "$$SCREEN_DAY = Get ( CurrentDate )"),
    b.iff("$new and $today"), b.sv("$$SCREEN_USE", "List ( $$SCREEN_USE ; $screen )"), b.END,
    b.iff("not $new or not $today or ValueCount ( $$SCREEN_USE ) ≥ 10"),
    *WRITE,
    b.sv("$$SCREEN_USE", 'If ( $new and not $today ; $screen ; "" )'), b.sv("$$SCREEN_DAY", "Get ( CurrentDate )"), b.END,
    b.ex('"1"')]

ENTER = head("Count the screen, then run the script this layout already ran when opened.", "JSON with script and parameter") + [
    b.sv("$script", 'JSONGetElement ( Get ( ScriptParameter ) ; "script" )'), b.sv("$arg", 'JSONGetElement ( Get ( ScriptParameter ) ; "parameter" )'),
    b.perform("Log Screen"),
    {"stepID": 1, "step": "Perform Script", "scriptName": "$script", "parameter": "$arg"},
    b.ex('""')]

SQL = ('ExecuteSQL ( "SELECT SUM(Opens), COUNT(DISTINCT UserName), Screen FROM ScreenUse WHERE UserName <> \'Riley Barlow\' GROUP BY Screen ORDER BY 1 DESC" ; Char ( 9 ) ; "" )')
# One person at a time: grouping by two columns at once fails on an empty table.
PEOPLE = ('While ( [ ~people = ExecuteSQL ( "SELECT DISTINCT UserName FROM ScreenUse WHERE UserName <> \'Riley Barlow\' ORDER BY UserName" ; "" ; "" ) ; ~i = 0 ; ~out = "" ] ; '
          '~i < ValueCount ( ~people ) ; [ ~i = ~i + 1 ; ~who = GetValue ( ~people ; ~i ) ; '
          '~out = ~out & ¶ & ~who & ¶ & ExecuteSQL ( "SELECT SUM(Opens), Screen FROM ScreenUse WHERE UserName = ? GROUP BY Screen ORDER BY 1 DESC" ; Char ( 9 ) ; "" ; ~who ) & ¶ ] ; ~out )')
REPORT = head("Show how often each screen has been opened, busiest first. Full access accounts only. Riley's own use is left out.", "none") + [
    b.iff(f"Get ( AccountPrivilegeSetName ) <> {b.FULL}"), b.ex('"0"'), b.END,
    b.perform("Log Screen", '"flush"'),
    b.sv("$report", '"Since " & ExecuteSQL ( "SELECT MIN(UseDate) FROM ScreenUse" ; "" ; "" ) & ¶ & ¶ & "Opens" & Char ( 9 ) & "People" & Char ( 9 ) & "Screen" & ¶ & ' + SQL + ' & ¶ & ¶ & "BY PERSON" & ¶ & ' + PEOPLE),
    {"stepID": 122, "step": "New Window", "name": '"Screen Use"', "layout": "Screen Use Report", "width": "640", "height": "700", "style": {"type": "card", "closeButton": False}},
    b.iff('Get ( LayoutName ) ≠ "Screen Use Report"'), b.ex('"0"'), b.END,
    b.setf("ScreenUse::ReportText", "$report"), b.COMMIT, b.ex('"1"')]
SCRIPTS = (("Log Screen", LOG, True), ("Screen Enter", ENTER, False), ("Screen Use Report", REPORT, False))
HELPERS = ["Screen Use", "Screen Use Report"]

# ---------- schema ----------
def schema():
    f = lambda n, ty="text", **k: b.f(TABLE, n, ty, **k)
    ops = [{"op": "create:table", "name": TABLE},
           f("PrimaryKey", options={"primaryKey": True, "autoEnter": {"type": "calc", "calculation": {"text": "Get ( UUID )", "context": TABLE}, "prohibitModification": True}}),
           f("CreationTimestamp", "timestamp", options={"autoEnter": {"type": "variable", "variable": "creationTimestamp", "prohibitModification": True}}),
           f("UseDate", "date"), *[f(x) for x in TEXT], f("Opens", "number"),
           f("ReportText", options={"global": True}),
           {"op": "create:tableOccurrence", "name": "ScreenUse_Save", "table": TABLE},
           {"op": "create:relation", "left": TABLE, "right": "ScreenUse_Save", "predicates": [{"leftField": "SaveID", "op": "=", "rightField": "SaveID"}], "rightRecords": {"createRelated": True}}]
    portal = {"type": "portal", "objectName": "more", "tableOccurrence": "ScreenUse_Save", "rows": 3, "bounds": b.box(20, 220, 620, 90),
              "objects": [{"type": "field", "field": "ScreenUse_Save::" + x, "label": "", "bounds": b.box(4 + 100 * j, 2, 95, 20)} for j, x in enumerate(ALL[1:])]}
    ops.append({"op": "create:layout", "name": "Screen Use", "tableOccurrence": TABLE, "theme": THEME, "folder": "API", "hidden": True, "parts": [{"type": "body", "height": 340}],
                "objects": [b.field(f"{TABLE}::{x}", (200, 20 + 30 * i, 300, 22), "UI Kit - Edit Box", browseEntry="edit") for i, x in enumerate(ALL)] + [portal]})
    ops.append({"op": "create:layout", "name": "Screen Use Report", "tableOccurrence": TABLE, "theme": THEME, "folder": "API", "hidden": True, "geometry": {"baseWidth": 640},
                "parts": [{"type": "body", "height": 700}],
                "objects": [b.label("Screen use", (20, 12, 300, 28), "• Header Text"),
                            b.field("ScreenUse::ReportText", (20, 52, 600, 592), "UI Kit - Note Box", showVerticalScrollBar=True),
                            b.button("Close", (526, 656, 94, 32), "UI Kit - Button Primary", {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True})]})
    ops += [{"op": "create:script", "name": n, "folder": "Audits", "runWithFullAccess": full, "body": body} for n, body, full in SCRIPTS]
    ops += [{"op": "update:privilegeSet", "name": p,
             "records": {"tables": [{"name": TABLE, "view": "no", "edit": "no", "create": "no", "delete": "no", "fields": {"access": "none"}}]},
             "layouts": {"layouts": [{"name": n, "access": "noAccess"} for n in HELPERS]}} for p in b.CUSTOM_SETS]
    return ops


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file"); p.add_argument("--username", required=True); p.add_argument("--credentials-from")
    p.add_argument("--no-prompt", action="store_true"); p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    hosted = a.file.lower().startswith("fmnet") and "localhost" not in a.file.lower()
    if hosted and not a.file.lower().endswith("/mel2-dev"):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            sys.exit("Stopped. A live file can only be changed or checked by Riley, from a terminal.")
        if a.apply and input(f"This changes {a.file}. Make a backup first. Type LIVE to go on: ").strip() != "LIVE":
            sys.exit("Stopped. Nothing was changed.")

    def fm(ops, dry=False):
        with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
            f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
        cmd = [CLI, "--file=" + a.file, "--username=" + a.username, "--keychain", "--no-prompt" if a.no_prompt else "--prompt"]
        if a.credentials_from: cmd.append("--credentials-from=" + a.credentials_from)
        if dry: cmd.append("--dry-run")
        try:
            r = subprocess.run(cmd + [f.name], capture_output=True, text=True)
        finally:
            os.unlink(f.name)
        rows = []
        for line in (r.stdout + "\n" + r.stderr).splitlines():
            try: rows.append(json.loads(line))
            except ValueError: pass
        bad = [x for x in rows if x.get("status") == "error" or x.get("type") == "fatal"]
        done = next((x for x in rows if x.get("type") == "summary"), None)
        if bad or not done or done.get("rolledBack"):
            for x in bad: print("  ERROR:", x.get("op", "open"), "-", json.dumps(x.get("error"))[:700])
            if not bad: print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed in this step." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        return [x["result"] for x in rows if x.get("op")]

    def step(what, ops):
        if ops:
            fm(ops, dry=True); fm(ops); print("  done:", what)

    tables, scripts, tree, sets = fm([{"op": "read:table"}, {"op": "read:script", "flatten": True}, {"op": "read:layout"}, {"op": "read:privilegeSet"}], dry=True)
    tables = {t["name"] for t in tables["items"]}
    scripts = {s["name"] for s in scripts["items"]}
    print("Opened", a.file)
    for need in ("scriptLog", "Close File", "Tab Trigger Home"):
        if need not in scripts: sys.exit(f"Stopped. This file has no {need} script.")
    custom = {s["name"] for s in sets["items"] if not s.get("builtIn")}
    if not set(b.CUSTOM_SETS) <= custom: sys.exit("Stopped. Missing privilege set: " + ", ".join(set(b.CUSTOM_SETS) - custom))

    present = [n for n, _, _ in SCRIPTS if n in scripts]
    if TABLE not in tables and present: sys.exit("Stopped. Scripts exist without the table: " + ", ".join(present))
    if TABLE in tables and len(present) != len(SCRIPTS): sys.exit("Stopped. The ScreenUse table is here but only these scripts: " + ", ".join(present))

    screens, seen = [], set()
    def walk(items, top):
        for i in items:
            if i["type"] == "folder": walk(i.get("items", []), top or i["name"])
            elif i["type"] == "layout" and top in FOLDERS and i["name"] not in PRINT_LAYOUTS: screens.append(i)
    walk(tree["items"], None)
    if not screens: sys.exit("Stopped. Found no screens in the Consultant and Billing folders.")

    # scripts that already exist and need one more step
    def add_step(name, new, before=None):
        r = fm([{"op": "read:script", "name": name}], dry=True)[0]
        if any(s.get("stepID") == 1 and s.get("script") == "Log Screen" for s in r["body"]): return []
        at = next((i for i, s in enumerate(r["body"]) if before and s.get("stepID") == 1 and s.get("script") == before), None)
        if at is None:
            at = next((i for i, s in enumerate(r["body"]) if s.get("stepID") == 103), len(r["body"]))
        return [{"op": "update:script", "name": name, "token": r["token"], "edits": [{"op": "insert", "path": f"/{at}", "value": new}]}]

    detail = fm([{"op": "read:layout", "id": s["id"], "detail": True} for s in screens], dry=True)
    triggers = []
    for s, l in zip(screens, detail):
        old = next((t for t in l.get("scriptTriggers", []) if t["event"] == "OnLayoutEnter"), None)
        name = old and (old.get("script") or {}).get("name")
        if name in ("Log Screen", "Screen Enter"): continue
        new = {"event": "OnLayoutEnter", "script": "Log Screen", "modes": ["browse"]}
        if old:
            if not name: sys.exit(f"Stopped. {s['name']} runs a script on open that could not be read.")
            pairs = [('"script"', json.dumps(name), b.S)] + ([('"parameter"', old["parameter"], b.S)] if old.get("parameter") else [])
            new = {"event": "OnLayoutEnter", "script": "Screen Enter", "parameter": b.js(pairs), "modes": old.get("modes", ["browse"])}
        triggers.append({"op": "update:layout", "id": s["id"], "setScriptTriggers": [new]})

    base = [] if TABLE in tables else schema()
    def report_token():
        r = fm([{"op": "read:script", "name": "Screen Use Report"}], dry=True)[0]
        return None if any("BY PERSON" in str(x.get("value", "")) for x in r["body"]) else r["token"]
    stale = not base and report_token()
    tab = add_step("Tab Trigger Home", b.perform("Log Screen", '"Home tab: " & $$HomeTab'))
    close = add_step("Close File", b.perform("Log Screen", '"flush"'), before="End Dev Time")
    todo = (["the ScreenUse table and scripts"] if base else []) + (["the per-person report"] if stale else []) + (["Home tab counting"] if tab else []) + (["a save when the file closes"] if close else []) \
        + ([f"counting on {len(triggers)} of {len(screens)} screens"] if triggers else [])
    if not todo:
        print("\nScreen Use is already in this file. Nothing to do."); return
    print("\nTo do: " + "; ".join(todo) + ".")
    if not a.apply:
        fm(base or tab + close + triggers or [{"op": "read:table"}], dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes."); return
    step("ScreenUse table and scripts", base)
    if stale: step("per-person report", [{"op": "update:script", "name": "Screen Use Report", "body": REPORT, "token": report_token()}])
    # read these two again: the token changes once the new scripts exist
    if tab: step("Home tab counting", add_step("Tab Trigger Home", b.perform("Log Screen", '"Home tab: " & $$HomeTab')))
    if close: step("save when the file closes", add_step("Close File", b.perform("Log Screen", '"flush"'), before="End Dev Time"))
    step(f"counting on {len(triggers)} screens", triggers)
    print("\nFinished. Counting starts the next time each person opens MEL2. To see the totals, run the script Screen Use Report.")


if __name__ == "__main__":
    main()
