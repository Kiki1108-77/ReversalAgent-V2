import json
from .tasks import plan,ROOT
from .model import solve,ask
from .memory import clean,choose,evolve,text

def grow(ds,live):
    book=[]
    steps=[]
    for r in plan(ds)[:6]:
        e=solve(ds,r,'seed',text(book),live)
        hint,c=ask(ds,r['uid']+'-reflect',
           'Question: '+r['q']+'\nProposed answer: '+str(e['pred'])+'\nCorrect answer: '+r['gold']+
           '\nIdentify a reusable method or a pitfall for similar problems. Explain it in one short English sentence without any numbers or proper names.',live)
        rule,t=ask(ds,r['uid']+'-curate','Lesson: '+hint+
           '\nWrite one concise English instruction for a future problem solver. Start with a verb. No digits, no specific entities or examples. Output only the instruction.',live)
        e.update(reflection=clean(hint),rule=clean(rule),write_tokens=c+t,question=r['q'])
        book,e['status']=evolve(book,e)
        e['active']=[x['id'] for x in book]
        steps.append(e)
    pair=choose(book,sorted(set(e['group'] for e in steps)))
    print(ds,len(book),[e['rule'][:85] for e in pair],flush=True)
    return steps,book,pair

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    from .tasks import SETS
    import sys
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda d:grow(d,'--live' in sys.argv),SETS))
