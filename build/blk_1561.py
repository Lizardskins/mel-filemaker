import json
ls=[json.loads(l) for l in open('d2.ndjson')]
for c in ls[1]['objects'][0]['objects']:
    b=c['bounds']
    if c['type']=='button': b['height']=40
    elif c['field'].endswith('Title'): b.update(top=2,height=20)
    else: b.update(top=22,height=16)
open('d2.ndjson','w').write('\n'.join(json.dumps(x) for x in ls)+'\n')