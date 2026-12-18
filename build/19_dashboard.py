import json
def s(i,n,**k): return dict(stepID=i,step=n,**k)
def c(t): return s(89,"#",text=t)
def v(n,val): return s(141,"Set Variable",name=n,value=val)
def lit(x): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
html="\n".join(open("19_dashboard.html").read().strip().split("\n"))
html=html.replace("\n","")
def sql(q): return 'ExecuteSQL ( %s ; Char ( 9 ) ; "¶" )'%lit(q)
late="FROM Tickets WHERE \"Status\"='Active' AND \"Inspection Due Date\" < CURDATE"
data=('JSONSetElement ( "{}" ; '
 '[ "today" ; Year ( Get ( CurrentDate ) ) & "-" & Right ( "0" & Month ( Get ( CurrentDate ) ) ; 2 ) & "-" & Right ( "0" & Day ( Get ( CurrentDate ) ) ; 2 ) ; JSONString ] ; '
 + " ; ".join('[ "%s" ; $%s ; JSONString ]'%(k,k) for k in ["status","who","where","due","oldest","unassigned"]) + " )")
build=[c("PURPOSE: Build the operations dashboard from live ticket data (read-only SQL) and show it in the web viewer."),
 c("Context: ZZ_ADK_Dashboard layout. Runs on layout enter and from the Refresh button."),
 s(86,"Set Error Capture",on=True),
 v("$status",sql('SELECT "Status", COUNT(*) FROM Tickets GROUP BY "Status"')),
 v("$who",sql('SELECT "Consultant Name", COUNT(*) %s GROUP BY "Consultant Name"'%late)),
 v("$where",sql('SELECT "Facility Name", COUNT(*) %s GROUP BY "Facility Name"'%late)),
 v("$due",sql('SELECT "Inspection Due Date", COUNT(*) FROM Tickets WHERE "Status"=\'Active\' AND "Inspection Due Date" >= CURDATE GROUP BY "Inspection Due Date"')),
 v("$oldest",sql('SELECT MIN("Inspection Due Date") %s'%late)),
 v("$unassigned",sql('SELECT COUNT(*) FROM Tickets WHERE "Status"=\'Active\' AND "Consultant Name"=\'Unassigned\'')),
 v("$data",'Substitute ( %s ; "<" ; "\\\\u003c" )'%data),
 v("$html",'Substitute ( %s ; "__DATA__" ; $data )'%lit(html)),
 v("$$ADK_DASH",'"data:text/html;base64," & Base64EncodeRFC ( 4648 ; $html )'),
 s(167,"Refresh Object",objectName='"dash"',repetition="1"),
 s(146,"Set Web Viewer",objectName='"dash"',action="goToUrl",url="$$ADK_DASH")]
A={"top":True,"left":True,"right":False,"bottom":False}
theme="com.filemaker.theme.custom.EEC23E7D_7041_4448_92E9_5213640A749D"
layout={"op":"create:layout","name":"ZZ_ADK_Dashboard","tableOccurrence":"Tickets","theme":theme,"geometry":{"baseWidth":1000},
 "parts":[{"type":"header","height":50},{"type":"body","height":580},{"type":"footer","height":44}],
 "objects":[
  {"type":"label","text":"Operations Dashboard","style":"Title Text 1","bounds":{"left":16,"top":8,"width":420,"height":34},"anchors":A},
  {"type":"button","text":"Refresh","style":"UI Kit - Button Secondary","action":{"stepID":1,"step":"Perform Script","script":"ZZ_ADK_BuildDashboard"},"bounds":{"left":870,"top":10,"width":110,"height":30},"anchors":A},
  {"type":"webViewer","objectName":"dash","urlCalculation":"$$ADK_DASH","encodeUrl":False,"showProgressBar":False,"showStatusMessages":False,"allowJavaScriptToPerformScripts":True,"bounds":{"left":0,"top":50,"width":1000,"height":580},"anchors":{"top":True,"left":True,"right":True,"bottom":True}},
  {"type":"button","text":"All Tickets","style":"Navigation Button","action":{"stepID":6,"step":"Go to Layout","layout":"ZZ_ADK_Tickets List + Sections"},"bounds":{"left":20,"top":635,"width":150,"height":34},"anchors":A,"builtInIcon":"list","iconPosition":"left"}],
 "scriptTriggers":[{"event":"OnLayoutEnter","script":"ZZ_ADK_BuildDashboard","modes":["browse"]}]}
# create the script first as a shell (the layout needs it), then fill in
ops=[{"op":"create:script","name":"ZZ_ADK_BuildDashboard","body":build},
 layout,
 {"op":"update:layout","name":"ZZ_ADK_Tickets List + Sections","addObjects":[{"type":"button","text":"Dashboard","style":"Navigation Button","action":{"stepID":6,"step":"Go to Layout","layout":"ZZ_ADK_Dashboard"},"bounds":{"left":500,"top":457,"width":150,"height":34},"anchors":A,"builtInIcon":"info","iconPosition":"left"}]}]
def iso(k): return 'Let ( v = JSONGetElement ( $p ; "%s" ) ; Date ( Middle ( v ; 6 ; 2 ) ; Right ( v ; 2 ) ; Left ( v ; 4 ) ) )'%k
def sf(f,val): return s(76,"Set Field",field="Tickets::"+f,value=val)
def iff(cond): return s(68,"If",condition=cond)
end=s(70,"End If")
match='Let ( n = JSONGetElement ( $p ; "name" ) ; If ( IsEmpty ( n ) ; "=" ; "==" & n ) )'
drill=[c("PURPOSE: Open the tickets behind a dashboard tile or bar. Parameter: JSON {kind, name, from, to}."),
 s(86,"Set Error Capture",on=True),
 v("$p","Get ( ScriptParameter )"),
 v("$kind",'JSONGetElement ( $p ; "kind" )'),
 s(6,"Go to Layout",layout="ZZ_ADK_Tickets List + Sections"),
 s(22,"Enter Find Mode",pause=False),
 sf("Status",'If ( $kind = "review" ; "==Review" ; "==Active" )'),
 iff('$kind = "overdue" or $kind = "consultant" or $kind = "facility"'),
 sf("Inspection Due Date",'"<" & Get ( CurrentDate )'),end,
 iff('$kind = "unassigned"'),sf("Consultant Name",'"==Unassigned"'),end,
 iff('$kind = "consultant"'),sf("Consultant Name",match),end,
 iff('$kind = "facility"'),sf("Facility Name",match),end,
 iff('$kind = "month"'),sf("Inspection Due Date",iso("from")+' & "..." & '+iso("to")),end,
 s(28,"Perform Find")]
ops.append({"op":"create:script","name":"ZZ_ADK_DashDrill","body":drill})
open("19_dashboard.ndjson","w").write("".join(json.dumps(o,ensure_ascii=False)+"\n" for o in ops))
print(len(html))
