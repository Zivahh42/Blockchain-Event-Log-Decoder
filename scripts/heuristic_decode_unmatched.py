import json
from pathlib import Path
from eth_utils import to_checksum_address
from eth_utils import decode_hex


def load_json(p: Path):
    with open(p, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, indent=2)


def decode_fixed(data_hex: str, types):
    # very small heuristic: treat data as tightly-packed ABI words
    if not data_hex or data_hex == '0x':
        return None
    hexs = data_hex[2:]
    words = [hexs[i:i+64] for i in range(0, len(hexs), 64)]
    if len(words) < len(types):
        return None
    out = []
    for i, t in enumerate(types):
        w = words[i]
        if t == 'uint256':
            out.append(int(w, 16))
        elif t == 'address':
            addr = '0x' + w[-40:]
            try:
                out.append(to_checksum_address(addr))
            except Exception:
                out.append(addr)
        elif t == 'bytes':
            out.append('0x' + w)
        else:
            # unknown type: return raw hex word
            out.append('0x' + w)
    return out


def try_decode(data_hex: str, guesses):
    if not data_hex or data_hex == '0x':
        return None
    for types in guesses:
        vals = decode_fixed(data_hex, types)
        if vals is not None:
            return types, vals
    return None


def make_guesses(n_words):
    # produce a list of candidate type-lists ordered by preference
    guesses = []
    # all uint256
    guesses.append(tuple(['uint256'] * n_words))
    # try address + uint256 combos if space allows
    if n_words >= 1:
        # address occupies 1 word when encoded as padded
        for k in range(1, min(3, n_words + 1)):
            types = ['address'] * k + ['uint256'] * (n_words - k)
            guesses.append(tuple(types))
    # fallback: bytes
    guesses.append(tuple(['bytes'] * n_words))
    # convert to list of lists
    return [list(g) for g in guesses]


def checksum_from_topic(topic_hex: str):
    if not topic_hex:
        return None
    if topic_hex.startswith('0x'):
        h = topic_hex[2:]
    else:
        h = topic_hex
    # last 40 hex chars are address
    addr = '0x' + h[-40:]
    try:
        return to_checksum_address(addr)
    except Exception:
        return addr


def main():
    repo = Path(__file__).resolve().parents[1]
    decoded_p = repo / 'analysis' / 'decoded_all.json'
    out_p = repo / 'analysis' / 'decoded_all_heuristic.json'
    phase2_p = repo / 'analysis' / 'phase2_signatures.json'

    decoded = load_json(decoded_p)
    phase2 = load_json(phase2_p)
    unmatched = set(phase2.get('unmatched', []))

    events = decoded.get('events', [])
    changed = 0
    for ev in events:
        if ev.get('eventName') != 'Unknown':
            continue
        topic0 = ev.get('topic0')
        if topic0 not in unmatched:
            # this Unknown isn't one we're tracking, skip
            continue
        data = ev.get('raw', {}).get('data')
        topics = ev.get('raw', {}).get('topics', [])
        # count 32-byte words in data
        if not data or data == '0x':
            n_words = 0
        else:
            n_words = max(1, (len(data) - 2) // 64)

        guesses = []
        if n_words > 0:
            guesses = make_guesses(n_words)
        else:
            # no data: maybe event only had indexed fields
            guesses = [ ['address','address'], ['address'] ]

        result = try_decode(data, guesses)
        if result:
            types, vals = result
            decoded_map = {}
            for i, v in enumerate(vals):
                name = f'v{i}'
                if isinstance(v, (bytes, bytearray)):
                    decoded_map[name] = '0x' + v.hex()
                else:
                    try:
                        decoded_map[name] = int(v)
                    except Exception:
                        decoded_map[name] = v
            # also map indexed topics that look like addresses
            idx_addrs = []
            for t in topics[1:]:
                if t is None:
                    idx_addrs.append(None)
                else:
                    addr = checksum_from_topic(t)
                    idx_addrs.append(addr)
            # attach heuristic decoded event
            ev['eventName'] = 'Heuristic'
            ev['heuristic'] = {
                'guessed_signature': f"Heuristic({','.join(types)})",
                'decoded_data': decoded_map,
                'indexed_topics': idx_addrs
            }
            changed += 1

    decoded['heuristic_decoded'] = changed
    save_json(out_p, decoded)
    print('Heuristic decode complete. events changed:', changed)
    print('Wrote:', out_p)


if __name__ == '__main__':
    main()
