import json
from pathlib import Path


def load_json(p: Path):
    return json.loads(p.read_text(encoding='utf-8'))


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding='utf-8')


def main():
    repo = Path(__file__).resolve().parents[1]
    hfile = repo / 'analysis' / 'decoded_all_heuristic.json'
    phase2p = repo / 'analysis' / 'phase2_signatures.json'
    if not hfile.exists():
        print('No heuristic file found:', hfile)
        return
    dec = load_json(hfile)
    phase2 = load_json(phase2p)
    unmatched = set(phase2.get('unmatched', []))
    matched = phase2.get('matched', {})
    added = 0
    for ev in dec.get('events', []):
        if ev.get('eventName') != 'Heuristic':
            continue
        topic0 = ev.get('topic0')
        h = topic0
        info = ev.get('heuristic', {})
        sig = info.get('guessed_signature')
        if not sig:
            continue
        # create a simple inputs list based on signature types
        inside = sig[sig.find('(')+1:sig.rfind(')')]
        types = [t.strip() for t in inside.split(',')] if inside else []
        inputs = []
        for i, t in enumerate(types):
            # create placeholder names
            inputs.append({
                'indexed': False,
                'internalType': t,
                'name': f'v{i}',
                'type': t
            })
        matched[h] = {
            'signature': sig.replace('Heuristic', 'HeuristicGuess'),
            'event': 'HeuristicGuess',
            'abi_file': 'heuristic',
            'inputs': inputs
        }
        if h in unmatched:
            unmatched.remove(h)
        added += 1
    phase2['matched'] = matched
    phase2['unmatched'] = list(unmatched)
    phase2['sig_db_count'] = phase2.get('sig_db_count', 0) + added
    save_json(phase2p, phase2)
    print('Merged', added, 'heuristic signatures into', phase2p)

if __name__ == '__main__':
    main()
