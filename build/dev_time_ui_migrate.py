#!/usr/bin/env python3
"""Put the Dev Time page, the readable table and the Dev popover into a MEL file. Checks only, unless --apply is given.

  python3 dev_time_ui_migrate.py <file> --username="Riley Barlow"            check, change nothing
  python3 dev_time_ui_migrate.py <file> --username="Riley Barlow" --apply    make the changes

Run dev_time_migrate.py first: this needs the DevTime table. Live is for Riley to run, from a terminal.
Safe to run again: finished steps are skipped.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dev_time_ui as ui
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--username", required=True)
    p.add_argument("--credentials-from")
    p.add_argument("--no-prompt", action="store_true")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    hosted = a.file.lower().startswith("fmnet") and "localhost" not in a.file.lower()
    if hosted and not a.file.lower().endswith("/mel2-dev"):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            sys.exit("Stopped. A live file can only be changed or checked by Riley, from a terminal.")
        if a.apply and input(f"This changes {a.file}. Type LIVE to go on: ").strip() != "LIVE":
            sys.exit("Stopped. Nothing was changed.")

    def fm(ops, dry=False):
        with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
            f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
        cmd = [CLI, "--file=" + a.file, "--username=" + a.username, "--keychain", "--no-prompt" if a.no_prompt else "--prompt"]
        if a.credentials_from:
            cmd.append("--credentials-from=" + a.credentials_from)
        if dry:
            cmd.append("--dry-run")
        try:
            r = subprocess.run(cmd + [f.name], capture_output=True, text=True)
        finally:
            os.unlink(f.name)
        rows = []
        for line in (r.stdout + "\n" + r.stderr).splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        bad = [x for x in rows if x.get("status") == "error" or x.get("type") == "fatal"]
        done = next((x for x in rows if x.get("type") == "summary"), None)
        if bad or not done or done.get("rolledBack"):
            for x in bad:
                print("  ERROR:", x.get("op", "open"), "-", (x.get("error") or {}).get("message"))
            if not bad:
                print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed by this step." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        return [x["result"] for x in rows if x.get("op")]

    names = lambda r: {i["name"] for i in r["items"]}
    tables, layouts, themes, scripts = fm([{"op": "read:table"}, {"op": "read:layout", "flatten": True}, {"op": "read:theme"}, {"op": "read:script", "flatten": True}])
    print("Opened", a.file)
    if "DevTime" not in names(tables) or ui.TABLE not in names(layouts):
        sys.exit("Stopped. The DevTime table is not in this file yet. Run dev_time_migrate.py first.")
    need = {"Home Button", "ScriptLog", "LoginLog", "AuditLog", "API_Log", "Consultant Home"} - names(scripts) - names(layouts)
    if need:
        sys.exit("Stopped. Not in this file: " + ", ".join(sorted(need)))
    parts = {"theme " + ui.THEME: ui.THEME in {t["displayName"] for t in themes["items"]}, "layout " + ui.PAGE: ui.PAGE in names(layouts),
             "script Open Dev Time": "Open Dev Time" in names(scripts), "script Select Dev Time Row": "Select Dev Time Row" in names(scripts)}
    have = [n for n, there in parts.items() if there]

    if not have:
        ops = ui.base_ops()
        fm(ops, dry=True)
        print(f"Step 1: styles, two fields, the Dev Time page, two scripts and access limits. Check passed ({len(ops)} changes).")
        if a.apply:
            fm(ops)
            print("Step 1 done.")
    elif len(have) == len(parts):
        print("Step 1: already in the file, skipped.")
    else:
        sys.exit("Stopped. Only part of step 1 is in the file: " + ", ".join(have))

    home, table = fm([{"op": "read:layout", "name": "Consultant Home", "detail": True}, {"op": "read:layout", "name": ui.TABLE, "detail": True}])
    try:
        ops = ui.home_ops(home) + ui.table_ops(table)
    except AssertionError as e:
        sys.exit(f"Stopped. {e} Step 2 was not run.")
    if not ops:
        print("Step 2: home page and table already updated, skipped.")
    elif a.apply or have:
        fm(ops, dry=True)
        if a.apply:
            fm(ops)
            print("Step 2 done: Dev popover, Tony's Dev Time button and the table's headings.")
        else:
            print("Step 2: Dev popover, Tony's Dev Time button and the table's headings. Check passed.")
    else:
        print("Step 2: the home page is as expected. It will be updated after step 1.")
    print("All changes are in the file." if a.apply else "Check only. Nothing was changed. Add --apply to make the changes.")


main()
