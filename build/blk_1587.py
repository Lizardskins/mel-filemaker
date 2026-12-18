import json
ls=[json.loads(l) for l in open('d2.ndjson')]
L=ls[1]
for o in L['objects']:
    if o['type']=='portal':
        o['rows']=7
        o['localStyle'][1]['set'].update({"border-bottom-style":"none"})
        for c in o['objects']:
            b=c['bounds']
            if c['type']=='button': b['height']=46
            elif c['field'].endswith('Title'): b.update(top=5,height=20)
            else:
                b.update(top=25,height=20)
                s={"background-color":"rgba(0%,0%,0%,0)","font-size":"10pt","color":"#777777"}
                for x in ['top','right','bottom','left']:
                    s[f'border-{x}-width']='1pt'; s[f'border-{x}-color']='#E3E0D8'; s[f'border-{x}-style']='solid' if x=='bottom' else 'none'
                c['localStyle']=[{"part":"self","state":"normal","set":s}]
    if o['type']=='field' and o['field'].endswith('::Title') and o['bounds']['top']<20:
        o['localStyle'].append({"part":"text","state":"normal","set":{"padding-left":"0pt"}})
open('d3.ndjson','w').write('\n'.join(json.dumps(x) for x in ls)+'\n')