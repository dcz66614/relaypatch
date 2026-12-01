import json, sqlite3
from decimal import Decimal
from collections import Counter

# JSONL: reservation_id -> priced_usd (only attempts that carry both)
jsonl_priced = {}
jsonl_noprice_with_rid = 0
with open('artifacts/W12/results/live3_runs.jsonl') as fh:
    for line in fh:
        r = json.loads(line)
        for a in r.get('attempts', []):
            rid = a.get('reservation_id')
            if not rid:
                continue
            if a.get('priced_usd') is not None:
                assert rid not in jsonl_priced, f"duplicate rid {rid}"
                jsonl_priced[rid] = Decimal(a['priced_usd'])
            else:
                jsonl_noprice_with_rid += 1
print('jsonl priced attempts:', len(jsonl_priced), '| attempts with rid but no price:', jsonl_noprice_with_rid)

def ledger_settlements(db):
    out = {}
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    for entry_id, payload in con.execute("SELECT entry_id, payload FROM costs WHERE entry_id LIKE '%:settlement'"):
        rid = entry_id[:-len(':settlement')]
        body = json.loads(payload)
        if body.get('value') is not None:
            out[rid] = Decimal(body['value'])
    con.close()
    return out

l3 = ledger_settlements('artifacts/W12/live3_costs.sqlite3')
l2 = ledger_settlements('artifacts/W12/live2_costs.sqlite3')
print('live3 ledger settlements:', len(l3), 'sum:', sum(l3.values()))
print('live2 ledger settlements:', len(l2), 'sum:', sum(l2.values()))

# split jsonl priced ids into live3 (fresh) vs live2 (carried) by prefix
fresh_ids = {k: v for k, v in jsonl_priced.items() if k.startswith('live3-')}
carried_ids = {k: v for k, v in jsonl_priced.items() if k.startswith('live2-')}
other_ids = {k: v for k, v in jsonl_priced.items() if not k.startswith(('live3-', 'live2-'))}
print('fresh ids:', len(fresh_ids), 'sum:', sum(fresh_ids.values()))
print('carried ids:', len(carried_ids), 'sum:', sum(carried_ids.values()))
print('other-prefix ids:', len(other_ids))

def diff_report(name, jsonl_map, ledger_map):
    only_jsonl = set(jsonl_map) - set(ledger_map)
    only_ledger = set(ledger_map) - set(jsonl_map)
    diffs = []
    for rid in set(jsonl_map) & set(ledger_map):
        d = ledger_map[rid] - jsonl_map[rid]
        if d != 0:
            diffs.append((rid, jsonl_map[rid], ledger_map[rid], d))
    print(f'--- {name} ---')
    print('only in jsonl (priced, no settlement):', len(only_jsonl), list(only_jsonl)[:5])
    print('only in ledger (settled, no jsonl priced):', len(only_ledger), list(only_ledger)[:5])
    print('nonzero diffs:', len(diffs), 'sum of diffs:', sum(d for _, _, _, d in diffs))
    if diffs:
        mx = max(diffs, key=lambda x: abs(x[3]))
        print('max abs diff:', mx)
        print('diff value histogram (by magnitude):', Counter(str(abs(d[3]))[:12] for d in diffs).most_common(5))
        print('sample diffs:', diffs[:5])

diff_report('FRESH live3', fresh_ids, l3)
diff_report('CARRIED live2', carried_ids, l2)
