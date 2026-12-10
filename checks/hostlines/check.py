import json, re, sys
sys.path.insert(0, r'C:/Block4Block-website/business/marketing/variants')
from owner_short import norm
V = set(json.load(open('vocab.json')))
for name in ('muse.txt', 'claude.json'):
    raw = open(name, encoding='utf-8').read(); items = json.loads(raw[raw.index('['):raw.rindex(']')+1])
    ok = 0
    for it in items:
        ws = [norm(w) for w in re.sub(r'block4block', 'block for block', it['line'], flags=re.I).split() if norm(w)]
        miss = [w for w in ws if w not in V]; n = len(ws)
        good = not miss and 2 <= n <= 8; ok += good
        print(name, 'OK ' if good else 'BAD', n, it['moment'], it['line'], miss or '')
    print(name, ok, '/', len(items))
