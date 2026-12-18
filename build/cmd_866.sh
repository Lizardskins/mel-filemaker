cd /private/tmp/claude-501/s/290739503840/scratchpad/gen; python3 -I - <<'E'
p='build_audit.py'
s=open(p).read()
old=';\\r[ "__fk_ID" ; $pk ; JSONString ] ;\\r[ "Modified" ; $changeCount ; JSONNumber ]\\r) ; JSONObject ]'
new=';\\r[ "__fk_ID" ; $pk ; JSONString ]\\r) ; JSONObject ]'
assert old in s
s=s.replace(old,new)
open(p,'w').write(s)
E
python3 -I build_audit.py; cd ~/Developer/FileMakerDevelopment/adk-project; FM="$HOME/Library/Application Support/ADK/fm-cli/fm-cli"; S=/private/tmp/claude-501/s/290739503840/scratchpad; python3 -I - <<'E'
import json
S='/private/tmp/claude-501/s/290739503840/scratchpad'
ops=[json.loads(l) for l in open(S+'/audit_scripts.ndjson')]
endop=[o for o in ops if o['name']=='Audit End'][0]
body=[{"stepID":89,"step":"#","text":"Check script for the audit test. Safe to delete."},
 {"stepID":141,"step":"Set Variable","name":"$logs","value":'ExecuteSQL ( "SELECT PrimaryKey, \\"Table\\", Layout, Changed FROM AuditLog WHERE TriggerType = ?" ; " | " ; "¶" ; "ZZ_ADK_AuditTest" )'},
 {"stepID":141,"step":"Set Variable","name":"$changes","value":'ExecuteSQL ( "SELECT Field, \\"From\\", \\"To\\", \\"By\\", __fk_AuditLog FROM AuditChanges WHERE \\"Table\\" = ? AND Layout = ?" ; " | " ; "¶" ; "ZZ_ADK_Test" ; "ZZ_ADK_Test Dashboard" )'},
 {"stepID":103,"step":"Exit Script","result":'"LOGS:" & ¶ & $logs & ¶ & "CHANGES:" & ¶ & $changes'}]
new=[{"op":"delete:script","name":"Audit End"},endop,{"op":"delete:script","name":"ZZ_ADK_AuditCheck"},{"op":"create:script","name":"ZZ_ADK_AuditCheck","body":body}]
open(S+'/w10.ndjson','w').write('\n'.join(json.dumps(o,ensure_ascii=False) for o in new)+'\n')
E
"$FM" --file="fmnet://localhost/MEL2" --username=AIAgent --prompt --dry-run --out=$S/w10dry.out $S/w10.ndjson 2>&1 | tail -1; python3 -I -c "
import json
for l in open('$S/w10dry.out'):
    d=json.loads(l); print(d['op'],d['status'],json.dumps(d.get('result',d.get('error')),ensure_ascii=False)[:300])"