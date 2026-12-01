import json, math, random, sys
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/relaypatch')
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/artifacts/W12')
from generate_live2_tasks import _effective_template
ROOT='/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/'
def percentile(sv,q):
    if len(sv)==1: return sv[0]
    pos=q*(len(sv)-1); lo=int(math.floor(pos)); hi=int(math.ceil(pos))
    if lo==hi: return sv[lo]
    f=pos-lo; return sv[lo]*(1-f)+sv[hi]*f
tasks=json.load(open(ROOT+'artifacts/W12/live2_tasks.json'))
run=json.load(open(ROOT+'artifacts/W12/results/live3_run.json'))
task_ids=[t['task_id'] for t in tasks]
tmpl={t['task_id']:_effective_template(t) for t in tasks}
frac={tid:{c:run['per_task'][tid][c]['pass_fraction'] for c in
  ("B0_single_agent","B1_native_handoff","B2_native_cache","B3_rule_reference","B5_relaypatch","naive_full_history")} for tid in task_ids}
PRIMARY=(("B5_relaypatch","B1_native_handoff"),("B2_native_cache","B1_native_handoff"),("B3_rule_reference","B1_native_handoff"))
clusters=sorted(set(tmpl.values()))
ct={cl:[t for t in task_ids if tmpl[t]==cl] for cl in clusters}
for seed in [20261130, 20261131, 20261132, 1]:
    rng=random.Random(seed)
    line=[f'seed {seed}:']
    for opt,base in PRIMARY:
        cdir={cl:[frac[t][opt]-frac[t][base] for t in ct[cl]] for cl in clusters}
        boots=[]
        for _ in range(10000):
            drawn=rng.choices(clusters, k=len(clusters))
            s=0.0; n=0
            for cl in drawn:
                dl=cdir[cl]; s+=sum(dl); n+=len(dl)
            boots.append(s/n)
        srt=sorted(boots)
        line.append(f"{opt[:2]} lower {percentile(srt,0.05)*100:+.4f} CI [{percentile(srt,0.025)*100:+.2f},{percentile(srt,0.975)*100:+.2f}]")
    print(' '.join(line))
