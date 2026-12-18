#!/usr/bin/env python3
"""Draft the Work Completed note from what changed in the file during the session. Runs after shared_line.py.

  python3 draft_notes.py <file> --username="Riley Barlow"            check, change nothing
  python3 draft_notes.py <file> --username="Riley Barlow" --apply    make the changes

Live is for Riley to run, from a terminal. Safe to run again.
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dev_time_scripts as s
import shared_line as sl
from dev_time_scripts import c, sv, iff, ELSE, END, ex, NOW

CATALOGS = ("ScriptCatalog", "LayoutCatalog", "ValueListCatalog", "CustomFunctionsCatalog")
XML = "devtime_draft.xml"


def names_list(ids, names):
    """'id|name' for each script or layout in this file."""
    return (f"Let ( [ ~ids = {ids} ( Get ( FileName ) ) ; ~names = {names} ( Get ( FileName ) ) ] ; "
            'While ( [ ~i = 1 ; ~n = ValueCount ( ~ids ) ; ~out = "" ] ; ~i ≤ ~n ; '
            '[ ~name = GetValue ( ~names ; ~i ) ; ~out = If ( ~name = "-" or IsEmpty ( ~name ) ; ~out ; List ( ~out ; GetValue ( ~ids ; ~i ) & "|" & ~name ) ) ; ~i = ~i + 1 ] ; ~out ) )')


# 'table#id|table::field|modification count' for each field
FIELDS = ('Let ( ~rows = Substitute ( ExecuteSQL ( "SELECT * FROM FileMaker_BaseTableFields" ; "|" ; "^" ) ; [ "¶" ; " " ] ; [ "^" ; "¶" ] ) ; '
          'While ( [ ~i = 1 ; ~n = ValueCount ( ~rows ) ; ~out = "" ] ; ~i ≤ ~n ; '
          '[ ~p = Substitute ( GetValue ( ~rows ; ~i ) ; "|" ; "¶" ) ; '
          '~out = ~out & GetValue ( ~p ; 1 ) & "#" & GetValue ( ~p ; 4 ) & "|" & GetValue ( ~p ; 1 ) & "::" & GetValue ( ~p ; 2 ) & "|" & GetValue ( ~p ; 7 ) & "¶" ; ~i = ~i + 1 ] ; ~out ) )')


def only_in(these, those):
    """Labels of the entries in `these` whose key is not in `those`."""
    return (f'Let ( ~keys = While ( [ ~i = 1 ; ~n = ValueCount ( {those} ) ; ~k = "" ] ; ~i ≤ ~n ; '
            f'[ ~v = GetValue ( {those} ; ~i ) ; ~k = ~k & Left ( ~v ; Position ( ~v & "|" ; "|" ; 1 ; 1 ) - 1 ) & "¶" ; ~i = ~i + 1 ] ; ~k ) ; '
            f'While ( [ ~i = 1 ; ~n = ValueCount ( {these} ) ; ~out = "" ] ; ~i ≤ ~n ; '
            f'[ ~v = GetValue ( {these} ; ~i ) ; ~p = Substitute ( ~v ; "|" ; "¶" ) ; '
            f'~out = If ( IsEmpty ( FilterValues ( ~keys ; GetValue ( ~p ; 1 ) ) ) ; List ( ~out ; GetValue ( ~p ; 2 ) ) ; ~out ) ; ~i = ~i + 1 ] ; ~out ) )')


FIELDS_CHANGED = ('While ( [ ~i = 1 ; ~n = ValueCount ( $fields ) ; ~out = "" ] ; ~i ≤ ~n ; '
                  '[ ~v = GetValue ( $fields ; ~i ) ; ~p = Substitute ( ~v ; "|" ; "¶" ) ; ~key = GetValue ( ~p ; 1 ) & "|" ; '
                  '~at = Position ( "¶" & $$DEV_TIME_SNAP_FIELDS ; "¶" & ~key ; 1 ; 1 ) ; '
                  '~was = If ( ~at = 0 ; "" ; GetValue ( Substitute ( GetValue ( Middle ( $$DEV_TIME_SNAP_FIELDS ; ~at ; 1000 ) ; 1 ) ; "|" ; "¶" ) ; 3 ) ) ; '
                  '~out = If ( ~at > 0 and ~was ≠ GetValue ( ~p ; 3 ) ; List ( ~out ; GetValue ( ~p ; 2 ) ) ; ~out ) ; ~i = ~i + 1 ] ; ~out )')


def touched(catalog, tag):
    """Names of the items in one XML catalog saved since the snapshot. Each carries the time it was last modified.
    Only stamps from the session's own dates are looked at, which skips nearly all of a large layout catalog."""
    return f'''Let ( [
~a = Position ( $xml ; "<{catalog} " ; 1 ; 1 ) ;
~b = Position ( $xml ; "</{catalog}>" ; ~a ; 1 ) ;
~v = GetAsText ( $$DEV_TIME_SNAP_AT ) ;
~from = Left ( ~v ; 4 ) & "-" & Middle ( ~v ; 5 ; 2 ) & "-" & Middle ( ~v ; 7 ; 2 ) ;
~now = Get ( CurrentDate ) ;
~today = Year ( ~now ) & "-" & Right ( "0" & Month ( ~now ) ; 2 ) & "-" & Right ( "0" & Day ( ~now ) ; 2 ) ;
~dates = If ( ~from = ~today ; ~today ; ~from & "¶" & ~today )
] ;
While ( [ ~k = 1 ; ~p = If ( ~a > 0 ; Position ( $xml ; "timestamp=\\"" & GetValue ( ~dates ; 1 ) ; ~a ; 1 ) ; 0 ) ; ~out = "" ] ; ~k ≤ ValueCount ( ~dates ) ;
[
~hit = ~p > 0 and ~p < ~b ;
~t = If ( ~hit ; GetAsNumber ( Filter ( Middle ( $xml ; ~p + 11 ; 19 ) ; "0123456789" ) ) ; 0 ) ;
~q = If ( ~hit and ~t ≥ $$DEV_TIME_SNAP_AT ; Position ( $xml ; "<{tag} id=" ; ~p ; -1 ) ; 0 ) ;
~head = If ( ~q > ~a ; Middle ( $xml ; ~q ; Position ( $xml ; ">" ; ~q ; 1 ) - ~q ) ; "" ) ;
~s = Position ( ~head ; " name=\\"" ; 1 ; 1 ) ;
~name = If ( ~s = 0 or PatternCount ( ~head ; "isFolder=\\"True\\"" ) ; "" ; Middle ( ~head ; ~s + 7 ; Position ( ~head ; "\\"" ; ~s + 7 ; 1 ) - ~s - 7 ) ) ;
~name = Substitute ( ~name ; [ "&quot;" ; "\\"" ] ; [ "&apos;" ; "'" ] ; [ "&lt;" ; "<" ] ; [ "&gt;" ; ">" ] ; [ "&amp;" ; "&" ] ) ;
~out = If ( IsEmpty ( ~name ) or ~name = "-" or not IsEmpty ( FilterValues ( ~out ; ~name ) ) ; ~out ; List ( ~out ; ~name ) ) ;
~k = If ( ~hit ; ~k ; ~k + 1 ) ;
~p = If ( ~k > ValueCount ( ~dates ) ; 0 ; Position ( $xml ; "timestamp=\\"" & GetValue ( ~dates ; ~k ) ; If ( ~hit ; ~p + 1 ; ~a ) ; 1 ) )
] ; ~out ) )'''


def without(these, those):
    return (f'While ( [ ~i = 1 ; ~n = ValueCount ( {these} ) ; ~out = "" ] ; ~i ≤ ~n ; '
            f'[ ~v = GetValue ( {these} ; ~i ) ; ~out = If ( IsEmpty ( FilterValues ( {those} ; ~v ) ) ; List ( ~out ; ~v ) ; ~out ) ; ~i = ~i + 1 ] ; ~out )')


LINES = (("Changed scripts", "$scriptsChanged"), ("New scripts", "$scriptsNew"), ("Removed scripts", "$scriptsGone"),
         ("Changed layouts", "$layoutsChanged"), ("New layouts", "$layoutsNew"), ("Removed layouts", "$layoutsGone"),
         ("Changed fields", "$fieldsChanged"), ("New fields", "$fieldsNew"), ("Removed fields", "$fieldsGone"),
         ("Changed value lists", "$valueLists"), ("Changed custom functions", "$functions"))
TEXT = "List (\n" + " ;\n".join(f'If ( IsEmpty ( {v} ) ; "" ; "{label}: " & Substitute ( {v} ; "¶" ; ", " ) )' for label, v in LINES) + "\n)"

OPTIONS = ('JSONSetElement ( "{}" ;\n[ "catalogs_included" ; "[' + ",".join(f'\\"{x}\\"' for x in CATALOGS) + ']" ; JSONArray ] ;\n'
           '[ "include_details" ; False ; JSONBoolean ] ;\n[ "split_catalogs" ; False ; JSONBoolean ] ;\n[ "standalone_binarydata" ; False ; JSONBoolean ]\n)')


def read_xml(encoding):
    return [{"stepID": 191, "step": "Open Data File", "path": ["$path"], "target": "$file"},
            {"stepID": 193, "step": "Read from Data File", "fileId": "$file", "target": "$xml", "readAs": encoding},
            {"stepID": 196, "step": "Close Data File", "fileId": "$file"}]


DRAFT = sl.head("Note what is in this file when a dev time session starts, and describe what changed when it ends.",
                "snapshot, or draft", "for draft, the drafted note, empty when nothing changed") + [
    sv("$mode", "Get ( ScriptParameter )"),
    sv("$scripts", names_list("ScriptIDs", "ScriptNames")),
    sv("$layouts", names_list("LayoutIDs", "LayoutNames")),
    sv("$fields", FIELDS),
    iff('$mode = "snapshot"'),
    sv("$now", "Get ( CurrentTimestamp )"),
    c("Year to second as one number, the same digits as the timestamps in the XML"),
    sv("$$DEV_TIME_SNAP_AT", 'GetAsNumber ( Year ( $now ) & Right ( "0" & Month ( $now ) ; 2 ) & Right ( "0" & Day ( $now ) ; 2 ) & Right ( "0" & Hour ( $now ) ; 2 ) & Right ( "0" & Minute ( $now ) ; 2 ) & Right ( "0" & Seconds ( $now ) ; 2 ) )'),
    sv("$$DEV_TIME_SNAP_SCRIPTS", "$scripts"),
    sv("$$DEV_TIME_SNAP_LAYOUTS", "$layouts"),
    sv("$$DEV_TIME_SNAP_FIELDS", "$fields"),
    ex('""'),
    END,
    iff("IsEmpty ( $$DEV_TIME_SNAP_AT )"), ex('""'), END,
    sv("$scriptsNew", only_in("$scripts", "$$DEV_TIME_SNAP_SCRIPTS")),
    sv("$scriptsGone", only_in("$$DEV_TIME_SNAP_SCRIPTS", "$scripts")),
    sv("$layoutsNew", only_in("$layouts", "$$DEV_TIME_SNAP_LAYOUTS")),
    sv("$layoutsGone", only_in("$$DEV_TIME_SNAP_LAYOUTS", "$layouts")),
    sv("$fieldsNew", only_in("$fields", "$$DEV_TIME_SNAP_FIELDS")),
    sv("$fieldsGone", only_in("$$DEV_TIME_SNAP_FIELDS", "$fields")),
    sv("$fieldsChanged", FIELDS_CHANGED),
    c("********Edits inside a script or layout: only the XML copy says when each was last saved********"),
    sv("$path", f'"filemac:" & Get ( TemporaryPath ) & "{XML}"'),
    {"stepID": 3, "step": "Save a Copy as XML", "path": ["$path"], "specifyOptionsAsJson": True, "optionsJson": OPTIONS},
    iff("Get ( LastError ) = 0"),
    *read_xml("utf8"),
    iff('not PatternCount ( Left ( $xml ; 500 ) ; "<FMSaveAsXML" )'),
    *read_xml("utf16"),
    END,
    {"stepID": 197, "step": "Delete File", "path": ["$path"]},
    sv("$scriptsChanged", touched("ScriptCatalog", "Script")),
    sv("$scriptsChanged", without("$scriptsChanged", "$scriptsNew")),
    sv("$layoutsChanged", touched("LayoutCatalog", "Layout")),
    sv("$layoutsChanged", without("$layoutsChanged", "$layoutsNew")),
    sv("$valueLists", touched("ValueListCatalog", "ValueList")),
    sv("$functions", touched("CustomFunctionsCatalog", "CustomFunction")),
    sv("$xml", '""'),
    END,
    ex(TEXT)]


def _changed(body, find, put):
    i = next(i for i, x in enumerate(body) if find(x))
    return body[:i] + put(body[i]) + body[i + 1:]


# Start: take the snapshot once this file is on a line
START = sl.START[:-2] + [iff("not IsEmpty ( $$DEV_TIME_RECORD_ID )"), sl.run("Dev Time Draft", '"snapshot"'), END] + sl.START[-2:]
# End: build the draft before the card opens, and hand it to the card
END_ = _changed(sl.END_, lambda x: x.get("script") == "Dev Time Note",
                lambda x: [c("********Draft from what changed in this file********"), sl.run("Dev Time Draft", '"draft"'), sv("$draft", "Get ( ScriptResult )"),
                           sl.run("Dev Time Note", sl.obj(("message", 'If ( $last ; "What did you work on?" ; "What did you work on in " & $me & "? The time keeps running in your other file." )', sl.S),
                                                          ("last", "If ( $last ; 1 ; 0 )", sl.N), ("draft", "$draft", sl.S)))])
NOTE = _changed(sl.NOTE, lambda x: x.get("field") == "DevTime::NoteEntry" and x.get("step") == "Set Field",
                lambda x: [sl.setf("NoteEntry", sl.get("$sp", "draft"))])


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
        cmd = [sl.CLI, "--file=" + a.file, "--username=" + a.username, "--keychain", "--no-prompt" if a.no_prompt else "--prompt"]
        if a.credentials_from:
            cmd.append("--credentials-from=" + a.credentials_from)
        try:
            r = subprocess.run(cmd + (["--dry-run"] if dry else []) + [f.name], capture_output=True, text=True)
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
            sys.exit("Stopped. " + ("Nothing was changed in this step." if dry or (done and done.get("rolledBack")) else "Check the file before running again."))
        return [x["result"] for x in rows if x.get("op")]

    have = {i["name"] for i in fm([{"op": "read:script", "flatten": True}])[0]["items"]}
    print("Opened", a.file)
    if not {"Start Dev Time", "End Dev Time", "Dev Time Note"} <= have:
        sys.exit("Stopped. Run shared_line.py on this file first.")
    read = lambda n: fm([{"op": "read:script", "name": n}])[0]
    changes = []
    for name, new, old in (("Dev Time Draft", DRAFT, None), ("Start Dev Time", START, sl.START), ("End Dev Time", END_, sl.END_), ("Dev Time Note", NOTE, sl.NOTE)):
        if name not in have:
            changes.append((name, new))
            continue
        now = sl.shape(read(name)["body"])
        if now == sl.shape(new):
            continue
        if old is not None and now != sl.shape(old):
            sys.exit(f"Stopped. {name} is not the version this update expects, so it was not replaced. Nothing was changed.")
        changes.append((name, new))
    if not changes:
        print("Already in the file. Nothing to do.")
        return
    print("To add or replace:", ", ".join(n for n, _ in changes) + ".")
    if not a.apply:
        print("Check passed. Nothing was changed. Add --apply to make the changes.")
        return
    if "Dev Time Draft" not in have:
        ops = [{"op": "create:script", "name": "Dev Time Draft", "body": [], "hidden": True}]
        fm(ops, dry=True)
        fm(ops)
    for name, body in changes:
        ops = [{"op": "update:script", "name": name, "token": read(name)["token"], "body": body}]
        fm(ops, dry=True)
        fm(ops)
    print("All changes are in the file.")


if __name__ == "__main__":
    main()
