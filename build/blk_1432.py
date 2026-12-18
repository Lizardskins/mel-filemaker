import json
TH="com.filemaker.theme.custom.2E12B2A7_C78A_4348_9C30_A6C6DACAF2E0"
sides=['top','right','bottom','left']
def box(color='#B8B4AA',w='1pt',bg='#FFFFFF',only_bottom=False):
    s={'background-color':bg} if bg else {}
    for x in sides:
        on=(x=='bottom') if only_bottom else True
        s[f'border-{x}-width']=w if on else '0pt'
        s[f'border-{x}-color']=color
        s[f'border-{x}-style']='solid' if on else 'none'
    return [{"part":"self","state":"normal","set":s}]
def B(l,t,w,h): return {"left":l,"top":t,"width":w,"height":h}
AN=lambda t,l,r,b:{"top":t,"left":l,"right":r,"bottom":b}
def lab(text,l,t,w=200,style=None):
    o={"type":"label","text":text,"bounds":B(l,t,w,18),"anchors":AN(True,True,False,False)}
    if style:o["style"]=style
    return o
def fld(n,l,t,w,h=26,ls=None,anch=None,style="Minimal Edit Box"):
    o={"type":"field","field":"ZZ_ADK_Test::"+n,"label":"","style":style,"bounds":B(l,t,w,h),"anchors":anch or AN(True,True,False,False)}
    if ls:o["localStyle"]=ls
    return o
def btns(top):
    return [{"type":"button","text":t,"style":s,"action":a,"bounds":B(20+i*140,top,130,30),"anchors":AN(True,True,False,False)}
      for i,(t,s,a) in enumerate([("New Record","Accent Button 1",{"stepID":7,"step":"New Record/Request"}),("Find","Accent Button 2",{"stepID":22,"step":"Enter Find Mode"}),("Show All","Accent Button 3",{"stepID":23,"step":"Show All Records"})])]
def lay(name,objs,hh=50,bh=400,fh=44):
    return {"op":"create:layout","name":name,"tableOccurrence":"ZZ_ADK_Test","theme":TH,"geometry":{"baseWidth":960},
      "parts":[{"type":"header","height":hh},{"type":"body","height":bh},{"type":"footer","height":fh}],"objects":objs}
ops=[]
# A: sectioned cards, record title in header
bx=box()
A=[fld("Title",20,8,600,34,box(bg=None,only_bottom=True),style="Title Text 2"),
 {"type":"rectangle","objectName":"cardDetails","style":"Content Region","bounds":B(20,70,440,340),"anchors":AN(True,True,False,True)},
 lab("DETAILS",40,84,200,"Accent Text 1"),
 lab("Status",40,112),fld("Status",40,132,400,ls=bx),
 lab("Priority",40,176),fld("Priority",40,196,400,ls=bx),
 lab("Owner",40,240),fld("Owner",40,260,400,ls=bx),
 {"type":"rectangle","objectName":"cardNotes","style":"Content Region","bounds":B(480,70,460,340),"anchors":AN(True,True,True,True)},
 lab("SCHEDULE & NOTES",500,84,300,"Accent Text 1"),
 lab("Due Date",500,112),fld("Due Date",500,132,200,ls=bx),
 lab("Note",500,176),fld("Note",500,196,420,200,bx,AN(True,True,True,True))]+btns(457)
# fix: left card bottom-anchored but must not stretch weirdly: body objects ok
ops.append(lay("ZZ_ADK_Test Dashboard A - Sections",A))
# B: sidebar
Bv=[lab("ADK Test Tracker",20,10,320,"Title Text 2").copy(),
 {"type":"rectangle","objectName":"sidebar","style":"Navigation Region","bounds":B(0,50,260,400),"anchors":AN(True,True,False,True)},
 lab("Status",20,70,200,"Navigation Text"),fld("Status",20,90,220,ls=bx),
 lab("Priority",20,134,200,"Navigation Text"),fld("Priority",20,154,220,ls=bx),
 lab("Owner",20,198,200,"Navigation Text"),fld("Owner",20,218,220,ls=bx),
 lab("Due Date",20,262,200,"Navigation Text"),fld("Due Date",20,282,220,ls=bx),
 {"type":"rectangle","objectName":"mainCard","style":"Content Region","bounds":B(280,70,660,340),"anchors":AN(True,True,True,True)},
 lab("Title",300,84),fld("Title",300,104,620,ls=bx,anch=AN(True,True,True,False)),
 lab("Note",300,148),fld("Note",300,168,620,220,bx,AN(True,True,True,True))]+btns(457)
ops.append(lay("ZZ_ADK_Test Dashboard B - Sidebar",Bv))
# C: minimal underline, labels beside, single column
bl=box(color='#9A968B',bg=None,only_bottom=True)
C=[lab("ADK Test Tracker",20,10,320,"Title Text 2"),
 {"type":"rectangle","objectName":"formCard","style":"Content Region","bounds":B(120,60,720,350),"anchors":AN(True,True,True,True)}]
y=84
for n in ["Title","Status","Priority","Owner","Due Date"]:
    C+= [lab(n,150,y+4,110,"Accent Text 2"),fld(n,270,y,540,ls=bl,anch=AN(True,True,True,False))]; y+=44
C+=[lab("Note",150,y+4,110,"Accent Text 2"),fld("Note",270,y,540,150,bl,AN(True,True,True,True))]+btns(457)
ops.append(lay("ZZ_ADK_Test Dashboard C - Minimal",C))
open('vars.ndjson','w').write('\n'.join(json.dumps(o) for o in ops)+'\n')