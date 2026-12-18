mkdir -p /private/tmp/claude-501/s/290739503840/scratchpad/gen; cat > /private/tmp/claude-501/s/290739503840/scratchpad/gen/build_audit.py <<'PYEOF'
import json, sys
S='/private/tmp/claude-501/s/290739503840/scratchpad'

def c(t=""): return {"stepID":89,"step":"#","text":t} if t else {"stepID":89,"step":"#"}
def sv(name,value): return {"stepID":141,"step":"Set Variable","name":name,"value":value}
def IF(cond): return {"stepID":68,"step":"If","condition":cond}
ELSE={"stepID":69,"step":"Else"}
ENDIF={"stepID":70,"step":"End If"}
LOOP={"stepID":71,"step":"Loop"}
ENDLOOP={"stepID":73,"step":"End Loop"}
def XLOOP(cond): return {"stepID":72,"step":"Exit Loop If","condition":cond}
def EXIT(res): return {"stepID":103,"step":"Exit Script","result":res}
def API(target,req): return {"stepID":203,"step":"Execute FileMaker Data API","target":target,"request":req,"select":True}

def header(purpose, date="2026-12-06"):
    return [c("PURPOSE:"),c(purpose),c("Start, End Context: Any, Any"),c(date+", RB, Created script."),c(),c(),
            c("----------INITIALIZE-----------"),
            {"stepID":85,"step":"Allow User Abort","on":False},
            {"stepID":86,"step":"Set Error Capture","on":True},
            c(),c(),c("----------HANDLE UI ERRORS-----------"),c(),c(),
            c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
            c("Constants"),c("Variables"),c("Parameters"),
            sv("$sp","Get ( ScriptParameter )")]

TS_US = lambda v: ('Right ( "0" & Month ( %s ) ; 2 ) & "/" & Right ( "0" & Day ( %s ) ; 2 ) & "/" & Year ( %s ) & " " & '
                   'Right ( "0" & Hour ( %s ) ; 2 ) & ":" & Right ( "0" & Minute ( %s ) ; 2 ) & ":" & Right ( "0" & Int ( Seconds ( %s ) ) ; 2 )') % ((v,)*6)

# ---------------- AUDIT BEGIN ----------------
begin = header("Snapshot the current record through the FileMaker Data API so Audit End can compare it. Call at the START of a script: Perform Script [ Audit Begin ; Parameter: Get ( ScriptName ) ]. Pushes onto $$AUDIT_STACK, so calls can nest.")
begin += [
 sv("$label",'If ( IsEmpty ( $sp ) ; "Unlabeled" ; $sp )'),
 sv("$table","Get ( LayoutTableName )"),
 sv("$layout","Get ( LayoutName )"),
 sv("$recordID","Get ( RecordID )"),
 c(),c(),c("----------DO SCRIPT ACTION-----------"),c("********Do sub action********"),
 IF('IsEmpty ( $table ) or IsEmpty ( $recordID ) or $recordID = 0'),
 EXIT('"0"'),
 ENDIF,
 c("Read the record as it is right now (all fields on the current layout)"),
 sv("$request",'JSONSetElement ( "{}" ;\r[ "action" ; "read" ; JSONString ] ;\r[ "layouts" ; $layout ; JSONString ] ;\r[ "recordId" ; $recordID ; JSONString ]\r)'),
 API("$response","$request"),
 IF('JSONGetElement ( $response ; "messages[0].code" ) <> 0'),
 sv("$$AUDIT_ERROR",'"Audit Begin: Data API read failed - " & JSONGetElement ( $response ; "messages[0].message" )'),
 EXIT('"0"'),
 ENDIF,
 sv("$before",'JSONGetElement ( $response ; "response.data[0].fieldData" )'),
 sv("$pk",'If ( PatternCount ( JSONListKeys ( $before ; "" ) ; "PrimaryKey" ) ; JSONGetElement ( $before ; "PrimaryKey" ) ; $recordID )'),
 sv("$entry",'JSONSetElement ( "{}" ;\r[ "script" ; $label ; JSONString ] ;\r[ "layout" ; $layout ; JSONString ] ;\r[ "table" ; $table ; JSONString ] ;\r[ "recordId" ; $recordID ; JSONString ] ;\r[ "pk" ; $pk ; JSONString ] ;\r[ "user" ; Get ( AccountName ) ; JSONString ] ;\r[ "timestamp" ; Get ( CurrentTimeStamp ) ; JSONString ] ;\r[ "before" ; $before ; JSONObject ]\r)'),
 c("Push onto the stack"),
 sv("$stack",'If ( IsEmpty ( $$AUDIT_STACK ) ; "[]" ; $$AUDIT_STACK )'),
 sv("$$AUDIT_STACK",'JSONSetElement ( $stack ; "[" & ValueCount ( JSONListKeys ( $stack ; "" ) ) & "]" ; $entry ; JSONObject )'),
 c(),c("----------WRAP UP-----------"),
 {"stepID":1,"step":"Perform Script","disabled":True,"script":"scriptLog","parameter":'Get ( ScriptName ) & ¶ & 1 & ¶ & Get ( ApplicationVersion )'},
 EXIT('"1"'),c()]

# ---------------- AUDIT END ----------------
end = header("Compare the record to the Audit Begin snapshot and write an AuditLog record plus one AuditChanges row per changed field - only when something actually changed. Call at the END of a script: Perform Script [ Audit End ].")
end += [
 sv("$count","0"),sv("$changeCount","0"),sv("$changes",'"[]"'),sv("$changedList",'""'),sv("$logPK",'""'),
 c(),c(),c("----------DO SCRIPT ACTION-----------"),c("********Do sub action********"),
 IF('IsEmpty ( $$AUDIT_STACK )'),
 EXIT('"0"'),
 ENDIF,
 c("Pop the newest snapshot"),
 sv("$n",'ValueCount ( JSONListKeys ( $$AUDIT_STACK ; "" ) )'),
 sv("$entry",'JSONGetElement ( $$AUDIT_STACK ; "[" & $n - 1 & "]" )'),
 sv("$$AUDIT_STACK",'If ( $n = 1 ; "" ; JSONDeleteElement ( $$AUDIT_STACK ; "[" & $n - 1 & "]" ) )'),
 sv("$label",'JSONGetElement ( $entry ; "script" )'),
 sv("$layout",'JSONGetElement ( $entry ; "layout" )'),
 sv("$table",'JSONGetElement ( $entry ; "table" )'),
 sv("$recordID",'JSONGetElement ( $entry ; "recordId" )'),
 sv("$pk",'JSONGetElement ( $entry ; "pk" )'),
 sv("$user",'JSONGetElement ( $entry ; "user" )'),
 sv("$before",'JSONGetElement ( $entry ; "before" )'),
 c("Read the same record again, by layout and record ID, wherever the user is now"),
 sv("$request",'JSONSetElement ( "{}" ;\r[ "action" ; "read" ; JSONString ] ;\r[ "layouts" ; $layout ; JSONString ] ;\r[ "recordId" ; $recordID ; JSONString ]\r)'),
 API("$response","$request"),
 IF('JSONGetElement ( $response ; "messages[0].code" ) <> 0'),
 c("Record gone (deleted?) or layout unavailable - nothing to compare"),
 sv("$$AUDIT_ERROR",'"Audit End: Data API read failed - " & JSONGetElement ( $response ; "messages[0].message" )'),
 EXIT('"0"'),
 ENDIF,
 sv("$after",'JSONGetElement ( $response ; "response.data[0].fieldData" )'),
 c("Compare field by field. Related (Occurrence::Field) values belong to other records and are skipped."),
 sv("$keys",'JSONListKeys ( $before ; "" )'),
 sv("$total",'ValueCount ( $keys )'),
 sv("$i","0"),
 LOOP,
 sv("$i","$i + 1"),
 XLOOP("$i > $total"),
 sv("$key",'GetValue ( $keys ; $i )'),
 IF('PatternCount ( $key ; "::" ) = 0'),
 sv("$from",'JSONGetElement ( $before ; $key )'),
 sv("$to",'JSONGetElement ( $after ; $key )'),
 IF('$from <> $to'),
 sv("$changes",'JSONSetElement ( $changes ; "[" & $changeCount & "]" ;\rJSONSetElement ( "{}" ;\r[ "field" ; $key ; JSONString ] ;\r[ "from" ; $from ; JSONString ] ;\r[ "to" ; $to ; JSONString ]\r) ; JSONObject )'),
 sv("$changeCount","$changeCount + 1"),
 sv("$changedList",'List ( $changedList ; $key )'),
 ENDIF,
 ENDIF,
 ENDLOOP,
 c("Only changed records get an audit log"),
 IF('$changeCount = 0'),
 EXIT('"0"'),
 ENDIF,
 c("Create the AuditLog record (script triggers prohibited so the audit cannot trigger itself)"),
 sv("$ts","Get ( CurrentTimeStamp )"),
 sv("$tsUS",TS_US("$ts")),
 sv("$data",'JSONSetElement ( "{}" ;\r[ "before" ; $before ; JSONObject ] ;\r[ "after" ; $after ; JSONObject ]\r)'),
 sv("$request",'JSONSetElement ( "{}" ;\r[ "action" ; "create" ; JSONString ] ;\r[ "layouts" ; "AuditLog" ; JSONString ] ;\r[ "options" ; "{ \\"prohibitmode\\" : \\"script\\" }" ; JSONObject ] ;\r[ "fieldData" ; JSONSetElement ( "{}" ;\r[ "Table" ; $table ; JSONString ] ;\r[ "Layout" ; $layout ; JSONString ] ;\r[ "Fields" ; $keys ; JSONString ] ;\r[ "Data" ; $data ; JSONString ] ;\r[ "Changed" ; $changedList ; JSONString ] ;\r[ "TriggerType" ; $label ; JSONString ] ;\r[ "__fk_ID" ; $pk ; JSONString ] ;\r[ "Modified" ; $changeCount ; JSONNumber ]\r) ; JSONObject ]\r)'),
 API("$response","$request"),
 IF('JSONGetElement ( $response ; "messages[0].code" ) <> 0'),
 sv("$$AUDIT_ERROR",'"Audit End: AuditLog create failed - " & JSONGetElement ( $response ; "messages[0].message" )'),
 EXIT('"0"'),
 ENDIF,
 c("AuditLog.PrimaryKey is auto-entered and cannot be supplied, so read it back"),
 sv("$request",'JSONSetElement ( "{}" ;\r[ "action" ; "read" ; JSONString ] ;\r[ "layouts" ; "AuditLog" ; JSONString ] ;\r[ "recordId" ; JSONGetElement ( $response ; "response.recordId" ) ; JSONString ]\r)'),
 API("$response","$request"),
 sv("$logPK",'JSONGetElement ( $response ; "response.data[0].fieldData.PrimaryKey" )'),
 c("One AuditChanges row per changed field"),
 sv("$j","0"),
 LOOP,
 XLOOP("$j >= $changeCount"),
 sv("$change",'JSONGetElement ( $changes ; "[" & $j & "]" )'),
 sv("$request",'JSONSetElement ( "{}" ;\r[ "action" ; "create" ; JSONString ] ;\r[ "layouts" ; "AuditChanges" ; JSONString ] ;\r[ "options" ; "{ \\"prohibitmode\\" : \\"script\\" }" ; JSONObject ] ;\r[ "fieldData" ; JSONSetElement ( "{}" ;\r[ "__fk_AuditLog" ; $logPK ; JSONString ] ;\r[ "__fk_ID" ; $pk ; JSONString ] ;\r[ "Table" ; $table ; JSONString ] ;\r[ "Layout" ; $layout ; JSONString ] ;\r[ "Field" ; JSONGetElement ( $change ; "field" ) ; JSONString ] ;\r[ "From" ; JSONGetElement ( $change ; "from" ) ; JSONString ] ;\r[ "To" ; JSONGetElement ( $change ; "to" ) ; JSONString ] ;\r[ "By" ; $user ; JSONString ] ;\r[ "TimeStamp" ; $tsUS ; JSONString ]\r) ; JSONObject ]\r)'),
 API("$response","$request"),
 IF('JSONGetElement ( $response ; "messages[0].code" ) <> 0'),
 sv("$$AUDIT_ERROR",'"Audit End: AuditChanges create failed - " & JSONGetElement ( $response ; "messages[0].message" )'),
 ENDIF,
 sv("$j","$j + 1"),
 ENDLOOP,
 c(),c("----------WRAP UP-----------"),
 {"stepID":1,"step":"Perform Script","disabled":True,"script":"scriptLog","parameter":'Get ( ScriptName ) & ¶ & 1 & ¶ & Get ( ApplicationVersion )'},
 EXIT('JSONSetElement ( "{}" ;\r[ "changed" ; $changeCount ; JSONNumber ] ;\r[ "auditLogId" ; $logPK ; JSONString ]\r)'),c()]

ops=[{"op":"create:script","name":"Audit Begin","folder":"Audits/New","body":begin},
     {"op":"create:script","name":"Audit End","folder":"Audits/New","body":end}]
open(S+'/audit_scripts.ndjson','w').write('\n'.join(json.dumps(o,ensure_ascii=False) for o in ops)+'\n')
print(len(begin),len(end))
PYEOF
python3 -I /private/tmp/claude-501/s/290739503840/scratchpad/gen/build_audit.py