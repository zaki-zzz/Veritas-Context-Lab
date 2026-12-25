"""Bounded, restartable CPU study for llama.cpp. Only local verified weights."""
import argparse
from collections import Counter
import contextlib
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import random
import shutil
import socket
import statistics
import subprocess as sp
import threading
import time

from .client import Client
from .records import run_grid, validate

WEIGHTS = {
    "0.5B-Q4_K_M": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    "0.5B-Q8_0": "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e",
    "1.5B-Q4_K_M": "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
}
SEEDS = (43, 79, 137, 223, 307)
CONTEXTS = (4096, 8192)
SCHEDULE_SEED = 20261225
THREADS = 5


def schedule(models):
    """Share case order inside paired blocks. Alternate first quantization."""
    rng = random.Random(SCHEDULE_SEED)
    blocks = [(s, c) for s in SEEDS for c in CONTEXTS]
    rng.shuffle(blocks)
    for i, (seed, cap) in enumerate(blocks):
        grid = [(n, p) for n in (512, 2048, cap - 64, cap - 1, cap, cap * 2)
                for p in (0, 50, 100)]
        rng.shuffle(grid)
        for model in (models if i % 2 == 0 else models[::-1]):
            yield (model, cap, seed), grid


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def atomic(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf8")
    for attempt in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.15)


def write_json(path, value):
    atomic(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def label(model, cap):
    return f"Qwen2.5-{model} CPU {cap}"


def load_rows(path, allowed):
    rows = {}
    if not path.exists():
        return rows
    with path.open("rb+") as f:
        while line := f.readline():
            if not line.endswith(b"\n"):
                # An interrupted append is never a completed measurement.
                f.seek(-len(line), 1)
                f.truncate()
                break
            row = json.loads(line)
            validate(row)
            key = (row["model"], row["capacity"], row["seed"], row["length"], row["position"])
            if (key not in allowed or key in rows or row["source"] != "llama.cpp"
                    or row["label"] != label(*key[:2]) or row["max_output"] != 32
                    or row["trial"] != 1):
                raise ValueError("unexpected or duplicate checkpoint")
            rows[key] = row
    return rows


def available_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def server(binary, model, cap, logs):
    import psutil
    port = available_port()
    args = [str(binary), "-m", str(model), "--host", "127.0.0.1", "--port", str(port),
            "-c", str(cap), "-np", "1", "-t", str(THREADS), "-tb", str(THREADS),
            "-ngl", "0", "--no-cache-prompt"]
    with logs.open("ab") as out, sp.Popen(args, stdout=out, stderr=out, stdin=sp.DEVNULL) as proc:
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError("server exited during launch")
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                try:
                    conn.request("GET", "/health")
                    if conn.getresponse().status == 200:
                        break
                except (OSError, http.client.HTTPException):
                    pass
                finally:
                    conn.close()
                time.sleep(.25)
            else:
                raise TimeoutError("server failed to become ready")
            yield Client(f"http://127.0.0.1:{port}", timeout=240), psutil.Process(proc.pid)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except sp.TimeoutExpired:
                    proc.kill()


def gpu_used():
    """Optional system-wide observation only. The experiment runs on CPU."""
    if not shutil.which("nvidia-smi"):
        return None
    try:
        result = sp.check_output(["nvidia-smi", "--query-gpu=memory.used",
                                  "--format=csv,noheader,nounits"],
                                 timeout=3, stderr=sp.DEVNULL)
        return [int(n) for n in result.splitlines()]
    except (ValueError, OSError, sp.SubprocessError):
        return None


def observe(client, process, model, cap, seed, length, pos):
    import psutil
    rss = [process.memory_info().rss]
    stop = threading.Event()

    def sample():
        while not stop.wait(.15):
            try:
                rss.append(process.memory_info().rss)
            except psutil.Error:
                break

    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    t = time.perf_counter()
    try:
        row = next(run_grid(client, label(model, cap), [length], [pos], 1, seed, 32))
    finally:
        stop.set()
        monitor.join()
    row.update(model=model, capacity=cap, wall_s=round(time.perf_counter() - t, 3),
               rss_mib=round(max(rss) / 2**20, 1), completed=now())
    validate(row)
    return row


def summarize(row):
    if row["error"]:
        if row["error"].endswith("/completion returned HTTP 400"):
            return "http_400"
        return "error"
    if row["truncated"] and row["output_limited"] and row["evaluated_tokens"] == row["length"]:
        return "full_count_with_limit"
    return row["outcome"]


def snapshot(root, rows, total, status):
    counts = Counter(summarize(r) for r in rows.values())
    value = dict(updated=now(), status=status, completed=len(rows), total=total,
                 outcomes=dict(counts), measured_s=round(sum(r["wall_s"] for r in rows.values()), 2))
    write_json(root / "progress.json", value)
    parts = []
    for model, cap in sorted({key[:2] for key in rows}):
        group = [r for k, r in rows.items() if k[:2] == (model, cap)]
        tokens = [r["ttft_ms"] for r in group if r["ttft_ms"] is not None]
        parts.append(dict(model=model, capacity=cap, n=len(group),
                          counts=dict(Counter(summarize(r) for r in group)),
                          median_ttft_ms=round(statistics.median(tokens), 2) if tokens else None))
        atomic(root / f"{model}-{cap}.jsonl", "".join(json.dumps(r) + "\n" for r in group))
    write_json(root / "groups.json", parts)
    from .study_report import render
    atomic(root / "report.html", render(value, list(rows.values())))


def study(binary, weights, root):
    import psutil
    root.mkdir(parents=True, exist_ok=True)
    for model, path in weights.items():
        if sha(path) != WEIGHTS[model]:
            raise ValueError(f"weight mismatch for {model}")
    plan = list(schedule(list(weights)))
    allowed = {key + pair for key, grid in plan for pair in grid}
    manifest = dict(schedule=plan, server_sha256=sha(binary), threads=THREADS, max_output=32,
                    cpu_only=True, seed=SCHEDULE_SEED, os=platform.system(), arch=platform.machine(),
                    logical_cpus=os.cpu_count(), ram_mib=round(psutil.virtual_memory().total / 2**20),
                    models={m: WEIGHTS[m] for m in weights})
    spec = root / "protocol.json"
    if spec.exists() and json.loads(spec.read_text()) != json.loads(json.dumps(manifest)):
        raise ValueError("protocol changed, choose an unused directory")
    write_json(spec, manifest)
    path = root / "records.jsonl"
    rows = load_rows(path, allowed)
    snapshot(root, rows, len(allowed), "running")
    try:
        for idx, (key, grid) in enumerate(plan):
            todo = [p for p in grid if key + p not in rows]
            if not todo:
                continue
            model, cap, seed = key
            with server(binary, weights[model], cap, root / f"block-{idx:02}.log") as (client, proc):
                used = gpu_used()
                for n, p in todo:
                    if (root / "PAUSE").exists():
                        snapshot(root, rows, len(allowed), "paused")
                        return False
                    for attempt in range(2):
                        row = observe(client, proc, *key, n, p)
                        if summarize(row) != "error":
                            break
                        time.sleep(1)
                    if summarize(row) == "error":
                        raise RuntimeError(row["error"])
                    row.update(block=idx, retries=attempt, gpu_system_used_mib_at_block_start=used)
                    with path.open("ab") as f:
                        f.write((json.dumps(row) + "\n").encode())
                        f.flush()
                        os.fsync(f.fileno())
                    rows[key + (n, p)] = row
                    snapshot(root, rows, len(allowed), "running")
        snapshot(root, rows, len(allowed), "complete")
        return True
    except BaseException:
        snapshot(root, rows, len(allowed), "interrupted")
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--q4", required=True, type=Path)
    parser.add_argument("--q8", required=True, type=Path)
    parser.add_argument("--larger", type=Path)
    parser.add_argument("--out", default=Path("runs"), type=Path)
    args = parser.parse_args()
    # One loopback lock per output root. OS releases it on process exit.
    args.out.mkdir(parents=True, exist_ok=True)
    with socket.socket() as lock:
        port = 24000 + int(hashlib.sha256(str(args.out.resolve()).encode()).hexdigest()[:4], 16) % 12000
        lock.bind(("127.0.0.1", port))
        lock.listen(1)
        primary = {"0.5B-Q4_K_M": args.q4, "0.5B-Q8_0": args.q8}
        if study(args.server, primary, args.out / "primary") and args.larger:
            study(args.server, {"1.5B-Q4_K_M": args.larger}, args.out / "larger")


if __name__ == "__main__":
    main()
