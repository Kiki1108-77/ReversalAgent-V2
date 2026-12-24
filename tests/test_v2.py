import unittest, json, tempfile
from unittest.mock import patch
from pathlib import Path
from core.analysis import read,derive
from core.tasks import ROOT, SETS,parse,calc,score,group,plan
from core.policy import fit,interval
from core.memory import evolve,choose,overlap
from core.model import solve
from controls import control
from sensitivity import years

class Arithmetic(unittest.TestCase):
    def test_rational(self):
        self.assertEqual(parse("ANSWER: (1,000 + 2) / 3",'gsm'),'334')
        self.assertEqual(calc('0.1 + 0.2 - 0.3'),'0')
    def test_unsafe(self):
        for x in ('open("file")','a+2','2**10','4/0','(1).__class__','1'*141):
            self.assertIsNone(parse(x,'aime'))
    def test_f1(self):
        self.assertEqual(score('hot','An orange','orange'),1)
        self.assertEqual(score('hot','yes','yes sir'),0)
        self.assertAlmostEqual(score('hot','Blue Sky','sky'),2/3)
    def test_years(self):
        self.assertEqual(years('1963-1991'),'1963 to 1991')
        self.assertEqual(years('42-7'),'42-7')
    def test_group(self):
        self.assertEqual(group('gsm','20 miles per hour'),'rate')
        self.assertEqual(group('hot','Are they both musicians?'),'comparison')
        self.assertEqual(group('aime','How many solutions?'),'count')
    def test_retry(self):
        r=dict(uid='T',stage='test',q='question',docs=[],group='rate',gold='87364')
        with patch('core.model.ask',side_effect=[('bad',12),('87364',9)]) as ask:
            got=solve('gsm',r,'none','',False)
            self.assertEqual(got['retry'],1)
            self.assertEqual(got['tokens'],21)
            self.assertEqual(got['score'],1)
            for call in ask.call_args_list:
                self.assertNotIn('87364',call.args[2])
    def test_invalid(self):
        r=dict(uid='T',stage='test',q='q',docs=[],group='rate',gold='5')
        with patch('core.model.ask',return_value=('unparseable',8)) as ask:
            self.assertEqual(solve('gsm',r,'A','',False)['score'],0)
            self.assertEqual(ask.call_count,2)

class Memory(unittest.TestCase):
    def row(self,rule,uid='a'):
        return dict(rule=rule,uid=uid,group='one',score=1)
    def test_filter(self):
        self.assertEqual(evolve([],self.row('Use the answer 12'))[1],'filtered')
    def test_duplicate(self):
        b,_=evolve([],self.row('Check the correct order of operations'))
        newer,status=evolve(b,self.row('Check correct order of operations'))
        self.assertEqual(status,'duplicate')
        self.assertEqual(newer[0]['seen'],1)
        self.assertEqual(b[0]['seen'],0)
    def test_limit(self):
        b=[]
        for i in range(10):
            b,_=evolve(b,self.row('Only test '+(chr(97+i)*5),str(i)))
        self.assertEqual(len(b),4)
    def test_selection(self):
        with self.assertRaises(ValueError):choose([],['one','two'])
    def test_overlap(self):
        self.assertEqual(overlap('',''),0)

class Policy(unittest.TestCase):
    def test_duplicated(self):
        x=control(True)
        self.assertTrue(x['interaction'] and x['switch'])
    def test_complements(self):
        x=control(False)
        self.assertFalse(x['interaction'])
        self.assertEqual(x['test']['V2'],1)
        self.assertEqual(x['test']['interaction'],.5)
    def test_constant(self):
        self.assertEqual(interval([0]*12),[0,0])
    def test_testlabels_unused(self):
        r=read('gsm')['records']
        before=fit(r)
        for row in r:
            if row['stage']=='test':row['score']=1-row['score']
        self.assertEqual(fit(r),before)
    def test_minimum(self):
        r=[x for x in read('gsm')['records'] if x['stage']=='learn']
        ids=set(sorted(set(x['uid'] for x in r))[:-1])
        z=fit([x for x in r if x['uid'] in ids])
        self.assertFalse(z['switch'] or z['interaction'])
    def test_scores(self):
        for ds in SETS:
            s=derive(read(ds))
            self.assertEqual(len(s['metrics']),15)
            self.assertEqual(len(s['tests']),20)
            self.assertEqual(len(s['curve']),6)
    def test_tampering(self):
        r=read('gsm')
        r['records'][0]['score']=2
        with self.assertRaises(AssertionError):derive(r)
    def test_no_pilot_overlap(self):
        excluded=set(json.loads((ROOT/'protocol/exclude.json').read_text()))
        for ds in SETS:
            self.assertFalse(set(read(ds)['outcomes']) & excluded)
    def test_cost(self):
        for ds in SETS:
            x=derive(read(ds))
            self.assertEqual(x['metrics']['none']['setup'],0)
            self.assertGreater(x['metrics']['V2']['setup'],x['metrics']['ACE']['setup'])
