import json
import requests
from pathlib import Path


def load_phase2(p: Path):
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_results(p: Path, data):
    p.parent.mkdir(exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def query_4byte(hex_sig: str):
    url = f"https://www.4byte.directory/api/v1/signatures/?hex_signature={hex_sig}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    j = r.json()
    return [entry["text_signature"] for entry in j.get("results", [])]


def main():
    repo = Path(__file__).resolve().parents[1]
    p2 = repo / "analysis" / "phase2_signatures.json"
    out = repo / "analysis" / "phase2_signatures_auto.json"

    phase2 = load_phase2(p2)
    unmatched = phase2.get("unmatched", [])

    results = {"auto_matches": {}, "errors": {}}

    for h in unmatched:
        print(f"Querying: {h}")
        try:
            sigs = query_4byte(h)
            print(f"  found {len(sigs)} signatures")
            results["auto_matches"][h] = sigs
        except Exception as e:
            print(f"  error: {e}")
            results["errors"][h] = str(e)

    save_results(out, results)
    print("Wrote", out)


if __name__ == "__main__":
    main()
