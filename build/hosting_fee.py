#!/usr/bin/env python3
"""Monthly hosting fee as a row in dev time, paid through the same Pay button.

  python3 hosting_fee.py <file> --username="Riley Barlow"            check, change nothing
  python3 hosting_fee.py <file> --username="Riley Barlow" --apply    make the changes

Run stripe_pay.py first. Live is for Riley to run, from a terminal. Safe to run again.
The prices and the first month are in the script Add Hosting Fee: $30 for January 2027, $175 from February.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import stripe_scripts as st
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
                print("  ERROR:", x.get("op", "open"), "-", json.dumps(x.get("error"))[:700])
            if not bad:
                print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed in this step." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        for x in rows:
            for w in (x.get("result") or {}).get("warnings", []) if isinstance(x.get("result"), dict) else []:
                print("  note:", x.get("op"), "-", json.dumps(w)[:300])
        return [x["result"] for x in rows if x.get("op")]

    def step(ops):
        if ops:
            if not a.apply:
                fm(ops, dry=True)
            else:
                fm(ops, dry=True); fm(ops)

    names = lambda r: {i["name"] for i in r["items"]}
    scripts, layouts, fields = fm([{"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}, {"op": "read:field", "table": "DevTime", "detail": True}])
    scripts, layouts = names(scripts), names(layouts)
    print("Opened", a.file)
    if "Stripe Check Payment" not in scripts or st.ROWS not in layouts:
        sys.exit("Stopped. Stripe payments are not in this file yet. Run stripe_pay.py first.")
    charge = next(f for f in fields["items"] if f["name"] == "Charge")["calculation"]["text"]
    new_fields = [{"op": "create:field", "table": "DevTime", "name": n, "type": t, "comment": note} for n, t, note in st.HOSTING_FIELDS if n not in names(fields)]
    new_charge = [] if "FlatAmount" in charge else [{"op": "update:field", "table": "DevTime", "name": "Charge", "calculation": {"text": st.CHARGE, "context": "DevTime"}}]
    opened, pay, rows = fm([{"op": "read:script", "name": "Open Dev Time"}, {"op": "read:script", "name": "Pay Dev Time"}, {"op": "read:layout", "name": st.ROWS, "detail": True}])
    on_layout = json.dumps(rows["contents"]["objects"])
    to_place = [n for n in st.HOSTING_ON_LAYOUT if f'"DevTime::{n}"' not in on_layout]
    new_objects = [{"op": "update:layout", "name": st.ROWS, "addObjects": [
        {"type": "field", "field": f"DevTime::{n}", "bounds": {"left": 620, "top": 20 + i * 36, "width": 253, "height": 28}} for i, n in enumerate(to_place)]}] if to_place else []
    make = "Add Hosting Fee" not in scripts
    fill = make or not fm([{"op": "read:script", "name": "Add Hosting Fee"}])[0]["body"]            # an earlier run stopped halfway
    call, words = "Add Hosting Fee" not in json.dumps(opened["body"]), "$hosting" not in json.dumps(pay["body"])
    if not (new_fields or new_charge or new_objects or fill or call or words):
        sys.exit("Already in the file. Nothing to do.")
    print(f"To add: {len(new_fields)} fields{', the script Add Hosting Fee' if fill else ''}. To change: " + ", ".join(
        n for n, on in (("the Charge calculation", new_charge), ("a hidden layout", new_objects), ("Open Dev Time", call), ("Pay Dev Time", words)) if on) + ".")
    if not a.apply:
        step(new_fields)
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    step(new_fields)
    step(new_charge)
    step(new_objects)
    if make:
        step([{"op": "create:script", "name": "Add Hosting Fee", "body": [], "hidden": True}])
    read = lambda n: fm([{"op": "read:script", "name": n}])[0]
    if fill:
        step([{"op": "update:script", "name": "Add Hosting Fee", "token": read("Add Hosting Fee")["token"], "body": st.HOSTING}])
    if words:
        step([{"op": "update:script", "name": "Pay Dev Time", "token": read("Pay Dev Time")["token"], "body": st.PAY}])
    if call:
        now = read("Open Dev Time")
        at = next(s for s in now["body"] if s.get("script") == "Stripe Check Payment")
        step([{"op": "update:script", "name": "Open Dev Time", "token": now["token"], "edits": [
            {"op": "insert", "path": "/" + at["uuid"], "value": s} for s in (st.c("********The hosting fee of a month that has started********"), st.run("Add Hosting Fee"))]}])
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
