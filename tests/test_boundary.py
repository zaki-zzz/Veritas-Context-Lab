import unittest
from veritas.client import decode_rate
from veritas.records import classify

class Boundary(unittest.TestCase):
    def test_one_token_has_no_inter_token_interval(self):
        self.assertIsNone(decode_rate(dict(predicted_n=1,predicted_ms=.001)))
        self.assertIsNone(decode_rate(dict(predicted_n=0,predicted_ms=5)))
        self.assertEqual(decode_rate(dict(predicted_n=10,predicted_ms=100)),100)
    def test_output_exhaustion_can_coexist_with_full_count(self):
        row=dict(error=None,truncated=True,evaluated_tokens=4095,length=4095,
                 output_limited=True,exact=False)
        self.assertEqual(classify(row),'truncated')
        row['truncated']=False
        self.assertEqual(classify(row),'output_limit')
