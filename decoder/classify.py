\
from __future__ import annotations
from typing import Dict, Any, Tuple
from .registry import load_address_labels

def classify_address(addr: str, topic0: str, labels: Dict[str, Dict[str, str]]) -> Tuple[str, str]:
    """Return (protocol, protocolType). Defaults to Unknown."""
    info = labels.get(addr.lower()) or labels.get(addr) or {}
    if info:
        return info.get("protocol", "Unknown"), info.get("protocolType", "unknown")

    # Heuristics by topic-only (coarse):
    # ERC20 Transfer/Approval -> token
    # Uniswap V2/V3 Swap -> dex
    # Aave Deposit/Borrow -> lending
    # Else -> unknown
    if topic0 in {
        # Transfer
        "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
        # Approval
        "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925",
    }:
        return "ERC20", "token"
    if topic0 in {
        # UniswapV2 Swap/Mint/Burn
        "0xd78ad95fa46c994b6551d0da85fc275fe613ce37657fb8d5e3d130840159d822",
        "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9",
        "0xdccd4c0d3a8383c7bcb1a0b37a5bdf1a4f5b2f0aa5f4f0d94d0aa1a6cbb8b8f8",  # Burn (placeholder topic; may differ by ABI change)
    }:
        return "Uniswap V2 (heuristic)", "dex"
    if topic0 in {
        # UniswapV3 Swap
        "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67",
    }:
        return "Uniswap V3 (heuristic)", "dex"
    if topic0 in {
        # Aave V2 Deposit, Borrow
        "0xe1fffcc4923d2b0d5c0b1d2f7c6d2dbe0f7f9f0b3c9a3a3c4e3b6f5a9b2c3d6e",  # Deposit topic (placeholder; depends on exact ABI)
        "0xc6a898309e1a6b06ce38f4a7f2d72b2b392b01d0ed7d8d1a5b3b52c8a4910915",  # Borrow topic (placeholder)
    }:
        return "Aave V2 (heuristic)", "lending"
    return "Unknown", "unknown"
