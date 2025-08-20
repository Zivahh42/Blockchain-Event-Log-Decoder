import json
from pathlib import Path
from decoder.decoders import decode_event


def load_json(p: Path):
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main():
    repo = Path(__file__).resolve().parents[1]
    sample = repo / "mock_sample.json"
    p1 = repo / "analysis" / "phase1_summary.json"
    p2 = repo / "analysis" / "phase2_signatures.json"
    out = repo / "analysis" / "decoded_all.json"

    data = load_json(sample)
    phase1 = load_json(p1)
    phase2 = load_json(p2)

    addr_details = phase1.get("address_details", {})
    matched = phase2.get("matched", {})

    decoded_events = []
    total = 0
    decoded_count = 0

    for pack in data:
        for log in pack.get("logs", []):
            total += 1
            t0 = (log.get("topics") or [None])[0]
            addr = (log.get("address") or "").lower()
            entry = {
                "transactionHash": log.get("transactionHash"),
                "blockNumber": log.get("blockNumber"),
                "logIndex": log.get("logIndex"),
                "contractAddress": addr,
                "topic0": t0,
            }

            if t0 and t0 in matched:
                meta = matched[t0]
                abi_event = {"name": meta.get("event"), "inputs": meta.get("inputs", [])}
                try:
                    decoded = decode_event(abi_event, log.get("topics", []), log.get("data", "0x"))
                    entry.update({"eventName": meta.get("event"), "decoded": decoded})
                    decoded_count += 1
                except Exception as e:
                    entry.update({"eventName": meta.get("event"), "error": str(e)})
            else:
                entry.update({"eventName": "Unknown", "raw": {"topics": log.get("topics"), "data": log.get("data")}})

            # protocol hint from phase1 known mapping
            known = addr_details.get(addr, {}).get("known")
            if known:
                entry["protocolName"] = known.get("name")
                entry["protocolType"] = known.get("type")
            else:
                entry["protocolName"] = None
                entry["protocolType"] = None

            decoded_events.append(entry)

    summary = {"total_logs": total, "decoded": decoded_count, "undecoded": total - decoded_count}
    out_data = {"summary": summary, "events": decoded_events}

    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(out_data, fh, indent=2)

    print("Wrote", out)
    print(summary)


if __name__ == "__main__":
    main()
