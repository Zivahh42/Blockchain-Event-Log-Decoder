import subprocess
import sys
import os

API_KEY = os.environ.get('ETHERSCAN_API_KEY')

steps = []
steps.append(('Scan sample', ['python', 'scripts/scan_sample.py']))
steps.append(('Map signatures', ['python', 'scripts/map_signatures.py']))

# Fetch ABIs step: only run if API key is present; otherwise skip with a message
if API_KEY:
    steps.append(('Fetch ABIs (existing script)', ['python', 'scripts/fetch_abis_from_etherscan.py', API_KEY]))
else:
    print('WARNING: ETHERSCAN_API_KEY not set in environment; skipping fetch_abis_from_etherscan step')

steps.extend([
    ('Query Etherscan sourcecode for proxies', ['python', 'scripts/query_etherscan_sourcecode.py']),
    ('Fetch implementation ABIs', ['python', 'scripts/fetch_impl_abis.py']),
    ('Map signatures (after new ABIs)', ['python', 'scripts/map_signatures.py']),
    ('Query 4byte for unmatched', ['python', 'scripts/query_4byte_now.py']),
    ('Propose simple heuristics', ['python', 'scripts/propose_and_merge_simple_heuristics.py']),
    ('Map signatures (after heuristics)', ['python', 'scripts/map_signatures.py']),
    ('Decode all', ['python', 'scripts/decode_all.py']),
    ('Mark heuristics in outputs', ['python', 'scripts/mark_heuristics.py']),
])

for name, cmd in steps:
    print('\n==>', name, '::', ' '.join(cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print('Step failed:', name)
        sys.exit(r.returncode)

print('\nPipeline complete. Check analysis/decoded_all.json and analysis/phase2_signatures.json')
