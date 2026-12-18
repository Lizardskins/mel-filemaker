"""Step bodies for MEL's dev time scripts. The same three scripts go in MEL2-Dev and live MEL2."""
def c(t=""): return {"stepID":89,"step":"#",**({"text":t} if t else {})}
def sv(n,v): return {"stepID":141,"step":"Set Variable","name":n,"value":v,"repetition":"1"}
def iff(x): return {"stepID":68,"step":"If","condition":x}
ELSE={"stepID":69,"step":"Else"}; END={"stepID":70,"step":"End If"}
def ex(r): return {"stepID":103,"step":"Exit Script","result":r}
def run(p): return {"stepID":1,"step":"Perform Script","script":"DevTime Request","parameter":p}
def dlg(m): return {"stepID":87,"step":"Show Custom Dialog","title":'"Dev Time"',"message":m,"button1":'"OK"',"button1Commit":False}
def url(target,u,opt): return {"stepID":160,"step":"Insert from URL","target":target,"url":u,"curlOptions":opt,"verifySslCertificates":True,"select":True,"withDialog":False,"encodeUrl":False}
INIT=[c("----------INITIALIZE-----------"),{"stepID":85,"step":"Allow User Abort","on":False},{"stepID":86,"step":"Set Error Capture","on":True},c()]
OK='JSONGetElement ( $result ; "messages[0].code" ) = "0"'
BAD='JSONGetElement ( $result ; "messages[0].code" ) ≠ "0"'
MSG='JSONGetElement ( $result ; "messages[0].message" )'
DEVICE='Get ( PersistentID ) = "6C0E673F1ADD222833F3213E93EAB90B" or Get ( PersistentID ) = "B855D057BD6DA5CCD634EFAB32E80F9D"'
NOW='''Let ( [ ~t = Get ( CurrentTimestamp ) ; ~p = "0" ] ;
Right ( ~p & Month ( ~t ) ; 2 ) & "/" & Right ( ~p & Day ( ~t ) ; 2 ) & "/" & Year ( ~t ) & " " & Right ( ~p & Hour ( ~t ) ; 2 ) & ":" & Right ( ~p & Minute ( ~t ) ; 2 ) & ":" & Right ( ~p & Seconds ( ~t ) ; 2 )
)'''
def err(m): return 'JSONSetElement ( "{}" ; [ "messages[0].code" ; "-1" ; JSONString ] ; [ "messages[0].message" ; '+m+' ; JSONString ] )'

REQUEST=[
 c("PURPOSE: Send one dev time request to the DevTime table in live MEL2, from whichever MEL file this runs in."),
 c("Start, End Context: Any, Any"),
 c("2026-12-12, RB, Created script. MEL2-Dev runs this same script in live MEL2 through the data source MEL2 Live."),
 c("Parameter: JSON for Execute FileMaker Data API, without layouts: action (create, update, read), fieldData, recordId, query"),
 c("Returns: the Data API response. messages[0].code is 0 when it worked."),
 c(),*INIT,
 c("----------POPULATE PARAMETERS, VARIABLES, CONSTANTS-----------"),
 c("Constants"),
 sv("$liveFile",'"MEL2"'),sv("$layout",'"DevTimeQuery"'),
 c("Parameters"),
 sv("$sp","Get ( ScriptParameter )"),sv("$action",'JSONGetElement ( $sp ; "action" )'),
 c(),c("----------DO SCRIPT ACTION-----------"),
 c("********Choose where this session is saved********"),
 c("$$DEV_TIME_STORE is set only here, when a session starts, so a session always ends in the table it started in"),
 iff('$action = "create"'),
 sv("$$DEV_TIME_STORE",'If ( Get ( FileName ) = $liveFile ; "local" ; "live" )'),
 END,
 c("********This file's own table********"),
 iff('$$DEV_TIME_STORE ≠ "live"'),
 {"stepID":203,"step":"Execute FileMaker Data API","target":"$result","request":'JSONSetElement ( $sp ; "layouts" ; $layout ; JSONString )',"select":True},
 ex("$result"),
 END,
 c("********Live MEL2********"),
 c("Performing a script in live opens it hidden WITHOUT its startup script. If it was not already open, it is closed again after the session's last request, so it starts normally when opened by hand"),
 iff('IsEmpty ( FilterValues ( DatabaseNames ; $liveFile ) )'),
 sv("$$DEV_TIME_LIVE_OPENED","1"),
 END,
 {"stepID":1,"step":"Perform Script","scriptName":'"MEL2 Live::DevTime Request"',"parameter":"$sp"},
 sv("$error","Get ( LastError )"),
 sv("$result","Get ( ScriptResult )"),
 c("These errors mean live MEL2 or its script could not be reached, so a result left over from an earlier call is ignored"),
 iff('not IsEmpty ( FilterValues ( $error ; List ( 9 ; 100 ; 104 ; 212 ; 802 ; 803 ; 825 ) ) ) or IsEmpty ( $result ) or Left ( JSONGetElement ( $result ; "messages[0].code" ) ; 1 ) = "?"'),
 sv("$result",err('"Could not reach live MEL2 (error " & $error & ")."')),
 END,
 c("Last request of Start Dev Time is the create. Last request of End Dev Time is the one that saves WorkCompleted"),
 iff('$$DEV_TIME_LIVE_OPENED = 1 and ( $action = "create" or not IsEmpty ( FilterValues ( JSONListKeys ( $sp ; "fieldData" ) ; "WorkCompleted" ) ) )'),
 {"stepID":34,"step":"Close File","dataSource":"MEL2 Live"},
 sv("$$DEV_TIME_LIVE_OPENED",'""'),
 END,
 c(),c("----------WRAP UP-----------"),ex("$result")]

START=[
 c("PURPOSE: Start a dev time session on Riley's computers. Called by Open File."),
 c("Start, End Context: Any, Any"),
 c("2026-12-12, RB, Saves to the DevTime table in live MEL2 instead of the TimeKeeping file."),
 c(),
 iff("("+DEVICE+") and IsEmpty ( $$DEV_TIME_RECORD_ID )"),
 sv("$now",NOW),
 run('''JSONSetElement ( "{}" ;
[ "action" ; "create" ; JSONString ] ;
[ "fieldData.StartTS" ; $now ; JSONString ] ;
[ "fieldData.FileName" ; Get ( FileName ) ; JSONString ] ;
[ "fieldData.DeviceID" ; Get ( PersistentID ) ; JSONString ]
)'''),
 sv("$result","Get ( ScriptResult )"),
 c("$$DEV_TIME_RECORD_ID and $$DEV_TIME_START are set only here and cleared in End Dev Time"),
 iff(OK),
 sv("$$DEV_TIME_RECORD_ID",'JSONGetElement ( $result ; "response.recordId" )'),
 sv("$$DEV_TIME_START","$now"),
 ELSE,
 dlg('"Dev time did not start: " & '+MSG),
 END,
 END]

_ID='[ "recordId" ; $$DEV_TIME_RECORD_ID ; JSONString ]'
END_=[
 c("PURPOSE: End the dev time session and ask what was done. Called by Close File."),
 c("Start, End Context: Any, Any"),
 c("2026-12-12, RB, Saves to the DevTime table in live MEL2 instead of the TimeKeeping file."),
 c(),
 iff("("+DEVICE+") and not IsEmpty ( $$DEV_TIME_RECORD_ID )"),
 sv("$endTS",NOW),
 c("********Time already counted by another MEL file open on this computer********"),
 run('''JSONSetElement ( "{}" ;
[ "action" ; "read" ; JSONString ] ;
[ "query[0].DeviceID" ; "==" & Get ( PersistentID ) ; JSONString ] ;
[ "query[0].EndTS" ; ">=" & $$DEV_TIME_START ; JSONString ]
)'''),
 sv("$others","Get ( ScriptResult )"),
 sv("$overlap",'''If ( JSONGetElement ( $others ; "messages[0].code" ) ≠ "0" ; 0 ;
While ( [
~s = GetAsNumber ( GetAsTimestamp ( $$DEV_TIME_START ) ) ;
~e = GetAsNumber ( GetAsTimestamp ( $endTS ) ) ;
~n = ValueCount ( JSONListKeys ( $others ; "response.data" ) ) ;
~i = 0 ; ~total = 0
] ;
~i < ~n ;
[
~row = JSONGetElement ( $others ; "response.data[" & ~i & "]" ) ;
~from = Max ( ~s ; GetAsNumber ( GetAsTimestamp ( JSONGetElement ( ~row ; "fieldData.StartTS" ) ) ) ) ;
~to = Min ( ~e ; GetAsNumber ( GetAsTimestamp ( JSONGetElement ( ~row ; "fieldData.EndTS" ) ) ) ) ;
~total = ~total + If ( JSONGetElement ( ~row ; "recordId" ) ≠ $$DEV_TIME_RECORD_ID and ~to > ~from ; ~to - ~from ; 0 ) ;
~i = ~i + 1
] ;
Round ( ~total / 3600 ; 2 )
) )'''),
 c("********Save the end time before the question, so it is kept even if the question is never answered********"),
 run('JSONSetElement ( "{}" ;\n[ "action" ; "update" ; JSONString ] ;\n'+_ID+' ;\n[ "fieldData.EndTS" ; $endTS ; JSONString ] ;\n[ "fieldData.OverlapHours" ; $overlap ; JSONNumber ]\n)'),
 sv("$result","Get ( ScriptResult )"),
 iff(BAD),dlg('"The end time was not saved: " & '+MSG),END,
 c("********Ask what was done********"),
 {"stepID":87,"step":"Show Custom Dialog","title":'"Dev Time"',"message":'"What did you work on?"',"input1":"$work","input1Label":'"Work completed"',"input1Password":False,"button1":'"Billable"',"button1Commit":True,"button2":'"Not Billable"',"button2Commit":True},
 sv("$billable",'If ( Get ( LastMessageChoice ) = 2 ; "No" ; "Yes" )'),
 run('JSONSetElement ( "{}" ;\n[ "action" ; "update" ; JSONString ] ;\n'+_ID+' ;\n[ "fieldData.WorkCompleted" ; $work ; JSONString ] ;\n[ "fieldData.Billable" ; $billable ; JSONString ]\n)'),
 sv("$result","Get ( ScriptResult )"),
 iff(BAD),dlg('"The work note was not saved: " & '+MSG),END,
 sv("$$DEV_TIME_RECORD_ID",'""'),sv("$$DEV_TIME_START",'""'),
 END]

HOURS='If ( IsEmpty ( EndTS ) or IsEmpty ( StartTS ) ; "" ; Max ( 0 ; Round ( ( EndTS - StartTS ) / 3600 - OverlapHours ; 2 ) ) )'
OVERLAP={"op":"create:field","table":"DevTime","name":"OverlapHours","type":"number","comment":"Hours already counted by another MEL file open on the same computer. Taken off Hours. Editable."}
API_SET={"op":"create:privilegeSet","name":"DevTime API","description":"Data API access to dev time only, for the DevTimeAPI account",
 "records":{"tables":[{"name":"DevTime","view":"yes","edit":"yes","create":"yes","delete":"no","fields":{"access":"all"}}]},
 "layouts":{"layouts":[{"name":"DevTimeQuery","access":"viewOnly","records":"modifiable"}]},"extendedPrivileges":["fmrest"]}
