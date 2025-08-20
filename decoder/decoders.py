\
from __future__ import annotations
from typing import Dict, Any, List, Tuple
from eth_abi import decode as abi_decode
from eth_utils import decode_hex, to_checksum_address

# When this module is executed directly (python decoder/decoders.py) the
# package-relative import `from .utils import safe_checksum` raises
# "attempted relative import with no known parent package". Try the
# relative import first, and if it fails, add the project root to
# sys.path and import absolutely so the file can be run standalone.
try:
    from .utils import safe_checksum
except Exception:
    import sys
    from pathlib import Path
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from decoder.utils import safe_checksum

def _indexed_inputs(abi_event: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [inp for inp in abi_event["inputs"] if inp.get("indexed")]

def _non_indexed_inputs(abi_event: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [inp for inp in abi_event["inputs"] if not inp.get("indexed")]

def _types_of(inputs: List[Dict[str, Any]]) -> List[str]:
    return [x["type"] for x in inputs]

def decode_event(abi_event: Dict[str, Any], topics: List[str], data_hex: str) -> Dict[str, Any]:
    """
    Decode an event with mixed indexed/non-indexed params.
    topics[0] = event topic hash
    topics[1..] = indexed parameters (encoded as 32-byte words)
    data_hex = ABI-encoded non-indexed params
    """
    indexed = _indexed_inputs(abi_event)
    non_indexed = _non_indexed_inputs(abi_event)

    # Decode indexed (each topic is 32 bytes abi-encoded)
    decoded_indexed: Dict[str, Any] = {}
    for i, inp in enumerate(indexed, start=1):
        if i >= len(topics):
            break
        raw = topics[i]
        # For indexed dynamic types (string/bytes), topic holds keccak hash (cannot decode). Here we just return the raw topic.
        if inp["type"] in ("address", "uint256", "int256", "uint160", "uint128", "int24"):
            val = int(raw, 16) if inp["type"].startswith("uint") or inp["type"].startswith("int") else "0x" + raw[-40:]
            if inp["type"] == "address":
                val = safe_checksum("0x" + raw[-40:])
        else:
            val = raw
        decoded_indexed[inp["name"] or f"indexed_{i}"] = val

    # Decode non-indexed via eth_abi
    decoded_non_indexed: Dict[str, Any] = {}
    if data_hex and data_hex != "0x" and len(non_indexed) > 0:
        types = _types_of(non_indexed)
        try:
            decoded = abi_decode(types, decode_hex(data_hex))
            for inp, val in zip(non_indexed, decoded):
                    name = inp["name"] or "arg"
                    # Normalize addresses
                    if inp["type"] == "address":
                        val = safe_checksum(val)
                    # Convert bytes to hex for JSON serialization
                    if isinstance(val, (bytes, bytearray)):
                        val = '0x' + val.hex()
                    decoded_non_indexed[name] = val
        except Exception as e:
            decoded_non_indexed["__decode_error__"] = str(e)

    return {**decoded_indexed, **decoded_non_indexed}


if __name__ == "__main__":
    # Small demo: read the repository's mock_sample.json and decode the
    # first ERC-20 Transfer log we find. This gives visible output when the
    # module is executed directly.
    import json
    import sys
    from pathlib import Path

    transfer_topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    repo_root = Path(__file__).resolve().parents[1]
    sample_path = repo_root / "mock_sample.json"

    if not sample_path.exists():
        print("mock_sample.json not found at", sample_path)
        sys.exit(1)

    with open(sample_path, "r", encoding="utf-8") as fh:
        samples = json.load(fh)

    for pack in samples:
        for log in pack.get("logs", []):
            topics = log.get("topics") or []
            if topics and topics[0] == transfer_topic:
                abi_event = {
                    "name": "Transfer",
                    "inputs": [
                        {"indexed": True, "name": "from", "type": "address"},
                        {"indexed": True, "name": "to", "type": "address"},
                        {"indexed": False, "name": "value", "type": "uint256"},
                    ],
                }
                decoded = decode_event(abi_event, topics, log.get("data", "0x"))
                print("Decoded Transfer:")
                print(decoded)
                sys.exit(0)

    print("No Transfer log found in mock_sample.json")
