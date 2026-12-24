"""Render an offline, self-contained viewer from archived scores."""
from core.analysis import ROOT,SETS,read,derive
import json

def build():
    data={ds:dict(run=read(ds),stats=derive(read(ds))) for ds in SETS if (ROOT/'results'/(ds+'.json')).exists()}
    data['controls']=json.loads((ROOT/'results'/'controls.json').read_text())
    template=(ROOT/'dashboard'/'template.html').read_text(encoding='utf8')
    payload=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    output=template.replace('__PAYLOAD__',payload)
    path=ROOT/'dashboard'/'index.html'
    path.write_text(output,encoding='utf8')
    print(path.name,len(data)-1,'benchmarks')

if __name__=='__main__':build()
