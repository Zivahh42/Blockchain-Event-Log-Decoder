import json
import requests

with open('analysis/phase2_signatures.json','r',encoding='utf-8') as f:
    p2 = json.load(f)
unmatched = p2.get('unmatched', [])
out = {}
for t in unmatched:
    print('Querying 4byte for', t)
    url = f'https://www.4byte.directory/api/v1/signatures/?hex_signature={t}'
    try:
        r = requests.get(url, timeout=10)
        j = r.json()
    except Exception as e:
        out[t] = {'error': str(e)}
        continue
    results = j.get('results', [])
    out[t] = results
    print('found', len(results), 'results')

with open('analysis/4byte_matches.json','w',encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print('Wrote analysis/4byte_matches.json')
