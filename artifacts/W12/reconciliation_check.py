import json, sqlite3
from decimal import Decimal
from collections import Counter

jsonl_priced = {}
jsonl_attempt_time = {}
with open('artifacts/W12/results/live3_runs.jsonl') as fh:
    for line in fh:
        r = json.loads(line)
        for a in r.get('attempts', []):
            rid = a.get('reservation_id')
            if not rid:
                continue
            if a.get('priced_usd') is not None:
                jsonl_priced[rid] = Decimal(a['priced_usd'])
                jsonl_attempt_time[rid] = a.get('utc_time')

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
fresh = {k: v for k, v in jsonl_priced.items() if k.startswith('live3-')}
carried = {k: v for k, v in jsonl_priced.items() if k.startswith('live2-')}

def analyze(name, jm, lm):
    diffs = {rid: (jm[rid], lm[rid]) for rid in set(jm) & set(lm) if jm[rid] != lm[rid]}
    orphans = {rid: lm[rid] for rid in set(lm) - set(jm)}
    # orphan rids that belong to THIS experiment's jobs (fresh: live3- prefix; carried: live2-openai carried set)
    print(f'--- {name} ---')
    print('diff rids:', len(diffs), 'sum L:', sum(v[1] for v in diffs.values()), 'sum J:', sum(v[0] for v in diffs.values()))
    print('orphan rids (in ledger, no jsonl price):', len(orphans), 'sum L:', sum(orphans.values()))
    times = sorted(jsonl_attempt_time.get(rid, '') for rid in diffs)
    print('diff rid jsonl attempt times: earliest', times[0] if times else None, 'latest', times[-1] if times else None)
    buckets = Counter(t[:13] for t in times)  # by hour
    print('diff rids by hour:', dict(sorted(buckets.items())))
    reps = Counter(rid.split('-r')[1][0] if '-r' in rid else '?' for rid in list(diffs) + list(orphans))
    print('diff+orphan rids by repeat:', dict(reps))
    return diffs, orphans

d_f, o_f = analyze('FRESH live3', fresh, l3)
d_c, o_c = analyze('CARRIED live2', carried, l2)
# carried orphans in l2 that are live2-openai (could be carried jobs' first attempts?)
o_c_openai = {rid: v for rid, v in o_c.items() if rid.startswith('live2-openai-')}
print('carried orphans that are live2-openai:', len(o_c_openai), 'sum:', sum(o_c_openai.values()))
# reconciled true total = jsonl total + sum L(diffs) + sum L(orphans in this experiment)
j_total = sum(jsonl_priced.values())
true_total = j_total + sum(v[1] for v in d_f.values()) + sum(o_f.values()) + sum(v[1] for v in d_c.values())
print('jsonl total:', j_total)
print('RECONCILED true total (jsonl + first-attempt costs of re-attempted jobs):', true_total)
print('ledger totals: live3', sum(l3.values()), '+ live2-carried', sum(v for k, v in l2.items() if k in carried), '=', sum(l3.values()) + sum(v for k, v in l2.items() if k in carried))
