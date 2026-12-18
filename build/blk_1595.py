import json
ls=[json.loads(l) for l in open('d3.ndjson')]
for o in ls[1]['objects']:
    if o['type']=='field' and o['field'].endswith('::Title') and o['bounds']['top']<20:
        o['localStyle']=o['localStyle'][:1]; o['bounds'].update(left=308,width=632)
open('d3.ndjson','w').write('\n'.join(json.dumps(x) for x in ls)+'\n')