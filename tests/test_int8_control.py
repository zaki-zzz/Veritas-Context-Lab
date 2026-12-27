"""Known-answer checks need no graph runtime or third-party packages."""
import json
import unittest

from veritas import int8_control as control


SAFE = [278384, -280576, 210432, -212624, 138096, -138096, 2192, -2192,
        -16880, -3232, -10064, -19968, 12880, 672, 3824, 7488]
EXTREME = [1776984, -1790976, 1343232, -1357224, 881496, -881496, 13992, -13992,
           -144016, -54664, -38784, -74104, 72080, 29592, 54176, 75176]


def sample(precision='default'):
    return dict(schema='u8s8-control/1', precision=precision, shape=[1, 64, 16],
                sha256='b0ba771fad495d0c09cb15eefab7b97933179b5e95b6ef16b0401f65f68f048d',
                safe=dict(reference=SAFE[:], observed=SAFE[:], errors=0),
                extreme=dict(reference=EXTREME[:], observed=EXTREME[:], errors=0),
                errors=0)


def clipped_pairs(name):
    # Hypothetical signed 16-bit saturation after each two products. This
    # models an arithmetic failure, not an assertion about any tested CPU.
    a = control._INPUTS[name]
    values = []
    for col in zip(*control._WEIGHTS):
        partials = (a[i]*col[i] + a[i+1]*col[i+1] for i in range(0, 64, 2))
        values.append(sum(max(-32768, min(32767, x)) for x in partials))
    return values


class IntegerControl(unittest.TestCase):
    def test_known_answers_and_json_round_trip(self):
        for precision in ('default', '1'):
            report = json.loads(json.dumps(sample(precision)))
            self.assertEqual(control.validate(report), sample(precision))

    def test_saturation_is_detectable_and_preserved(self):
        self.assertEqual(clipped_pairs('safe'), SAFE)
        observed = clipped_pairs('extreme')
        self.assertLess(observed[0], EXTREME[0])
        self.assertGreater(observed[1], EXTREME[1])
        self.assertEqual(observed[4:8], EXTREME[4:8])
        report = sample()
        report['extreme']['observed'] = observed
        errors = sum(x != y for x,y in zip(observed, EXTREME))
        self.assertEqual(errors, 12)
        report['extreme']['errors'] = report['errors'] = errors
        self.assertEqual(control.validate(report)['errors'], errors)
        report['errors'] = 0
        with self.assertRaises(ValueError):
            control.validate(report)

    def test_actual_errors_allowed_even_for_safe_case(self):
        report = sample('1')
        report['safe']['observed'][0] -= 5
        with self.assertRaises(ValueError):
            control.validate(report)
        report['safe']['errors'] = report['errors'] = 1
        self.assertEqual(control.validate(report)['safe']['observed'][0], SAFE[0]-5)
        report['safe']['reference'][0] -= 5
        report['safe']['errors'] = report['errors'] = 0
        with self.assertRaises(ValueError):
            control.validate(report)

    def test_reject_precision_before_optional_imports(self):
        for precision in (None, 1, True, {}, '0', 'DEFAULT', '1 '):
            with self.subTest(precision=precision), self.assertRaises(ValueError):
                control.probe(precision)
            with self.assertRaises(ValueError):
                control.validate(sample(precision))

    def test_malformed_fields(self):
        for bad in (None, [], {}, dict(sample(), extra='field'),
                    dict(sample(), schema='u8s8-control/2'), dict(sample(), sha256='0'*64),
                    dict(sample(), errors=False), dict(sample(), shape=[True,64,16]),
                    dict(sample(), shape=[1,16,64]), dict(sample(), extreme=None)):
            with self.assertRaises(ValueError):
                control.validate(bad)
        for key, value in (('errors', 0.0), ('errors', -1), ('other', 2),
                           ('reference', SAFE[:-1]), ('observed', SAFE+[1]),
                           ('observed', [True]*16), ('observed', [float('nan')]*16),
                           ('observed', [2**31]*16), ('observed', [-(2**31)-1]*16),
                           ('observed', [float(x) for x in SAFE])):
            report = sample()
            report['safe'][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                control.validate(report)


if __name__ == '__main__':
    unittest.main()
