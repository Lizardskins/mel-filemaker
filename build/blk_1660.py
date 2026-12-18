import json
TH="com.filemaker.theme.custom.EEC23E7D_7041_4448_92E9_5213640A749D"
D=json.loads(open('d3.ndjson').readlines()[1])
def strip(o):
    if isinstance(o,dict):
        o.pop('localStyle',None)
        for v in o.values(): strip(v)
    elif isinstance(o,list):
        for x in o: strip(x)
def restyle(o):
    t=o['type']
    if t=='portal':
        o['style']="UI Kit - List Portal"
        for c in o['objects']:
            if c['type']=='button': c['style']="UI Kit - Row Button"
            elif c['field'].endswith('Title'): c['style']="UI Kit - List Row Title"
            else: c['style']="UI Kit - List Row Status"
    elif t=='rectangle': o['style']="UI Kit - Card"
    elif t=='label':
        o['style']="UI Kit - Section Heading" if o['text'].isupper() else "UI Kit - Field Label"
    elif t=='field':
        n=o['field'].split('::')[1]
        if n=='Title' and o['bounds']['top']<20: o['style']="UI Kit - Header Title"
        elif n=='Note': o['style']="UI Kit - Note Box"
        else: o['style']="UI Kit - Edit Box"
    elif t=='button':
        o['style']={"New Record":"UI Kit - Button Primary","Find":"UI Kit - Button Secondary","Show All":"UI Kit - Button Destructive"}[o['text']]
strip(D)
for o in D['objects']: restyle(o)
D['theme']=TH
ops=[{"op":"delete:layout","name":D['name']},D]
open('d4.ndjson','w').write('\n'.join(json.dumps(x) for x in ops)+'\n')
# UI Kit layout
def B(l,t,w,h): return {"left":l,"top":t,"width":w,"height":h}
AN=lambda t,l,r,b:{"top":t,"left":l,"right":r,"bottom":b}
def lab(text,l,t,w,style,h=18): return {"type":"label","text":text,"style":style,"bounds":B(l,t,w,h),"anchors":AN(True,True,False,False)}
def fld(n,l,t,w,h,style): return {"type":"field","field":"ZZ_ADK_Test::"+n,"label":"","style":style,"bounds":B(l,t,w,h),"anchors":AN(True,True,False,False)}
def btn(text,style,l,t): return {"type":"button","text":text,"style":style,"action":{"stepID":23,"step":"Show All Records"},"bounds":B(l,t,130,30),"anchors":AN(True,True,False,False)}
K=[fld("Title",20,8,500,34,"UI Kit - Header Title"),
 {"type":"rectangle","objectName":"kitIntro","style":"UI Kit - Card","bounds":B(20,70,920,86),"anchors":AN(True,True,True,False)},
 lab("HOW TO USE THIS UI KIT",40,82,400,"UI Kit - Section Heading"),
 lab("Each sample below wears one named style from the 'Sophisticated UI Kit' theme. Edit a sample in Layout mode, then Format > Save as Style to update that style and every layout using it.",40,102,880,"UI Kit - Field Label",44),
 {"type":"rectangle","objectName":"kitForm","style":"UI Kit - Card","bounds":B(20,176,440,330),"anchors":AN(True,True,False,True)},
 lab("CARD + SECTION HEADING",40,190,300,"UI Kit - Section Heading"),
 lab("Field Label (UI Kit - Field Label)",40,218,400,"UI Kit - Field Label"),
 fld("Status",40,238,400,26,"UI Kit - Edit Box"),
 lab("Edit Box (UI Kit - Edit Box)",40,272,400,"UI Kit - Field Label"),
 lab("Note Box (UI Kit - Note Box)",40,326,400,"UI Kit - Field Label"),
 fld("Note",40,346,400,140,"UI Kit - Note Box"),
 lab("Header Title: top of this layout",40,300,400,"UI Kit - Field Label"),
 {"type":"portal","objectName":"kitList","style":"UI Kit - List Portal","tableOccurrence":"ZZ_ADK_Test","rows":3,"bounds":B(480,176,280,150),"anchors":AN(True,True,False,False),"allowVerticalScrolling":True,"useActiveRowState":True,
  "objects":[{"type":"field","field":"ZZ_ADK_Test::Title","label":"","style":"UI Kit - List Row Title","bounds":B(8,5,250,20)},
   {"type":"field","field":"ZZ_ADK_Test::Status","label":"","style":"UI Kit - List Row Status","bounds":B(8,25,250,20)}]},
 lab("List Portal: row title + grey status; Row Button sits over each row",480,334,440,"UI Kit - Field Label"),
 lab("Buttons: Primary, Secondary, Destructive",480,370,440,"UI Kit - Field Label"),
 btn("Primary","UI Kit - Button Primary",480,392),btn("Secondary","UI Kit - Button Secondary",620,392),btn("Destructive","UI Kit - Button Destructive",760,392)]
K+= [btn("Primary","UI Kit - Button Primary",20,457),btn("Secondary","UI Kit - Button Secondary",160,457),btn("Destructive","UI Kit - Button Destructive",300,457)]
# adjust: body height such that footer buttons are in footer (top 20+header 50 + body 400=...)
L={"op":"create:layout","name":"ZZ_ADK_UI Kit","tableOccurrence":"ZZ_ADK_Test","theme":TH,"geometry":{"baseWidth":960},"parts":[{"type":"header","height":50},{"type":"body","height":456},{"type":"footer","height":44}],"objects":K}
for k in K[-3:]: k['bounds']['top']=514
open('k.ndjson','w').write(json.dumps(L)+'\n')