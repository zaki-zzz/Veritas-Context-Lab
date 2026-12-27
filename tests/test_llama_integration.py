"""Metadata-only preflight for onnx-community/Llama-3.2-3B-Instruct-ONNX.

Fixture source: revision 20a709c49b57c1bbd761a54344a8b5eb5ad8939c, model_int8.onnx
and its config. These are simulated descriptors, with no weights or model calls.
"""

import unittest

from veritas.llama_integration import check_layout


def fixture():
    # Numeric element types in the graph metadata: 7 = INT64, 1 = FLOAT.
    batch, seq = "batch_size", "sequence_length"
    past, present = "past_sequence_length", "past_sequence_length + 1"
    inputs = [
        ["input_ids", 7, [batch, seq]],
        ["attention_mask", 7, [batch, present]],
        ["position_ids", 7, [batch, seq]],
    ]
    outputs = [["logits", 1, [batch, seq, 128256]]]
    for layer in range(28):
        for kind in ("key", "value"):
            inputs.append([f"past_key_values.{layer}.{kind}", 1, [batch, 8, past, 128]])
            outputs.append([f"present.{layer}.{kind}", 1, [batch, 8, present, 128]])
    config = dict(architectures=["LlamaForCausalLM"], model_type="llama",
                  hidden_size=3072, num_attention_heads=24, head_dim=128,
                  num_key_value_heads=8, num_hidden_layers=28, vocab_size=128256,
                  use_cache=True)
    return inputs, outputs, config


class LlamaLayoutTests(unittest.TestCase):
    def test_export_layout(self):
        inputs, outputs, config = fixture()
        self.assertEqual((len(inputs), len(outputs)), (59, 57))
        self.assertEqual(check_layout(inputs, outputs, config), (8, 28, 128, 128256))

    def test_token_inputs(self):
        for index in range(3):
            for field, bad in ((0, "unknown"), (1, 1), (2, ["batch_size"]),
                               (2, ["batch_size", "wrong_length"])):
                inputs, outputs, config = fixture()
                inputs[index][field] = bad
                with self.subTest(index=index, field=field, bad=bad), self.assertRaises(ValueError):
                    check_layout(inputs, outputs, config)

    def test_cache_names_types_and_shapes(self):
        for side, start in (("past", 3), ("present", 1)):
            for layer in (0, 13, 27):
                for offset in (0, 1):
                    for mutation in ("name", "dtype", "rank", "batch", "heads", "time", "width"):
                        inputs, outputs, config = fixture()
                        ports = inputs if side == "past" else outputs
                        port = ports[start + layer * 2 + offset]
                        if mutation == "name":
                            port[0] = ports[start + layer * 2 + 1 - offset][0]
                        elif mutation == "dtype":
                            port[1] = 10  # FLOAT16
                        elif mutation == "rank":
                            port[2].pop()
                        else:
                            axis, value = {
                                "batch": (0, 1), "heads": (1, 24),
                                "time": (2, "sequence_length"), "width": (3, 64),
                            }[mutation]
                            port[2][axis] = value
                        with self.subTest(port=(side, layer, offset), mutation=mutation):
                            with self.assertRaises(ValueError):
                                check_layout(inputs, outputs, config)

    def test_layer_coverage(self):
        inputs, outputs, config = fixture()
        for i, o in ((inputs[:-1], outputs), (inputs, outputs[:-1]),
                     (inputs + inputs[-2:], outputs), (inputs, outputs + outputs[-2:]),
                     (inputs[:-2], outputs[:-2])):
            with self.subTest(lengths=(len(i), len(o))), self.assertRaises(ValueError):
                check_layout(i, o, config)
        # A coherent smaller model is still outside this pinned export.
        with self.assertRaises(ValueError):
            check_layout(inputs[:-2], outputs[:-2], dict(config, num_hidden_layers=27))

    def test_logits(self):
        for field, bad in ((0, "output"), (1, 10), (2, ["batch_size", 128256]),
                           (2, ["batch_size", "sequence_length", 128000]),
                           (2, ["batch_size", 1, 128256])):
            inputs, outputs, config = fixture()
            outputs[0][field] = bad
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                check_layout(inputs, outputs, config)

    def test_config_disagrees_with_graph(self):
        inputs, outputs, config = fixture()
        for key, value in (("num_key_value_heads", 24), ("num_hidden_layers", 27),
                           ("head_dim", 64), ("vocab_size", 128000),
                           ("hidden_size", 2048), ("num_attention_heads", 16),
                           ("model_type", "qwen2"), ("use_cache", False)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_layout(inputs, outputs, dict(config, **{key: value}))

    def test_malformed_metadata(self):
        inputs, outputs, config = fixture()
        for index, invalid in enumerate((
            (None, outputs, config), (inputs, None, config), (inputs, outputs, None),
            ([], outputs, config), (inputs, [], config), (inputs, outputs, {}),
            ([["input_ids"]] + inputs[1:], outputs, config),
            (inputs, [None] + outputs[1:], config),
            (inputs, outputs, dict(config, num_key_value_heads="8")),
        )):
            with self.subTest(case=index), self.assertRaises(ValueError):
                check_layout(*invalid)


class InferenceBoundaryTests(unittest.TestCase):
    def test_three_layouts(self):
        from veritas.words_run import layout
        self.assertEqual(layout("llama3b"), (8, 28, 128, 128256))
        self.assertEqual(layout("smol"), (5, 32, 64, 49152))
        self.assertEqual(layout("qwen"), (2, 24, 64, 151936))
        self.assertEqual(layout("fp"), layout("qwen"))
        with self.assertRaises(ValueError):
            layout("unknown")

    def test_commitment_and_first_tied_extremes(self):
        from veritas import llama_integration as mod
        self.assertEqual([s["index"] for s in mod.frozen_inputs()], [167, 99])
        tied = [dict(index=i, length=n) for i, n in enumerate((4, 3, 4, 3))]
        self.assertEqual(mod.boundaries(tied), [tied[1], tied[0]])
        for split in ("calibration", "evaluation"):
            raw = mod.read(mod.INPUTS.read_bytes())
            raw[split].reverse()
            with self.assertRaises(ValueError):
                mod.validate_inputs(raw)

    def test_measured_compatibility_receipt(self):
        from veritas import llama_integration as mod
        data = mod.read((mod.ROOT / "llama-check.json").read_bytes())
        self.assertEqual([x["length"] for x in mod.verify(data)], [48, 670])
        data["records"][0]["repeat"][2] -= 1.0
        with self.assertRaises((ValueError, AssertionError)):
            mod.verify(data)

    def test_complete_receipt(self):
        from veritas import llama_integration as mod
        from tests.test_smol_calibration import synthetic_row
        job = "a" * 32
        graph = mod.read((mod.ROOT / "llama-layout.json").read_bytes())
        records = [synthetic_row(s, job) for s in mod.frozen_inputs()]
        data = dict(graph=graph, weights=mod.WEIGHTS, runtime=["1.32.0", "2.5.5"],
                    process=job, records=records)
        self.assertEqual([x["margin_checks"] for x in mod.verify(data)], [945, 945])
        for change in (dict(weights="a"*64), dict(graph={}), dict(process="b"*32),
                       dict(records=records[::-1]), dict(records=records[:1])):
            with self.assertRaises(ValueError):
                mod.verify(dict(data, **change))


if __name__ == "__main__":
    unittest.main()
