import json
L=json.loads(open('k.ndjson').readline())
# keep header title; replace captions: caption sits ABOVE each sample.
objs=[o for o in L['objects'] if not (o['type']=='label' and o['bounds']['left']==40 and o['bounds']['top']>=218)]
def B(l,t,w,h): return {"left":l,"top":t,"width":w,"height":h}
def lab(text,l,t,w,style="UI Kit - Field Label",h=18): return {"type":"label","text":text,"style":style,"bounds":B(l,t,w,h),"anchors":{"top":True,"left":True,"right":False,"bottom":False}}
for o in objs:
    if o['type']=='field' and o['field'].endswith('Status'): o['bounds']['top']=262
    if o['type']=='field' and o['field'].endswith('Note'): o['bounds']['top']=346; 
extra=[lab("Field Label: a caption above a field",40,218,400),
 lab("Edit Box: single-line field",40,238,400,"UI Kit - Section Heading"),
 lab("Note Box: multi-line field",40,296,400,"UI Kit - Section Heading"),
 lab("Header Title: the white record title in the header band above",40,490,400)]
# restructure positions
for o in objs:
    if o['type']=='field' and o['field'].endswith('Status'): o['bounds']['top']=260
extra=[lab("Field Label (this text)",40,218,400),lab("EDIT BOX",40,238,400,"UI Kit - Section Heading"),
 lab("NOTE BOX",40,296,400,"UI Kit - Section Heading"),lab("HEADER TITLE: the white record title in the header band above",40,486,420,"UI Kit - Section Heading")]
for o in objs:
    if o['type']=='field' and o['field'].endswith('Note'): o['bounds'].update(top=316,height=160)
L['objects']=objs+extra
open('k2.ndjson','w').write(json.dumps({"op":"delete:layout","name":"ZZ_ADK_UI Kit"})+'\n'+json.dumps(L)+'\n')