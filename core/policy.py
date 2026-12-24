"""Task-paired signals. No held-out outcomes are read in this module."""
import random
from statistics import mean
ARMS=('none','A','B','AB')
BASE=ARMS+('Naive','Recent','Retrieve','ACE')
POLICIES=('global','context','interaction','switch','dual','V2')

def interval(values,reps=2000):
    rng=random.Random(1268)
    n=len(values)
    if min(values)==max(values):return [values[0],values[0]]
    means=sorted(sum(rng.choices(values,k=n))/n for _ in range(reps))
    return [means[int(.025*reps)-1],means[int(.975*reps)-1]]

def direction(ci):
    return int(ci[0]>0)-int(ci[1]<0)

def values(rows):
    return {a:mean(x[a] for x in rows) for a in ARMS}

def best(rows):
    scores=values(rows)
    return max(ARMS,key=scores.get)

def fit(records):
    grouped={}
    for e in records:
        if e['stage']=='learn':
            grouped.setdefault(e['group'],{}).setdefault(e['uid'],{})[e['arm']]=e['score']
    groups={g:list(rows.values()) for g,rows in sorted(grouped.items())}
    if len(groups)!=2:raise ValueError('Two groups required')
    allrows=sum(groups.values(),[])
    common=best(allrows)
    local={g:best(v) for g,v in groups.items()}
    x,y=local.values()
    info={}
    for g,rows in groups.items():
        delta=[r['AB']-r['A']-r['B']+r['none'] for r in rows]
        margin=[r[x]-r[y] for r in rows]
        info[g]=dict(n=len(rows),means=values(rows),effect=mean(delta),ci=interval(delta),
                     advantage=mean(margin),margin_ci=interval(margin))
    def reversed_sign(key):
        return min(map(len,groups.values()))>=12 and {direction(i[key]) for i in info.values()}=={-1,1}
    rev,swap=reversed_sign('ci'),reversed_sign('margin_ci')
    default={g:common for g in groups}
    p=dict(context=local)
    p['global']=default
    p['interaction']=local if rev else default
    p['switch']=local if swap else default
    p['dual']=local if rev or swap else default
    # Stop using a candidate when local empirical benefit is nonpositive.
    p['V2']={}
    for g,arm in p['dual'].items():
        gain=info[g]['means'][arm]-info[g]['means']['none']
        p['V2'][g]=arm if gain>1e-10 else 'none'
    return dict(groups=info,interaction=rev,switch=swap,policies=p)
