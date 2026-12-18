cd ~/Developer/FileMakerDevelopment/adk-project; FM="$HOME/Library/Application Support/ADK/fm-cli/fm-cli"; S=/private/tmp/claude-501/s/290739503840/scratchpad; printf '%s\n' '{"op":"read:script","name":"Audit End"}' '{"op":"read:script","name":"ZZ_ADK_AuditCheck"}' | "$FM" --file="fmnet://localhost/MEL2" --username=AIAgentRead --keychain --no-prompt --out=$S/tok.out 2>&1 | tail -1; python3 -I - <<'E'
import json
S='/private/tmp/claude-501/s/290739503840/scratchpad'
tok={json.loads(l)['result']['name']:json.loads(l)['result']['token'] for l in open(S+'/tok.out')}
new=[json.loads(l) for l in open(S+'/w10.ndjson')]
bodies={o['name']:o['body'] for o in new if o['op']=='create:script'}
ops=[{"op":"update:script","name":n,"body":bodies[n],"token":tok[n]} for n in ("Audit End","ZZ_ADK_AuditCheck")]
open(S+'/w11.ndjson','w').write('\n'.join(json.dumps(o,ensure_ascii=False) for o in ops)+'\n')
E
"$FM" --file="fmnet://localhost/MEL2" --username=AIAgent --prompt --dry-run --out=$S/w11dry.out $S/w11.ndjson 2>&1 | tail -1; python3 -I -c "
import json
for l in open('$S/w11dry.out'):
    d=json.loads(l); print(d['op'],d['status'],json.dumps(d.get('result',d.get('error')),ensure_ascii=False)[:250])"; "$FM" --file="fmnet://localhost/MEL2" --username=AIAgent --prompt --out=$S/w11.out $S/w11.ndjson 2>&1 | tail -1