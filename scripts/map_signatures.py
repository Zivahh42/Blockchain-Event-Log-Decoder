import json
from pathlib import Path
from eth_utils import keccak


def event_sig(event_abi: dict) -> str:
    # build signature like Transfer(address,address,uint256)
    types = ",".join(i["type"] for i in event_abi.get("inputs", []))
    return f"{event_abi.get('name')}({types})"


def sig_to_topic(sig: str) -> str:
    return keccak(text=sig).hex()


def main():
    repo = Path(__file__).resolve().parents[1]
    abis_dir = repo / "config" / "abis"
    phase1 = repo / "analysis" / "phase1_summary.json"
    out = repo / "analysis" / "phase2_signatures.json"

    with open(phase1, "r", encoding="utf-8") as fh:
        p1 = json.load(fh)

    topics = [t for t, _ in p1.get("top_topic0", [])]

    sig_db = {}
    for abi_file in abis_dir.glob("*.json"):
        try:
            with open(abi_file, "r", encoding="utf-8") as fh:
                abi = json.load(fh)
        except Exception:
            continue
        for entry in abi:
            if entry.get("type") != "event":
                continue
            sig = event_sig(entry)
            topic = sig_to_topic(sig)
            sig_db[topic] = {
                "signature": sig,
                "event": entry.get("name"),
                "abi_file": abi_file.name,
                "inputs": entry.get("inputs", []),
            }

    matched = {}
    unmatched = []
    for t in topics:
        key = t.replace("0x", "")
        if key in sig_db:
            matched[t] = sig_db[key]
        else:
            unmatched.append(t)

    result = {"matched": matched, "unmatched": unmatched, "sig_db_count": len(sig_db)}
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)

    print("Wrote", out)


if __name__ == "__main__":
    main()
