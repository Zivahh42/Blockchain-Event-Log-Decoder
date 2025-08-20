import json
import os
import time
from urllib.parse import urlencode
import requests

API_KEY = "R9YYKPATMATU7ZRIGKEQ2SD57XAHYMAE3J"

with open('analysis/etherscan_sourcecode.json', 'r', encoding='utf-8') as f:
    src = json.load(f)

impls = set()
for addr, resp in src.items():
    try:
        for item in resp.get('result', []):
            impl = item.get('Implementation')
            if impl and impl.startswith('0x'):
                impls.add(impl.lower())
    except Exception:
        continue

os.makedirs('config/abis', exist_ok=True)

for impl in sorted(impls):
    outpath = os.path.join('config', 'abis', f'{impl}.json')
    if os.path.exists(outpath):
        print(f'skipping existing ABI for {impl}')
        continue
    url = f"https://api.etherscan.io/api?{urlencode({'module':'contract','action':'getabi','address':impl,'apikey':API_KEY})}"
    print(f'Fetching ABI for implementation {impl}')
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        print('HTTP', r.status_code)
        continue
    j = r.json()
    if j.get('status') != '1':
        print('No verified ABI for', impl, '-', j.get('result')[:200])
        continue
    abi_str = j.get('result')
    try:
        abi = json.loads(abi_str)
    except Exception:
        print('ABI parse error for', impl)
        continue
    with open(outpath, 'w', encoding='utf-8') as f:
        json.dump(abi, f, indent=2)
    print('Wrote', outpath)
    time.sleep(1)

print('Done')
