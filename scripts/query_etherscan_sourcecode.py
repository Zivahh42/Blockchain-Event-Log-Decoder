import json
import sys
import time
from urllib.parse import urlencode
import requests

API_KEY = "R9YYKPATMATU7ZRIGKEQ2SD57XAHYMAE3J"
addresses = [
    "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2",
    "0x39053d51b77dc0d36036fc1fcc8cb819df8ef37a",
]

out = {}
for a in addresses:
    url = f"https://api.etherscan.io/api?{urlencode({'module':'contract','action':'getsourcecode','address':a,'apikey':API_KEY})}"
    print(f"Querying Etherscan getsourcecode for {a}")
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        print("HTTP", r.status_code, r.text[:200])
        out[a] = {"error": f"http {r.status_code}", "text": r.text}
    else:
        try:
            j = r.json()
        except Exception as e:
            out[a] = {"error": "invalid json", "text": r.text[:500], "exc": str(e)}
            continue
        out[a] = j
    time.sleep(1)

with open("analysis/etherscan_sourcecode.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)

print("Wrote analysis/etherscan_sourcecode.json")
