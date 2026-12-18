import json
TH="com.filemaker.theme.custom.2E12B2A7_C78A_4348_9C30_A6C6DACAF2E0"
src=[json.loads(l) for l in open('vars.ndjson')]
A=src[0]
sel={"op":"create:script","name":"ZZ_ADK_SelectRow","body":[
 {"stepID":89,"step":"#","text":"PURPOSE:"},
 {"stepID":89,"step":"#","text":"Portal row click: go to the record of the clicked row (current-table portal, so row number = record number)."},
 {"stepID":86,"step":"Set Error Capture","on":True},
 {"stepID":16,"step":"Go to Record/Request/Page","selection":"byCalculation","record":"Get ( PortalRowNumber )"}]}
seed=[("Calibrate linac output","Open",1,"Dr. Patel"),("Shielding survey","In Progress",2,"Dr. Nguyen"),("CT QA annual","Open",3,"Dr. Patel"),("Review invoice 1042","Done",1,"R. Lee"),("MRI safety audit","In Progress",2,"Dr. Nguyen"),("Update rate sheet","Open",3,"R. Lee")]
body=[{"stepID":89,"step":"#","text":"PURPOSE:"},{"stepID":89,"step":"#","text":"Create sample ZZ_ADK_Test rows so the list portal has content. Test data only."},{"stepID":86,"step":"Set Error Capture","on":True},{"stepID":6,"step":"Go to Layout","layout":"ZZ_ADK_Test Dashboard"}]
for t,s,p,o in seed:
    body+=[{"stepID":7,"step":"New Record/Request"},
      {"stepID":76,"step":"Set Field","field":"ZZ_ADK_Test::Title","value":json.dumps(t)},
      {"stepID":76,"step":"Set Field","field":"ZZ_ADK_Test::Status","value":json.dumps(s)},
      {"stepID":76,"step":"Set Field","field":"ZZ_ADK_Test::Priority","value":str(p)},
      {"stepID":76,"step":"Set Field","field":"ZZ_ADK_Test::Owner","value":json.dumps(o)},
      {"stepID":75,"step":"Commit Records/Requests","skipDataEntryValidation":False,"withDialog":False,"forceCommit":False}]
body+=[{"stepID":23,"step":"Show All Records"},{"stepID":103,"step":"Exit Script","result":"\"1\""}]
seedop={"op":"create:script","name":"ZZ_ADK_SeedRows","body":body}
# layout D
objs=[]
for o in A['objects']:
    b=o.get('bounds',{})
    if o.get('type')=='rectangle' and o['objectName']=='cardDetails':
        o['bounds']={"left":320,"top":70,"width":300,"height":340}
    elif o.get('type')=='rectangle':
        o['bounds']={"left":640,"top":70,"width":300,"height":340}
    objs.append(o)
# rebuild positions by shifting: left col fields x from 40->340 (w 260), right col 500->660 (w 260)
for o in objs:
    b=o['bounds']
    if o['type'] in('label','field') and o.get('objectName')!='x':
        if 40<=b['left']<460 and b['top']>=84: b['left']+=300; b['width']=min(b['width'],260)
        elif b['left']>=500: b['left']-=-160; b['width']=min(b['width'],260) if b['top']<190 else 260
    if o['type']=='field' and o['field'].endswith('Title'): b['left']=320; b['width']=620
# note field: make it taller/anchored (already). 
portal={"type":"portal","objectName":"recordList","tableOccurrence":"ZZ_ADK_Test","rows":8,
 "bounds":{"left":20,"top":70,"width":280,"height":340},"anchors":{"top":True,"left":True,"right":False,"bottom":True},
 "allowVerticalScrolling":True,"useActiveRowState":True,
 "localStyle":[{"part":"row_active","state":"normal","set":{"background-color":"#D9E8EA"}}],
 "objects":[
  {"type":"field","field":"ZZ_ADK_Test::Title","label":"","style":"Minimal Edit Box","bounds":{"left":8,"top":4,"width":260,"height":22}},
  {"type":"field","field":"ZZ_ADK_Test::Status","label":"","style":"Minimal Edit Box","bounds":{"left":8,"top":26,"width":260,"height":18}},
  {"type":"button","text":"","action":{"stepID":1,"step":"Perform Script","script":"ZZ_ADK_SelectRow"},"bounds":{"left":0,"top":0,"width":280,"height":48}}]}
objs=[x for x in objs if x.get('type')!='button']
import copy
bt=[o for o in A['objects'] if o.get('type')=='button']
objs=[portal]+objs+bt
A['name']="ZZ_ADK_Test Dashboard D - List + Sections"
A['objects']=objs
open('d.ndjson','w').write('\n'.join(json.dumps(x) for x in [sel,seedop,A])+'\n')