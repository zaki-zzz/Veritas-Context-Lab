"""Compare the unmodified, full-window and prefix-window computations locally."""
import argparse
import json
from pathlib import Path

from .boundary_probe import ARTIFACTS, compare, design, score, tails
from .budget import rebuild, sha
from .scale_graph import BOUND

PROBE_SHA = "7c86b27f5f49baf66c44c1485ba1769c12dc87bff3d4f65e43350ab0e084746d"
ARMS = ("original", "full", "prefix")


class Window:
    """Pass only the statistics-window limit as an additional runtime input."""
    def __init__(self, session, stop):
        if stop not in (230, 246):
            raise ValueError("unplanned range")
        self.get_inputs = session.get_inputs
        self.get_outputs = session.get_outputs
        self.session = session
        self.stop = stop

    def run(self, names, feed):
        import numpy as np
        return self.session.run(names, {**feed, BOUND: np.array([self.stop], dtype=np.int64)})


def models(folder, probe):
    import onnxruntime as ort
    model = folder / ARTIFACTS["q"][0]
    if sha(model) != ARTIFACTS["q"][1] or sha(probe) != PROBE_SHA:
        raise ValueError("unrecognized artifact")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 5
    opts.inter_op_num_threads = 1

    def load(file):
        return ort.InferenceSession(str(file), opts, providers=["CPUExecutionProvider"])

    edited = load(probe)
    return dict(original=load(model), full=Window(edited, 246), prefix=Window(edited, 230))


def observe(tokens, sessions, reverse):
    variants = tails(tokens)
    inputs = dict(base=tokens, **variants)
    values = {}
    for arm in (ARMS[::-1] if reverse else ARMS):
        values[arm] = {name: score(sessions[arm], tok, 246, 229) for name, tok in inputs.items()}
    result = {}
    for arm in ARMS:
        result[arm] = {name: compare(values[arm]["base"], values[arm][name]) for name in variants}
    result["sham"] = {k: compare(values["original"][k], values["full"][k]) for k in inputs}
    result["shift"] = compare(values["full"]["base"], values["prefix"]["base"])
    return result


def collect(folder, probe, root, phase):
    import onnxruntime as ort
    import numpy as np
    from tokenizers import __version__ as tokenizer_version
    _, prompts = rebuild(folder)
    if len(prompts) != 120:
        raise ValueError("unexpected prompt set")
    root.mkdir(exist_ok=True)
    config = dict(ort=ort.__version__, numpy=np.__version__, tokenizers=tokenizer_version,
                  threads=5, model=ARTIFACTS["q"][1], graph=PROBE_SHA)
    metadata = root/"setup.json"
    if metadata.exists():
        if json.loads(metadata.read_bytes()) != config:
            raise ValueError("configuration changed")
    else:
        if any(root.iterdir()):
            raise ValueError("expected an empty directory")
        metadata.write_bytes(json.dumps(config).encode())
    sessions = models(folder, probe)
    for i, (key, _, calibration) in enumerate(design(prompts)):
        if (root/"STOP").exists():
            return
        if phase != "all" and (phase == "calibration") != calibration:
            continue
        target = root/f"case-{i:03d}.json"
        # Alternate within both strata, including every tenth calibration case.
        reverse = bool((i//10 if calibration else i-i//10) % 2)
        header = dict(sha=key, calibration=calibration, reversed=reverse)
        if target.exists():
            saved = json.loads(target.read_bytes())
            if any(saved[k] != v for k, v in header.items()):
                raise ValueError("unexpected row")
            continue
        row = dict(header, **observe(prompts[key].tokens, sessions, reverse))
        temp = target.with_suffix(".tmp")
        temp.write_bytes((json.dumps(row, separators=(",", ":"))+"\n").encode())
        temp.replace(target)
        print(i, "sham", max(x["delta"] for x in row["sham"].values()),
              "full", row["full"]["copy"]["delta"], "prefix", row["prefix"]["copy"]["delta"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--probe", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--phase", choices=("calibration", "extension", "all"), default="all")
    args = cli.parse_args()
    collect(args.model, args.probe, args.out, args.phase)
