\
from __future__ import annotations
from typing import Dict, Any
import json, pathlib

CFG_DIR = pathlib.Path(__file__).resolve().parent.parent / "config"

def load_address_labels() -> Dict[str, Dict[str, str]]:
    path = CFG_DIR / "address_protocol_map.json"
    if path.exists():
        return json.loads(path.read_text())
    return {}

def load_token_map() -> Dict[str, Dict[str, Any]]:
    path = CFG_DIR / "tokens.json"
    if path.exists():
        return json.loads(path.read_text())
    return {}

SYSTEM_BY_CHAIN = {
    "polygon": {
        "native_token_address": "0x0000000000000000000000000000000000001010",
        "native_symbol": "MATIC",
        "native_decimals": 18,
    }
}

def system_meta(chain: str) -> Dict[str, Any]:
    return SYSTEM_BY_CHAIN.get(chain.lower(), {})
