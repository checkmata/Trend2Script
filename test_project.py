import unittest
from copy import deepcopy
from unittest.mock import patch
from pipeline import run, store_brief, samples
from brief import example, validate, markdown
from score import handler


class Local:
    """Test double only. Neither dashboard nor CLI selects this backend."""
    def __init__(self):
        self.db={}
        self.objects={}
        self.queues={'jobs':[], 'alerts':[]}
        self.sent=0

    def source(self):
        return 'MOCK'

    def save(self,k,v):
        self.objects[k]=deepcopy(v)

    def load(self,k):
        return deepcopy(self.objects[k])

    def put(self,k,v,once=False):
        if once and k in self.db:
            return False
        self.db[k]=deepcopy(v)
        return True

    def get(self,k):
        return deepcopy(self.db.get(k))

    def score(self,row,prev):
        return handler({'item':row,'previous':prev})

    def emit(self,data):
        self.queues['jobs'].append(data)

    def publish(self,data):
        self.sent+=1
        self.queues['alerts'].append(data)

    def consume(self,q,fn):
        return fn(self.queues[q].pop(0))


class Test(unittest.TestCase):
    key='demo-MA-tea'

    def setUp(self):
        self.c=Local()
        self.assertEqual(run(self.c,'initial'),dict(alerts=0,briefs=0))

    def test_demo(self):
        c=self.c
        self.assertEqual(run(c,'jump'),dict(alerts=1,briefs=1))
        a=c.get('alert/'+self.key)
        self.assertEqual(a['score'],96)
        self.assertEqual([h['rank'] for h in a['history']],[35,5])
        b=c.load(c.get('brief/'+self.key+'/MOCK')['path'])
        self.assertIn('21–30s',markdown(b))
        self.assertEqual(run(c,'repeat'),dict(alerts=0,briefs=0))
        self.assertEqual(run(c,'jump'),dict(alerts=0,briefs=0))
        self.assertEqual(c.sent,1)
        with patch('pipeline.example',side_effect=AssertionError):
            self.assertFalse(store_brief(c,self.key,'MOCK'))

    def test_manual(self):
        c=self.c
        self.assertEqual(run(c,'jump','CODEX_MANUAL'),dict(alerts=1,briefs=0))
        b=example(c.get('alert/'+self.key))
        for field,value in [('id','other'),('angles',['x']*3),('hook',''),('duration',31),('hashtags',['bad'])]:
            with self.assertRaises(ValueError):
                store_brief(c,self.key,'CODEX_MANUAL',{**b,field:value})
        self.assertTrue(store_brief(c,self.key,'CODEX_MANUAL',b))
        self.assertFalse(store_brief(c,self.key,'CODEX_MANUAL',b))
        b['storyboard'][1]['start']=6
        with self.assertRaises(ValueError):
            validate(b,self.key)

    def test_bounds(self):
        old=samples('initial')[0]
        item=dict(old,views=0,likes=0,comments=0,rank=50)
        self.assertEqual(self.c.score(item,old)['score'],0)
        item.update(views=100000,likes=50000,rank=1)
        self.assertEqual(self.c.score(item,old)['score'],100)
        self.assertFalse(self.c.score(item,None)['detected'])

    def test_order(self):
        with self.assertRaises(ValueError):
            run(Local(),'jump')
        with self.assertRaises(ValueError):
            run(self.c,'live')

    def test_fixed_clock(self):
        c=Local()
        with patch('pipeline.time.time_ns',return_value=100):
            run(c,'initial')
            self.assertEqual(run(c,'jump')['briefs'],1)
            self.assertEqual(run(c,'repeat')['briefs'],0)

    def test_manual_example_file(self):
        from pathlib import Path
        import json
        run(self.c,'jump','CODEX_MANUAL')
        b=json.loads(Path('sample-import.json').read_text(encoding='utf8'))
        self.assertTrue(store_brief(self.c,self.key,'CODEX_MANUAL',b))
