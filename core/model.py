"""Calls only the designated endpoint. No dynamic code, no secrets in logs."""
import os,json,time,hashlib,urllib.request,urllib.error
from .tasks import ROOT,parse,score

def ask(ds,name,prompt,live):
    path=ROOT/'cache'/ds/(name+'.json')
    path.parent.mkdir(parents=True,exist_ok=True)
    body=json.dumps(dict(model="glm-4-flash",temperature=.2,max_tokens=240,
                         messages=[dict(role='user',content=prompt)])).encode()
    digest=hashlib.sha256(body).hexdigest()
    if path.exists():
        obj=json.loads(path.read_text())
        if digest!=obj['digest']:raise ValueError('Different experiment in cache: '+name)
        return obj['answer'],obj['tokens']
    if not live:raise RuntimeError('No cache for '+name)
    req=urllib.request.Request('https://open.bigmodel.cn/api/paas/v4/chat/completions',body,
                         {'Content-Type':'application/json','Authorization':'Bearer '+os.environ['GLM_API_KEY']})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=120) as reply:data=json.load(reply)
            break
        except TimeoutError:
            if attempt==2:raise
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt==2:raise
            time.sleep(5*2**attempt)
    obj=dict(answer=data['choices'][0]['message']['content'] or '',tokens=data['usage']['total_tokens'],digest=digest)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)
    return obj['answer'],obj['tokens']

def solve(ds,r,arm,tips,live):
    task={'hot':'Use the supplied passages. Give the shortest answer span, or yes/no, without explanation.',
          'aime':'Solve the contest problem. Give the final integer between 0 and 999.'}.get(ds,
          'Give one arithmetic expression or number that computes the requested value. Use only numbers, parentheses, + - * /. No units.')
    prompt='Optional previous lessons:\n'+tips+'\n'+'\n'.join(r['docs'])+'\nQuestion: '+r['q']+'\n'+task+' One line only: ANSWER: <answer>'
    tokens=0
    for i in range(2):
        raw,cost=ask(ds,r['uid']+'-'+arm+str(i),prompt,live)
        tokens+=cost
        pred=parse(raw,ds)
        if pred is not None:break
        prompt+='\nFormat error. Submit the final answer only. No explanation.'
    return dict(uid=r['uid'],group=r['group'],stage=r['stage'],arm=arm,pred=pred,score=score(ds,r['gold'],pred),tokens=tokens,retry=i)

