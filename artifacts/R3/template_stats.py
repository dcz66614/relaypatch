import json, sys, collections
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/relaypatch')
sys.path.insert(0, '/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/artifacts/W12')
from generate_live2_tasks import _effective_template  # same definition as generator/validator
ROOT='/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/'
tasks=json.load(open(ROOT+'artifacts/W12/live2_tasks.json'))
print('total tasks:', len(tasks))
print('list sha check: first 28 ids:', [t['task_id'] for t in tasks[:28]])
print('first 28 all lack template field:', all('template' not in t for t in tasks[:28]))
print('tasks 29+ all have template field:', all('template' in t for t in tasks[28:]))

def eff(t): return _effective_template(t)
# sanity: new tasks' template field == effective template
assert all(eff(t)==t['template'] for t in tasks if 'template' in t)
# frozen: effective template distinct count
frozen=tasks[:28]; new=tasks[28:]
print('frozen n=%d new n=%d'%(len(frozen),len(new)))
print('distinct eff templates overall:', len(set(map(eff,tasks))))
print('distinct eff templates frozen:', len(set(map(eff,frozen))))
print('distinct eff templates new:', len(set(map(eff,new))))
print('templates in new but NOT in frozen:', sorted(set(map(eff,new))-set(map(eff,frozen))))
print('templates in frozen but NOT in new:', sorted(set(map(eff,frozen))-set(map(eff,new))))

def table(subset, label):
    by=collections.defaultdict(lambda: collections.Counter())
    for t in subset:
        by[eff(t)][t['split']]+=1
    print(f'--- {label} ---')
    cross=only_cal=only_hold=0
    for tm in sorted(by):
        c=by[tm]['calibration']; h=by[tm]['holdout']
        status='CROSS' if c and h else ('CAL-ONLY' if c else 'HOLD-ONLY')
        if c and h: cross+=1
        elif c: only_cal+=1
        else: only_hold+=1
        print(f'{tm:22s} total={c+h:5d} calibration={c:5d} holdout={h:5d} {status}')
    print(f'{label}: templates={len(by)} cross={cross} cal-only={only_cal} hold-only={only_hold}')
    return by

all_by=table(tasks,'ALL 6805')
new_by=table(new,'NEW 6777 (has template field)')
fr_by=table(frozen,'FROZEN 28 (no template field)')
# cluster breakdown
for cl in ['protocol','structured']:
    sub=[t for t in tasks if t['cluster']==cl]
    print(cl,'templates:',sorted(set(map(eff,sub))),'n=',len(sub))
    subn=[t for t in new if t['cluster']==cl]
    print('  new',cl,'templates:',sorted(set(map(eff,subn))),'n=',len(subn))
# splits totals
print('splits overall:', collections.Counter(t['split'] for t in tasks))
print('splits new:', collections.Counter(t['split'] for t in new))
print('splits frozen:', collections.Counter(t['split'] for t in frozen))
# per-template new-task split shares (min holdout share)
print('--- new-task holdout share per template (min/max) ---')
shares=[]
for tm in sorted(new_by):
    c=new_by[tm]['calibration']; h=new_by[tm]['holdout']
    shares.append((h/(c+h), tm, c, h))
shares.sort()
for s,tm,c,h in shares[:5]: print(f'{tm}: holdout share {s:.3f} cal={c} hold={h}')
for s,tm,c,h in shares[-3:]: print(f'{tm}: holdout share {s:.3f} cal={c} hold={h}')
# frozen per-template split detail
print('--- frozen 28 per-template ---')
for tm in sorted(fr_by):
    print(tm, dict(fr_by[tm]), [t['task_id'] for t in frozen if eff(t)==tm])
# save machine-readable summary
out={'all':{tm:dict(v) for tm,v in all_by.items()},
     'new':{tm:dict(v) for tm,v in new_by.items()},
     'frozen':{tm:dict(v) for tm,v in fr_by.items()}}
json.dump(out, open('/tmp/r3/template_table.json','w'), ensure_ascii=False, indent=1, sort_keys=True)
print('saved /tmp/r3/template_table.json')
