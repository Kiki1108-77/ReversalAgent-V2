"""Small evolving rule bank. Every revision is deterministic given model outputs."""
import re

def words(s):
    return set(re.findall(r'[a-z]{3,}',s.lower()))-set('the and for that with from this how what which are was his has have did were'.split())

def overlap(a,b):
    x,y=words(a),words(b)
    return len(x&y)/max(1,len(x|y))

def clean(s):
    return ' '.join(s.strip().split())[:240]

def evolve(book,step):
    """Increment feedback for exposed rules; merge near copies; retain four rules."""
    book=[dict(x) for x in book]
    for rule in book:
        rule['value']+=step['score']-.5
        rule['seen']+=1
    candidate=clean(step['rule'])
    status='accepted'
    if len(words(candidate))<3 or re.search(r'\d|https?://',candidate):
        status='filtered'
    elif any(overlap(candidate,x['rule'])>=.60 for x in book):
        status='duplicate'
    else:
        book.append(dict(id=step['uid'],rule=candidate,group=step['group'],value=0,seen=0))
    book.sort(key=lambda x:-x['value']/(x['seen']+2))
    return book[:4],status

def choose(book,groups):
    chosen=[]
    for group in groups:
        pool=[e for e in book if e not in chosen]
        if not pool:raise ValueError('Need at least two distinct accepted experiences')
        chosen.append(max(pool,key=lambda e:(e['group']==group,e['value']/(e['seen']+2))))
    return chosen

def text(book):
    return '\n'.join(e['rule'] for e in book)

def prompts(seeds,book,pair,q):
    raw=[e['reflection'] for e in seeds]
    retrieval=max(seeds,key=lambda e:overlap(q,e['question']))
    return {'none':'','A':pair[0]['rule'],'B':pair[1]['rule'],'AB':text(pair),
            'ACE':text(book),'Naive':'\n'.join(raw),'Retrieve':retrieval['reflection'],
            'Recent':raw[-1]}
