"""Checks for stop handling, free continuation and the forced-path certificate."""
from copy import deepcopy
from importlib.util import find_spec
from types import SimpleNamespace
import unittest

from veritas.prefill import decode_cached
from veritas.prefill_audit import project
from veritas.replay_audit import audit_pair, tally


def toy():
    def output(ids, split, edits=None):
        text = ''.join({1:'A', 2:'B', 3:'\n'}[i] for i in ids)
        row = dict(token_ids=ids, decoded=text, predicted=len(ids),
                   newline=True, budget=False, eos=False, exact=False,
                   cache_lengths=list(range(246-int(split), 246+len(ids))))
        if edits:
            row['overrides'] = edits
        return row
    row = dict(sha='toy', size=246, expected='A'*12, full=output([1, 1, 3], False),
               split=output([2, 3], True), full_once=output([2, 1, 3], False, [[1, 1]]),
               full_path=output([2, 3], False, [[1, 1], [2, 1]]),
               split_once=output([1, 1, 3], True, [[1, 2]]),
               split_path=output([1, 1, 3], True, [[1, 2]]))
    previous = dict(sha='toy', step=1, common_prefix=0, full=project(row['full']),
                    split=project(row['split']))
    return row, previous


class Audit(unittest.TestCase):
    def test_both_directions(self):
        details = audit_pair('qwen', *toy())
        self.assertEqual(tally(details)['interventions'], {'1': 1, '2': 1})
        self.assertEqual(tally(details)['both_wrong']['matched'], 1)

    def test_reject_edits(self):
        row, previous = toy()
        for change in [lambda r: r.pop('split_once'),
                       lambda r: r['full_once']['overrides'].append([2, 1]),
                       lambda r: r['full_path']['overrides'].pop(),
                       lambda r: r['full_path']['overrides'][1].__setitem__(1, 2),
                       lambda r: r['split_path']['overrides'].append([2, 1]),
                       lambda r: r['split_once'].update(exact=True),
                       lambda r: r['split_once']['cache_lengths'].pop(),
                       lambda r: r['split_once']['token_ids'].__setitem__(1, 2)]:
            bad = deepcopy(row)
            change(bad)
            with self.assertRaises(ValueError):
                audit_pair('qwen', bad, previous)


@unittest.skipUnless(find_spec('numpy'), 'simulation uses numpy')
class Decoding(unittest.TestCase):
    def simulate(self, path, once, predictions):
        import numpy as np
        calls = []
        class Model:
            def get_inputs(self):
                return [SimpleNamespace(name='past_key_values.0.'+k) for k in ('key', 'value')]

            def get_outputs(self):
                return [SimpleNamespace(name=n) for n in ('present.0.key', 'present.0.value', 'logits')]

            def run(self, _, feed):
                ids = feed['input_ids'].tolist()[0]
                calls.append(ids)
                n = feed['attention_mask'].shape[1]
                cache = np.zeros((1, 1, n, 64), dtype=np.float32)
                logits = np.eye(5)[predictions[len(calls)-1]].reshape(1, 1, 5)
                return [cache, cache, logits]
        tok = SimpleNamespace(decode=lambda ids, **kw: ''.join(' AB\nX'[i] for i in ids))
        p = SimpleNamespace(tokens=[8, 8], expected='AB')
        result = decode_cached(Model(), tok, p, 2, 1, 1, (4,), forced_path=path, once=once)
        self.assertEqual(calls, [[8, 8]]+[[i] for i in result['token_ids'][:-1]])
        return result

    def test_override_precedes_stop(self):
        for terminal in (3, 4):
            self.assertEqual(self.simulate([terminal], True, [1])['predicted'], 1)
            self.assertTrue(self.simulate([1, 2, 3], True, [terminal, 2, 3])['exact'])

    def test_regain_and_then_lose(self):
        one = self.simulate([1, 2, 3], True, [2, 1, 3])
        path = self.simulate([1, 2, 3], False, [2, 1, 3])
        self.assertEqual(one['token_ids'], [1, 1, 3])
        self.assertEqual(path['overrides'], [[1, 2], [2, 1]])
        self.assertTrue(path['exact'])

    def test_limit_and_exhaustion(self):
        result = self.simulate([1]*31+[2], True, [1]*32)
        self.assertTrue(result['budget'])
        self.assertEqual(result['overrides'], [[32, 1]])
        with self.assertRaises(ValueError):
            self.simulate([2], False, [1, 3])
