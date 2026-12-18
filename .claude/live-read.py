#!/usr/bin/python3
"""The only way Claude reads live MEL2. Takes an NDJSON ops file, allows read: and search: ops,
and runs them as a dry run so nothing is saved."""
import json, os, subprocess, sys

CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")

def no_dupes(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)

if len(sys.argv) != 2:
    sys.exit("usage: live-read.py <ops.ndjson>")
ops = []
with open(os.path.expanduser(sys.argv[1])) as f:
    for n, line in enumerate(f, 1):
        if not line.strip():
            continue
        try:
            op = json.loads(line, object_pairs_hook=no_dupes)
            verb = op["op"].split(":", 1)[0]
        except Exception as e:
            sys.exit("line %d refused: %s" % (n, e))
        if verb not in ("read", "search"):
            sys.exit("line %d refused: only read: and search: ops are allowed on live, got %r" % (n, op["op"]))
        ops.append(json.dumps(op))
r = subprocess.run([CLI, "--file=fmnet://fm.coyotedev.com/MEL2", "--username=AIAgentLive",
                    "--keychain", "--no-prompt", "--dry-run", "--timeout=280"],
                   input="".join(o + "\n" for o in ops), text=True)
sys.exit(r.returncode)
