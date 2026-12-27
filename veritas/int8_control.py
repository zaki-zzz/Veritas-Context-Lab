"""Known-answer CPU MatMulInteger probe. Replay needs only the standard library.

Run safe and extreme inputs through one fixed U8S8 graph per setting. A host
can return exact results for both settings. This controls one product and
does not identify which kernels ran in any language model.
"""
from hashlib import sha256


_SCHEMA = 'u8s8-control/1'
_M, _K, _N = 1, 64, 16
# Both inputs use the same 1 x 64 geometry. Pairwise products at the safe
# amplitude fit a signed 16-bit subtotal, even with both weights at -128.
_INPUTS = {
    'safe': (63, 61, 17, 0, 1, 32, 45, 55) * 8,
    'extreme': (255, 255, 251, 0, 255, 254, 230, 249) * 8,
}
# First eight columns expose the two saturation directions and nonsaturating
# controls. Remaining columns vary by input coordinate to check indexing.
_COLUMNS = (127, -128, 96, -97, 63, -63, 1, -1)
_WEIGHTS = tuple(_COLUMNS + tuple((k * 13 + j * 29) % 256 - 128 for j in range(8))
                 for k in range(_K))
# Concatenate safe U8, extreme U8, row-major S8 two's complement, then A/B zeros.
_DIGEST = sha256(bytes(_INPUTS['safe'] + _INPUTS['extreme'])
                 + bytes(w & 255 for row in _WEIGHTS for w in row) + b'\0\0').hexdigest()


def _reference(name):
    return [sum(a * b for a, b in zip(_INPUTS[name], col)) for col in zip(*_WEIGHTS)]


def _check(ok):
    if not ok:
        raise ValueError('Invalid U8S8 control report')


def _precision(value):
    _check(type(value) is str and value in ('default', '1'))


def _vector(values, n):
    return (type(values) is list and len(values) == n
            and all(type(v) is int and -(2**31) <= v < 2**31 for v in values))


def _errors(reference, observed):
    return sum(a != b for a, b in zip(reference, observed))


def validate(report):
    """Recompute all reference entries and counts. Reported mismatches are valid."""
    _check(type(report) is dict and set(report) == {
        'schema', 'precision', 'shape', 'sha256', 'safe', 'extreme', 'errors'})
    _precision(report['precision'])
    _check(report['schema'] == _SCHEMA and report['sha256'] == _DIGEST)
    _check(_vector(report['shape'], 3) and report['shape'] == [_M, _K, _N])
    total = 0
    for name in _INPUTS:
        case = report[name]
        _check(type(case) is dict and set(case) == {'reference', 'observed', 'errors'})
        _check(_vector(case['reference'], _N) and _vector(case['observed'], _N))
        _check(case['reference'] == _reference(name))
        errors = _errors(case['reference'], case['observed'])
        _check(type(case['errors']) is int and case['errors'] == errors)
        total += errors
    _check(type(report['errors']) is int and report['errors'] == total)
    return report


def probe(precision):
    """Measure both inputs with one CPU session. Requires NumPy, ONNX and ORT."""
    _precision(precision)
    import numpy as np
    import onnx
    import onnxruntime as ort

    h = onnx.helper
    tensor = onnx.numpy_helper.from_array
    graph = h.make_graph(
        [h.make_node('MatMulInteger', ['a', 'b', 'az', 'bz'], ['c'])],
        'u8s8_control',
        [h.make_tensor_value_info('a', onnx.TensorProto.UINT8, [_M, _K])],
        [h.make_tensor_value_info('c', onnx.TensorProto.INT32, [_M, _N])],
        initializer=[tensor(np.array(_WEIGHTS, dtype=np.int8), 'b'),
                     tensor(np.array(0, dtype=np.uint8), 'az'),
                     tensor(np.array(0, dtype=np.int8), 'bz')])
    model = h.make_model(graph, opset_imports=[h.make_opsetid('', 13)], ir_version=8)
    onnx.checker.check_model(model)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 5
    options.inter_op_num_threads = 1
    if precision == '1':
        options.add_session_config_entry('session.x64quantprecision', '1')
    session = ort.InferenceSession(model.SerializeToString(), sess_options=options,
                                   providers=['CPUExecutionProvider'])
    report = dict(schema=_SCHEMA, precision=precision, shape=[_M, _K, _N],
                  sha256=_DIGEST, errors=0)
    for name, row in _INPUTS.items():
        observed, = session.run(['c'], {'a': np.array([row], dtype=np.uint8)})
        _check(observed.shape == (_M, _N) and observed.dtype == np.int32)
        actual = observed[0].tolist()
        expected = _reference(name)
        errors = _errors(expected, actual)
        report[name] = dict(reference=expected, observed=actual, errors=errors)
        report['errors'] += errors
    return validate(report)
