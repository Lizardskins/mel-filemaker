#!/usr/bin/env python3
"""Writes the ops for MEL's new audit (one table, one save script, one History card). Writes files only; never opens a FileMaker file.

audit_build.py  ->  a1_base.ndjson    table, logged fields, layouts, scripts, access
                    a2_card.ndjson    History card (needs a1 saved first)
                    a3_trigger.ndjson  turns the save trigger on
                    a0_testcopy.ndjson only for the private test copy (adds a plain DevTime table, removes the startup script)
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
THEME = "Sophisticated UI Kit"
FULL = '"[Full Access]"'
CUSTOM_SETS = ["Consultant", "Billing", "Admin", "Admin Dan"]
fields_of = lambda f, i: json.loads(open(os.path.join(HERE, f)).read().splitlines()[i])["result"]["items"]
TICKETS, DEVTIME, ASSETS = fields_of("r1.out", 3), fields_of("r2.out", 0), fields_of("r6.out", 0)

SKIP = {"PrimaryKey", "CreationTimestamp", "CreatedBy", "ModificationTimestamp", "ModifiedBy"}
SKIP_TICKETS = SKIP | {"ModifiedBy Stored", "ModificationTimestamp Stored", "Color", "fCal_obj", "Label", "ListLabel", "ConsultantMatch", "Active Match Field", "AreaSurveyTypeMatch", "Search"}
# OpenFiles and LastSeenTS change every five minutes. PaymentURL is a live payment link.
SKIP_DEVTIME = SKIP | {"OpenFiles", "LastSeenTS", "PaymentURL"}
SKIP_ASSETS = {"PrimaryKey", "Created TS", "Created By", "Modified TS", "Modified By", "Google Map URL", "Google Map Response", "Lattitude", "Logitude", "Label", "PC Display Field", "PC Search Field",
               "Search MYC", "Search Serial Number", "Search Serial Number Last Done", "List Display Field", "Audit Field", "Active Match Field", "Edit Record", "LockCheck", "Batch Edit Checkbox"}
NO_RESTORE = "PaidDate¶PaymentStartedDate¶PaymentReference¶PaymentURL"


def logged(items, skip):
    return [f["name"] for f in items if f["fieldType"] == "normal" and f["type"] != "container" and not f["options"].get("global") and f["name"] not in skip]


TABLES = {"DevTime": logged(DEVTIME, SKIP_DEVTIME), "Tickets": logged(TICKETS, SKIP_TICKETS), "Assets": logged(ASSETS, SKIP_ASSETS)}

# ---------- step helpers ----------
def c(t=""): return {"stepID": 89, "step": "#", "text": t} if t else {"stepID": 89, "step": "#"}
def sv(n, v): return {"stepID": 141, "step": "Set Variable", "name": n, "value": v, "repetition": "1"}
def iff(x): return {"stepID": 68, "step": "If", "condition": x}
ELSE, END = {"stepID": 69, "step": "Else"}, {"stepID": 70, "step": "End If"}
LOOP, ENDLOOP = {"stepID": 71, "step": "Loop"}, {"stepID": 73, "step": "End Loop"}
def xl(x): return {"stepID": 72, "step": "Exit Loop If", "condition": x}
def ex(r): return {"stepID": 103, "step": "Exit Script", "result": r}
def api(t, r): return {"stepID": 203, "step": "Execute FileMaker Data API", "target": t, "request": r, "select": True}
def perform(s, p=None): return {"stepID": 1, "step": "Perform Script", "script": s, **({"parameter": p} if p else {})}
def setf(f, v): return {"stepID": 76, "step": "Set Field", "field": f, "value": v}
COMMIT = {"stepID": 75, "step": "Commit Records/Requests", "withDialog": False}
INIT = [c("----------INITIALIZE-----------"), {"stepID": 85, "step": "Allow User Abort", "on": False}, {"stepID": 86, "step": "Set Error Capture", "on": True}, c()]
def head(purpose, context, param): return [c("PURPOSE: " + purpose), c("Start, End Context: " + context), c("2026-12-12, RB, Created script."), c("Parameter: " + param), c(), *INIT]
def js(pairs, start='"{}"'): return f"JSONSetElement ( {start} ;\n" + " ;\n".join(f'[ {k} ; {v} ; {t} ]' for k, v, t in pairs) + "\n)"
S, O, A = "JSONString", "JSONObject", "JSONArray"

# ---------- what each logged table hands to the trigger ----------
def audit_data(table, fields):
    rows = [('"id"', f"{table}::PrimaryKey", S), ('"by"', "Get ( AccountName )", S), ('"layout"', "Get ( LayoutName )", S), ('"script"', "Get ( ScriptName )", S)]
    return js(rows + [(f'"f.{f}"', f"GetAsText ( {table}::{f} )", S) for f in fields])


CHANGES = '''While (
[ ~k = JSONListKeys ( If ( $action = "Deleted" ; $old ; $new ) ; "" ) ; ~n = ValueCount ( ~k ) ; ~i = 0 ; ~out = "{}" ] ;
~i < ~n ;
[ ~i = ~i + 1 ; ~f = GetValue ( ~k ; ~i ) ;
~a = If ( $old = "{}" ; "" ; JSONGetElement ( $old ; ~f ) ) ;
~b = If ( $action = "Deleted" ; "" ; JSONGetElement ( $new ; ~f ) ) ;
~out = If ( Exact ( ~a ; ~b ) ; ~out ; JSONSetElement ( ~out ; [ ~f & ".from" ; ~a ; JSONString ] ; [ ~f & ".to" ; ~b ; JSONString ] ) ) ] ;
~out
)'''
ROW = [("SaveID", "$saveId"), ("TableName", "$table"), ("__fk_ID", "$id"), ("Action", "$action"), ("ChangedBy", 'JSONGetElement ( $c ; "by" )'), ("LayoutName", 'JSONGetElement ( $c ; "layout" )'),
       ("ScriptName", 'JSONGetElement ( $c ; "script" )'), ("Changes", "$changes"), ("Copy", 'If ( $action = "Deleted" ; $old ; $new )')]
def add_row():
    """The first row of a write is the record itself, the rest go through the portal, so a whole save is one write."""
    return [sv("$w", "$w + 1"), iff("$w = 1"), sv("$first", js([(f'"{k}"', v, S) for k, v in ROW])), ELSE,
            sv("$more", '$more & If ( $w > 2 ; "," ) & ' + js([(f'"Audit_Save::{k}"', v, S) for k, v in ROW])), END]
WRITE = [api("$saved", js([('"action"', '"create"', S), ('"layouts"', '"Audit"', S), ('"fieldData"', "$first", O), ('"portalData.more"', '"[" & $more & "]"', A)])),
         sv("$error", 'JSONGetElement ( $saved ; "messages[0].code" )')]
LATEST = ('Let ( ~x = ExecuteSQL ( "SELECT Copy FROM Audit WHERE \\"__fk_ID\\" = ? ORDER BY Seq DESC FETCH FIRST 1 ROWS ONLY" ; "" ; "" ; $id ) ;\n'
          'If ( Left ( ~x ; 1 ) = "{" ; ~x ; "{}" ) )')

SAVE = head("Log every save. FileMaker runs this after each save in any table (File Options, OnWindowTransaction).", "Any, Any", "FileMaker's list of the records just saved") + [
    sv("$p", "JSONGetElement ( Get ( ScriptParameter ) ; Get ( FileName ) )"), sv("$tables", 'JSONListKeys ( $p ; "" )'),
    c("Writing the log is a save too. Stop there"),
    iff('IsEmpty ( $tables ) or $tables = "Audit"'), ex('"1"'), END,
    sv("$saveId", "Get ( UUID )"), sv("$t", "0"), sv("$w", "0"),
    LOOP, xl("$t ≥ ValueCount ( $tables )"), sv("$t", "$t + 1"), sv("$table", "GetValue ( $tables ; $t )"),
    sv("$rows", "JSONGetElement ( $p ; $table )"), sv("$n", 'ValueCount ( JSONListKeys ( $rows ; "" ) )'), sv("$i", "0"),
    LOOP, xl("$i ≥ $n"), sv("$r", 'JSONGetElement ( $rows ; "[" & $i & "]" )'), sv("$i", "$i + 1"),
    sv("$action", 'JSONGetElement ( $r ; "[0]" )'), sv("$c", 'JSONGetElement ( $r ; "[2]" )'),
    c("Only tables with an AuditData field send their values"),
    iff('Left ( $c ; 1 ) = "{"'),
    sv("$id", 'JSONGetElement ( $c ; "id" )'), sv("$new", 'JSONGetElement ( $c ; "f" )'),
    c("A deleted record that is put back counts as new, so it shows all its values"),
    iff('$action = "New"'), sv("$old", '"{}"'), ELSE, sv("$old", LATEST), END,
    c("No earlier copy: keep this one, and do not claim the old values were empty"),
    iff('$old = "{}" and $action = "Modified"'), sv("$changes", '"{}"'), *add_row(),
    ELSE, sv("$changes", CHANGES), iff('$changes <> "{}"'), *add_row(), END, END,
    END, ENDLOOP, ENDLOOP,
    iff("$w > 0"), *WRITE,
    iff('$error <> "0"'), perform("scriptLog", '"Audit Save" & ¶ & "Not logged, error " & $error & ": " & JSONGetElement ( $saved ; "messages[0].message" ) & ¶ & "Client"'), END, END,
    ex('"1"')]

SEED = head("Store a starting copy of every record that has none yet, so the first change to it shows the old values. Safe to run again.", "Any, Any", "none. Runs on the server when the file is hosted") + [
    iff('not PatternCount ( Get ( ApplicationVersion ) ; "Server" ) and Get ( MultiUserState ) = 2'),
    {"stepID": 164, "step": "Perform Script on Server", "scriptName": '"Audit Seed"', "waitForCompletion": False}, ex('"1"'), END,
    c("Two runs at once would store some copies twice"),
    iff('GetAsNumber ( ExecuteSQL ( "SELECT COUNT ( * ) FROM Audit WHERE \\"Action\\" = \'Start\' AND CreationTimestamp > ?" ; "" ; "" ; Get ( CurrentTimestamp ) - 60 ) ) > 0'), ex('"Already running"'), END,
    {"stepID": 79, "step": "Freeze Window"},
    sv("$action", '"Start"'), sv("$changes", '"{}"'), sv("$tables", '"' + "¶".join(TABLES) + '"'), sv("$t", "0"), sv("$count", "0"),
    LOOP, xl("$t ≥ ValueCount ( $tables )"), sv("$t", "$t + 1"), sv("$table", "GetValue ( $tables ; $t )"),
    {"stepID": 6, "step": "Go to Layout", "target": "layoutNameByCalc", "layoutName": '"Audit " & $table'},
    {"stepID": 23, "step": "Show All Records"}, {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "first", "withDialog": False},
    sv("$done", "0"), sv("$w", "0"), sv("$more", '""'), sv("$saveId", "Get ( UUID )"),
    iff("Get ( FoundCount ) > 0"),
    LOOP, sv("$id", 'GetField ( $table & "::PrimaryKey" )'),
    iff('GetAsNumber ( ExecuteSQL ( "SELECT COUNT ( * ) FROM Audit WHERE \\"__fk_ID\\" = ?" ; "" ; "" ; $id ) ) = 0'),
    sv("$c", 'GetField ( $table & "::AuditData" )'), sv("$new", 'JSONGetElement ( $c ; "f" )'), *add_row(), END,
    sv("$last", "Get ( RecordNumber ) ≥ Get ( FoundCount )"),
    iff("$w = 100 or ( $last and $w > 0 )"), *WRITE, iff('$error = "0"'), sv("$count", "$count + $w"), ELSE, sv("$failed", "$error"), END,
    sv("$w", "0"), sv("$more", '""'), sv("$saveId", "Get ( UUID )"), END,
    xl("$last"), {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "next", "exitAfterLast": True, "withDialog": False}, ENDLOOP, END, ENDLOOP,
    perform("scriptLog", '"Audit Seed" & ¶ & $count & " starting copies stored" & If ( not IsEmpty ( $failed ) ; ", last error " & $failed ) & ¶ & "Server"'),
    ex("$count")]

FIND = [{"stepID": 22, "step": "Enter Find Mode", "pause": False}, setf("Audit::__fk_ID", '"==" & $id'), setf("Audit::TableName", '"==" & $table'), {"stepID": 28, "step": "Perform Find", "restore": False},
        {"stepID": 39, "step": "Sort Records", "withDialog": False, "restore": True, "sortOrder": {"fields": [{"field": "Audit::Seq", "order": "descending"}]}},
        {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "first", "withDialog": False}]
HISTORY = head("Show the history card for the record on screen. Full access accounts only.", "Any, Any", "none for the current record, or JSON with table and id, or close") + [
    iff('Get ( ScriptParameter ) = "close"'), {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True},
    {"stepID": 80, "step": "Refresh Window", "flushCachedJoinResults": True, "flushCachedExternalData": False}, ex('"1"'), END,
    iff(f"Get ( AccountPrivilegeSetName ) <> {FULL}"), ex('"0"'), END,
    sv("$sp", "Get ( ScriptParameter )"),
    iff("IsEmpty ( $sp )"), COMMIT,
    sv("$table", 'ExecuteSQL ( "SELECT BaseTableName FROM FileMaker_Tables WHERE TableName = ?" ; "" ; "" ; Get ( LayoutTableName ) )'),
    sv("$id", 'GetField ( Get ( LayoutTableName ) & "::PrimaryKey" )'),
    ELSE, sv("$table", 'JSONGetElement ( $sp ; "table" )'), sv("$id", 'JSONGetElement ( $sp ; "id" )'), END,
    iff("IsEmpty ( $id ) or $id = \"?\""), ex('"0"'), END,
    sv("$$AUDIT_NOTE", '""'),
    {"stepID": 122, "step": "New Window", "name": '"History"', "layout": "Audit History", "width": "900", "height": "560", "style": {"type": "card", "closeButton": False}},
    iff('Get ( LayoutName ) ≠ "Audit History"'), ex('"0"'), END, *FIND,
    iff("Get ( FoundCount ) = 0"), sv("$$AUDIT_NOTE", '"No changes logged for this record yet."'), END,
    {"stepID": 80, "step": "Refresh Window"}, ex('"1"')]

NOTE = lambda t: [sv("$$AUDIT_NOTE", t), {"stepID": 80, "step": "Refresh Window"}, ex('"0"')]
# The Data API wants padded US dates and a 24 hour clock
API_VALUE = '''Let ( [ ~type = MiddleWords ( FieldType ( Get ( FileName ) ; $table & "::" & $f ) ; 2 ; 1 ) ; ~p = "0" ;
~d = If ( ~type = "timestamp" ; GetAsDate ( GetAsTimestamp ( $v ) ) ; GetAsDate ( $v ) ) ;
~t = If ( ~type = "timestamp" ; GetAsTime ( GetAsTimestamp ( $v ) ) ; GetAsTime ( $v ) ) ;
~date = Right ( ~p & Month ( ~d ) ; 2 ) & "/" & Right ( ~p & Day ( ~d ) ; 2 ) & "/" & Year ( ~d ) ;
~time = Right ( ~p & Hour ( ~t ) ; 2 ) & ":" & Right ( ~p & Minute ( ~t ) ; 2 ) & ":" & Right ( ~p & Seconds ( ~t ) ; 2 ) ] ;
Case ( IsEmpty ( $v ) ; "" ; ~type = "date" ; ~date ; ~type = "timestamp" ; ~date & " " & ~time ; ~type = "time" ; ~time ; $v ) )'''
RESTORE = head("Put back the old values of the history line clicked. A deleted record is created again. Dev time is for Riley only, and never once a payment has started.", "Audit History, Audit History", "none") + [
    iff(f'Get ( LayoutName ) ≠ "Audit History" or Get ( AccountPrivilegeSetName ) <> {FULL}'), ex('"0"'), END,
    sv("$table", "Audit::TableName"), sv("$id", "Audit::__fk_ID"), sv("$action", "Audit::Action"), sv("$changes", "Audit::Changes"),
    iff('( $action <> "Modified" and $action <> "Deleted" ) or $changes = "{}"'), *NOTE('"There is nothing to restore on this line."'), END,
    iff('$table = "DevTime"'),
    iff('Get ( AccountName ) <> "Riley Barlow"'), *NOTE('"Only Riley can restore dev time."'), END,
    sv("$paid", '''If ( $action = "Deleted" ;
not IsEmpty ( JSONGetElement ( Audit::Copy ; "PaidDate" ) & JSONGetElement ( Audit::Copy ; "PaymentStartedDate" ) & JSONGetElement ( Audit::Copy ; "PaymentReference" ) ) ;
ExecuteSQL ( "SELECT COUNT ( * ) FROM DevTime WHERE PrimaryKey = ? AND ( PaidDate IS NOT NULL OR PaymentStartedDate IS NOT NULL OR PaymentReference IS NOT NULL )" ; "" ; "" ; $id ) <> 0 )'''),
    iff("$paid"), *NOTE('"Not restored. A payment has been started or made for this line."'), END, END,
    api("$found", js([('"action"', '"read"', S), ('"layouts"', '"Audit " & $table', S), ('"query[0].PrimaryKey"', '"==" & $id', S)])),
    sv("$recordId", 'If ( JSONGetElement ( $found ; "messages[0].code" ) = "0" ; JSONGetElement ( $found ; "response.data[0].recordId" ) ; "" )'),
    iff('$action = "Modified" and IsEmpty ( $recordId )'), *NOTE('"This record no longer exists. Restore its Deleted line first."'), END,
    iff('$action = "Deleted" and not IsEmpty ( $recordId )'), *NOTE('"This record already exists again."'), END,
    c("********Old values, without payment fields********"),
    sv("$keys", 'JSONListKeys ( If ( $action = "Deleted" ; Audit::Copy ; $changes ) ; "" )'), sv("$i", "0"), sv("$data", '"{}"'),
    LOOP, xl("$i ≥ ValueCount ( $keys )"), sv("$i", "$i + 1"), sv("$f", "GetValue ( $keys ; $i )"),
    iff(f'$table <> "DevTime" or IsEmpty ( FilterValues ( $f ; "{NO_RESTORE}" ) )'),
    sv("$v", 'If ( $action = "Deleted" ; JSONGetElement ( Audit::Copy ; $f ) ; JSONGetElement ( $changes ; $f & ".from" ) )'),
    sv("$data", "JSONSetElement ( $data ; $f ; " + API_VALUE + " ; JSONString )"), END, ENDLOOP,
    iff('$data = "{}"'), *NOTE('"Nothing on this line can be restored."'), END,
    iff('$action = "Deleted"'), sv("$data", 'JSONSetElement ( $data ; "PrimaryKey" ; $id ; JSONString )'), END,
    api("$saved", 'Let ( ~r = ' + js([('"action"', 'If ( $action = "Deleted" ; "create" ; "update" )', S), ('"layouts"', '"Audit " & $table', S), ('"fieldData"', "$data", O),
        ('"options.prohibitmode"', '"script"', S), ('"options.entrymode"', '"script"', S)]) + ' ;\nIf ( $action = "Deleted" ; ~r ; JSONSetElement ( ~r ; "recordId" ; $recordId ; JSONString ) ) )'),
    sv("$error", 'JSONGetElement ( $saved ; "messages[0].code" )'),
    sv("$$AUDIT_NOTE", 'If ( $error = "0" ; "Restored. The restore is logged too." ; "Not restored: " & JSONGetElement ( $saved ; "messages[0].message" ) & " (error " & $error & ")" )'),
    {"stepID": 80, "step": "Refresh Window"}, ex('If ( $error = "0" ; "1" ; "0" )')]

CHANGES_TEXT = '''Case (
Audit::Action = "Start" ; "Starting copy" ;
Audit::Changes = "{}" or IsEmpty ( Audit::Changes ) ; "Changed before a starting copy was stored, so the old values are not known" ;
While ( [ ~j = Audit::Changes ; ~k = JSONListKeys ( ~j ; "" ) ; ~n = ValueCount ( ~k ) ; ~i = 0 ; ~out = "" ] ;
~i < ~n ;
[ ~i = ~i + 1 ; ~f = GetValue ( ~k ; ~i ) ; ~a = JSONGetElement ( ~j ; ~f & ".from" ) ; ~b = JSONGetElement ( ~j ; ~f & ".to" ) ;
~out = ~out & If ( ~i > 1 ; ¶ ) & ~f & ": " & Case ( Audit::Action = "New" ; ~b ; Audit::Action = "Deleted" ; ~a ; If ( IsEmpty ( ~a ) ; "(empty)" ; ~a ) & "  →  " & If ( IsEmpty ( ~b ) ; "(empty)" ; ~b ) ) ] ;
~out ) )'''

# ---------- schema ----------
def f(t, n, ty="text", comment=None, **k): return {"op": "create:field", "table": t, "name": n, "type": ty, **({"comment": comment} if comment else {}), **k}
def box(l, t, w, h): return {"left": l, "top": t, "width": w, "height": h}
TL = {"top": True, "left": True, "right": False, "bottom": False}
def label(t, b, style, **k): return {"type": "label", "text": t, "bounds": box(*b), "style": style, "anchors": TL, **k}
def field(n, b, style, **k): return {"type": "field", "field": n, "label": "", "bounds": box(*b), "style": style, "anchors": TL, "browseEntry": "viewOnly", "findEntry": "edit", **k}
def button(t, b, style, action, **k): return {"type": "button", "text": t, "bounds": box(*b), "style": style, "anchors": TL, "action": action, "showHandCursor": True, **k}
AUDIT_TEXT = ["SaveID", "TableName", "__fk_ID", "Action", "ChangedBy", "LayoutName", "ScriptName", "Changes", "Copy"]

ops = [{"op": "create:table", "name": "Audit"},
    f("Audit", "PrimaryKey", options={"primaryKey": True, "autoEnter": {"type": "calc", "calculation": {"text": "Get ( UUID )", "context": "Audit"}, "prohibitModification": True}}),
    f("Audit", "CreationTimestamp", "timestamp", options={"autoEnter": {"type": "variable", "variable": "creationTimestamp", "prohibitModification": True}}),
    f("Audit", "Seq", "number", "Order of the entries", options={"autoEnter": {"type": "serial", "generate": "onCreation", "next": "1", "increment": 1, "prohibitModification": True}})]
NOTES = {"SaveID": "Same for every record changed in one save", "__fk_ID": "PrimaryKey of the record that was changed", "Action": "New, Modified, Deleted or Start", "Changes": "JSON: old and new value of each changed field", "Copy": "JSON: the record's values after this change"}
ops += [f("Audit", x, comment=NOTES.get(x)) for x in AUDIT_TEXT]
ops.append(f("Audit", "ChangesText", comment="The changes, easy to read", fieldType="calculated", calculation={"text": CHANGES_TEXT, "context": "Audit"}, options={"stored": False}))
for t, fs in TABLES.items():
    ops.append(f(t, "AuditData", comment="Values the audit logs at each save. Add a field here to log it", fieldType="calculated", calculation={"text": audit_data(t, fs), "context": t}, options={"stored": False}))
ops += [{"op": "create:tableOccurrence", "name": "Audit_Save", "table": "Audit"},
    {"op": "create:relation", "left": "Audit", "right": "Audit_Save", "predicates": [{"leftField": "SaveID", "op": "=", "rightField": "SaveID"}], "rightRecords": {"createRelated": True}}]
def plain(name, to, fields, extra=()):
    return {"op": "create:layout", "name": name, "tableOccurrence": to, "theme": THEME, "folder": "API", "hidden": True, "parts": [{"type": "body", "height": max(500, 60 + 26 * len(fields))}],
            "objects": [field(f"{to}::{x}", (200, 20 + 26 * i, 300, 22), "UI Kit - Edit Box", browseEntry="edit") for i, x in enumerate(fields)] + list(extra)}
ops.append(plain("Audit", "Audit", ["Seq", "CreationTimestamp"] + AUDIT_TEXT, [{"type": "portal", "objectName": "more", "tableOccurrence": "Audit_Save", "rows": 3, "bounds": box(20, 380, 900, 90),
    "objects": [{"type": "field", "field": "Audit_Save::" + x, "label": "", "bounds": box(4 + 95 * j, 2, 90, 20)} for j, x in enumerate(AUDIT_TEXT)]}]))
for t, fs in TABLES.items():
    ops.append(plain("Audit " + t, t, ["PrimaryKey"] + fs))
ops += [{"op": "create:script", "name": n, "folder": "Audits", "runWithFullAccess": full, "body": b} for n, b, full in
        (("Audit Save", SAVE, True), ("Audit Seed", SEED, True), ("Audit Restore", RESTORE, False))]
R = 'Audit::Action = "New" or Audit::Action = "Start" or Audit::Changes = "{}" or ( Audit::TableName = "DevTime" and Get ( AccountName ) <> "Riley Barlow" )'
def deny(names, table=False):
    """Only full access accounts may see the log: it also holds dev time."""
    return [{"op": "update:privilegeSet", "name": p, **({"records": {"tables": [{"name": "Audit", "view": "no", "edit": "no", "create": "no", "delete": "no", "fields": {"access": "none"}}]}} if table else {}),
             "layouts": {"layouts": [{"name": n, "access": "noAccess"} for n in names]}} for p in CUSTOM_SETS]
ops += deny(["Audit"] + ["Audit " + t for t in TABLES], True)
card = []
card.append({"op": "create:layout", "name": "Audit History", "tableOccurrence": "Audit", "theme": THEME, "folder": "API", "hidden": True, "geometry": {"baseWidth": 900},
    "viewStyles": {"default": "list"},
    "parts": [{"type": "header", "height": 44}, {"type": "body", "height": 96}, {"type": "footer", "height": 52}],
    "objects": [label("History", (20, 8, 300, 28), "• Header Text"),
        field("Audit::CreationTimestamp", (20, 52, 180, 20), "UI Kit - List Row Title"),
        field("Audit::ChangedBy", (20, 74, 180, 18), "UI Kit - List Row Status"),
        field("Audit::ScriptName", (20, 94, 180, 18), "UI Kit - List Row Status"),
        field("Audit::Action", (210, 52, 90, 20), "UI Kit - List Row Title"),
        field("Audit::ChangesText", (310, 50, 460, 84), "UI Kit - Note Box", showVerticalScrollBar=True, browseEntry="edit"),
        button("Restore", (786, 54, 94, 30), "UI Kit - Button Secondary", perform("Audit Restore"), hideCondition=R),
        label("<<$$AUDIT_NOTE>>", (20, 156, 700, 20), "UI Kit - Muted Text"),
        button("Close", (786, 150, 94, 32), "UI Kit - Button Primary", {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True})]})
card.append({"op": "create:script", "name": "Audit History", "folder": "Audits", "runWithFullAccess": False, "body": HISTORY})
card += deny(["Audit History"])

def named(o): return (o["op"], o.get("table"), o.get("name"))
def assets_ops():
    """For a file that already has the audit for dev time and tickets."""
    out = [o for o in ops if named(o) in {("create:field", "Assets", "AuditData"), ("create:layout", None, "Audit Assets")}]
    return out + deny(["Audit Assets"])
seed_update = [{"op": "update:script", "name": "Audit Seed", "body": SEED, "token": "READ_FIRST"}]  # after a4_assets: read the script, then token.py


# History button, footer of the main ticket and asset screens: layout id, left, top, anchors
T = {"top": True, "left": False, "right": False, "bottom": False}
SCREENS = [(26, 320, 936, T), (49, 320, 816, T), (50, 320, 893, T), (51, 320, 813, T), (161, 320, 816, T), (29, 336, 590, TL), (34, 336, 926, TL)]
buttons = [{"op": "update:layout", "id": i, "addObjects": [{"type": "button", "text": "History", "bounds": box(l, t, 90, 25), "style": "Accent Button 1", "anchors": a, "showHandCursor": True,
            "tooltip": '"Show what was changed on this record"', "hideCondition": f"Get ( AccountPrivilegeSetName ) <> {FULL}", "action": perform("Audit History")}]} for i, l, t, a in SCREENS]

trigger = [{"op": "update:fileOptions", "triggers": [{"event": "OnWindowTransaction", "script": "Audit Save", "field": "AuditData"}]}]
auto = {"PrimaryKey": {"primaryKey": True, "autoEnter": {"type": "calc", "calculation": {"text": "Get ( UUID )", "context": "DevTime"}, "prohibitModification": True}}}
testcopy = [{"op": "update:fileOptions", "triggers": [{"event": "OnFirstWindowOpen", "script": ""}, {"event": "OnLastWindowClose", "script": ""}]}, {"op": "create:table", "name": "DevTime"}]
testcopy += [f("DevTime", x["name"], x["type"], **({"options": auto[x["name"]]} if x["name"] in auto else {})) for x in DEVTIME if x["fieldType"] == "normal"]

if __name__ == "__main__":
    for name, o in (("a0_testcopy", testcopy), ("a1_base", ops), ("a2_card", card), ("a3_trigger", trigger), ("a4_assets", assets_ops()), ("a4_seed", seed_update), ("a5_buttons", buttons)):
        with open(os.path.join(HERE, name + ".ndjson"), "w") as fh: fh.write("\n".join(json.dumps(x, ensure_ascii=False) for x in o) + "\n")
    print({t: len(v) for t, v in TABLES.items()}, "ops", len(ops))
