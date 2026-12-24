"""Paired comparison and replay. No network, no inference."""
import json
from statistics import mean
from .tasks import ROOT,score,SETS,plan
from .memory import evolve
from .policy import fit,ARMS,BASE,POLICIES,interval

def derive(run,verify=False):
    ds=run['dataset']
    records=run['records']
    seeds=run['seeds']
    assert len(seeds)==6 and len(records)==256
    outcomes=run['outcomes']
    assert len(outcomes)==50
    if verify:
        rows=plan(ds)
        assert {r['uid']:r['gold'] for r in rows}==outcomes
        assert all(run['groups'][r['uid']]==r['group'] for r in rows)
        assert [r['uid'] for r in rows if r['stage']=='learn']==run['order']
        assert [r['uid'] for r in rows if r['stage']=='seed']==[s['uid'] for s in seeds]
    book=[]
    for seed in seeds:
        book,status=evolve(book,seed)
        assert seed['status']==status and seed['active']==[b['id'] for b in book]
    assert book==run['book']
    byid={}
    for r in records+seeds:
        uid=r['uid']
        assert r['group']==run['groups'][uid]
        assert score(ds,outcomes[uid],r['pred'])==r['score']
        assert r['retry'] in (0,1) and r['tokens']>0
        assert r['arm'] not in byid.setdefault(uid,{})
        byid[uid][r['arm']]=r
    assert len(byid)==50
    assert set(run['order'])=={r['uid'] for r in records if r['stage']=='learn'}
    for uid,items in byid.items():
        stages=set(x['stage'] for x in items.values())
        assert len(stages)==1
        assert set(items)==set(dict(learn=ARMS,test=BASE,seed=('seed',))[stages.pop()])
    decision=fit(records)
    assert decision==run['policy']
    tests=sorted({r['uid'] for r in records if r['stage']=='test'})
    assert len(tests)==20
    choices=decision['policies']
    def pick(uid,m):
        a=m if m in BASE else choices[m][run['groups'][uid]]
        return byid[uid][a]
    # At each checkpoint, score only on the next pair. Never adapt on test examples.
    curve=[]
    for k in (2,6,12,18,22,24):
        phase=fit([e for e in records if e['uid'] in run['order'][:k]])
        acts=phase['policies']['V2']
        following=run['order'][k:k+2]
        nxt=mean(byid[i][acts[run['groups'][i]]]['score'] for i in following) if following else None
        curve.append(dict(n=k,choice=acts,next=nxt,groups=phase['groups']))
    seedsolve=sum(s['tokens'] for s in seeds)
    reflection=sum(s['reflection_tokens'] for s in seeds)
    prep=seedsolve+reflection+sum(s['write_tokens']-s['reflection_tokens'] for s in seeds)
    synth=sum(e['tokens'] for e in run['pair'])
    explore=sum(r['tokens'] for r in records if r['stage']=='learn')
    stats={}
    for m in BASE+POLICIES:
        chosen=[pick(uid,m) for uid in tests]
        cost=sum(r['tokens'] for r in chosen)
        setup=0 if m=='none' else prep
        if m in ('A','B','AB')+POLICIES:setup+=synth
        if m in POLICIES:setup+=explore
        scores=[r['score'] for r in chosen]
        delta=[pick(uid,'V2')['score']-pick(uid,m)['score'] for uid in tests]
        stats[m]=dict(mean=mean(scores),selected=[r['arm'] for r in chosen],
                      cost=cost,setup=setup,full=cost+setup,
                      retry=sum(r['retry'] for r in chosen),invalid=sum(r['pred'] is None for r in chosen),
                      diff=mean(delta),ci=interval(delta,5000),
                      wtl=[sum(v>0 for v in delta),delta.count(0),sum(v<0 for v in delta)])
    extra=run.get('refine',[])
    if extra:
        assert len(extra)==len(tests) and {e['uid'] for e in extra}==set(tests)
        for e in extra:
            uid=e['uid']
            assert e['score']==score(ds,outcomes[uid],e['pred'])
            assert e['draft_tokens']==byid[uid]['none']['tokens']
        cost=sum(e['tokens']+e['draft_tokens']+e['feedback_cost'] for e in extra)
        delta=[pick(e['uid'],'V2')['score']-e['score'] for e in extra]
        stats['Refine']=dict(mean=mean(e['score'] for e in extra),selected=['Refine']*len(extra),
            cost=cost,setup=0,full=cost,retry=sum(e['retry']+pick(e['uid'],'none')['retry'] for e in extra),
            invalid=sum(e['pred'] is None for e in extra),diff=mean(delta),ci=interval(delta,5000),
            wtl=[sum(v>0 for v in delta),delta.count(0),sum(v<0 for v in delta)])
    return dict(metrics=stats,tests=tests,curve=curve,setup=prep,synthesis=synth,exploration=explore,
                calls=sum(2+e['retry'] for e in extra)+len(records)+3*len(seeds)+2+sum(e['retry'] for e in records+seeds),
                invalid=sum(e['pred'] is None for e in records+seeds+extra),
                tokens=prep+synth+sum(e['tokens'] for e in records)+sum(e['tokens']+e['feedback_cost'] for e in extra))


def archive(ds):
    folder=ROOT/'cache'/ds
    run=json.loads((folder/'results.json').read_text(encoding='utf8'))
    run['refine']=json.loads((folder/'refine.json').read_text())
    rows=plan(ds)
    run['outcomes']={r['uid']:r['gold'] for r in rows}
    run['groups']={r['uid']:r['group'] for r in rows}
    for s in run['seeds']:
        s['reflection_tokens']=json.loads((folder/(s['uid']+'-reflect.json')).read_text())['tokens']
    assert json.loads((folder/'frozen.json').read_text())==run['policy']
    return run

def read(ds):
    return json.loads((ROOT/'results'/(ds+'.json')).read_text(encoding='utf8'))
