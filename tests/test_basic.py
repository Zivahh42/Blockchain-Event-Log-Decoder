\
import json
from decoder.signatures import build_signature_registry
from decoder.decoders import decode_event

def test_signature_registry():
    reg = build_signature_registry()
    # ERC20 Transfer
    assert "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef" in reg

def test_decode_transfer():
    # topic0 = Transfer(address,address,uint256)
    topic0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    reg = build_signature_registry()
    meta = reg[topic0]
    # Build a fake log: from=0x1..1, to=0x2..2, value=1000
    topics = [
        topic0,
        "0x0000000000000000000000001111111111111111111111111111111111111111",
        "0x0000000000000000000000002222222222222222222222222222222222222222",
    ]
    # Non-indexed: value=uint256(1000)
    data = "0x" + (64*"0")
    data = "0x" + ("0"*62) + "3e8"  # 1000 in hex
    decoded = decode_event(meta["abi"], topics, data)
    assert decoded["value"] == 1000
