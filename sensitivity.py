"""Secondary audit. Never changes the primary token-F1 scores or policy."""
import re
from core.analysis import *
from core.tasks import hot

def years(s):
    return re.sub(r'\b([12]\d{3})\s*[-–—]\s*([12]\d{3})\b',r'\1 to \2',s or '')

def audit():
    run=read('hot')
    report=derive(run)
    trials={(x['uid'],x['arm']):x for x in run['records']+run['refine'] if x['stage']=='test'}
    result={}
    for k,m in report['metrics'].items():
        delta={}
        total=0
        for uid,a in zip(report['tests'],m['selected']):
            x=trials[uid,a]
            val=hot._evaluate(years(run['outcomes'][uid]),years(x['pred']))
            total+=val
            if val!=x['score']:delta[uid]=val-x['score']
        result[k]={'before':m['mean'],'after':total/20,'delta_by_id':delta}
    return result

if __name__=='__main__':
    for k,d in audit().items():
        print(k,round(d['before'],4),round(d['after'],4),d['delta_by_id'])
