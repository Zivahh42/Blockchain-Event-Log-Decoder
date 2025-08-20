import json
import requests
import csv
import io
from pathlib import Path


def load_phase2(p: Path):
    with open(p, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def save(out: Path, data):
    out.parent.mkdir(exist_ok=True)
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=2)


def main():
    repo = Path(__file__).resolve().parents[1]
    p2 = repo / 'analysis' / 'phase2_signatures.json'
    out = repo / 'analysis' / 'phase2_signatures_csv_search.json'

    phase2 = load_phase2(p2)
    unmatched = phase2.get('unmatched', [])

    csv_url = 'https://raw.githubusercontent.com/ethereum-lists/signatures/master/signatures.csv'
    print('Downloading signatures CSV...')
    r = requests.get(csv_url, timeout=30)
    r.raise_for_status()
    text = r.text

    reader = csv.reader(io.StringIO(text))
    sig_map = {}
    for row in reader:
        if not row: continue
        h = row[0].strip().lower()
        t = row[1].strip() if len(row) > 1 else ''
        if h:
            # normalize without 0x prefix
            sig_map[h.lstrip('0x')] = t

    results = {}
    for h in unmatched:
        key = h.lower().lstrip('0x')
        results[h] = sig_map.get(key, '')

    save(out, {'csv_matches': results})
    print('Wrote', out)


if __name__ == '__main__':
    main()
