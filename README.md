# Blockchain Event Log Decoder

A modular, protocol-agnostic decoder for raw EVM logs (topics/data). Focuses on:
- Protocol identification (by address map + heuristics)
- Event signature recognition (topic0 -> event)
- Universal decoding (indexed vs non-indexed args)
- Fallback strategies (4byte.directory lookup, best-effort decode)
- Rich, structured JSON output with analytics

## Quick Start

```bash
# 1) Create & activate a virtualenv (recommended)
python -m venv .venv && source .venv/bin/activate  # on Windows: .venv\Scripts\activate

# 2) Install deps
pip install -r requirements.txt

# 3) Put your logs file as JSON (list of receipt log objects)
#    e.g., sample.json (the dataset from the challenge)
#    The expected shape is a list of dicts with keys:
#    removed, logIndex, transactionIndex, transactionHash, blockHash, blockNumber,
#    address, data, topics

# 4) (Optional) Update config/address_protocol_map.json with known contract labels

# 5) Run the decoder
python -m decoder.main --input sample.json --out output.json --chain polygon
```

## CLI

```
python -m decoder.main --input <path> --out <path> [--chain <name>] [--no-4byte] [--max-4byte 200]
```

- `--chain`: hint for system token (e.g., polygon -> MATIC address 0x...1010)
- `--no-4byte`: disable 4byte.directory lookups (offline mode)
- `--max-4byte`: cap 4byte lookups (avoid rate limits)

## Files

- `decoder/main.py` – CLI runner, orchestrates pipeline.
- `decoder/signatures.py` – Event signature registry (hash -> ABI fragment).
- `decoder/decoders.py` – Decoding engine (indexed/non-indexed handling).
- `decoder/classify.py` – Protocol identification heuristics.
- `decoder/registry.py` – Loads config (address labels, tokens), canonical system addresses.
- `decoder/utils.py` – Utilities (keccak, hex conversions, safety).
- `config/abis/*.json` – Minimal ABI fragments (ERC20, UniswapV2/V3, Aave V2).
- `config/address_protocol_map.json` – Address -> {protocol, type, notes}.
- `tests/test_basic.py` – Minimal smoke tests with mock logs.

## Output

The output JSON matches the challenge structure:
- `summary`
- `eventsByProtocol` (lending/dex/system/token/unknown)

## Notes

- The tool does not rely on any paid API. Optional free 4byte.directory queries are supported.
- For best human-readable token symbols, provide a token map in `config/tokens.json` or extend `registry.py`.
- The system token (e.g., Polygon's *native MATIC* pseudo-address `0x000...1010`) is recognized when `--chain polygon`.

## Full pipeline runner

A convenience runner that executes the full discovery + decode pipeline (scan → map → fetch ABIs → 4byte → heuristics → decode) is available as a script in `scripts/run_full_pipeline.py`.

Run the pipeline (PowerShell):

```powershell
python scripts/run_full_pipeline.py
```

This runs the sequence of helper scripts located under `scripts/` and writes results under the `analysis/` folder.

## Heuristics vs verified signatures

- Verified signatures come from known ABIs (files in `config/abis/`) and are considered authoritative.
- Heuristic signatures are best-effort fallbacks created when no verified ABI or public signature match exists. Heuristic signatures in the signature map are labeled with `"source": "heuristic"` in `analysis/phase2_signatures.json`.
- Decoded events that used heuristic signatures will include `"signatureSource": "heuristic"` in `analysis/decoded_all.json`.

Use `analysis/phase2_signatures.json.bak` to revert the signature map if you want to remove heuristic proposals.
