\
from __future__ import annotations
from typing import Dict, Any, List
import json, pathlib
from .utils import topic_hash

# Load ABI fragments from config and build a registry of event topics -> ABI
ABI_DIR = pathlib.Path(__file__).resolve().parent.parent / "config" / "abis"

def _load_abi(name: str) -> List[Dict[str, Any]]:
    return json.loads((ABI_DIR / f"{name}.json").read_text())

ERC20_ABI = _load_abi("erc20")
U2_ABI = _load_abi("uniswap_v2_pair")
U3_ABI = _load_abi("uniswap_v3_pool")
AAVE_V2_ABI = _load_abi("aave_v2_lendingpool")

def _event_sig(evt: Dict[str, Any]) -> str:
    # e.g., Transfer(address,address,uint256)
    name = evt["name"]
    types = ",".join(inp["type"] for inp in evt["inputs"])
    return f"{name}({types})"

def build_signature_registry() -> Dict[str, Dict[str, Any]]:
    reg: Dict[str, Dict[str, Any]] = {}
    for abi in (ERC20_ABI, U2_ABI, U3_ABI, AAVE_V2_ABI):
        for evt in abi:
            if evt.get("type") != "event":
                continue
            sig = _event_sig(evt)
            topic = topic_hash(sig)
            reg[topic] = {"name": evt["name"], "abi": evt, "signature": sig}
    return reg
