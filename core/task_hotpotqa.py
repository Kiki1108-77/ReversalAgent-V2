"""HotpotQA 多跳问答任务：从给定段落中找证据并回答。
可用函数：
- get_question() -> str：返回当前问题。
- search(query: str, topk: int = 3) -> List[str]：用 BM25 在本题的 10 个段落中检索，返回最相似的 topk 个段落（含标题）。
- submit_answer(pred: str)：提交最终答案（简短文本，如 "Arthur's Magazine"）。
  提交后会按 HotpotQA 官方归一化的 token 级 F1 打分（0~1），并结束循环。
"""
import math, re, string
from collections import Counter

_agent = _question = _gold = _pred = _docs = None


def setup(agent, item):
    """由实验环境调用：绑定智能体并载入一道题。"""
    global _agent, _question, _gold, _pred, _docs
    _agent, _question, _gold, _pred = agent, item["question"], item["answer"], None
    _docs = item["context"].split("\n")   # 每行是一个段落：[标题] 正文


def get_question() -> str:
    return _question


def _tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def search(query: str, topk: int = 3):
    """BM25 检索：返回与 query 最相关的段落文本列表。"""
    q = _tokens(query)
    docs = [_tokens(d) for d in _docs]
    n = len(docs)
    avg = max(1, sum(len(d) for d in docs) / n)
    df = Counter(t for d in docs for t in set(d))
    k1, b = 1.5, 0.75
    scores = []
    for d in docs:
        tf = Counter(d)
        s = 0.0
        for t in q:
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg))
        scores.append(s)
    top = sorted(range(n), key=lambda i: -scores[i])[:topk]
    return [_docs[i] for i in top]


def _evaluate(gold, pred) -> float:
    # HotpotQA 官方 f1_score：小写、去冠词、去标点、合并空白后算词级 F1。
    def norm(s):
        s = re.sub(r"\b(a|an|the)\b", " ", str(s).lower())
        s = "".join(ch for ch in s if ch not in set(string.punctuation))
        return " ".join(s.split())
    p, g = norm(pred), norm(gold)
    if p in ("yes", "no", "noanswer") and p != g:
        return 0.0
    if g in ("yes", "no", "noanswer") and p != g:
        return 0.0
    pt, gt = p.split(), g.split()
    common = sum((Counter(pt) & Counter(gt)).values())
    if not common:
        return 0.0
    prec, rec = common / len(pt), common / len(gt)
    return 2 * prec * rec / (prec + rec)


def submit_answer(pred: str):
    global _pred
    _pred = str(pred)
    score = _evaluate(_gold, _pred)
    print(f"提交 {_pred}，标准答案 {_gold}，F1={score:.3f}")
    _agent._done = True


def result():
    return {"pred": _pred, "gold": _gold, "f1": _evaluate(_gold, _pred)}
