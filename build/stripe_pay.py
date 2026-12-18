#!/usr/bin/env python3
"""Online payment for dev time through Stripe.

  python3 stripe_pay.py <file> --username="Riley Barlow"            check, change nothing
  python3 stripe_pay.py <file> --username="Riley Barlow" --apply    make the changes

Run dev_time_pay.py first. Live is for Riley to run, from a terminal. Safe to run again.
It never reads or writes a Stripe key: afterwards Riley enters the key in FileMaker (script Stripe Set Key).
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
    scripts, layouts, tables = fm([{"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}, {"op": "read:table"}])
    scripts, layouts, tables = names(scripts), names(layouts), names(tables)
    print("Opened", a.file)
    if not {"Pay Dev Time", "Set Dev Time Status", "Open Dev Time", "Dev Time Totals"} <= scripts or "DevTimeQuery" not in layouts:
        sys.exit("Stopped. The payment tracking is not in this file yet. Run dev_time_pay.py first.")
    theme, pay, status, opened = fm([{"op": "read:layout", "name": "DevTimeQuery", "detail": True}] + [{"op": "read:script", "name": n} for n in ("Pay Dev Time", "Set Dev Time Status", "Open Dev Time")])
    theme = theme["theme"]["name"] if isinstance(theme.get("theme"), dict) else theme["theme"]
    has = lambda s: "Stripe " in json.dumps(s["body"])

    # 1. table, 2. layouts and access, 3. new scripts (empty first, because they call each other), 4. the three existing scripts
    new_table = [] if st.TABLE in tables else st.table_ops()
    new_layouts = [o for o in st.layout_ops(theme) if o["name"] not in layouts]
    there = [n for n, _ in st.NEW_SCRIPTS if n in scripts]
    empty = {n for n, s in zip(there, fm([{"op": "read:script", "name": n} for n in there]) if there else []) if not s["body"]}   # an earlier run stopped halfway
    missing = [(n, b) for n, b in st.NEW_SCRIPTS if n not in scripts or n in empty]
    def script_edits(pay, status, opened):
      edits = []
      if not has(pay):
          edits.append({"op": "update:script", "name": "Pay Dev Time", "token": pay["token"], "body": st.PAY})
      if not has(status):
          body, ins = status["body"], []
          for field, value in (("PaidDate", "Get ( CurrentDate )"), ("ReadyDate", '""')):      # marked paid by hand, then back to review
              at = next(i for i, s in enumerate(body) if s["step"] == "Set Field" and s["field"] == "DevTime::" + field and s["value"] == value)
              ins += [{"op": "insert", "path": "/" + body[at]["uuid"], "value": s} for s in st.CLOSE_PAGE]
          edits.append({"op": "update:script", "name": "Set Dev Time Status", "token": status["token"], "edits": ins})
      if not has(opened):
          at = next(s for s in opened["body"] if s["step"] == "Go to Layout")
          edits.append({"op": "update:script", "name": "Open Dev Time", "token": opened["token"], "edits": [{"op": "insert", "path": "/" + at["uuid"], "value": s} for s in st.CHECK_FIRST]})
      return edits

    edits = script_edits(pay, status, opened)
    if not (new_table or new_layouts or missing or edits):
        sys.exit("Already in the file. Nothing to do.")
    print(f"To add: {'the Stripe settings table, ' if new_table else ''}{len(new_layouts)} hidden layouts, {len(missing)} scripts. To change: {len(edits)} scripts.")
    if not a.apply:
        step(new_table)
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    step(new_table)
    step(new_layouts)
    if new_layouts:
        step(st.access_ops())
    step([{"op": "create:script", "name": n, "body": [], "hidden": True} for n, _ in missing if n not in empty])
    if missing:
        made = fm([{"op": "read:script", "name": n} for n, _ in missing])
        step([{"op": "update:script", "name": n, "token": m["token"], "body": b} for (n, b), m in zip(missing, made)])
    if edits:       # read again: the steps above made the first read out of date
        step(script_edits(*fm([{"op": "read:script", "name": n} for n in ("Pay Dev Time", "Set Dev Time Status", "Open Dev Time")])))
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
