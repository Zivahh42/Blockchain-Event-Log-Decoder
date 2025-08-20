import json
import os

p2_path = 'analysis/phase2_signatures.json'
decoded_path = 'analysis/decoded_all.json'

with open(p2_path, 'r', encoding='utf-8') as f:
    p2 = json.load(f)

with open(decoded_path, 'r', encoding='utf-8') as f:
    dec = json.load(f)

unmatched = p2.get('unmatched', [])
if not unmatched:
    print('No unmatched signatures')
    raise SystemExit(0)

matched = p2.get('matched', {})

changed = 0
for t in unmatched[:]:
    # find one event with this topic
    sample = None
    for ev in dec.get('events', []):
        if ev.get('topic0') == t:
            sample = ev
            break
    if not sample:
        print('no sample for', t)
        continue
    raw = sample.get('raw')
    if not raw:
        print('no raw payload for', t)
        continue
    topics = raw.get('topics', [])
    data = raw.get('data','')
    # detect addresses in topics[1], topics[2]
    addr_count = 0
    for i in [1,2]:
        if i < len(topics) and topics[i] and topics[i].startswith('0x000000000000000000000000'):
            addr_count += 1
    sig = None
    inputs = []
    if addr_count >= 2:
        # if data empty -> two indexed addresses only
        if data == '0x' or data == '' or int(data,16) == 0:
            sig = 'Heuristic(address,address)'
            inputs = [
                {"indexed": True, "internalType": "address", "name": "a0", "type": "address"},
                {"indexed": True, "internalType": "address", "name": "a1", "type": "address"}
            ]
        else:
            # check data length
            hexdata = data[2:]
            if len(hexdata) == 64:
                sig = 'Heuristic(address,address,uint256)'
                inputs = [
                    {"indexed": True, "internalType": "address", "name": "a0", "type": "address"},
                    {"indexed": True, "internalType": "address", "name": "a1", "type": "address"},
                    {"indexed": False, "internalType": "uint256", "name": "val", "type": "uint256"}
                ]
            else:
                sig = 'Heuristic(address,address,bytes)'
                inputs = [
                    {"indexed": True, "internalType": "address", "name": "a0", "type": "address"},
                    {"indexed": True, "internalType": "address", "name": "a1", "type": "address"},
                    {"indexed": False, "internalType": "bytes", "name": "data", "type": "bytes"}
                ]
    else:
        # fallback: if data has one 32-byte -> single uint256
        hexdata = data[2:]
        if len(hexdata) == 64:
            sig = 'Heuristic(uint256)'
            inputs = [{"indexed": False, "internalType": "uint256", "name": "v0", "type": "uint256"}]
        else:
            sig = 'Heuristic(bytes)'
            inputs = [{"indexed": False, "internalType": "bytes", "name": "data", "type": "bytes"}]
    if sig:
        print('Proposing', t, '->', sig)
        matched[t] = {
            'signature': sig,
            'event': sig.split('(')[0],
            'abi_file': 'Heuristic',
            'inputs': inputs
        }
        # remove from unmatched
        if t in p2['unmatched']:
            p2['unmatched'].remove(t)
        changed += 1

if changed > 0:
    p2['matched'] = matched
    # bump sig_db_count
    p2['sig_db_count'] = p2.get('sig_db_count',0) + changed
    # write backup
    os.rename(p2_path, p2_path + '.bak')
    with open(p2_path, 'w', encoding='utf-8') as f:
        json.dump(p2, f, indent=2)
    print('Wrote', p2_path, 'with', changed, 'heuristic proposals')
else:
    print('No proposals made')
