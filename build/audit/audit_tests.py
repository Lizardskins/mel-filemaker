"""Test scripts for the private test copy only."""
import json, os
from audit_build import *
US = "Get ( CurrentTimeUTCMicroseconds )"
lay = lambda l: {"stepID": 6, "step": "Go to Layout", "layout": l}
ALL = {"stepID": 23, "step": "Show All Records"}
rec = lambda s: {"stepID": 16, "step": "Go to Record/Request/Page", "selection": s, "withDialog": False}
ERR = {"stepID": 86, "step": "Set Error Capture", "on": True}
PICK = [lay("Audit Tickets"), {"stepID": 22, "step": "Enter Find Mode", "pause": False}, setf("Tickets::Scheduled Date", '"*"'), {"stepID": 28, "step": "Perform Find", "restore": False}, rec("last"), sv("$$TID", "Tickets::PrimaryKey"), sv("$$TDATE", "GetAsText ( Tickets::Scheduled Date )")]
MS = lambda v: sv(v, f"Round ( ( {US} - $s0 ) / 1000 ; 0 )")
cases = {
 "T seed": [sv("$s0", US), perform("Audit Seed"), sv("$$SEEDED", "Get ( ScriptResult )"), MS("$$SEED_MS")],
 "T blank": PICK + [setf("Tickets::Scheduled Date", '""'), COMMIT],
 "T hist": [perform("Audit History", js([('"table"', '"Tickets"', S), ('"id"', "$$TID", S)])), sv("$$HIST", 'Get ( FoundCount ) & " rows, " & Get ( LayoutName ) & ": " & Audit::ChangesText')],
 "T restore": [perform("Audit Restore"), sv("$$REST", "$$AUDIT_NOTE"), perform("Audit History", '"close"')],
 "T dev": [lay("Audit DevTime"), {"stepID": 7, "step": "New Record/Request"}, setf("DevTime::StartTS", "Get ( CurrentTimeStamp )"), setf("DevTime::Billable", '"Yes"'), setf("DevTime::PaymentURL", '"https://secret"'), COMMIT,
           setf("DevTime::LastSeenTS", "Get ( CurrentTimeStamp )"), setf("DevTime::OpenFiles", '"X"'), COMMIT, setf("DevTime::Discount", "20"), COMMIT, sv("$e", "Get ( LastError )"), sv("$$DEVERR", "$e")],
 "T delete": [lay("Audit Tickets"), ALL, rec("last"), sv("$$TID", "Tickets::PrimaryKey"), sv("$$DELNUM", "Tickets::Ticket Number"), {"stepID": 9, "step": "Delete Record/Request", "withDialog": False}],
 "T loop10": [lay("Audit Tickets"), ALL, rec("first"), sv("$k", "0"), LOOP, sv("$k", "$k + 1"), setf("Tickets::Work Requested By", '"test " & Get ( CurrentTimeStamp ) & $k'), COMMIT, rec("next"), xl("$k ≥ 10"), ENDLOOP],
 "T bulk100": [lay("Audit Tickets"), ALL, rec("first"), {"stepID": 24, "step": "Show Omitted Only"}] ,
}
cases.pop("T bulk100")
report = [ex(js([('"audit"', 'ExecuteSQL ( "SELECT COUNT ( * ) FROM Audit" ; "" ; "" )', S), ('"start"', 'ExecuteSQL ( "SELECT COUNT ( * ) FROM Audit WHERE \\"Action\\" = \'Start\'" ; "" ; "" )', S),
  ('"tickets"', 'ExecuteSQL ( "SELECT COUNT ( * ) FROM Tickets" ; "" ; "" )', S), ('"seeded"', '$$SEEDED & " in " & $$SEED_MS & " ms"', S), ('"tid"', '$$TID & " date was " & $$TDATE', S),
  ('"dateNow"', 'ExecuteSQL ( "SELECT \\"Scheduled Date\\" FROM Tickets WHERE PrimaryKey = ?" ; "" ; "" ; $$TID )', S), ('"exists"', 'ExecuteSQL ( "SELECT \\"Ticket Number\\" FROM Tickets WHERE PrimaryKey = ?" ; "" ; "" ; $$TID ) & " / " & $$DELNUM', S),
  ('"hist"', "$$HIST", S), ('"rest"', "$$REST", S), ('"deverr"', "$$DEVERR", S), ('"ms"', "$$AUDIT_MS", S), ('"log"', 'ExecuteSQL ( "SELECT Status FROM ScriptLog WHERE ScriptName LIKE \'Audit%\'" ; "" ; " ^ " )', S),
  ('"rows"', 'ExecuteSQL ( "SELECT Seq, \\"Action\\", TableName, ChangedBy, LayoutName, ScriptName, Changes FROM Audit WHERE \\"Action\\" <> \'Start\' ORDER BY Seq DESC FETCH FIRST 6 ROWS ONLY" ; " ~ " ; " ^ " )', S)]))]
out = [{"op": "create:script", "name": n, "body": [ERR, *b, ex('"{}"')]} for n, b in cases.items()] + [{"op": "create:script", "name": "T report", "body": report}]
open(os.path.join(HERE, "a9_tests.ndjson"), "w").write("\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n")
