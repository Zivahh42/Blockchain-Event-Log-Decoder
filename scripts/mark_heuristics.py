import json

# Mark heuristic signatures in analysis/phase2_signatures.json and annotate decoded events
P2 = 'analysis/phase2_signatures.json'
DECODED = 'analysis/decoded_all.json'

with open(P2, 'r', encoding='utf-8') as f:
    p2 = json.load(f)

matched = p2.get('matched', {})
changed = False
for k, v in matched.items():
    abi_file = v.get('abi_file','')
    sig = v.get('signature','')
    if abi_file == 'Heuristic' or sig.startswith('Heuristic') or v.get('event','').startswith('Heuristic'):
        if v.get('source') != 'heuristic':
            v['source'] = 'heuristic'
            changed = True

if changed:
    with open(P2, 'w', encoding='utf-8') as f:
        json.dump(p2, f, indent=2)
    print('Updated', P2, 'with heuristic sources')
else:
    print('No changes to', P2)

# Annotate decoded events
try:
    with open(DECODED, 'r', encoding='utf-8') as f:
        dec = json.load(f)
except FileNotFoundError:
    print('No decoded file found:', DECODED)
    raise SystemExit(0)

sig_to_source = {}
for k, v in matched.items():
    src = v.get('source','verified')
    sig_to_source[k.lower()] = src

events = dec.get('events', [])
annotated = 0
for ev in events:
    t = ev.get('topic0')
    if not t:
        continue
    src = sig_to_source.get(t.lower())
    # also mark heuristic guess events named HeuristicGuess
    if ev.get('eventName','').lower().startswith('heuristic'):
        ev['signatureSource'] = 'heuristic'
        annotated += 1
    elif src == 'heuristic':
        ev['signatureSource'] = 'heuristic'
        annotated += 1

if annotated > 0:
    with open(DECODED, 'w', encoding='utf-8') as f:
        json.dump(dec, f, indent=2)
    print('Annotated', annotated, 'events in', DECODED)
else:
    print('No events annotated')
