import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
import requests
from eth_utils import keccak


def load_json(p: Path):
    with open(p, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=2)


def fetch_abi(address: str, api_key: str):
    base = 'https://api.etherscan.io/api'
    params = {'module': 'contract', 'action': 'getabi', 'address': address, 'apikey': api_key}
    url = base + '?' + urlencode(params)
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    j = r.json()
    if j.get('status') == '1' and j.get('message','').lower() == 'ok':
        return j.get('result')
    return None


def abi_event_signatures(abi_json):
    if isinstance(abi_json, str):
        try:
            abi = json.loads(abi_json)
        except Exception:
            return {}
    else:
        abi = abi_json
    out = {}
    for item in abi:
        if item.get('type') == 'event':
            name = item.get('name')
            types = ','.join([i['type'] for i in item.get('inputs', [])])
            sig = f"{name}({types})"
            h = '0x' + keccak(text=sig).hex()
            out[h] = {'signature': sig, 'event': name, 'inputs': item.get('inputs', [])}
    return out


def main():
    if len(sys.argv) > 1:
        api_key = sys.argv[1]
    else:
        api_key = os.environ.get('ETHERSCAN_API_KEY')
    if not api_key:
        print('Usage: resolve_remaining_with_etherscan.py <API_KEY>')
        sys.exit(1)

    repo = Path(__file__).resolve().parents[1]
    phase2_p = repo / 'analysis' / 'phase2_signatures.json'
    decoded_p = repo / 'analysis' / 'decoded_all.json'

    phase2 = load_json(phase2_p)
    decoded = load_json(decoded_p)

    unmatched = set(phase2.get('unmatched', []))
    if not unmatched:
        print('No unmatched signatures. Nothing to do.')
        return

    # map topic0 -> set(addresses)
    topic_to_addrs = {}
    for ev in decoded.get('events', []):
        t0 = ev.get('topic0')
        addr = ev.get('contractAddress')
        if t0 and addr and t0 in unmatched:
            topic_to_addrs.setdefault(t0, set()).add(addr.lower())

    print('Topics to resolve:', len(topic_to_addrs))

    new_matches = {}
    saved = []

    for t0, addrs in topic_to_addrs.items():
        for addr in addrs:
            # check if ABI already exists
            abi_path = repo / 'config' / 'abis' / f'{addr}.json'
            if abi_path.exists():
                try:
                    abi = json.loads(abi_path.read_text(encoding='utf-8'))
                except Exception:
                    abi = None
            else:
                print('Fetching ABI for', addr)
                try:
                    abi_text = fetch_abi(addr, api_key)
                except Exception as exc:
                    print('  fetch error', exc)
                    abi_text = None
                if not abi_text:
                    print('  no ABI for', addr)
                    abi = None
                else:
                    try:
                        abi = json.loads(abi_text)
                    except Exception:
                        abi = None
                    if abi is not None:
                        save_json(abi_path, abi)
                        saved.append(str(abi_path))
                        print('  saved ABI to', abi_path)
            if abi:
                sigs = abi_event_signatures(abi)
                if t0 in sigs:
                    info = sigs[t0]
                    new_matches[t0] = {
                        'signature': info['signature'],
                        'event': info['event'],
                        'abi_file': f'{addr}.json',
                        'inputs': info['inputs']
                    }
                    print('  matched', t0, '->', info['signature'], 'from', addr)
        # be polite
        time.sleep(0.2)

    if new_matches:
        matched = phase2.get('matched', {})
        for h, meta in new_matches.items():
            matched[h] = meta
            if h in unmatched:
                unmatched.remove(h)
        phase2['matched'] = matched
        phase2['unmatched'] = list(unmatched)
        phase2['sig_db_count'] = phase2.get('sig_db_count', 0) + len(new_matches)
        save_json(phase2_p, phase2)
        print('Updated', phase2_p)
    else:
        print('No new matches found')

    if saved:
        print('Saved ABIs:', saved)

    # re-run decoder
    print('Re-running decoder')
    import subprocess
    subprocess.check_call([sys.executable, str(repo / 'scripts' / 'decode_all.py')])
    print('Done')

if __name__ == '__main__':
    main()
