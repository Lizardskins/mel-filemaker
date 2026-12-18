#!/usr/bin/env python3
"""Adds MEL's new audit: dev time, tickets and assets are logged at every save, with a History button and Restore.

  python3 audit_migrate.py <file> --username="Riley Barlow"            check, change nothing
  python3 audit_migrate.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal, after a backup. Safe to run again: it only adds what is missing.
Does not touch the old audit, any dev time or Stripe script, or the Dev Time Review page. Afterwards run the script Audit Seed once in MEL2.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import audit_build as b
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
SCRIPTS = {"Audit Save": b.SAVE, "Audit Seed": b.SEED, "Audit Restore": b.RESTORE, "Audit History": b.HISTORY}
HELPERS = ["Audit"] + ["Audit " + t for t in b.TABLES]
# screen: left, distance below the top of the footer, anchors
SCREENS = {"Asset Ticket Detail": (320, 8, b.T), "Shielding Ticket Detail": (320, 7, b.T), "Area Survey Ticket Detail": (320, 5, b.T), "General Ticket Detail": (320, 7, b.T),
           "TJC Shielding Assessment": (320, 7, b.T), "Asset Detail": (336, 8, b.TL), "Asset Detail From Client": (336, 7, b.TL)}


def same(body, want):
    keys = ("condition", "name", "value", "script", "scriptName", "parameter", "request", "target", "result", "field", "layout", "layoutName")
    flat = lambda x: [[s.get("stepID"), {k: " ".join(str(s[k]).split()).lower() for k in keys if k in s}] for s in x if s.get("stepID") != 89]
    return flat(body) == flat(want)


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

    items = lambda r: {i["name"]: i for i in r["items"]}
    reads = [{"op": "read:table"}, {"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}, {"op": "read:fileOptions"}, {"op": "read:privilegeSet", "detail": True}]
    tables, scripts, layouts, options, sets = fm(reads, dry=True)
    tables, scripts = items(tables), items(scripts)
    by_name = {}
    for l in layouts["items"]: by_name.setdefault(l["name"], []).append(l)
    print("Opened", a.file)
    if not set(b.TABLES) <= set(tables): sys.exit("Stopped. This file has no " + ", ".join(set(b.TABLES) - set(tables)) + " table.")
    if "scriptLog" not in scripts: sys.exit("Stopped. This file has no scriptLog script.")
    got = fm([{"op": "read:field", "table": t, "detail": True} for t in b.TABLES], dry=True)
    fields = {t: items(r) for t, r in zip(b.TABLES, got)}
    log, skip = {}, {"DevTime": b.SKIP_DEVTIME, "Tickets": b.SKIP_TICKETS, "Assets": b.SKIP_ASSETS}
    for t, want in b.TABLES.items():
        log[t] = [f for f in want if f in fields[t]]
        missing = [f for f in want if f not in fields[t]]
        extra = [f for f in b.logged([x for x in fields[t].values() if "fieldType" in x], skip[t]) if f not in want]
        print(f"  {t}: {len(log[t])} fields logged" + (". Not in this file, so left out: " + ", ".join(missing) if missing else "") + (". New here and NOT logged: " + ", ".join(extra) if extra else ""))

    trigger = next((t for t in options["triggers"] if t["event"] == "OnWindowTransaction"), {})
    if trigger.get("script") not in (None, "", "Audit Save"): sys.exit(f"Stopped. The save trigger already runs {trigger['script']}.")
    custom = {s["name"] for s in sets["items"] if not s.get("builtIn")}
    if not set(b.CUSTOM_SETS) <= custom: sys.exit("Stopped. Missing privilege set: " + ", ".join(set(b.CUSTOM_SETS) - custom))
    if custom - set(b.CUSTOM_SETS) - {"DevTime API"}: sys.exit("Stopped. A privilege set this update does not know could see the log: " + ", ".join(custom - set(b.CUSTOM_SETS) - {"DevTime API"}))

    # what each stage still has to do
    has_base = "Audit" in tables
    present = [x for x in HELPERS if x in by_name] + [s for s in ("Audit Save", "Audit Seed", "Audit Restore") if s in scripts] + [t + "::AuditData" for t in b.TABLES if "AuditData" in fields[t]]
    if not has_base and present: sys.exit("Stopped. Part of the audit is here without its table: " + ", ".join(present))
    if has_base and len(present) != len(HELPERS) + 3 + len(b.TABLES): sys.exit("Stopped. The Audit table is here but the rest is not complete. Found only: " + ", ".join(present))
    base = []
    for o in b.ops:
        o = dict(o)
        if o["op"] == "create:field" and o["name"] == "AuditData": o["calculation"] = {"text": b.audit_data(o["table"], log[o["table"]]), "context": o["table"]}
        if o["op"] == "create:layout" and o["name"][6:] in log: o = b.plain(o["name"], o["name"][6:], ["PrimaryKey"] + log[o["name"][6:]])
        base.append(o)
    stale_fields, stale_scripts = [], []
    if has_base:
        for t in b.TABLES:
            want = b.audit_data(t, log[t])
            if "".join(fields[t]["AuditData"]["calculation"]["text"].split()).lower() != "".join(want.split()).lower():
                stale_fields.append({"op": "update:field", "table": t, "name": "AuditData", "calculation": {"text": want, "context": t}})
        have = [n for n in SCRIPTS if n in scripts]
        for n, r in zip(have, fm([{"op": "read:script", "name": n} for n in have], dry=True)):
            if not same(r["body"], SCRIPTS[n]): stale_scripts.append(n)
    need_card = "Audit History" not in by_name
    if need_card != ("Audit History" not in scripts): sys.exit("Stopped. Only half of the History card is here.")

    buttons = []
    for name, (left, below, anchors) in SCREENS.items():
        found = by_name.get(name, [])
        if len(found) != 1: sys.exit(f"Stopped. Expected one layout named {name}, found {len(found)}.")
    detail = fm([{"op": "read:layout", "id": by_name[n][0]["id"], "detail": True} for n in SCREENS], dry=True)
    for (name, (left, below, anchors)), l in zip(SCREENS.items(), detail):
        objs = l["contents"]["objects"]
        if any((o.get("action") or {}).get("script") == "Audit History" for o in objs): continue
        foot = next((x for x in l["parts"] if x["type"] == "footer"), None)
        if not foot: sys.exit(f"Stopped. {name} has no footer.")
        top = foot["offset"] + below
        hit = [o for o in objs if o.get("hideCondition") != "1" and o["bounds"]["top"] < top + 25 and o["bounds"]["top"] + o["bounds"]["height"] > top and o["bounds"]["left"] < left + 90 and o["bounds"]["left"] + o["bounds"]["width"] > left]
        if hit: sys.exit(f"Stopped. Something already sits where the History button goes on {name}.")
        new = json.loads(json.dumps(b.buttons[0]["addObjects"][0])); new["bounds"] = b.box(left, top, 90, 25); new["anchors"] = anchors
        buttons.append({"op": "update:layout", "id": l["id"], "addObjects": [new]})
    need_trigger = trigger.get("script") != "Audit Save"

    if has_base:
        counts = fm([{"op": "evaluate:calculation", "calculation": f'ExecuteSQL ( "SELECT COUNT ( * ) FROM {t}" ; "" ; "" )'} for t in b.TABLES]
                    + [{"op": "evaluate:calculation", "calculation": 'ExecuteSQL ( "SELECT TableName, COUNT ( * ) FROM Audit WHERE \\"Action\\" = \'Start\' GROUP BY TableName" ; "=" ; "|" )'}], dry=True)
        start = dict(x.split("=") for x in counts[-1]["value"].split("|") if "=" in x)
        for t, n in zip(b.TABLES, counts): print(f"  {t}: {n['value']} records, {start.get(t, 0)} starting copies")
    todo = ([] if has_base else ["the Audit table, logged fields and scripts"]) + (["the History card"] if need_card else []) + ([f"{len(buttons)} History buttons"] if buttons else []) \
        + (["updated field lists: " + ", ".join(x["table"] for x in stale_fields)] if stale_fields else []) + (["updated scripts: " + ", ".join(stale_scripts)] if stale_scripts else []) + (["the save trigger"] if need_trigger else [])
    if not todo:
        print("\nThe audit is already in this file. Nothing to do."); return
    print("\nTo do: " + "; ".join(todo) + ".")
    if not a.apply:
        fm(([] if has_base else base) + (buttons if has_base and not need_card else []) or [{"op": "read:table"}], dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes."); return
    if not has_base: step("Audit table, logged fields and scripts", base)
    step("field lists", stale_fields)
    for n in stale_scripts:
        step(n, [{"op": "update:script", "name": n, "body": SCRIPTS[n], "token": fm([{"op": "read:script", "name": n}], dry=True)[0]["token"]}])
    if need_card:
        styles = json.dumps(fm([{"op": "read:theme", "name": b.THEME}], dry=True)[0])
        card = json.loads(json.dumps(b.card) if "UI Kit - Muted Text" in styles else json.dumps(b.card).replace("UI Kit - Muted Text", "UI Kit - Field Label"))
        step("History card", card)
    step("History buttons", buttons)
    if need_trigger: step("save trigger, the audit is now on", b.trigger)
    print("\nFinished. Now open the file and run the script Audit Seed once. It runs on the server for a few minutes. Run this check again afterwards to see the number of starting copies.")


if __name__ == "__main__":
    main()
