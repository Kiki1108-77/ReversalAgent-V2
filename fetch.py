"""Download and verify the exact public file prefixes used for V2."""
import hashlib
import json
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BASE=Path(__file__).resolve().parent
GSM='https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/'
HOT='https://www.modelscope.cn/datasets/OpenDataLab/HotpotQA/resolve/master/raw/'
URLS={'svamp':'https://raw.githubusercontent.com/arkilpatel/SVAMP/main/SVAMP.json',
      'aime_full.json':'https://gitee.com/jswrt/class-20261222/raw/984fdc7c28194c4d55688a10a824214060e9769c/aime_full.json',
      'gh':GSM+'test.jsonl','train':GSM+'train.jsonl','hot':HOT+'hotpot_train_v1.1.json',
      'dev':HOT+'hotpot_dev_distractor_v1.json'}

def fetch(name):
    dest=BASE/'data'/name
    expected=json.loads((BASE/'protocol'/'hashes.json').read_text())[name]
    if dest.exists():
        raw=dest.read_bytes()
    else:
        with urllib.request.urlopen(URLS[name], timeout=60) as resp:
            raw=resp.read(4000000 if name=='aime_full.json' else 3000000)
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError('Source prefix differs, check version before proceeding: '+name)
    if not dest.exists():
        dest.write_bytes(raw)
    print(name,len(raw),'bytes verified')

if __name__=='__main__':
    (BASE/'data').mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,URLS))
