"""Vary the dynamic quantizer's statistics window without changing the model weights."""
import argparse
from hashlib import sha256
from pathlib import Path

from .boundary_probe import ARTIFACTS
from .budget import sha

BOUND = "probe_statistics_end"
START = "probe_statistics_start"
AXIS = "probe_statistics_axis"


def weight_fingerprint(graph):
    h = sha256()
    for t in graph.initializer:
        h.update(t.SerializeToString(deterministic=True))
    return h.hexdigest()


def rewrite(source):
    """Only accept the pinned, prequantized model. Do not overwrite its file."""
    import onnx
    from onnx import TensorProto, helper

    if sha(source) != ARTIFACTS["q"][1]:
        raise ValueError("wrong source weights")
    m = onnx.load(str(source), load_external_data=False)
    g = m.graph
    if len(m.opset_import) != 1 or m.opset_import[0].version != 14:
        raise ValueError("expected opset 14")
    before = weight_fingerprint(g)
    info = {x.name: x.type.tensor_type for x in g.value_info}
    g.input.append(helper.make_tensor_value_info(BOUND, TensorProto.INT64, [1]))
    nodes = []
    for name, value in ((START, 0), (AXIS, 1)):
        nodes.append(helper.make_node("Constant", [], [name], name=name,
                     value=helper.make_tensor(name, TensorProto.INT64, [1], [value])))
    count = 0
    for node in g.node:
        if node.op_type != "DynamicQuantizeLinear":
            nodes.append(node)
            continue
        name = "probe_%02d_" % count
        x, = node.input
        q, scale, zero = node.output
        dims = info[x].shape.dim
        if (node.domain or node.attribute or info[x].elem_type != TensorProto.FLOAT
                or len(dims) != 3 or dims[1].dim_param != "sequence_length"):
            raise ValueError("unsupported quantizer layout")
        # The mask, the tensor consumed by MatMulInteger and its length all stay fixed.
        nodes.extend([
            helper.make_node("Slice", [x, START, BOUND, AXIS], [name+"view"], name=name+"slice"),
            helper.make_node("DynamicQuantizeLinear", [name+"view"],
                             [name+"unused", scale, zero], name=name+"range"),
            helper.make_node("QuantizeLinear", [x, scale, zero], [q], name=name+"apply"),
        ])
        count += 1
    if count != 96:
        raise ValueError("unexpected number of sites")
    del g.node[:]
    g.node.extend(nodes)
    if before != weight_fingerprint(g):
        raise ValueError("initializer bytes changed")
    onnx.checker.check_model(m)
    return m


def build(model, target):
    m = rewrite(model / ARTIFACTS["q"][0])
    with target.open("xb") as stream:
        stream.write(m.SerializeToString(deterministic=True))
    print("96 sites, original initializers preserved", sha(target))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    build(args.model, args.out)
