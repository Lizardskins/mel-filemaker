#!/usr/bin/env python3
"""Audit Log screen: search every logged change by table, field, person, dates, or ticket/asset. Writes l1_fields, l2_scripts, l3_screen, l4_open (.ndjson), applied in that order."""
import json, os
import audit_build as b
from audit_build import c, sv, iff, ELSE, END, ex, perform, setf, COMMIT, INIT, head, f, box, label, field, button, TL, THEME
HERE = os.path.dirname(os.path.abspath(__file__))
ADMINS = ["Admin", "Admin Dan"]
OTHERS = ["Consultant", "Billing"]
GLOBALS = [("gTable", "text"), ("gField", "text"), ("gBy", "text"), ("gFrom", "date"), ("gTo", "date"), ("gRecord", "text")]
STORED = ["PrimaryKey", "CreationTimestamp", "Seq"] + b.AUDIT_TEXT
SEES = 'Audit::TableName <> "DevTime"'
FREEZE = {"stepID": 79, "step": "Freeze Window"}
REFRESH = {"stepID": 80, "step": "Refresh Window"}
LOOP, ENDLOOP = {"stepID": 71, "step": "Loop"}, {"stepID": 73, "step": "End Loop"}
def xl(x): return {"stepID": 72, "step": "Exit Loop If", "condition": x}
def note(t): return sv("$$AUDIT_LOG_NOTE", t)

LABEL = '''Case (
Audit::TableName = "Tickets" ; "Ticket " & JSONGetElement ( Audit::Copy ; "Ticket Number" ) & "  ·  " & JSONGetElement ( Audit::Copy ; "Facility Name" ) ;
Audit::TableName = "Assets" ; Let ( [ ~id = JSONGetElement ( Audit::Copy ; "Facility Equipment ID" ) ; ~sn = JSONGetElement ( Audit::Copy ; "Unit Serial Number" ) ] ;
  JSONGetElement ( Audit::Copy ; "Asset Type" ) & " " & If ( IsEmpty ( ~id ) ; If ( not IsEmpty ( ~sn ) ; "SN " & ~sn ) ; ~id ) ) & "  ·  " & JSONGetElement ( Audit::Copy ; "Facility" ) ;
Audit::TableName = "DevTime" ; "Dev time " & JSONGetElement ( Audit::Copy ; "StartTS" ) ;
Audit::TableName )'''

fields = [f("Audit", n, t, "Audit Log search filter", options={"global": True}) for n, t in GLOBALS]
fields.append(f("Audit", "RecordLabel", comment="Which ticket, asset or dev time line, for the Audit Log", fieldType="calculated", calculation={"text": LABEL, "context": "Audit"}, options={"stored": False}))
names = sorted({x for fs in b.TABLES.values() for x in fs}, key=str.lower)
fields += [{"op": "create:valueList", "name": "Audit Tables", "type": "custom", "values": ["Tickets", "Assets", "DevTime"]},
           {"op": "create:valueList", "name": "Audit Fields", "type": "custom", "values": names},
           {"op": "create:valueList", "name": "Audit Changed By", "type": "field", "field": {"occurrence": "Audit", "field": "ChangedBy"}}]

IDS = ('Let ( [ ~r = Trim ( Audit::gRecord ) ;\n'
       '~t = If ( Filter ( ~r ; "0123456789" ) = ~r ; ExecuteSQL ( "SELECT PrimaryKey FROM Tickets WHERE \\"Ticket Number\\" = ?" ; "" ; "" ; GetAsNumber ( ~r ) ) ) ;\n'
       '~a = ExecuteSQL ( "SELECT PrimaryKey FROM Assets WHERE \\"Facility Equipment ID\\" = ? OR \\"Unit Serial Number\\" = ?" ; "" ; "" ; ~r ; ~r ) ] ;\n'
       'List ( If ( ~t <> "?" ; ~t ) ; If ( ~a <> "?" ; ~a ) ) )')
DATES = ('Case ( not IsEmpty ( Audit::gFrom ) and not IsEmpty ( Audit::gTo ) ; GetAsText ( Audit::gFrom ) & "..." & GetAsText ( Audit::gTo ) ;\n'
         'not IsEmpty ( Audit::gFrom ) ; "≥" & GetAsText ( Audit::gFrom ) ; not IsEmpty ( Audit::gTo ) ; "≤" & GetAsText ( Audit::gTo ) ; "" )')
def crit(fld, cond, val): return [iff(cond), setf(fld, val), END]
SEARCH = head("Find changes in the Audit Log by the filters in its header. Starting copies are left out.", "Audit Log, Audit Log", "none") + [FREEZE, COMMIT, c(),
    c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
    sv("$field", "Trim ( Audit::gField )"), sv("$ids", '""'), sv("$n", "1"),
    iff("not IsEmpty ( Trim ( Audit::gRecord ) )"), sv("$ids", IDS), sv("$n", "ValueCount ( $ids )"),
    iff("$n = 0"), sv("$ids", '"none"'), sv("$n", "1"), END, END, c(),
    c("----------DO SCRIPT ACTION-----------"), c("One find request per matching ticket or asset, each with every filter"),
    sv("$i", "0"), LOOP, sv("$i", "$i + 1"), xl("$i > $n"),
    iff("$i = 1"), {"stepID": 22, "step": "Enter Find Mode", "pause": False}, ELSE, {"stepID": 7, "step": "New Record/Request"}, END,
    setf("Audit::Action", '"*"'),
    *crit("Audit::TableName", "not IsEmpty ( Audit::gTable )", '"==" & Audit::gTable'),
    *crit("Audit::ChangedBy", "not IsEmpty ( Audit::gBy )", '"==" & Audit::gBy'),
    *crit("Audit::CreationTimestamp", "not IsEmpty ( Audit::gFrom & Audit::gTo )", DATES),
    *crit("Audit::Changes", "not IsEmpty ( $field )", '"\\"" & $field & "\\""'),
    *crit("Audit::__fk_ID", "not IsEmpty ( $ids )", '"==" & GetValue ( $ids ; $i )'),
    ENDLOOP,
    {"stepID": 7, "step": "New Record/Request"}, setf("Audit::Action", '"==Start"'), {"stepID": 25, "step": "Omit Record"},
    {"stepID": 28, "step": "Perform Find", "restore": False}, c(),
    c("The find matches the field name anywhere in the changes; keep only rows where that field itself changed"),
    iff("not IsEmpty ( $field ) and Get ( FoundCount ) ≤ 5000"), sv("$i", "Get ( FoundCount )"), LOOP, xl("$i < 1"),
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "byCalculation", "record": "$i", "withDialog": False},
    iff('IsEmpty ( JSONGetElement ( Audit::Changes ; "[\'" & $field & "\']" ) )'), {"stepID": 25, "step": "Omit Record"}, END,
    sv("$i", "$i - 1"), ENDLOOP, END,
    {"stepID": 39, "step": "Sort Records", "withDialog": False, "restore": True, "sortOrder": {"fields": [{"field": "Audit::Seq", "order": "descending"}]}},
    {"stepID": 16, "step": "Go to Record/Request/Page", "selection": "first", "withDialog": False}, c(),
    c("----------WRAP UP-----------"),
    note('Case ( $ids = "none" ; "No ticket or asset has the number " & Trim ( Audit::gRecord ) & "." ; Get ( FoundCount ) = 0 ; "No changes match these filters." ;'
         ' Get ( FoundCount ) & If ( Get ( FoundCount ) = 1 ; " change" ; " changes" ) )'),
    REFRESH, ex('"1"')]

OPEN_WIN = head("Open the Audit Log in its own window, showing the last 7 days.", "Any, Audit Log", "none") + [
    {"stepID": 122, "step": "New Window", "name": '"Audit Log"', "layout": "Audit Log", "width": "1240", "height": "780", "style": {"type": "document"}},
    iff('Get ( LayoutName ) ≠ "Audit Log"'), {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True}, ex('"0"'), END,
    {"stepID": 29, "step": "Show/Hide Toolbars", "state": "hide", "includeEditRecordToolbar": False, "lock": False},
    iff("IsEmpty ( Audit::gFrom & Audit::gTo & Audit::gTable & Audit::gField & Audit::gBy & Audit::gRecord )"), setf("Audit::gFrom", "Get ( CurrentDate ) - 7"), END,
    perform("Audit Log Search"), ex('"1"')]

CLEAR = head("Clear the Audit Log filters and show the last 7 days.", "Audit Log, Audit Log", "none") + [
    *[setf("Audit::" + n, '""') for n, _ in GLOBALS if n != "gFrom"], setf("Audit::gFrom", "Get ( CurrentDate ) - 7"),
    perform("Audit Log Search"), ex('"1"')]

OPEN_REC = head("Open the ticket or asset of the Audit Log row clicked, the same way the rest of MEL opens it.", "Audit Log, ticket or asset screen", "none") + [
    sv("$table", "Audit::TableName"), sv("$id", "Audit::__fk_ID"), sv("$$AUDIT_LOG_NOTE", '""'),
    iff('$table = "Tickets"'),
    sv("$num", 'ExecuteSQL ( "SELECT \\"Ticket Number\\" FROM Tickets WHERE PrimaryKey = ?" ; "" ; "" ; $id )'),
    iff('IsEmpty ( $num ) or $num = "?"'), note('"That ticket has been deleted. Its last values are in the changes shown here."'), REFRESH, ex('"0"'), END,
    setf("Midwest Medical Physics::SearchTicketNumber", "$num"), perform("Find ticket from home page"),
    {"stepID": 125, "step": "Else If", "condition": '$table = "Assets"'},
    iff('IsEmpty ( ExecuteSQL ( "SELECT PrimaryKey FROM Assets WHERE PrimaryKey = ?" ; "" ; "" ; $id ) )'),
    note('"That asset has been deleted. Its last values are in the changes shown here."'), REFRESH, ex('"0"'), END,
    {"stepID": 122, "step": "New Window", "name": '"Asset"', "layout": "Asset Detail", "style": {"type": "document"}},
    {"stepID": 22, "step": "Enter Find Mode", "pause": False}, setf("Assets::PrimaryKey", '"==" & $id'), {"stepID": 28, "step": "Perform Find", "restore": False},
    {"stepID": 31, "step": "Adjust Window", "action": "resizeToFit"},
    END, ex('"1"')]

W = 1240
HL = "UI Kit - Field Label"
LIGHT = [{"part": "self", "state": "normal", "set": {"color": "rgba(86%,86%,86%,1)"}}]   # the header is dark, the muted style is too
def filt(t, x, w, fld, **k):
    return [label(t, (x, 52, w, 18), "UI Kit - Muted Text", localStyle=LIGHT), field("Audit::" + fld, (x, 72, w, 28), k.pop("style", "UI Kit - Edit Box"), browseEntry="edit", **k)]
layout = {"op": "create:layout", "name": "Audit Log", "tableOccurrence": "Audit", "theme": THEME, "folder": "Reports", "hidden": False, "geometry": {"baseWidth": W},
    "viewStyles": {"default": "list"},
    "parts": [{"type": "header", "height": 116}, {"type": "body", "height": 96}],
    "objects": [label("Audit Log", (20, 10, 260, 32), "• Header Text"),
        label("<<$$AUDIT_LOG_NOTE>>", (290, 18, 700, 20), "UI Kit - Muted Text", localStyle=LIGHT),
        button("Close", (W - 120, 12, 100, 30), "UI Kit - Button Secondary", {"stepID": 121, "step": "Close Window", "window": "current", "currentFileOnly": True}),
        *filt("Table", 20, 130, "gTable", style="UI Kit - Pop-up Menu", control="popupMenu", valueList="Audit Tables", includeShowHideIcon=True),
        *filt("Field", 160, 210, "gField", style="UI Kit - Pop-up Menu", control="popupMenu", valueList="Audit Fields", includeShowHideIcon=True),
        *filt("Changed by", 380, 170, "gBy", style="UI Kit - Pop-up Menu", control="popupMenu", valueList="Audit Changed By", includeShowHideIcon=True),
        *filt("From", 560, 120, "gFrom", style="UI Kit - Date Picker", control="dropDownCalendar", includeShowHideIcon=True),
        *filt("To", 690, 120, "gTo", style="UI Kit - Date Picker", control="dropDownCalendar", includeShowHideIcon=True),
        *filt("Ticket # or asset ID", 820, 170, "gRecord", placeholderText='"Any"'),
        button("Search", (1000, 72, 100, 28), "UI Kit - Button Primary", perform("Audit Log Search")),
        button("Clear", (1110, 72, 100, 28), "UI Kit - Button Secondary", perform("Audit Log Clear")),
        field("Audit::CreationTimestamp", (20, 116 + 8, 170, 20), "UI Kit - List Row Title"),
        field("Audit::ChangedBy", (20, 116 + 30, 170, 18), "UI Kit - List Row Status"),
        field("Audit::ScriptName", (20, 116 + 50, 170, 18), "UI Kit - List Row Status"),
        field("Audit::RecordLabel", (200, 116 + 8, 300, 20), "UI Kit - List Row Title"),
        field("Audit::Action", (200, 116 + 30, 300, 18), "UI Kit - List Row Status"),
        field("Audit::ChangesText", (510, 116 + 6, 590, 84), "UI Kit - Note Box", showVerticalScrollBar=True, browseEntry="edit"),
        button("Open", (1110, 116 + 8, 100, 28), "UI Kit - Button Secondary", perform("Audit Log Open"), hideCondition='Audit::TableName = "DevTime"')]}
scripts = [{"op": "create:script", "name": n, "folder": "Audits", "runWithFullAccess": False, "body": body, **({"hidden": True} if n != "Audit Log" else {})}
           for n, body in (("Audit Log Search", SEARCH), ("Audit Log Clear", CLEAR), ("Audit Log Open", OPEN_REC), ("Audit Log", OPEN_WIN))]
lim = {"tableOccurrence": "Audit", "text": SEES}
access = [{"op": "update:privilegeSet", "name": p, "records": {"tables": [{"name": "Audit", "view": "limited", "viewCalculation": lim, "edit": "limited", "editCalculation": lim, "create": "no", "delete": "no",
            "fields": {"fields": [{"name": n, "access": "viewOnly"} for n in STORED + ["ChangesText", "RecordLabel"]] + [{"name": n, "access": "modifiable"} for n, _ in GLOBALS]}}]},
           "layouts": {"layouts": [{"name": "Audit Log", "access": "viewOnly", "records": "modifiable"}]}} for p in ADMINS]
access += [{"op": "update:privilegeSet", "name": p, "layouts": {"layouts": [{"name": "Audit Log", "access": "noAccess"}]}} for p in OTHERS]
label_fix = [{"op": "update:field", "table": "Audit", "name": "RecordLabel", "calculation": {"text": LABEL, "context": "Audit"}}]
stages = (("l1_fields", fields), ("l2_scripts", scripts[:3]), ("l3_screen", [layout]), ("l4_open", scripts[3:] + access))

for name, ops in stages:
    open(os.path.join(HERE, name + ".ndjson"), "w").write("\n".join(json.dumps(o, ensure_ascii=False) for o in ops) + "\n")
if __name__ == "__main__": print([len(o) for _, o in stages], len(names), "fields in list")


HOME = "Consultant Home"
def home_ops(objects):
    """An Audit Log button at the bottom of each Admin popover on Consultant Home (the full access one and the Admin one)."""
    ops = []
    for o in objects:
        if o["type"] != "popoverButton" or o.get("text") != "Admin": continue
        pop = o["popover"]
        if any(x.get("text") == "Audit Log" for x in pop["objects"]): continue
        low = max(x["bounds"]["top"] + x["bounds"]["height"] for x in pop["objects"])
        ops.append({"op": "update:layout", "name": HOME, "updateObjects": [{"id": pop["id"], "height": low + 3 + 43 + 28}]})
        ops.append({"op": "update:layout", "name": HOME, "addObjects": [{"type": "button", "text": "Audit Log", "style": "Navigation Button", "parent": pop["id"],
                    "bounds": box(18, low + 3, 176, 43), "action": perform("Audit Log"), "showHandCursor": True}]})
    return ops


if __name__ == "__main__" and len(__import__("sys").argv) > 2:
    import sys
    objs = json.load(open(sys.argv[1]))["result"]["contents"]["objects"]
    open(sys.argv[2], "w").write("\n".join(json.dumps(o) for o in home_ops(objs)) + "\n")
