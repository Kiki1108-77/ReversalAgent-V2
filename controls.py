"""Two constructed controls. Both use deterministic operations, not model calls."""
from itertools import product
import json,re
from core.diagnostic import generate
from core.policy import fit,ARMS
from core.tasks import ROOT
from statistics import mean

def control(duplicate):
    splits={'learn':{},'test':{}}
    for r in generate():
        n,target=map(int,re.findall(r'\d+',r['problem_en'])[1:])
        space=[t for t in product(range(1,n+1),repeat=3) if sum(t)==target]
        scores={}
        for arm in ARMS:
            cases=space
            if duplicate:
                if 'A' in arm:cases=[t for t in cases if t[0]<=t[1]<=t[2]]
                if 'B' in arm:cases=set(tuple(sorted(t)) for t in cases)
            else:
                if 'A' in arm:cases=[t for t in cases if t[0]<=t[1]]
                if 'B' in arm:cases=[t for t in cases if t[1]<=t[2]]
            scores[arm]=int(len(cases)==r['answer'])
        splits[r['stage']].setdefault(r['group'],[]).append(scores)
    report=fit([dict(stage='learn',uid=g+str(i),group=g,arm=a,score=s)
                for g,rows in splits['learn'].items() for i,row in enumerate(rows)
                for a,s in row.items()])
    report['test']={k:mean(row[act[g]] for g,rows in splits['test'].items() for row in rows)
                    for k,act in report['policies'].items()}
    return report

if __name__=='__main__':
    reports={'redundant':control(True),'complementary':control(False)}
    for k,v in reports.items(): print(k,v['interaction'],v['switch'],v['test'])
    (ROOT/'results'/'controls.json').write_text(json.dumps(reports,indent=2))
