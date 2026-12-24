"""One Self-Refine feedback/revision round, using the same vanilla draft."""
import argparse,json
from concurrent.futures import ThreadPoolExecutor
from core.tasks import plan,ROOT,SETS
from core.model import solve,ask

def run(ds,live):
    src=ROOT/'cache'/ds
    data=json.loads((src/'results.json').read_text(encoding='utf8'))
    original={e['uid']:e for e in data['records'] if e['stage']=='test' and e['arm']=='none'}
    def check(r):
        draft=original[r['uid']]
        answer=str(draft['pred'])
        message='Evaluate the proposed answer without a reference answer. Give a brief concrete check or correction in one sentence.\n'+'\n'.join(r['docs'])+'\nQuestion: '+r['q']+'\nProposed answer: '+answer
        feedback,cost=ask(ds,r['uid']+'-critique',message,live)
        revised=solve(ds,r,'Refine','Recheck your draft: '+answer+'\nFeedback: '+feedback[:600]+'\nKeep the draft if correct or revise it.',live)
        revised['feedback_cost']=cost
        revised['draft_tokens']=draft['tokens']
        return revised
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(check,[r for r in plan(ds) if r['stage']=='test']))
    (src/'refine.json').write_text(json.dumps(rows,indent=2))
    print(ds,len(rows),sum(r['score'] for r in rows),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--live',action='store_true')
    p.add_argument('sets',nargs='*')
    args=p.parse_args()
    for ds in args.sets or SETS:
        if ds not in SETS:raise ValueError(ds)
        run(ds,args.live)
