import json
from pathlib import Path
from collections import Counter, defaultdict


def main():
    repo = Path(__file__).resolve().parents[1]
    # try repo root and parent (some workspaces place the sample one level up)
    sample = repo / "mock_sample.json"
    if not sample.exists():
        sample = repo.parent / "mock_sample.json"
    if not sample.exists():
        sample = repo / "sample.json"
    if not sample.exists():
        sample = repo.parent / "sample.json"
    outdir = repo / "analysis"
    outdir.mkdir(exist_ok=True)
    out = outdir / "phase1_summary.json"

    with open(sample, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    addr_counter = Counter()
    topic0_counter = Counter()
    addr_topics = defaultdict(Counter)
    total_logs = 0

    for pack in data:
        for log in pack.get("logs", []):
            total_logs += 1
            addr = (log.get("address") or "").lower()
            addr_counter[addr] += 1
            topics = log.get("topics") or []
            if topics:
                t0 = topics[0]
                topic0_counter[t0] += 1
                addr_topics[addr][t0] += 1

    top_addresses = addr_counter.most_common(50)
    top_topics = topic0_counter.most_common(50)

    # Heuristic known-contract mapping for quick Phase1 suggestions
    known = {
        "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": {"name": "USDC", "type": "token"},
        "0xdac17f958d2ee523a2206206994597c13d831ec7": {"name": "USDT", "type": "token"},
        "0x2260fac5e5542a773aa44fbcfedf7c193bc2c599": {"name": "WBTC", "type": "token"},
        "0xc36442b4a4522e871399cd717abdd847ab11fe88": {"name": "UniswapV3:NFTPositionManager", "type": "dex"},
        "0x0000000000000000000000000000000000001010": {"name": "Polygon:system", "type": "system"},
    }

    addr_map = {}
    for addr, cnt in top_addresses:
        addr_map[addr] = {
            "count": cnt,
            "top_topics": addr_topics[addr].most_common(5),
            "known": known.get(addr)
        }

    summary = {
        "total_logs_scanned": total_logs,
        "unique_addresses": len(addr_counter),
        "unique_topic0": len(topic0_counter),
        "top_addresses": top_addresses,
        "top_topic0": top_topics,
        "address_details": addr_map,
    }

    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print("Wrote", out)


if __name__ == "__main__":
    main()
