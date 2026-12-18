#!/usr/bin/env python3
"""One shared dev time line for every MEL file open on a computer.

  python3 shared_line.py <file> --username="Riley Barlow"            check, change nothing, list overlapping unpaid lines
  python3 shared_line.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal. Safe to run again. Does not touch the Charge calculation or hosting fee lines.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dev_time_scripts as s
import dev_time_ui as ui
from dev_time_scripts import c, sv, iff, ELSE, END, ex, INIT, DEVICE, NOW
CLI = os.path.expanduser("~/Library/Application Support/ADK/fm-cli/fm-cli")
CARD = "Dev Time Note"
ROWS = "DevTimeQuery"
SETS = ("Consultant", "Billing", "Admin", "Admin Dan")
CRASH_NOTE = "Closed automatically: FileMaker quit before this session was closed."

LOOP = {"stepID": 71, "step": "Loop"}
ENDLOOP = {"stepID": 73, "step": "End Loop"}
COMMIT = {"stepID": 75, "step": "Commit Records/Requests", "withDialog": False}
CLOSE = {"stepID": 121, "step": "Close Window", "window": "current"}


def exitif(x): return {"stepID": 72, "step": "Exit Loop If", "condition": x}
def run(script, param=None): return {"stepID": 1, "step": "Perform Script", "script": script, **({"parameter": param} if param else {})}
def setf(f, v): return {"stepID": 76, "step": "Set Field", "field": "DevTime::" + f, "value": v}
def get(src, path): return f'JSONGetElement ( {src} ; "{path}" )'
def ok(src): return f'JSONGetElement ( {src} ; "messages[0].code" ) = "0"'
def obj(*parts): return 'JSONSetElement ( "{}" ;\n' + " ;\n".join(f'[ "{k}" ; {v} ; {t} ]' for k, v, t in parts) + "\n)"
S, N = "JSONString", "JSONNumber"
def api(var, request): return [run("DevTime Request", request), sv(var, "Get ( ScriptResult )")]


def head(purpose, param, returns="1"):
    return [c("PURPOSE: " + purpose), c("Start, End Context: Any, Any"), c("2026-12-12, RB, Created script."),
            c("Parameter: " + param), c("Returns: " + returns), c(), *INIT]


# ---------- start ----------
START = head("Start a dev time line, or join the one already running on this computer. Called by Open File.", "none") + [
    iff("(" + DEVICE + ") and IsEmpty ( $$DEV_TIME_RECORD_ID )"),
    c("********Which files are open now. Read before the first call to live, which opens live hidden********"),
    sv("$open", "DatabaseNames"),
    sv("$me", "Get ( FileName )"),
    sv("$now", NOW),
    c("$$DEV_TIME_SHARED is set only here. It stays empty while live MEL2 has no shared-line fields yet"),
    sv("$$DEV_TIME_SHARED", '""'),
    c("********Lines still running on this computer********"),
    *api("$found", obj(("action", '"read"', S), ("query[0].DeviceID", '"==" & Get ( PersistentID )', S),
                       ("query[0].EndTS", '"="', S), ("query[0].OpenFiles", '"*"', S))),
    sv("$join", '""'),
    iff(ok("$found")),
    sv("$count", 'ValueCount ( JSONListKeys ( $found ; "response.data" ) )'),
    sv("$i", "0"),
    LOOP, exitif("$i ≥ $count"),
    sv("$row", 'JSONGetElement ( $found ; "response.data[" & $i & "]" )'),
    sv("$files", get("$row", "fieldData.OpenFiles")),
    c("Files on the line that are still open. This file has only just opened, so its own entry is left over"),
    sv("$others", 'Let ( ~o = FilterValues ( $files ; $open ) ; While ( [ ~i = 1 ; ~n = ValueCount ( ~o ) ; ~out = "" ] ; ~i ≤ ~n ; [ ~v = GetValue ( ~o ; ~i ) ; ~out = If ( ~v = $me ; ~out ; List ( ~out ; ~v ) ) ; ~i = ~i + 1 ] ; ~out ) )'),
    iff("not IsEmpty ( $others ) and IsEmpty ( $join )"),
    sv("$join", get("$row", "recordId")),
    sv("$joinStart", get("$row", "fieldData.StartTS")),
    sv("$joinFiles", "List ( $others ; $me )"),
    sv("$joinNames", get("$row", "fieldData.FileName")),
    ELSE,
    c("********Nothing that had this line open is open any more: end it when it was last known to be alive********"),
    run("Dev Time Finish Line", obj(("recordId", get("$row", "recordId"), S), ("start", get("$row", "fieldData.StartTS"), S),
                                    ("end", f'If ( IsEmpty ( {get("$row", "fieldData.LastSeenTS")} ) ; {get("$row", "fieldData.StartTS")} ; {get("$row", "fieldData.LastSeenTS")} )', S),
                                    ("note", f'List ( {get("$row", "fieldData.WorkCompleted")} ; "{CRASH_NOTE}" )', S), ("shared", "1", N))),
    END,
    sv("$i", "$i + 1"),
    ENDLOOP,
    END,
    c("********Join the running line********"),
    iff("not IsEmpty ( $join )"),
    *api("$result", obj(("action", '"update"', S), ("recordId", "$join", S), ("fieldData.OpenFiles", "$joinFiles", S), ("fieldData.LastSeenTS", "$now", S),
                        ("fieldData.FileName", 'If ( PatternCount ( " + " & $joinNames & " + " ; " + " & $me & " + " ) ; $joinNames ; $joinNames & " + " & $me )', S))),
    iff(ok("$result")),
    sv("$$DEV_TIME_RECORD_ID", "$join"),
    sv("$$DEV_TIME_START", "$joinStart"),
    sv("$$DEV_TIME_SHARED", "1"),
    END,
    ELSE,
    c("********No line is running: start one********"),
    *api("$result", obj(("action", '"create"', S), ("fieldData.StartTS", "$now", S), ("fieldData.FileName", "$me", S), ("fieldData.DeviceID", "Get ( PersistentID )", S),
                        ("fieldData.OpenFiles", "$me", S), ("fieldData.LastSeenTS", "$now", S))),
    iff(ok("$result")),
    sv("$$DEV_TIME_SHARED", "1"),
    ELSE,
    c("102 is a missing field: live MEL2 has not had this update yet, so record the session the old way"),
    iff(get("$result", "messages[0].code") + ' = "102"'),
    *api("$result", obj(("action", '"create"', S), ("fieldData.StartTS", "$now", S), ("fieldData.FileName", "$me", S), ("fieldData.DeviceID", "Get ( PersistentID )", S))),
    END,
    END,
    iff(ok("$result")),
    sv("$$DEV_TIME_RECORD_ID", get("$result", "response.recordId")),
    sv("$$DEV_TIME_START", "$now"),
    ELSE,
    s.dlg('"Dev time did not start: " & ' + get("$result", "messages[0].message")),
    END,
    END,
    END,
    ex('"1"')]

# ---------- finish a line ----------
OVERLAP_CALC = '''If ( JSONGetElement ( $others ; "messages[0].code" ) ≠ "0" ; 0 ;
While ( [
~s = GetAsNumber ( GetAsTimestamp ( $start ) ) ;
~e = GetAsNumber ( GetAsTimestamp ( $end ) ) ;
~n = ValueCount ( JSONListKeys ( $others ; "response.data" ) ) ;
~i = 0 ; ~total = 0
] ;
~i < ~n ;
[
~row = JSONGetElement ( $others ; "response.data[" & ~i & "]" ) ;
~from = Max ( ~s ; GetAsNumber ( GetAsTimestamp ( JSONGetElement ( ~row ; "fieldData.StartTS" ) ) ) ) ;
~to = Min ( ~e ; GetAsNumber ( GetAsTimestamp ( JSONGetElement ( ~row ; "fieldData.EndTS" ) ) ) ) ;
~total = ~total + If ( JSONGetElement ( ~row ; "recordId" ) ≠ $recordId and ~to > ~from ; ~to - ~from ; 0 ) ;
~i = ~i + 1
] ;
Round ( ~total / 3600 ; 2 )
) )'''

FINISH = head("End one dev time line: save the end time and take off time another billable line already covers.",
              "JSON with recordId, start, end, note (optional, replaces WorkCompleted), shared (1 when live has the shared-line fields)", "the Data API response") + [
    sv("$sp", "Get ( ScriptParameter )"),
    sv("$recordId", get("$sp", "recordId")), sv("$start", get("$sp", "start")), sv("$end", get("$sp", "end")),
    c("********Time already on another billable line, from any of Riley's computers********"),
    *api("$others", obj(("action", '"read"', S), ("query[0].EndTS", '">=" & $start', S), ("query[0].Billable", '"==Yes"', S))),
    sv("$overlap", OVERLAP_CALC),
    sv("$update", obj(("action", '"update"', S), ("recordId", "$recordId", S), ("fieldData.EndTS", "$end", S), ("fieldData.OverlapHours", "$overlap", N))),
    iff(get("$sp", "shared") + " = 1"),
    sv("$update", 'JSONSetElement ( $update ; "fieldData.OpenFiles" ; "" ; JSONString )'),
    END,
    iff(f'not IsEmpty ( {get("$sp", "note")} )'),
    sv("$update", f'JSONSetElement ( $update ; "fieldData.WorkCompleted" ; {get("$sp", "note")} ; JSONString )'),
    END,
    *api("$result", "$update"),
    ex("$result")]

# ---------- end ----------
END_ = head("This file is closing. Leave the shared line if another MEL file still has it open, otherwise end it, then ask what was done. Called by Close File.", "none") + [
    iff("(" + DEVICE + ") and not IsEmpty ( $$DEV_TIME_RECORD_ID )"),
    sv("$open", "DatabaseNames"),
    sv("$me", "Get ( FileName )"),
    sv("$now", NOW),
    *api("$line", obj(("action", '"read"', S), ("recordId", "$$DEV_TIME_RECORD_ID", S))),
    iff(f'not ( {ok("$line")} )'),
    s.dlg('"The end time was not saved: " & ' + get("$line", "messages[0].message")),
    ELSE,
    sv("$ended", f'not IsEmpty ( {get("$line", "response.data[0].fieldData.EndTS")} )'),
    sv("$others", f'Let ( ~o = FilterValues ( {get("$line", "response.data[0].fieldData.OpenFiles")} ; $open ) ; While ( [ ~i = 1 ; ~n = ValueCount ( ~o ) ; ~out = "" ] ; ~i ≤ ~n ; [ ~v = GetValue ( ~o ; ~i ) ; ~out = If ( ~v = $me ; ~out ; List ( ~out ; ~v ) ) ; ~i = ~i + 1 ] ; ~out ) )'),
    sv("$last", "not $ended and IsEmpty ( $others )"),
    c("********Save first, so nothing is lost if the question is never answered********"),
    iff("$last"),
    run("Dev Time Finish Line", obj(("recordId", "$$DEV_TIME_RECORD_ID", S), ("start", "$$DEV_TIME_START", S), ("end", "$now", S), ("note", '""', S), ("shared", "If ( $$DEV_TIME_SHARED = 1 ; 1 ; 0 )", N))),
    sv("$result", "Get ( ScriptResult )"),
    iff(f'not ( {ok("$result")} )'),
    s.dlg('"The end time was not saved: " & ' + get("$result", "messages[0].message")),
    END,
    {"stepID": 125, "step": "Else If", "condition": "not $ended and $$DEV_TIME_SHARED = 1"},
    *api("$result", obj(("action", '"update"', S), ("recordId", "$$DEV_TIME_RECORD_ID", S), ("fieldData.OpenFiles", "$others", S), ("fieldData.LastSeenTS", "$now", S))),
    END,
    c("********Ask what was done********"),
    run("Dev Time Note", obj(("message", 'If ( $last ; "What did you work on?" ; "What did you work on in " & $me & "? The time keeps running in your other file." )', S), ("last", "If ( $last ; 1 ; 0 )", N))),
    sv("$answer", "Get ( ScriptResult )"),
    sv("$work", f'Trim ( {get("$answer", "note")} )'),
    sv("$choice", get("$answer", "choice")),
    iff("not IsEmpty ( $work ) or $choice = \"nobill\""),
    c("The other file may have added its own note since the first read"),
    *api("$line", obj(("action", '"read"', S), ("recordId", "$$DEV_TIME_RECORD_ID", S))),
    sv("$names", get("$line", "response.data[0].fieldData.FileName")),
    sv("$before", get("$line", "response.data[0].fieldData.WorkCompleted")),
    sv("$update", obj(("action", '"update"', S), ("recordId", "$$DEV_TIME_RECORD_ID", S))),
    iff("not IsEmpty ( $work )"),
    sv("$update", 'JSONSetElement ( $update ; "fieldData.WorkCompleted" ; List ( $before ; If ( PatternCount ( $names ; " + " ) ; $me & ": " ; "" ) & $work ) ; JSONString )'),
    END,
    c("Billable or not is asked only when the line ends, and counts for the whole line"),
    iff('$choice = "nobill" or $choice = "bill"'),
    sv("$update", 'JSONSetElement ( $update ; "fieldData.Billable" ; If ( $choice = "nobill" ; "No" ; "Yes" ) ; JSONString )'),
    END,
    *api("$result", "$update"),
    iff(f'not ( {ok("$result")} )'),
    s.dlg('"The work note was not saved: " & ' + get("$result", "messages[0].message")),
    END,
    END,
    END,
    sv("$$DEV_TIME_RECORD_ID", '""'), sv("$$DEV_TIME_START", '""'), sv("$$DEV_TIME_SHARED", '""'),
    END,
    ex('"1"')]

# ---------- heartbeat ----------
BEAT = head("Note that this session is still alive, every five minutes. A line left behind by a crash ends at the last note.", "none") + [
    iff("not IsEmpty ( $$DEV_TIME_RECORD_ID ) and $$DEV_TIME_SHARED = 1"),
    sv("$now", NOW),
    *api("$result", obj(("action", '"update"', S), ("recordId", "$$DEV_TIME_RECORD_ID", S), ("fieldData.LastSeenTS", "$now", S))),
    END,
    ex('"1"')]

# ---------- the note card ----------
NOTE = head("Show the dev time note card and wait for an answer.", "JSON with message and last (1 when the line is ending)", "JSON with choice (save, bill or nobill) and note") + [
    sv("$sp", "Get ( ScriptParameter )"),
    sv("$$DEV_TIME_ASK", get("$sp", "message")),
    sv("$$DEV_TIME_LAST", get("$sp", "last")),
    sv("$$DEV_TIME_CHOICE", '""'),
    setf("NoteEntry", '""'),
    {"stepID": 122, "step": "New Window", "layout": CARD, "name": '"Dev Time"', "width": "480", "height": "300", "style": {"type": "card", "closeButton": False, "dimParentWindow": True}},
    iff(f'Get ( LayoutName ) ≠ "{CARD}"'), ex('""'), END,
    {"stepID": 17, "step": "Go to Field", "field": "DevTime::NoteEntry", "selectPerform": False},
    c("The card's buttons set $$DEV_TIME_CHOICE and resume this script"),
    LOOP,
    {"stepID": 62, "step": "Pause/Resume Script", "mode": "indefinitely"},
    exitif(f'not IsEmpty ( $$DEV_TIME_CHOICE ) or Get ( LayoutName ) ≠ "{CARD}"'),
    ENDLOOP,
    COMMIT,
    sv("$note", "DevTime::NoteEntry"),
    iff(f'Get ( LayoutName ) = "{CARD}"'), CLOSE, END,
    ex(obj(("choice", "$$DEV_TIME_CHOICE", S), ("note", "$note", S)))]

BUTTON = head("A button on the dev time note card.", "save, bill or nobill") + [
    sv("$$DEV_TIME_CHOICE", "Get ( ScriptParameter )"),
    ex('"1"')]

TIMER = {"stepID": 148, "step": "Install OnTimer Script", "script": "Dev Time Heartbeat", "interval": "300"}

# MEL2-Dev only: it saves to live, so it chooses the store on every call and closes live again after each one
REQUEST = json.loads(json.dumps(s.REQUEST))
_a = next(i for i, x in enumerate(REQUEST) if x.get("step") == "If" and x.get("condition") == '$action = "create"')
REQUEST[_a - 1:_a + 3] = [sv("$$DEV_TIME_STORE", 'If ( Get ( FileName ) = $liveFile ; "local" ; "live" )')]
_b = next(i for i, x in enumerate(REQUEST) if x.get("step") == "If" and str(x.get("condition", "")).startswith('IsEmpty ( FilterValues ( DatabaseNames'))
REQUEST[_b:_b + 3] = [sv("$openedHere", "IsEmpty ( FilterValues ( DatabaseNames ; $liveFile ) )")]
_d = next(i for i, x in enumerate(REQUEST) if x.get("step") == "If" and str(x.get("condition", "")).startswith("$$DEV_TIME_LIVE_OPENED = 1"))
REQUEST[_d - 1:_d + 4] = [c("Close live again if this request opened it, so it starts normally when opened by hand"),
                          iff("$openedHere"), {"stepID": 34, "step": "Close File", "dataSource": "MEL2 Live"}, END]

NEW_SCRIPTS = (("Dev Time Finish Line", FINISH), ("Dev Time Note Button", BUTTON), ("Dev Time Note", NOTE), ("Dev Time Heartbeat", BEAT))
FIELDS = ({"name": "OpenFiles", "type": "text", "comment": "MEL files that have this running line open. Empty once it has ended."},
          {"name": "LastSeenTS", "type": "timestamp", "comment": "Last time a running line was known to be alive."},
          {"name": "NoteEntry", "type": "text", "global": True, "comment": "What is typed on the note card."})


def card_layout():
    button = lambda text, b, style, mode, **k: {"type": "button", "text": text, "bounds": ui.box(*b), "style": style,
                                                "action": {**ui.perform("Dev Time Note Button", f'"{mode}"'), "onError": "resume"}, "showHandCursor": True, **k}
    return {"op": "create:layout", "name": CARD, "tableOccurrence": "DevTime", "theme": ui.THEME, "folder": "Consultant/Review", "hidden": True,
            "geometry": {"baseWidth": 480}, "parts": [{"type": "header", "height": 44}, {"type": "body", "height": 200}, {"type": "footer", "height": 56}],
            "objects": [
                ui.label("Dev Time", (20, 8, 300, 28), "• Header Text"),
                ui.label("<<$$DEV_TIME_ASK>>", (20, 56, 440, 40), "UI Kit - Section Heading"),
                ui.field("NoteEntry", (20, 104, 440, 124), "UI Kit - Note Box", browseEntry="edit"),
                button("Not Billable", (220, 256, 110, 32), "UI Kit - Button Secondary", "nobill", hideCondition="$$DEV_TIME_LAST ≠ 1"),
                button("Billable", (342, 256, 118, 32), "UI Kit - Button Primary", "bill", hideCondition="$$DEV_TIME_LAST ≠ 1"),
                button("Save", (342, 256, 118, 32), "UI Kit - Button Primary", "save", hideCondition="$$DEV_TIME_LAST = 1")]}


# ---------- overlapping lines ----------
LINES_SQL = ('ExecuteSQL ( "SELECT PrimaryKey, FileName, StartTS, EndTS, Hours, Charge, PaidDate, PaymentStartedDate, WorkCompleted '
             "FROM DevTime WHERE EndTS IS NOT NULL AND Billable = 'Yes' AND FlatAmount IS NULL ORDER BY StartTS\" ; \"|~|\" ; \"|^|\" )")


def overlapping(rows):
    """Groups of billable lines that together bill more time than the clock shows. rows: dicts with start, end (datetime) and hours."""
    groups, cur, until = [], [], None
    for r in sorted(rows, key=lambda r: r["start"]):
        if cur and r["start"] < until:
            cur.append(r); until = max(until, r["end"])
        else:
            cur, until = [r], r["end"]
            groups.append(cur)
    out = []
    for g in groups:
        clock, a, b = 0.0, g[0]["start"], g[0]["end"]
        for r in g[1:]:
            b = max(b, r["end"])
        clock = (b - a).total_seconds() / 3600
        billed = sum(r["hours"] for r in g)
        if len(g) > 1 and billed > clock + 0.02 and any(not r["paid"] for r in g):
            out.append((g, billed, clock))
    return out


def print_overlaps(fm):
    import datetime as dt
    text = fm([{"op": "evaluate:calculation", "calculation": LINES_SQL}])[0]["value"]
    if text == "?":
        print("Overlapping lines: could not be read.")
        return
    rows = []
    def when(v):
        v = v.strip()
        for f in ("%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %I:%M:%S %p"):
            try:
                return dt.datetime.strptime(v, f)
            except ValueError:
                pass
        raise SystemExit("Stopped. Unreadable time in DevTime: " + v)
    for line in [x for x in text.split("|^|") if x]:
        key, file, start, end, hours, charge, paid, sent, note = line.split("|~|")
        rows.append({"file": file, "start": when(start), "end": when(end), "hours": float(hours or 0), "charge": float(charge or 0),
                     "paid": bool(paid or sent), "note": " ".join(note.split())[:60]})
    found = overlapping(rows)
    if not found:
        print("Overlapping lines: none of the unpaid lines bill the same time twice.")
    for g, billed, clock in found:
        print(f"\nOVERLAP: these lines bill {billed:.2f} h for {clock:.2f} h on the clock. Fix before approving:")
        for r in g:
            print(f"  {r['start']:%b %d %I:%M %p} to {r['end']:%I:%M %p}  {r['hours']:.2f} h  ${r['charge']:.2f}  {r['file']:<10} {'PAID' if r['paid'] else 'unpaid'}  {r['note']}")


DROP = {"uuid", "stepID", "block", "step", "input1Password", "input2Password", "input3Password", "button1Text", "button2Text", "button3Text",
        "button1Commit", "button2Commit", "button3Commit", "scriptName"}


def shape(body):
    """What a script does, without comments or the engine's own extras, to tell whether it is the version we expect."""
    keys = ("condition", "name", "value", "script", "parameter", "request", "target", "result", "message")
    return [[x.get("stepID"), {k: " ".join(str(x[k]).split()).lower() for k in keys if k in x and k != "script"}] for x in body if x.get("stepID") != 89]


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
        return [x["result"] for x in rows if x.get("op")]

    def step(ops):
        if ops:
            fm(ops, dry=True)
            fm(ops)

    names = lambda r: {i["name"] for i in r["items"]}
    scripts, layouts, fields = fm([{"op": "read:script", "flatten": True}, {"op": "read:layout", "flatten": True}, {"op": "read:field", "table": "DevTime"}])
    scripts, layouts, fields = names(scripts), names(layouts), names(fields)
    print("Opened", a.file)
    if not {"Start Dev Time", "End Dev Time", "DevTime Request", "Open File"} <= scripts or ROWS not in layouts:
        sys.exit("Stopped. Dev time tracking is not in this file yet.")
    read = lambda n: fm([{"op": "read:script", "name": n}])[0]
    start, end, request, opened = (read(n) for n in ("Start Dev Time", "End Dev Time", "DevTime Request", "Open File"))
    query = fm([{"op": "read:layout", "name": ROWS, "detail": True}])[0]
    routes = any("MEL2 Live::DevTime Request" in str(x.get("scriptName", "")) for x in request["body"])      # MEL2-Dev

    changes = []
    for name, live, new, old in (("Start Dev Time", start, START, s.START), ("End Dev Time", end, END_, s.END_)) + ((("DevTime Request", request, REQUEST, s.REQUEST),) if routes else ()):
        if shape(live["body"]) == shape(new):
            continue
        if shape(live["body"]) != shape(old):
            sys.exit(f"Stopped. {name} is not the version this update expects, so it was not replaced. Nothing was changed.")
        changes.append((name, new))
    new_fields = [{"op": "create:field", "table": "DevTime", "name": f["name"], "type": f["type"], "comment": f["comment"],
                   **({"options": {"global": True}} if f.get("global") else {})} for f in FIELDS if f["name"] not in fields]
    on_query = json.dumps(query["contents"])
    add = [n for n in ("OpenFiles", "LastSeenTS") if "DevTime::" + n not in on_query]
    missing = [(n, b) for n, b in NEW_SCRIPTS if n not in scripts]
    card = CARD not in layouts
    timer = not any(x.get("stepID") == 148 for x in opened["body"])
    print_overlaps(fm)
    if not (new_fields or add or missing or card or timer or changes):
        print("\nAlready in the file. Nothing to do.")
        return
    print(f"\nTo add: {len(new_fields)} fields, {len(missing)} scripts" + (", the note card" if card else "") + (", a five minute timer in Open File" if timer else "")
          + (". To replace: " + ", ".join(n for n, _ in changes) if changes else "") + ".")
    if not a.apply:
        fm(new_fields or [{"op": "read:table"}], dry=True)
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    step(new_fields)
    if add:
        step([{"op": "update:layout", "name": ROWS, "addObjects": [
            {"type": "field", "field": "DevTime::" + n, "bounds": {"left": 220, "top": 320 + 36 * i, "width": 253, "height": 28}} for i, n in enumerate(add)]}])
    # scripts first as empty shells: they call each other, and the card's buttons name one
    if missing:
        step([{"op": "create:script", "name": n, "body": [], "hidden": True} for n, _ in missing])
    if card:
        step([card_layout()])
        step([{"op": "update:privilegeSet", "name": n, "layouts": {"layouts": [{"name": CARD, "access": "noAccess"}]}} for n in SETS])
    for name, body in missing:
        step([{"op": "update:script", "name": name, "token": read(name)["token"], "body": body}])
    for name, body in changes:
        step([{"op": "update:script", "name": name, "token": read(name)["token"], "body": body}])
    if timer:
        now = read("Open File")
        i = next((i for i, x in enumerate(now["body"]) if x.get("step") == "Perform Script" and x.get("script") == "Start Dev Time"), None)
        if i is None:
            sys.exit("Open File no longer calls Start Dev Time. Everything else is in; the timer was not added.")
        step([{"op": "update:script", "name": "Open File", "token": now["token"], "edits": [{"op": "insert", "path": "/" + now["body"][i + 1]["uuid"], "value": TIMER}]}])
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
