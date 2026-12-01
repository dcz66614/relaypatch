import json, sys, math, random, collections
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/relaypatch')
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/artifacts/W12')
from generate_live2_tasks import _effective_template
ROOT='/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/'
CONDITIONS=("B0_single_agent","B1_native_handoff","B2_native_cache","B3_rule_reference","B5_relaypatch","naive_full_history")
PRIMARY=(("B5_relaypatch","B1_native_handoff"),("B2_native_cache","B1_native_handoff"),("B3_rule_reference","B1_native_handoff"))

def percentile(sorted_values, q):
    if not sorted_values: return None
    if len(sorted_values)==1: return sorted_values[0]
    pos=q*(len(sorted_values)-1); lo=int(math.floor(pos)); hi=int(math.ceil(pos))
    if lo==hi: return sorted_values[lo]
    frac=pos-lo
    return sorted_values[lo]*(1-frac)+sorted_values[hi]*frac

tasks=json.load(open(ROOT+'artifacts/W12/live2_tasks.json'))
task_by_id={t['task_id']:t for t in tasks}
tmpl={t['task_id']:_effective_template(t) for t in tasks}
task_ids=[t['task_id'] for t in tasks]  # list order = live2_tasks.json order
# --- aggregate live3_runs.jsonl to per-task pass fractions (same rule as make_live3_results.py:
# every record counts in the denominator; task_passed truthy = pass, else fail incl. harness-error/transport-failed)
acc={tid:{c:[0,0] for c in CONDITIONS} for tid in task_ids}  # [passes, runs]
nlines=0; keys=set(); prov=collections.Counter(); status=collections.Counter()
with open(ROOT+'artifacts/W12/results/live3_runs.jsonl', encoding='utf-8') as fh:
    for line in fh:
        if not line.strip(): continue
        r=json.loads(line); nlines+=1
        keys.add(r['key']); prov[r['provider']]+=1; status[r.get('status')]+=1
        cell=acc[r['task_id']][r['condition']]
        cell[1]+=1
        if r.get('task_passed'): cell[0]+=1
print('jsonl lines:', nlines, 'unique keys:', len(keys), 'providers:', dict(prov), 'status:', dict(status))
bad=[(tid,c,acc[tid][c][1]) for tid in task_ids for c in CONDITIONS if acc[tid][c][1]!=6]
print('cells with runs != 6:', len(bad), bad[:5])
frac={tid:{c:(acc[tid][c][0]/acc[tid][c][1] if acc[tid][c][1] else None) for c in CONDITIONS} for tid in task_ids}
# --- verify against live3_run.json per_task ---
run=json.load(open(ROOT+'artifacts/W12/results/live3_run.json'))
ref=run['per_task']
print('live3_run.json per_task rows:', len(ref))
mism=0; maxd=0.0
refmap=ref
for tid in task_ids:
    for c in CONDITIONS:
        a=frac[tid][c]; b=refmap[tid][c]['pass_fraction']
        if a is None or b is None:
            if a!=b: mism+=1
        else:
            d=abs(a-b); maxd=max(maxd,d)
            if d>1e-12: mism+=1
print('per-task pass_fraction mismatches vs live3_run.json:', mism, 'max abs diff:', maxd)
# also verify totals per condition
for c in CONDITIONS:
    p=sum(acc[t][c][0] for t in task_ids); n=sum(acc[t][c][1] for t in task_ids)
    print(f'{c}: passes {p}/{n} = {p/n:.4f}  (live3_run.json by_condition: {run["by_condition"][c]["passed"]}/{run["by_condition"][c]["runs"]})')

# --- replicate task-unit bootstrap exactly as make_live3_results.py (seed 20261129) ---
def task_unit_bootstrap(task_subset, seed=20261129, nres=10000):
    rng=random.Random(seed); out={}; pvals=[]
    for opt,base in PRIMARY:
        diffs=[frac[t][opt]-frac[t][base] for t in task_subset]
        n=len(task_subset); obs=sum(diffs)/n
        boots=[]
        for _ in range(nres):
            drawn=rng.choices(range(n), k=n)
            boots.append(sum(diffs[i] for i in drawn)/n)
        s=sorted(boots)
        p=sum(1 for d in boots if d<=-0.02)/nres
        pvals.append(p)
        out[f'{opt}_vs_{base}']={'obs_pp':obs*100,'ci95_pp':[percentile(s,0.025)*100,percentile(s,0.975)*100],
            'lower1sided95_pp':percentile(s,0.05)*100,'p_vs_bound':p}
    # Holm
    order=sorted(range(len(pvals)), key=lambda i: pvals[i]); holm=[None]*len(pvals); rm=0.0; m=len(pvals)
    for rank,i in enumerate(order):
        adj=min(1.0,(m-rank)*pvals[i]); rm=max(rm,adj); holm[i]=rm
    for idx,(opt,base) in enumerate(PRIMARY):
        out[f'{opt}_vs_{base}']['p_holm']=holm[idx]
    return out

rep=task_unit_bootstrap(task_ids)
print('--- task-unit bootstrap replication (seed 20261129) vs live3_run.json ---')
for k,v in rep.items():
    refc=run['primary_comparisons'][k]
    print(f"{k}: obs {v['obs_pp']:.4f} (ref {refc['observed_mean_difference_pp']:.4f}) | "
          f"CI [{v['ci95_pp'][0]:.4f},{v['ci95_pp'][1]:.4f}] (ref {refc['bootstrap_95ci_pp']}) | "
          f"lower {v['lower1sided95_pp']:.4f} (ref {refc['bootstrap_one_sided_95_lower_bound_pp']:.4f}) | "
          f"p {v['p_vs_bound']} (ref {refc['p_value_one_sided_vs_bound']}) holm {v['p_holm']} (ref {refc['p_value_holm_adjusted']})")

# --- cluster (template) bootstrap: resample 27 template clusters ---
clusters=sorted(set(tmpl.values()))
print('clusters:', len(clusters), clusters)
cluster_tasks={cl:[t for t in task_ids if tmpl[t]==cl] for cl in clusters}
print('cluster sizes:', {cl:len(v) for cl,v in cluster_tasks.items()})
CL_SEED=20261130; NRES=10000
def cluster_bootstrap(seed=CL_SEED, nres=NRES):
    rng=random.Random(seed); out={}; pvals=[]
    # per-cluster task diff lists
    cdir={cl:{f'{o}_vs_{b}':[frac[t][o]-frac[t][b] for t in cluster_tasks[cl]] for o,b in PRIMARY} for cl in clusters}
    for opt,base in PRIMARY:
        key=f'{opt}_vs_{base}'
        obs=sum(frac[t][opt]-frac[t][base] for t in task_ids)/len(task_ids)
        boots=[]
        for _ in range(nres):
            drawn=rng.choices(clusters, k=len(clusters))
            s=0.0; n=0
            for cl in drawn:
                dl=cdir[cl][key]; s+=sum(dl); n+=len(dl)
            boots.append(s/n)
        srt=sorted(boots)
        p=sum(1 for d in boots if d<=-0.02)/nres
        pvals.append(p)
        out[key]={'obs_pp':obs*100,'ci95_pp':[percentile(srt,0.025)*100,percentile(srt,0.975)*100],
            'lower1sided95_pp':percentile(srt,0.05)*100,'p_vs_bound':p,
            'boot_mean_pp':sum(boots)/len(boots)*100,'boot_sd_pp':(sum((b-sum(boots)/len(boots))**2 for b in boots)/len(boots))**0.5*100}
    order=sorted(range(len(pvals)), key=lambda i: pvals[i]); holm=[None]*len(pvals); rm=0.0; m=len(pvals)
    for rank,i in enumerate(order):
        adj=min(1.0,(m-rank)*pvals[i]); rm=max(rm,adj); holm[i]=rm
    for idx,(opt,base) in enumerate(PRIMARY):
        out[f'{opt}_vs_{base}']['p_holm']=holm[idx]
    return out
clus=cluster_bootstrap()
print(f'--- cluster bootstrap (template cluster, seed {CL_SEED}, {NRES} resamples, Holm) ---')
for k,v in clus.items():
    print(f"{k}: obs {v['obs_pp']:.4f}pp | 95% CI [{v['ci95_pp'][0]:+.4f}, {v['ci95_pp'][1]:+.4f}] | "
          f"one-sided 95% lower {v['lower1sided95_pp']:+.4f}pp | p_vs_-2pp {v['p_vs_bound']} holm {v['p_holm']} | boot mean {v['boot_mean_pp']:.4f} sd {v['boot_sd_pp']:.4f}")

# --- per-template observed mean diffs (why clusters matter) ---
print('--- per-template observed mean diff (pp) ---')
for cl in clusters:
    ts=cluster_tasks[cl]
    row=[]
    for opt,base in PRIMARY:
        row.append(sum(frac[t][opt]-frac[t][base] for t in ts)/len(ts)*100)
    print(f'{cl:22s} n={len(ts):3d} B5-B1 {row[0]:+7.2f}  B2-B1 {row[1]:+6.2f}  B3-B1 {row[2]:+7.2f}')

# --- split-wise observed task-unit point estimates + task-unit bootstrap (supplementary) ---
for sp in ['calibration','holdout']:
    sub=[t for t in task_ids if task_by_id[t]['split']==sp]
    r=task_unit_bootstrap(sub, seed=20261129)
    print(f'--- split={sp} (n={len(sub)} tasks, task-unit bootstrap, seed 20261129) ---')
    for k,v in r.items():
        print(f"  {k}: obs {v['obs_pp']:+.4f}pp lower {v['lower1sided95_pp']:+.4f}pp p {v['p_vs_bound']} holm {v['p_holm']}")
# by_split_condition cross-check from live3_run.json
print('by_split_condition (live3_run.json):')
for k,v in run['by_split_condition'].items():
    print(' ', k, v['passed'], '/', v['runs'], f"= {v['pass_rate']:.4f}")

json.dump({'task_unit_replication':rep,'cluster_bootstrap':clus,'seed_cluster':CL_SEED,'nres_cluster':NRES,
  'per_template':{cl:{f'{o}_vs_{b}':sum(frac[t][o]-frac[t][b] for t in cluster_tasks[cl])/len(cluster_tasks[cl])*100 for o,b in PRIMARY} | {'n':len(cluster_tasks[cl])} for cl in clusters}},
  open('/tmp/r3/cluster_bootstrap.json','w'), ensure_ascii=False, indent=1)
print('saved /tmp/r3/cluster_bootstrap.json')
