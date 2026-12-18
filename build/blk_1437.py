import json
ops=[json.loads(l) for l in open('vars.ndjson')]
def fix(o):
    if isinstance(o,dict):
        for k in list(o):
            if k.endswith('-width') and o[k]=='0pt': o[k]='1pt'
            fix(o[k])
    elif isinstance(o,list):
        for x in o: fix(x)
fix(ops)
a=ops[0]['objects'][0]
a['style']="Minimal Edit Box"
a['localStyle'][0]['set'].update({'font-size':'20pt','font-weight':'bold'})
a['localStyle']=[{"part":"self","state":"normal","set":a['localStyle'][0]['set']}]
open('vars.ndjson','w').write('\n'.join(json.dumps(o) for o in ops)+'\n')