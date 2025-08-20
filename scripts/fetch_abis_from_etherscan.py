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


def fetch_abi_from_etherscan(address: str, api_key: str):
    base = 'https://api.etherscan.io/api'
    params = {'module': 'contract', 'action': 'getabi', 'address': address, 'apikey': api_key}
    url = base + '?' + urlencode(params)
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    j = r.json()
    if j.get('status') == '1' and j.get('message', '').lower() == 'ok':
        return j.get('result')
    # Etherscan may return status '0' with message 'Contract source code not verified'
    return None


def abi_event_signatures(abi_json):
    # abi_json can be a list or string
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
        print('Usage: fetch_abis_from_etherscan.py <API_KEY>')
        sys.exit(1)

    repo = Path(__file__).resolve().parents[1]
    decoded = load_json(repo / 'analysis' / 'decoded_all.json')
    phase2_p = repo / 'analysis' / 'phase2_signatures.json'
    phase2 = load_json(phase2_p)

    unmatched = set(phase2.get('unmatched', []))
    if not unmatched:
        print('No unmatched topic0 hashes. Nothing to do.')
        return

    # collect contract addresses from decoded_all where eventName == 'Unknown'
    addrs = set()
    for e in decoded.get('events', []):
        if e.get('eventName') == 'Unknown':
            addr = e.get('contractAddress')
            if addr:
                addrs.add(addr.lower())

    print(f'Found {len(addrs)} unknown contract addresses to query')

    new_matches = {}
    saved_abis = []

    for a in addrs:
        print('Fetching ABI for', a)
        try:
            abi_text = fetch_abi_from_etherscan(a, api_key)
        except Exception as exc:
            print('  error fetching:', exc)
            continue
        if not abi_text:
            print('  no verified ABI for', a)
            continue
        try:
            abi = json.loads(abi_text)
        except Exception:
            print('  failed to parse ABI JSON for', a)
            continue
        # save ABI
        fname = f'{a}.json'
        outp = repo / 'config' / 'abis' / fname
        save_json(outp, abi)
        saved_abis.append(str(outp))
        print('  saved ABI to', outp)
        # compute event signatures
        sigs = abi_event_signatures(abi)
        for h, info in sigs.items():
            if h in unmatched:
                new_matches[h] = {
                    'signature': info['signature'],
                    'event': info['event'],
                    'abi_file': fname,
                    'inputs': info['inputs']
                }
                print('  matched topic', h, '->', info['signature'])
        # rate-limit friendly
        time.sleep(0.2)

    # merge into phase2 and update unmatched list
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
        print('No new matches found via Etherscan ABIs')

    print('Saved ABIs:', saved_abis)
    # re-run decoder to refresh decoded_all.json
    print('Re-running scripts/decode_all.py to refresh decoded output...')
    import subprocess
    python_exe = sys.executable
    cmd = [python_exe, str(repo / 'scripts' / 'decode_all.py')]
    subprocess.check_call(cmd)
    print('Decoder re-run complete. See analysis/decoded_all.json')


if __name__ == '__main__':
    main()
