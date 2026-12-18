#!/usr/bin/env python3
"""Adds the Audit Log search screen (Consultant Home > Admin > Audit Log) to a file that already has the new audit.

  python3 audit_log_migrate.py <file> --username="Riley Barlow"            check, change nothing
  python3 audit_log_migrate.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal, after a backup. Safe to run again: it only adds what is missing.
Admin and Admin Dan get to see ticket and asset changes (not dev time) on that screen only. Nothing is removed.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import audit_log as L
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")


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

    names = lambda r: {i["name"] for i in r["items"]}
    reads = [{"op": "read:table"}, {"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}, {"op": "read:privilegeSet", "detail": True},
             {"op": "read:valueList"}, {"op": "read:field", "table": "Audit"}, {"op": "read:field", "table": "Midwest Medical Physics"}]
    tables, scripts, layouts, sets, vls, afields, mmp = fm(reads, dry=True)
    print("Opened", a.file)
    scripts, vls, afields = names(scripts), names(vls), names(afields)
    count = {}
    for l in layouts["items"]: count[l["name"]] = count.get(l["name"], 0) + 1
    folders = {l.get("folder") for l in layouts["items"]}
    if "Audit" not in names(tables) or "Audit History" not in count: sys.exit("Stopped. The new audit is not in this file. Run audit_migrate.py first.")
    for n in ("Asset Detail", L.HOME):
        if count.get(n) != 1: sys.exit(f"Stopped. Expected one layout named {n}, found {count.get(n, 0)}.")
    if "Find ticket from home page" not in scripts: sys.exit("Stopped. This file has no script Find ticket from home page.")
    if "SearchTicketNumber" not in names(mmp): sys.exit("Stopped. Midwest Medical Physics has no SearchTicketNumber field.")
    sets = {s["name"]: s for s in sets["items"]}
    if not set(L.ADMINS + L.OTHERS) <= set(sets): sys.exit("Stopped. Missing privilege set: " + ", ".join(set(L.ADMINS + L.OTHERS) - set(sets)))

    new_fields = [o for o in L.fields if (o["op"] == "create:field" and o["name"] not in afields) or (o["op"] == "create:valueList" and o["name"] not in vls)]
    new_scripts = [o for o in L.scripts[:3] if o["name"] not in scripts]
    need_layout = "Audit Log" not in count
    layout = dict(L.layout, folder=L.layout["folder"] if L.layout["folder"] in folders else "")
    open_script = [o for o in L.scripts[3:] if o["name"] not in scripts]
    admin_audit = lambda s: next((t for t in s["records"].get("tables", []) if t["name"] == "Audit"), {})
    need_access = need_layout or any(admin_audit(sets[n]).get("view") != "limited" for n in L.ADMINS)

    home = fm([{"op": "read:layout", "name": L.HOME, "detail": True}], dry=True)[0]["contents"]["objects"]
    buttons = L.home_ops(home)
    dev = [{"op": "update:layout", "name": L.HOME, "updateObjects": [{"id": x["id"], "action": L.perform("Audit Log")}]}
           for o in home if o["type"] == "popoverButton" and o.get("text") == "Dev"
           for x in o["popover"]["objects"] if x.get("text") == "Audit Log" and (x.get("action") or {}).get("script") != "Audit Log"]

    todo = ([f"{len(new_fields)} new fields and value lists"] if new_fields else []) + ([f"{len(new_scripts) + len(open_script)} scripts"] if new_scripts or open_script else []) \
        + (["the Audit Log screen"] if need_layout else []) + (["admin access to ticket and asset changes"] if need_access else []) \
        + ([f"{len(buttons) // 2} Admin menu buttons"] if buttons else []) + (["point the Dev menu's Audit Log button at the new screen"] if dev else [])
    if not todo:
        print("\nThe Audit Log is already in this file. Nothing to do."); return
    print("\nTo do: " + "; ".join(todo) + ".")
    if not a.apply:
        fm(new_fields or [{"op": "read:table"}], dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes."); return
    step("fields and value lists", new_fields)
    step("search scripts", new_scripts)
    if need_layout:
        have = json.dumps(fm([{"op": "read:theme", "name": L.THEME}], dry=True)[0], ensure_ascii=False)
        text = json.dumps(layout, ensure_ascii=False)
        if "UI Kit - Muted Text" not in have: text = text.replace("UI Kit - Muted Text", "UI Kit - Field Label")
        missing = sorted({o["style"] for o in json.loads(text)["objects"] if o.get("style") and o["style"] not in have})
        if missing: sys.exit("Stopped. The theme has no style " + ", ".join(missing) + ". Nothing else was changed after the scripts.")
        step("Audit Log screen", [json.loads(text)])
    step("open script", open_script)
    if need_access: step("access for Admin and Admin Dan", L.access)
    step("Admin menu buttons", buttons)
    step("Dev menu button", dev)
    print("\nFinished. Open Consultant Home > Admin > Audit Log to try it.")


if __name__ == "__main__":
    main()
