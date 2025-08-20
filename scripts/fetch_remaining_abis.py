import sys
import json
import time
from pathlib import Path
from urllib.parse import urlencode
import requests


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
    return r.json()


def main():
    if len(sys.argv) < 3:
        print('Usage: fetch_remaining_abis.py <API_KEY> <addr1> [addr2] ...')
        sys.exit(1)
    api_key = sys.argv[1]
    addrs = [a.lower() for a in sys.argv[2:]]
    repo = Path(__file__).resolve().parents[1]
    saved = []
    for a in addrs:
        print('Querying', a)
        try:
            resp = fetch_abi(a, api_key)
        except Exception as e:
            print(' error:', e)
            continue
        print(' response status:', resp.get('status'), 'message:', resp.get('message'))
        if resp.get('status') == '1' and resp.get('message', '').lower() == 'ok':
            abi_text = resp.get('result')
            try:
                abi = json.loads(abi_text)
            except Exception:
                print(' failed to parse ABI JSON for', a)
                continue
            outp = repo / 'config' / 'abis' / f'{a}.json'
            save_json(outp, abi)
            saved.append(str(outp))
            print(' saved ABI to', outp)
        else:
            print(' no verified ABI for', a)
        time.sleep(0.2)

    print('Saved ABIs:', saved)


if __name__ == '__main__':
    main()
