#!/usr/bin/env python3
"""Two throwaway local files to test the shared dev time line, so no test ever reaches live.

  python3 shared_line_testfiles.py make <an updated copy of MEL2.fmp12>   build DTLive.fmp12 and DTDev.fmp12
  python3 shared_line_testfiles.py lines                                  show DTLive's test lines (close both files first)

DTLive stands in for live MEL2 and DTDev for MEL2-Dev. The given copy must already have shared_line.py applied.
"""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile
FOLDER = os.path.expanduser("~/Developer/FileMakerDevelopment/DevTimeTest")
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")


def fm(file, ops):
    with tempfile.NamedTemporaryFile("w", suffix=".ndjson", delete=False, encoding="utf-8") as f:
        f.write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
    try:
        r = subprocess.run([CLI, "--file=" + os.path.join(FOLDER, file + ".fmp12"), "--username=AIAgent", "--keychain",
                            "--credentials-from=fmnet://localhost/MEL2", "--no-prompt", f.name], capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    rows = [json.loads(x) for x in (r.stdout + r.stderr).splitlines() if x.startswith("{")]
    done = next((x for x in rows if x.get("type") == "summary"), None)
    if not done or done.get("errors") or done.get("rolledBack"):
        sys.exit("Stopped: " + (r.stdout + r.stderr)[:900])
    return [x["result"] for x in rows if x.get("op")]


def make(source):
    os.makedirs(FOLDER, exist_ok=True)
    for name in ("DTLive", "DTDev"):
        path = os.path.join(FOLDER, name + ".fmp12")
        if os.path.exists(path):
            os.remove(path)
        shutil.copyfile(source, path)
        fm(name, [{"op": "update:externalDataSource", "name": "MEL2 Live", "paths": ["file:DTLive"]}])
        request = fm(name, [{"op": "read:script", "name": "DevTime Request"}])[0]
        step = next(s for s in request["body"] if s.get("name") == "$liveFile")
        fm(name, [{"op": "update:script", "name": "DevTime Request", "token": request["token"],
                   "edits": [{"op": "set", "path": f"/{step['uuid']}/value", "value": '"DTLive"', "expect": step["value"]}]}])
        opened = fm(name, [{"op": "read:script", "name": "Open File"}])[0]
        titles = [{"op": "set", "path": f"/{x['uuid']}/title", "value": "Get ( FileName )"} for x in opened["body"] if x.get("step") == "Set Window Title"]
        if titles:
            fm(name, [{"op": "update:script", "name": "Open File", "token": opened["token"], "edits": titles}])
        print("made", path)
    with open(os.path.join(FOLDER, "made.txt"), "w") as f:
        f.write(dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


def lines():
    sql = ('ExecuteSQL ( "SELECT FileName, StartTS, EndTS, Hours, Charge, Billable, OverlapHours, OpenFiles, WorkCompleted FROM DevTime '
           "WHERE FlatAmount IS NULL AND CreationTimestamp >= TIMESTAMP '{since}' ORDER BY StartTS\" ; \"|~|\" ; \"|^|\" )")
    since = open(os.path.join(FOLDER, "made.txt")).read()
    text = fm("DTLive", [{"op": "evaluate:calculation", "calculation": sql.replace("{since}", since)}])[0]["value"]
    if not text or text == "?":
        print("No test lines." if not text else "Could not read the lines.")
        return
    for line in text.split("|^|"):
        file, start, end, hours, charge, billable, overlap, open_files, note = line.split("|~|")
        print(f"{file:<14} {start[11:]} to {end[11:] or 'RUNNING':<8} hours {hours or '-':<5} ${charge or 0:<6} billable {billable:<3} "
              f"already counted {overlap or 0:<5} open in [{', '.join(open_files.split())}]  note: {' / '.join(note.splitlines())}")


if __name__ == "__main__":
    make(sys.argv[2]) if sys.argv[1:2] == ["make"] else lines()
