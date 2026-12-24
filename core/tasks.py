"""Source adapters and label-independent grouping. No model I/O."""
from pathlib import Path
import json, re, random, ast, operator
from fractions import Fraction
from . import task_hotpotqa as hot
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
SETS=('gsm','hot','svamp','aime')

def source(name):
    raw=(DATA/name).read_bytes().decode('utf8','ignore')
    if name in ('train','gh'):
        for line in raw.splitlines()[:500]:
            try: yield json.loads(line)
            except ValueError: break
    elif name in ('dev','hot'):
        i=1
        while True:
            i+=len(re.match(r'[\s,]*',raw[i:])[0])
            try: item,i=json.JSONDecoder().raw_decode(raw,i)
            except ValueError: break
            yield item
    elif name=='svamp': yield from json.loads(raw)
    else: yield from json.loads(raw)['items']

def group(ds,q):
    if ds=='hot':
        return 'comparison' if re.search(r'\b(both|same|either|earlier|later|older|younger|first|more|longer|higher|before|or)\b',q,re.I) else 'bridge'
    if ds=='aime':
        return 'count' if re.search(r'how many|number of|probability|random',q,re.I) else 'other'
    return 'rate' if re.search(r'\b(per|each|every|times|twice|half|percent|average|equally|equal|evenly|double|rate)\b|%',q,re.I) else 'quantity'

def plan(ds):
    excluded=set(json.loads((ROOT/'protocol'/'exclude.json').read_text()))
    result=[]
    used=set()
    names={'gsm':['train','gh'],'hot':['hot','dev'],'svamp':['svamp'],'aime':['aime_full.json']}[ds]
    for part,name in enumerate(names):
        buckets={}
        for i,x in enumerate(source(name)):
            uid=name+str(i)
            if ds=='aime':
                uid=x['id']
                q=x['problem_en']
                y=str(int(x['answer']))
            elif ds=='svamp':
                q=x['Body']+' '+x['Question']
                y=str(Fraction(str(x['Answer'])))
            else:
                q=x['question']
                y=x['answer'] if ds=='hot' else str(int(x['answer'].split('####')[-1].strip().replace(',','')))
            signature=x['Body'] if ds=='svamp' else q
            if uid in excluded or signature in used:continue
            used.add(signature)
            g=group(ds,q)
            buckets.setdefault(g,[]).append((uid,q,y,x))
        assert len(buckets)==2
        k=25 if len(names)==1 else (10 if part else 15)
        picks=[random.Random(62026).sample(buckets[g],k) for g in sorted(buckets)]
        for j,pair in enumerate(zip(*picks)):
            for uid,q,gold,x in pair:
                docs=[]
                if ds=='hot':
                    context='\n'.join('['+title+'] '+''.join(ss).replace('\n',' ') for title,ss in x['context'])
                    hot.setup(None,dict(question=q,answer='',context=context))
                    docs=hot.search(q)
                stage='test' if part or j>=15 else ('seed' if j<3 else 'learn')
                result.append(dict(uid=uid,q=q,docs=docs,gold=gold,group=group(ds,q),stage=stage))
    assert len(result)==len(set(r['uid'] for r in result))==50
    return result

def calc(expr):
    if len(expr)>140:raise ValueError
    def visit(t):
        if isinstance(t,ast.Constant) and type(t.value) in (int,float):
            return Fraction(str(t.value))
        if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):return -visit(t.operand)
        ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
        if isinstance(t,ast.BinOp) and type(t.op) in ops:
            return ops[type(t.op)](visit(t.left),visit(t.right))
        raise ValueError
    return str(visit(ast.parse(expr,mode='eval').body))

def parse(raw,ds):
    ans=re.split(r'(?im)^\s*(?:ANSWER|FINAL)\s*[:=]',raw)[-1].strip().strip(chr(96)+'* ').strip()
    if not ans or '\n' in ans:return None
    if ds=='hot':return ans if len(ans)<160 else None
    try:return calc(ans.replace(',','').rstrip('.'))
    except (ValueError,SyntaxError,ArithmeticError):return None

def score(ds,y,p):
    return hot._evaluate(y,p or '') if ds=='hot' else int(y==p)
