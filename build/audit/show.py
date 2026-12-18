import sys,json
t=sys.stdin.read().strip()
try:
    d=json.loads(t); rows=d.pop('rows').split(' ^ '); print(json.dumps({k:v for k,v in d.items() if v}))
    for x in rows: print('   ',x[:420])
except Exception: print(t[:600])
