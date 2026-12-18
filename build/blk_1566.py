import json
ls=[json.loads(l) for l in open('d2.ndjson')]
for c in ls[1]['objects'][0]['objects']:
    if c['type']=='button': c['bounds']['width']=270
open('d2.ndjson','w').write('\n'.join(json.dumps(x) for x in ls)+'\n')