\
from __future__ import annotations
import argparse, json, time
from typing import Any, Dict, List, Tuple
from collections import defaultdict, Counter
import requests
from tqdm import tqdm
from .signatures import build_signature_registry
from .decoders import decode_event
from .registry import load_address_labels, load_token_map, system_meta
from .classify import classify_address
from .utils import safe_checksum

FOURBYTE_URL = "https://www.4byte.directory/api/v1/event-signatures/?hex_signature="

def try_4byte(topic0: str) -> List[str]:
    try:
        r = requests.get(FOURBYTE_URL + topic0, timeout=6)
        if r.ok:
            data = r.json()
            texts = [e["text_signature"] for e in data.get("results", [])]
            return sorted(set(texts))
    except Exception:
        pass
    return []

def human_amount(raw: int, decimals: int) -> str:
    if decimals <= 0:
        return str(raw)
    return f"{raw / (10 ** decimals):.6f}".rstrip("0").rstrip(".")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Path to JSON list of logs")
    ap.add_argument("--out", required=True, help="Path to write decoded JSON")
    ap.add_argument("--chain", default="polygon", help="Chain hint (e.g., polygon)")
    ap.add_argument("--no-4byte", action="store_true", help="Disable 4byte lookups")
    ap.add_argument("--max-4byte", type=int, default=200, help="Max 4byte lookups")
    args = ap.parse_args()

    logs: List[Dict[str, Any]] = json.loads(open(args.input, "r").read())
    sig_reg = build_signature_registry()
    labels = load_address_labels()
    tokens = load_token_map()
    sysmeta = system_meta(args.chain)

    fourbyte_cache: Dict[str, List[str]] = {}
    fourbyte_budget = args.max_4byte

    events_by_proto = defaultdict(list)
    event_type_counter = Counter()
    decoded_count = 0

    for log in tqdm(logs, desc="Decoding logs"):
        addr = log.get("address")
        topics = log.get("topics", [])
        data_hex = log.get("data", "0x")
        topic0 = topics[0] if topics else None
        protocol, ptype = ("Unknown", "unknown")

        if topic0:
            # Identify protocol early
            protocol, ptype = classify_address(addr, topic0, labels)

            eventName = "Unknown Event"
            eventSig = None
            decodedData = None

            if topic0 in sig_reg:
                meta = sig_reg[topic0]
                eventName = meta["name"]
                eventSig = meta["signature"]
                decodedData = decode_event(meta["abi"], topics, data_hex)
            else:
                # Fallback via 4byte
                eventSig = topic0
                if not args.no_4byte and fourbyte_budget > 0:
                    if topic0 not in fourbyte_cache:
                        fourbyte_cache[topic0] = try_4byte(topic0)
                        fourbyte_budget -= 1
                    guesses = fourbyte_cache.get(topic0, [])
                    if guesses:
                        eventName = guesses[0].split("(")[0]

            # Human-readable enrichment (best effort)
            human = {}
            chksum_addr = safe_checksum(addr) if addr else addr

            # Token transfers/approvals
            if eventName in ("Transfer", "Approval"):
                # Try token meta
                tmeta = tokens.get(chksum_addr) or tokens.get((chksum_addr or "").lower()) or {}
                sym = tmeta.get("symbol", "UNKNOWN")
                decimals = tmeta.get("decimals", 18)
                if eventName == "Transfer" and decodedData:
                    val = decodedData.get("value")
                    if isinstance(val, int):
                        human = {"token": sym, "amount": human_amount(val, decimals)}
                elif eventName == "Approval" and decodedData:
                    val = decodedData.get("value")
                    if isinstance(val, int):
                        human = {"token": sym, "allowance": human_amount(val, decimals)}

            # System token (Polygon MATIC at 0x...1010) heuristic
            if sysmeta and chksum_addr and chksum_addr.lower() == sysmeta["native_token_address"].lower():
                ptype = "system"
                protocol = args.chain.title()
                # If it looks like a transfer, annotate gas fees best-effort
                if eventName == "Transfer" and decodedData:
                    val = decodedData.get("value")
                    if isinstance(val, int):
                        human["token"] = sysmeta["native_symbol"]
                        human["amount"] = human_amount(val, sysmeta["native_decimals"])

            # Count event type
            event_type_counter[eventName] += 1
            if decodedData and "__decode_error__" not in decodedData:
                decoded_count += 1

            events_by_proto[ptype].append({
                "transactionHash": log.get("transactionHash"),
                "blockNumber": log.get("blockNumber"),
                "logIndex": log.get("logIndex"),
                "protocol": protocol,
                "protocolType": ptype,
                "contractAddress": chksum_addr,
                "eventName": eventName,
                "eventSignature": eventSig,
                "decodedData": decodedData,
                "humanReadable": human or None,
                "raw": {"topics": topics, "data": data_hex},
            })
        else:
            event_type_counter["Unknown"] += 1
            events_by_proto["unknown"].append({
                "transactionHash": log.get("transactionHash"),
                "blockNumber": log.get("blockNumber"),
                "logIndex": log.get("logIndex"),
                "protocol": "Unknown",
                "protocolType": "unknown",
                "contractAddress": addr,
                "eventName": "Unknown Event (no topic0)",
                "eventSignature": None,
                "raw": {"topics": topics, "data": data_hex},
            })

    summary = {
        "totalLogsProcessed": len(logs),
        "totalEventsDecoded": decoded_count,
        "protocolsIdentified": {
            "countsByType": {k: len(v) for k, v in events_by_proto.items()},
        },
        "eventTypeDistribution": dict(event_type_counter),
        "processingTimestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    out = {
        "summary": summary,
        "eventsByProtocol": events_by_proto,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()
