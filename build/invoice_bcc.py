#!/usr/bin/env python3
"""Invoice "Email to Client": moves Tony and Dan from CC to BCC in the script Send Invoice to customer.

  python3 invoice_bcc.py <file> --username="Riley Barlow"            check, change nothing
  python3 invoice_bcc.py <file> --username="Riley Barlow" --apply    make the change

Live is for Riley to run, from a terminal, after a backup. Safe to run again. Changes only the CC and BCC of the two Send Mail steps.
"""
import argparse, json, os, subprocess, sys, tempfile
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
NAME = "Send Invoice to customer"
OLD_CC = 'Invoices::CCToEmail & "; " & " dan@midwestphysics.com; tony@midwestphysics.com"'
NEW_CC = "Invoices::CCToEmail"
BCC = '"tony@midwestphysics.com; dan@midwestphysics.com"'


def flat(calc):
    return " ".join(str(calc or "").split())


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

    def fm(op, dry=False):
        with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
            f.write(json.dumps(op, ensure_ascii=False) + "\n")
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
            for x in bad: print("  ERROR:", json.dumps(x.get("error"))[:700])
            if not bad: print("  ERROR: no clean finish.", r.stderr[-500:])
            sys.exit("Stopped. " + ("Nothing was changed." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        return next(x["result"] for x in rows if x.get("op"))

    script = fm({"op": "read:script", "name": NAME}, dry=True)
    print("Opened", a.file)
    mails = [s for s in script["body"] if s.get("stepID") == 63 and not s.get("disabled")]
    if len(mails) != 2: sys.exit(f"Stopped. Expected 2 Send Mail steps, found {len(mails)}. Nothing was changed.")
    edits = []
    for i, s in enumerate(mails, 1):
        cc, bcc = flat(s.get("cc")), flat(s.get("bcc"))
        if cc == NEW_CC and bcc == BCC: continue
        if cc != flat(OLD_CC) or bcc: sys.exit(f"Stopped. Send Mail {i} is not as expected. Nothing was changed.\n  CC: {cc}\n  BCC: {bcc}")
        edits += [{"op": "set", "path": f"/{s['uuid']}/cc", "value": NEW_CC}, {"op": "set", "path": f"/{s['uuid']}/bcc", "value": BCC}]
    if not edits:
        print("Tony and Dan are already BCC'd. Nothing to do."); return
    print(f"To do: move Tony and Dan from CC to BCC in {len(edits) // 2} Send Mail step(s).")
    op = {"op": "update:script", "name": NAME, "token": script["token"], "edits": edits}
    fm(op, dry=True)
    if not a.apply:
        print("Check passed. Nothing was changed. Add --apply to make the change."); return
    fm(op)
    after = [s for s in fm({"op": "read:script", "name": NAME}, dry=True)["body"] if s.get("stepID") == 63 and not s.get("disabled")]
    if any(flat(s.get("cc")) != NEW_CC or flat(s.get("bcc")) != BCC for s in after): sys.exit("The change did not read back as expected. Restore from the backup.")
    print("Finished. Both Send Mail steps now BCC Tony and Dan.")


if __name__ == "__main__":
    main()
