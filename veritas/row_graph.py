"""Build an experimental batch-two Qwen decoder with row-local INT8 projections."""
import argparse
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

from .budget import check, sha
from .scale_graph import weight_fingerprint
from .words import metadata


def isolate(model):
    """Split each activation through rescaling. Share all weight initializers."""
    import onnx
    from onnx import helper
    graph = model.graph
    before = weight_fingerprint(graph)
    consumers = defaultdict(list)
    for op in graph.node:
        for value in op.input:
            consumers[value].append(op)

    def only(node, expected):
        following = consumers[node.output[0]]
        check(len(following) == 1 and following[0].op_type == expected, "projection shape")
        return following[0]

    # Discover only closed projection chains. Original float outputs keep
    # their names so attention, residuals, cache and other nodes remain intact.
    split, duplicate, join = set(), set(), set()
    for node in graph.node:
        if node.op_type != "DynamicQuantizeLinear":
            continue
        q, scale, zero = node.output
        split.add(node.name)
        duplicate.add(node.name)
        for mat in consumers[q]:
            check(mat.op_type == "MatMulInteger" and mat.input[2] == zero, "integer projection")
            cast = only(mat, "Cast")
            mul = only(cast, "Mul")
            scale_mul, = [s for s in consumers[scale] if s.output[0] in mul.input]
            check(scale_mul.op_type == "Mul" and only(scale_mul, "Mul") == mul, "scaling")
            duplicate.update([mat.name, cast.name, scale_mul.name, mul.name])
            join.add(mul.name)
    check((len(split), len(join), len(duplicate)) == (96, 168, 768), "unexpected export")
    check(sum(n.name in duplicate for n in graph.node) == len(duplicate), "ambiguous names")
    outputs = {value for n in graph.node if n.name in duplicate and n.name not in join
               for value in n.output}
    check(all(all(c.name in duplicate for c in consumers[v]) for v in outputs), "external use")
    edited = []
    for node in graph.node:
        if node.name not in duplicate:
            edited.append(node)
            continue
        suffixes = ("__slot0", "__slot1")
        if node.name in split:
            slots = [node.output[0] + suffix + "_in" for suffix in suffixes]
            edited.append(helper.make_node("Split", [node.input[0]], slots, axis=0,
                                           name=node.name + "__split"))
        for i, suffix in enumerate(suffixes):
            copy = deepcopy(node)
            copy.name += suffix
            for k, key in enumerate(node.input):
                if key in outputs:
                    copy.input[k] = key + suffix
            if node.name in split:
                copy.input[0] = slots[i]
            for k, key in enumerate(node.output):
                copy.output[k] = key + suffix
            edited.append(copy)
        if node.name in join:
            out, = node.output
            edited.append(helper.make_node("Concat", [out + s for s in suffixes], [out],
                                           axis=0, name=node.name + "__concat"))
    del graph.node[:]
    graph.node.extend(edited)
    # Avoid stale intermediate metadata and reject a single-row prefix call.
    keep = [v for v in graph.value_info if v.name not in outputs]
    del graph.value_info[:]
    graph.value_info.extend(keep)
    for tensor in (*graph.input, *graph.output, *graph.value_info):
        for dim in tensor.type.tensor_type.shape.dim:
            if dim.dim_param == "batch_size":
                dim.dim_value = 2
    check(weight_fingerprint(graph) == before, "initializer drift")
    onnx.checker.check_model(model)
    return model


def build(source, dest):
    import onnx
    check(sha(source) == metadata("qwen")["model"], "only the pinned Qwen INT8 export")
    model = isolate(onnx.load(str(source), load_external_data=False))
    with dest.open("xb") as stream:
        stream.write(model.SerializeToString(deterministic=True))
    print("96 quantizers, 168 projections", sha(dest))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("dest", type=Path)
    build(**vars(cli.parse_args()))
