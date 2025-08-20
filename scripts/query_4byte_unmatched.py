import json
import sys
import time
from pathlib import Path
import requests


def load_json(p: Path):
    with open(p, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=2)


def query_4byte(topic0: str):
    url = 'https://www.4byte.directory/api/v1/signatures/'
    params = {'hex_signature': topic0}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    j = r.json()
    results = j.get('results', [])
    sigs = [r.get('text_signature') for r in results if r.get('text_signature')]
    return sigs


def main():
    repo = Path(__file__).resolve().parents[1]
    phase2_p = repo / 'analysis' / 'phase2_signatures.json'
    phase2 = load_json(phase2_p)
    unmatched = list(phase2.get('unmatched', []))
    if not unmatched:
        print('No unmatched topics')
        return
    new_matches = {}
    for t in unmatched:
        print('Querying 4byte for', t)
        try:
            sigs = query_4byte(t)
        except Exception as e:
            print(' error querying 4byte:', e)
            continue
        if sigs:
            print(' found signatures:', sigs[:3])
            # pick first as best guess
            sig = sigs[0]
            new_matches[t] = {
                'signature': sig,
                'event': sig.split('(')[0],
                'abi_file': '4byte.directory',
                'inputs': []
            }
        else:
            print(' no matches on 4byte')
        time.sleep(0.2)

    if not new_matches:
        print('No new 4byte matches')
        return

    matched = phase2.get('matched', {})
    for h, meta in new_matches.items():
        matched[h] = meta
        if h in unmatched:
            unmatched.remove(h)
    phase2['matched'] = matched
    phase2['unmatched'] = unmatched
    phase2['sig_db_count'] = phase2.get('sig_db_count', 0) + len(new_matches)
    save_json(phase2_p, phase2)
    print('Updated phase2_signatures.json with 4byte matches')

    # re-run decoder
    print('Re-running decoder...')
    import subprocess
    python_exe = sys.executable
    cmd = [python_exe, str(repo / 'scripts' / 'decode_all.py')]
    subprocess.check_call(cmd)
    print('Decoder re-run complete')


if __name__ == '__main__':
    main()
