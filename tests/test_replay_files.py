"""Regression checks on exported controls, aggregate tables and the viewer."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.replay_audit import BASE, compact, verify
from veritas.replay_view import check_view, render


class ReplayFiles(unittest.TestCase):
    def test_report(self):
        data = verify()
        for name, divergent in [('qwen', 88), ('smol', 58)]:
            study = data[name]
            self.assertEqual(study['divergent'], divergent)
            self.assertEqual(study['all']['directions'], 2*divergent)
            self.assertEqual(study['all']['matched'],
                             study['terminal']['directions']+study['continuing']['matched'])
        check_view()
        self.assertNotIn('<', render({'text': '</script>'}))

    def test_altered_results(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for key in ['summary.json', 'qwen.jsonl', 'smol.jsonl']:
                (folder/key).write_bytes((BASE/key).read_bytes())
            summary = folder/'summary.json'
            obj = json.loads(summary.read_bytes())
            obj['smol']['continuing']['matched'] += 1
            summary.write_bytes(json.dumps(obj).encode())
            with self.assertRaisesRegex(ValueError, 'summary drift'):
                verify(folder)
            summary.write_bytes((BASE/summary.name).read_bytes())
            records = folder/'qwen.jsonl'
            rows = list(map(json.loads, records.read_text('utf8').splitlines()))
            row = next(r for r in rows if 'split_once' in r)
            row['split_once']['exact'] = not row['split_once']['exact']
            records.write_bytes(compact(rows).encode())
            with self.assertRaisesRegex(ValueError, 'score'):
                verify(folder)
