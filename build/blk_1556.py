import json
L=json.loads(open('dl.ndjson').readline())
sides=['top','right','bottom','left']
def nob(): 
    s={}
    for x in sides: s[f'border-{x}-width']='1pt'; s[f'border-{x}-style']='none'; s[f'border-{x}-color']='#FFFFFF'
    return s
for o in L['objects']:
    if o['type']=='portal':
        o['bounds']['height']=336
        o['localStyle']=[
          {"part":"self","state":"normal","set":{"background-color":"#FFFFFF"}},
          {"part":"row","state":"normal","set":{"background-color":"#FFFFFF",**{"border-bottom-width":"1pt","border-top-width":"1pt","border-left-width":"1pt","border-right-width":"1pt","border-bottom-style":"solid","border-top-style":"none","border-left-style":"none","border-right-style":"none","border-bottom-color":"#E3E0D8","border-top-color":"#E3E0D8","border-left-color":"#E3E0D8","border-right-color":"#E3E0D8"}}},
          {"part":"row_active","state":"normal","set":{"background-color":"#D9E8EA"}}]
        for c in o['objects']:
            if c['type']=='button':
                c['bounds']={"left":0,"top":0,"width":280,"height":42}
                c['localStyle']=[{"part":"self","state":st,"set":{"background-color":"rgba(0%,0%,0%,0)",**nob()}} for st in ("normal","hover","pressed")]
            else:
                c['bounds']['top']=c['bounds']['top']
        # status smaller secondary
    if o['type']=='field' and o['field'].endswith('::Title') and o['bounds']['left']==320 and o['bounds']['top']<20:
        s=o['localStyle'][0]['set']; s.update(nob()); s['color']='#FFFFFF'
        s['background-color']='rgba(0%,0%,0%,0)'
print([ (o['type'],o.get('field')) for o in L['objects']][:6])
open('d2.ndjson','w').write(json.dumps({"op":"delete:layout","name":L['name']})+'\n'+json.dumps(L)+'\n')