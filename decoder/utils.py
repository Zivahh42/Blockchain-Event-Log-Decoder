\
from eth_utils import keccak, to_bytes, to_checksum_address
from typing import Optional

def keccak_text(text: str) -> bytes:
    return keccak(text=text)

def topic_hash(event_sig: str) -> str:
    return "0x" + keccak_text(event_sig).hex()

def hex_to_int(x: str) -> int:
    return int(x, 16) if isinstance(x, str) and x.startswith("0x") else int(x)

def safe_checksum(addr: str) -> str:
    try:
        return to_checksum_address(addr)
    except Exception:
        return addr

def is_zero_address(addr: str) -> bool:
    return addr.lower() == "0x0000000000000000000000000000000000000000"
