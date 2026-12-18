#!/usr/bin/env python3
"""A discount and a reason on each dev time line.

  python3 discount.py <file> --username="Riley Barlow"            check, change nothing
  python3 discount.py <file> --username="Riley Barlow" --apply    make the changes

Run hosting_fee.py first. Live is for Riley to run, from a terminal. Safe to run again.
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
    read = lambda n: fm([{"op": "read:script", "name": n}])[0]
    scripts, fields, page, rows, pay = fm([{"op": "read:script", "flatten": True}, {"op": "read:field", "table": "DevTime", "detail": True}, {"op": "read:layout", "name": st.ui.PAGE, "detail": True},
                                           {"op": "read:layout", "name": st.ROWS, "detail": True}, {"op": "read:script", "name": "Pay Dev Time"}])
    scripts = names(scripts)
    print("Opened", a.file)
    if "Add Hosting Fee" not in scripts or "FlatAmount" not in names(fields):
        sys.exit("Stopped. The hosting fee is not in this file yet. Run hosting_fee.py first.")
    charge = next(f for f in fields["items"] if f["name"] == "Charge")["calculation"]["text"]
    new_fields = [{"op": "create:field", "table": "DevTime", "name": n, "type": t, "comment": note} for n, t, note in st.DISCOUNT_FIELDS if n not in names(fields)]
    new_fields += [{"op": "create:field", "table": "DevTime", "name": n, "type": "text", "comment": note, "options": {"global": True}} for n, note in st.CARD_FIELDS if n not in names(fields)]
    new_charge = [] if "Discount" in charge else [{"op": "update:field", "table": "DevTime", "name": "Charge", "calculation": {"text": st.DISCOUNT_CHARGE, "context": "DevTime"}}]
    new_objects = [] if '"DevTime::Discount"' in json.dumps(rows["contents"]) else [{"op": "update:layout", "name": st.ROWS, "addObjects": [
        {"type": "field", "field": "DevTime::Discount", "bounds": {"left": 620, "top": 236, "width": 253, "height": 28}}]}]
    new_page = []
    if "Set Dev Time Discount" not in json.dumps(page["contents"]):
        parts = st.discount_page(page["contents"]["objects"])
        if not parts:
            sys.exit("Stopped. The Billing card on the Dev Time page has been changed by hand. Nothing was changed.")
        new_page = [{"op": "update:layout", "name": st.ui.PAGE, "updateObjects": parts[0], "addObjects": parts[1]}]
    bodies = {"Set Dev Time Discount": st.DISCOUNT, st.CARD_SCRIPT: st.DISCOUNT_CARD}
    make = [n for n in bodies if n not in scripts]
    card = st.CARD not in names(fm([{"op": "read:layout", "flatten": True}])[0])
    # empty: an earlier run stopped halfway. No New Window: the first version, which used a dialog box
    fill = [n for n in bodies if n in make or not (now := read(n)["body"]) or (n != st.CARD_SCRIPT and not any(s["step"] == "New Window" for s in now))]
    words = "$discount" not in json.dumps(pay["body"])
    if not (new_fields or new_charge or new_objects or new_page or fill or words or card):
        sys.exit("Already in the file. Nothing to do.")
    print(f"To add: {len(new_fields)} fields{', the discount card' if card else ''}, {len(fill)} scripts. To change: " + ", ".join(
        n for n, on in (("the Charge calculation", new_charge), ("a hidden layout", new_objects), ("the Billing card", new_page), ("Pay Dev Time", words)) if on) + ".")
    if not a.apply:
        step(new_fields)
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    step(new_fields)
    step(new_charge)
    step(new_objects)
    step([{"op": "create:script", "name": n, "body": [], "hidden": True} for n in make])
    if card:
        step([st.card_layout()] + [{"op": "update:privilegeSet", "name": s, "layouts": {"layouts": [{"name": st.CARD, "access": "noAccess"}]}} for s in st.SETS])
    for n in fill:
        step([{"op": "update:script", "name": n, "token": read(n)["token"], "body": bodies[n]}])
    if words:
        step([{"op": "update:script", "name": "Pay Dev Time", "token": read("Pay Dev Time")["token"], "body": st.PAY}])
    step(new_page)
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
