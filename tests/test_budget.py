"""Boundary cases for the independent output caps. No ONNX import for offline CI."""
from copy import deepcopy
import unittest

from veritas.budget import outcome, schedule, reference, validate
from veritas.budget_audit import BASE, read, summarize, verify
from veritas.probes import Prompt, digest


class Decoder:
    def decode(self, ids, skip_special_tokens=False):
        return ''.join({1:' ',2:'AB',3:'\n',4:'\n\n',5:'X'}[i] for i in ids)


class TestBudget(unittest.TestCase):
    def test_simultaneous_stops(self):
        early=outcome(Decoder(),[1,2,3],10,'AB')
        self.assertTrue(early['newline'] and early['exact'] and not early['budget'])
        tie=outcome(Decoder(),[1,2,4],3,'AB')
        self.assertTrue(tie['budget'] and tie['newline'] and tie['exact'])
        end=outcome(Decoder(),[1,2,151645],3,'AB')
        self.assertTrue(end['eos'] and end['budget'] and end['exact'] and not end['newline'])
        self.assertFalse(outcome(Decoder(),[2,5],2,'AB')['exact'])

    def test_checkpoint(self):
        probe=Prompt([9],'AB',0,1,digest([9]))
        meta=dict(limit=3,sha=probe.digest)
        for ids in ([1,2,3],[2,3,5],[1,2]):
            row=dict(**meta, token_ids=ids, **outcome(Decoder(),ids,3,'AB'))
            if ids==[1,2,3]:
                validate(row,meta,Decoder(),probe)
                row['exact']=False
            with self.assertRaises(ValueError):
                validate(row,meta,Decoder(),probe)

    def test_pairing(self):
        items=list(schedule())
        self.assertEqual(len(items),240)
        self.assertEqual({d['sha'] for d in items[::2]},set(reference()))
        for i in range(120):
            a,b=items[2*i:2*i+2]
            self.assertEqual(a['sha'],b['sha'])
            self.assertEqual((a['limit'],b['limit']), (10,32) if i%2==0 else (32,10))

    def test_export(self):
        t=verify()['total']
        self.assertEqual(t['pairs'],120)
        self.assertEqual(t['both']+t['short_only']+t['long_only']+t['neither'],120)
        self.assertEqual(t['short_exact'], t['short_correct_early']+
                         t['short_correct_at_newline']+t['short_correct_at_no_newline'])
        for arm in ('short','long'):
            self.assertEqual(sum(t[arm+'_'+suffix+'_cross'] for suffix in
                                 ('both','new_only','old_only','neither')),120)

    def test_tampering(self):
        rows=read(BASE/'pairs.json')
        for k,v in [('decoded','excluded'),('predicted',12),('eos',1)]:
            data=deepcopy(rows)
            data[0]['short'][k]=v
            with self.assertRaises(ValueError):
                summarize(data)
        for bad in (rows[1:],rows+[rows[0]],[dict(rows[0],common_prefix=50)]+rows[1:]):
            with self.assertRaises(ValueError):
                summarize(bad)
