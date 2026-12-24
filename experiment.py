"""Run all four benchmarks. Fresh results are isolated from the archive."""
import argparse,json,random
from concurrent.futures import ThreadPoolExecutor
from core.tasks import ROOT,SETS,plan
from core.model import solve,ask
from core.seed import grow
from core.memory import prompts
from core.policy import ARMS,BASE,fit

def run(ds,live):
    rows=plan(ds)
    seeds,book,pair=grow(ds,live)
    compressed=[]
    for candidate in pair:
        group=candidate['group']
        examples=[s['reflection'] for s in seeds if s['group']==group]
        prompt=("Combine these observations into ONE generally applicable procedural rule for "
                +group+" questions. Abstract away all specific objects, people, places, dates and digits. "
                "State when the rule applies and what precise action to perform. Only output a short English instruction.\n"
                +"\n".join(examples))
        advice,cost=ask(ds,'synthesis-'+group,prompt,live)
        from core.memory import clean,words
        import re
        text=clean(advice)
        valid=len(words(text))>=4 and not re.search(r'\d',text)
        compressed.append(dict(group=group,origin=candidate['id'],rule=text if valid else candidate['rule'],
                               synthesized=valid,tokens=cost))
    pair=compressed
    history=[]
    dest=ROOT/'cache'/ds
    for stage,arms in [('learn',ARMS),('test',BASE)]:
        jobs=[]
        for r in rows:
            if r['stage']==stage:
                options=prompts(seeds,book,pair,r['q'])
                for a in arms:jobs.append((r,a,options[a]))
        random.Random(138).shuffle(jobs)
        with ThreadPoolExecutor(3) as pool:
            for start in range(0,len(jobs),16):
                history.extend(pool.map(lambda j:solve(ds,*j,live),jobs[start:start+16]))
                print(ds,stage,len(history),flush=True)
        if stage=='learn':
            frozen=fit(history)
            (dest/'frozen.json').write_text(json.dumps(frozen,indent=2))
    for s in seeds:del s['question']
    output=dict(dataset=ds,seeds=seeds,book=book,pair=pair,policy=frozen,records=history,
                order=[x['uid'] for x in rows if x['stage']=='learn'])
    (dest/'results.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--live',action='store_true')
    p.add_argument('--dataset',choices=SETS)
    args=p.parse_args()
    for name in ([args.dataset] if args.dataset else SETS):run(name,args.live)
