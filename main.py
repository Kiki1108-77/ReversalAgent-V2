"""Verify, replay, and optionally export local experiment data."""
from core.analysis import *
import argparse

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--verify-labels',action='store_true')
    p.add_argument('--fresh',action='store_true',help='Replay cache instead of the fixed archive')
    p.add_argument('--publish-local',action='store_true',help='Create missing local archive files from cache. Never uploads.')
    p.add_argument('--dataset',choices=SETS)
    args=p.parse_args()
    if not __debug__:raise RuntimeError('Run without -O to enable checks')
    for ds in ([args.dataset] if args.dataset else SETS):
        run=archive(ds) if args.fresh or args.publish_local else read(ds)
        assert run['dataset']==ds
        stats=derive(run,args.verify_labels)
        if args.publish_local:
            target=ROOT/'results'/(ds+'.json')
            if target.exists():
                old=read(ds)
                if 'refine' not in old and old=={k:v for k,v in run.items() if k!='refine'}:
                    target.write_text(json.dumps(run,indent=2,ensure_ascii=False),encoding='utf8')
                else:assert old==run
            else:target.write_text(json.dumps(run,indent=2,ensure_ascii=False),encoding='utf8')
        print(ds,'| 50 tasks |',stats['calls'],'requests |',stats['tokens'],'tokens | invalid',stats['invalid'])
        print('Frozen policy:',run['policy']['policies']['V2'])
        for m,r in stats['metrics'].items():
            print(f"{m:12} {r['mean']:7.2%}   test={r['cost']:6}   total={r['full']:7}")
if __name__=='__main__':main()
