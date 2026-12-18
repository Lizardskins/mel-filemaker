cd ~/Developer/FileMakerDevelopment/adk-project; FM="$HOME/Library/Application Support/ADK/fm-cli/fm-cli"; S=/private/tmp/claude-501/s/290739503840/scratchpad; python3 -I - <<'E'
import json,sys
sys.path.insert(0,'/private/tmp/claude-501/s/290739503840/scratchpad/gen')
S='/private/tmp/claude-501/s/290739503840/scratchpad'
def c(t=""): return {"stepID":89,"step":"#","text":t} if t else {"stepID":89,"step":"#"}
def sv(n,v): return {"stepID":141,"step":"Set Variable","name":n,"value":v}
sf=lambda f,v:{"stepID":76,"step":"Set Field","field":"ZZ_ADK_Test::"+f,"value":v}
commit={"stepID":75,"step":"Commit Records/Requests","skipDataEntryValidation":False,"withDialog":False,"forceCommit":False}
body=[c("PURPOSE:"),c("Test harness for Audit Begin / Audit End on the ZZ_ADK_Test table. Safe to delete."),
 {"stepID":86,"step":"Set Error Capture","on":True},
 {"stepID":6,"step":"Go to Layout","layout":"ZZ_ADK_Test Dashboard"},
 {"stepID":21,"step":"Show All Records"},
 {"stepID":7,"step":"New Record/Request"},
 sf("Title",'"audit test"'),sf("Status",'"open"'),sf("Priority","1"),commit,
 c("Case 1: fields change between Begin and End -> expect one audit log"),
 {"stepID":1,"step":"Perform Script","script":"Audit Begin","parameter":'"ZZ_ADK_AuditTest"'},
 sf("Title",'"audit test - edited"'),sf("Priority","2"),commit,
 {"stepID":1,"step":"Perform Script","script":"Audit End"},
 sv("$r1","Get ( ScriptResult )"),
 c("Case 2: nothing changes -> expect no audit log"),
 {"stepID":1,"step":"Perform Script","script":"Audit Begin","parameter":'"ZZ_ADK_AuditTest"'},
 {"stepID":1,"step":"Perform Script","script":"Audit End"},
 sv("$r2","Get ( ScriptResult )"),
 c("Clean up the test record"),
 {"stepID":10,"step":"Delete Record/Request","withDialog":False},
 {"stepID":103,"step":"Exit Script","result":'"case1=" & $r1 & "¶case2=" & $r2 & "¶error=" & $$AUDIT_ERROR'}]
open(S+'/test_script.ndjson','w').write(json.dumps({"op":"create:script","name":"ZZ_ADK_AuditTest","body":body},ensure_ascii=False)+'\n')
E
"$FM" --file="fmnet://localhost/MEL2" --username=AIAgent --prompt --dry-run --out=$S/tdry.out $S/test_script.ndjson 2>&1 | tail -1; head -c 400 $S/tdry.out; echo; "$FM" --file="fmnet://localhost/MEL2" --username=AIAgent --prompt --out=$S/t.out $S/test_script.ndjson 2>&1 | tail -1; head -c 300 $S/t.out