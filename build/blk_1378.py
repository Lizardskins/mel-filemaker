import json
L=[json.loads(l) for l in open('lay1c.ndjson')]
c=L[1]
sides=['top','right','bottom','left']
s={'background-color':'#FFFFFF'}
for x in sides:
    s[f'border-{x}-width']='1pt'; s[f'border-{x}-color']='#B8B4AA'; s[f'border-{x}-style']='solid'
for o in c['objects']:
    if o['type']=='field':
        o['localStyle']=[{"part":"self","state":"normal","set":s}]
        o['anchors']={"top":True,"left":True,"right":False,"bottom":False}
        if o['field'].endswith('Note'): o['anchors']={"top":True,"left":True,"right":True,"bottom":True}
    if o['type']=='rectangle': o['anchors']={"top":True,"left":True,"right":True,"bottom":True}
    if o['type']=='button': o['anchors']={"top":True,"left":True,"right":False,"bottom":False}
open('lay2.ndjson','w').write('\n'.join(json.dumps(x) for x in L)+'\n')