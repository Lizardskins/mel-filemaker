#!/usr/bin/env python3
"""The monthly hosting fee adds itself at night, already marked Due.

  python3 hosting_auto.py <file> --username="Riley Barlow"            check, change nothing
  python3 hosting_auto.py <file> --username="Riley Barlow" --apply    make the changes

Run hosting_fee.py first. Live is for Riley to run, from a terminal. Safe to run again.
Two scripts change, in place: Add Hosting Fee marks its rows Due, and Daily Scripts (schedule MEL2 Daily) runs it first.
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

    scripts = {i["name"] for i in fm([{"op": "read:script", "flatten": True}])[0]["items"]}
    print("Opened", a.file)
    if "Add Hosting Fee" not in scripts:
        sys.exit("Stopped. The hosting fee is not in this file yet. Run hosting_fee.py first.")
    if "Daily Scripts" not in scripts:
        sys.exit("Stopped. The script Daily Scripts is not in this file.")
    fee, daily = fm([{"op": "read:script", "name": "Add Hosting Fee"}, {"op": "read:script", "name": "Daily Scripts"}])
    ops = []
    if "fieldData.ReadyDate" not in json.dumps(fee["body"]):
        ready = next(s for s in st.HOSTING if s.get("name") == "$ready")
        create = [s for s in fee["body"] if s["step"] == "Execute FileMaker Data API" and '"create"' in s["request"]]
        purpose = [s for s in fee["body"] if s["step"] == "#" and s.get("text", "").startswith("PURPOSE:")]
        if len(create) != 1 or len(purpose) != 1 or create[0]["request"].count('[ "fieldData.Billable"') != 1:
            sys.exit("Stopped. Add Hosting Fee has been changed by hand. Nothing was changed.")
        at = "/" + create[0]["uuid"]
        ops.append({"op": "update:script", "name": "Add Hosting Fee", "token": fee["token"], "edits": [
            {"op": "set", "path": "/" + purpose[0]["uuid"] + "/text", "value": st.HOSTING[0]["text"]},
            {"op": "insert", "path": at, "value": st.c("Due from the day it is added, so Tony can pay it without Riley approving it")},
            {"op": "insert", "path": at, "value": ready},
            {"op": "set", "path": at + "/request", "value": create[0]["request"].replace('[ "fieldData.Billable"', '[ "fieldData.ReadyDate" ; $ready ; JSONString ] ; [ "fieldData.Billable"')}]})
    if not any(s.get("script") == "Add Hosting Fee" for s in daily["body"]):
        first = next((s for s in daily["body"] if s["step"] == "Perform Script"), None)
        if not first:
            sys.exit("Stopped. Daily Scripts has been changed by hand. Nothing was changed.")
        ops.append({"op": "update:script", "name": "Daily Scripts", "token": daily["token"], "edits": [
            {"op": "insert", "path": "/" + first["uuid"], "value": s} for s in
            (st.c("The monthly hosting fee. It goes first because a later script can halt the whole run"), st.run("Add Hosting Fee"))]})
    if not ops:
        sys.exit("Already in the file. Nothing to do.")
    print("To change: " + ", ".join(o["name"] for o in ops) + ".")
    step(ops)
    print("All changes are in the file." if a.apply else "Check passed. Nothing was changed. Add --apply to make the changes.")


if __name__ == "__main__":
    main()
