"""Offline checks of prefill schedule, cache trace and paired projections."""
from copy import deepcopy
import unittest
from importlib.util import find_spec
from types import SimpleNamespace

from veritas.budget import outcome, read, reference
from veritas.prefill import schedule, check_case, decode
from veritas.prefill_audit import BASE, compare, design_ok, prefix, summarize, verify
from veritas.probes import Prompt, digest


class Decoder:
    def decode(self, ids, skip_special_tokens=False):
        return ''.join({1:'A', 2:'B', 3:'\n'}[i] for i in ids)


class TestPrefill(unittest.TestCase):
    def test_schedule(self):
        cases = list(schedule())
        self.assertEqual(len(cases), 240)
        self.assertEqual({c['sha'] for c in cases[::2]}, set(reference()))
        for i in range(120):
            a,b = cases[2*i:2*i+2]
            self.assertEqual(a['sha'], b['sha'])
            self.assertEqual((a['limit'], b['limit']), (32,32))
            self.assertEqual((a['first'], b['first']), (245,246) if i%2 else (246,245))

    def test_cache(self):
        probe = Prompt([9]*246, 'AB', 0, 1, digest([9]*246))
        ids = [1,2,3]
        for size in (245,246):
            meta = dict(first=size, limit=32, sha=probe.digest)
            trace = list(range(size,249))
            row = dict(**meta, cache_lengths=trace, token_ids=ids,
                       **outcome(Decoder(),ids,32,'AB'))
            check_case(row, meta, Decoder(), probe)
            for bad in (trace[1:],trace+[249],trace[::-1]):
                with self.assertRaises(ValueError):
                    check_case(dict(row, cache_lengths=bad), meta, Decoder(), probe)

    def test_prefix(self):
        self.assertEqual(prefix([3,1],[4]),0)
        self.assertEqual(prefix([1,2],[1,3]),1)
        self.assertEqual(prefix([1,2],[1,2]),2)
        a = dict(predicted=2, exact=True)
        self.assertTrue(compare(a,a,2))
        self.assertFalse(compare(a,a,0))
        for b,n in [(dict(a,exact=False),2),(dict(a,predicted=3),2),(a,True),(a,3)]:
            with self.assertRaises(ValueError):
                compare(a,b,n)

    def test_export(self):
        self.assertEqual(verify()['total']['pairs'],120)
        spec = read(BASE/'protocol.json')
        with self.assertRaises(ValueError):
            design_ok(dict(spec,ort='0.0.1'))
        rows = read(BASE/'pairs.json')
        for change in (
            lambda a: a.pop(),
            lambda a: a.append(a[0]),
            lambda a: a[0].update(decoded='unexpected'),
            lambda a: a[0].update(control_prefix=-1),
            lambda a: a[0]['split'].update(exact=1),
            lambda a: a[0]['full'].update(eos=True,newline=True),
            lambda a: a[0]['split'].update(predicted=33),
            lambda a: a[0].update(split=dict(a[0]['full'],exact=not a[0]['full']['exact']),
                                  common_prefix=a[0]['full']['predicted']),
        ):
            bad = deepcopy(rows)
            change(bad)
            with self.assertRaises(ValueError):
                summarize(bad)


@unittest.skipUnless(find_spec('numpy'), 'forward-loop simulation needs numpy')
class TestDecode(unittest.TestCase):
    def test_first_chunk_is_never_emitted(self):
        import numpy as np
        keys = [f'{i}.{k}' for i in range(24) for k in ('key','value')]

        class Model:
            def __init__(self):
                self.seen = []

            def get_inputs(self):
                return [SimpleNamespace(name='past_key_values.'+k) for k in keys]

            def get_outputs(self):
                return [SimpleNamespace(name='present.'+k) for k in reversed(keys)] + [
                    SimpleNamespace(name='logits')]

            def run(self, outputs, feed):
                past = len(self.seen)
                chunk = feed['input_ids'][0].tolist()
                self.seen.extend(chunk)
                end = len(self.seen)
                assert feed['position_ids'].tolist() == [list(range(past,end))]
                assert feed['attention_mask'].tolist() == [[1]*end]
                if past:
                    for i,k in enumerate(keys):
                        assert feed['past_key_values.'+k][0,0,0,0] == i
                # A decoy newline at 245 catches premature stopping.
                token = {245:3,246:1,247:2,248:3}[end]
                logits = np.eye(4,dtype='float32')[token].reshape(1,1,4)
                return [np.full((1,2,end,64),i,dtype='float32')
                        for i in reversed(range(len(keys)))] + [logits]

        prompt = SimpleNamespace(tokens=list(range(246)), expected='AB')
        for size in (245,246):
            model = Model()
            row = decode(model,Decoder(),prompt,size)
            self.assertEqual(model.seen,prompt.tokens+[1,2])
            self.assertEqual(row['token_ids'],[1,2,3])
            self.assertTrue(row['exact'] and row['newline'])
            self.assertEqual(row['cache_lengths'],list(range(size,249)))
