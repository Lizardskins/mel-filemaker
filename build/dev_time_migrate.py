#!/usr/bin/env python3
"""Put MEL's dev time changes into a MEL file. Checks only, unless --apply is given.

  python3 dev_time_migrate.py <file> --username="Riley Barlow"            check, change nothing
  python3 dev_time_migrate.py <file> --username="Riley Barlow" --apply    make the changes

<file> is fmnet://fm.coyotedev.com/MEL2 for live. Live is for Riley to run, from a terminal: the script
refuses live without one and asks for a typed confirmation before --apply. The password is asked for in a
FileMaker window or read from the Keychain; it is never typed here. Safe to run again: finished steps are skipped.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dev_time_scripts as d
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
SETS = ("Consultant", "Billing", "Admin", "Admin Dan")
LAYOUTS = ("DevTime", "DevTimeQuery", "DevTimeBlank")


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def additive_ops():
    ops = load("21_dev_time.ndjson")
    at = next(i for i, o in enumerate(ops) if o.get("name") == "Hours")
    ops[at]["calculation"]["text"] = d.HOURS
    ops.insert(at, d.OVERLAP)
    later = {o["name"]: o["addObjects"] for o in load("27_dev_time_live_store.ndjson") if o["op"] == "update:layout"}
    for o in ops:
        if o["op"] == "create:layout" and o["name"] in later:
            o["objects"] += later[o["name"]]
        if o["op"] == "create:layout" and o["name"] == "DevTime":
            o["geometry"]["baseWidth"] = 1344
    ops += load("25_dev_time_access.ndjson")
    ops += [d.API_SET, {"op": "create:script", "name": "DevTime Request", "hidden": True, "body": d.REQUEST}]
    return ops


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
    tables, layouts, sets, scripts, start, end = fm([
        {"op": "read:table"}, {"op": "read:layout", "flatten": True}, {"op": "read:privilegeSet"},
        {"op": "read:script", "flatten": True}, {"op": "read:script", "name": "Start Dev Time"}, {"op": "read:script", "name": "End Dev Time"}])
    print("Opened", a.file)
    parts = {"table DevTime": "DevTime" in names(tables), "script DevTime Request": "DevTime Request" in names(scripts),
             "privilege set DevTime API": "DevTime API" in names(sets), **{f"layout {l}": l in names(layouts) for l in LAYOUTS}}
    have = [n for n, there in parts.items() if there]
    missing = [s for s in SETS if s not in names(sets)]
    if missing:
        sys.exit("Stopped. These privilege sets are not in the file: " + ", ".join(missing))

    def state(script, param):
        steps = [s for s in script["body"] if s["stepID"] != 89]
        if [s["stepID"] for s in steps] == [68, 111, 70] and f"TimeKeeping.fmp12?script={param}" in steps[1].get("url", ""):
            return "old"
        return "new" if any(s.get("script") == "DevTime Request" for s in steps) else "unknown"

    states = [state(start, "newTime"), state(end, "endTime")]
    if "unknown" in states:
        sys.exit("Stopped. Start Dev Time or End Dev Time is not the version this replaces. Nothing was changed.")

    if not have:
        ops = additive_ops()
        fm(ops, dry=True)
        print(f"Step 1: new table, 3 layouts, access limits, API privilege set and request script. Check passed ({len(ops)} changes).")
        if a.apply:
            fm(ops)
            print("Step 1 done.")
    elif len(have) == len(parts):
        print("Step 1: already in the file, skipped.")
    else:
        sys.exit("Stopped. Only part of step 1 is in the file: " + ", ".join(have))

    if states == ["new", "new"]:
        print("Step 2: Start Dev Time and End Dev Time already updated, skipped.")
    elif a.apply or have:
        start, end = fm([{"op": "read:script", "name": "Start Dev Time"}, {"op": "read:script", "name": "End Dev Time"}])
        ops = [{"op": "update:script", "name": r["name"], "token": r["token"], "body": b} for r, b in ((start, d.START), (end, d.END_))]
        fm(ops, dry=True)
        if a.apply:
            fm(ops)
            print("Step 2 done: Start Dev Time and End Dev Time now use DevTime instead of TimeKeeping.")
        else:
            print("Step 2: Start Dev Time and End Dev Time. Check passed.")
    else:
        print("Step 2: Start Dev Time and End Dev Time will be updated after step 1.")
    print("All changes are in the file." if a.apply else "Check only. Nothing was changed. Add --apply to make the changes.")


main()
