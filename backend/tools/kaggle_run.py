"""Run a job on a private Kaggle machine, so this PC stays free.

    python tools/kaggle_run.py push svara-tune-0 --run "python -m svara_ml.tune search 100" --files a b c [--env K=V]
    python tools/kaggle_run.py status svara-tune-0
    python tools/kaggle_run.py pull svara-tune-0

The named files travel inside the notebook with the paths they have here, and the notebook prints the commit and the
hash of the bundle, so a result can always be traced to what made it. With --gpu it asks for two T4s and stops at
once if they are not there or can't multiply; each GPU job gets a line in results/gpu-ledger.csv.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / ".kaggle-out"
OWNER = os.environ.get("KAGGLE_OWNER", "chandan294")
RUNNER = """import base64, hashlib, io, os, subprocess, sys, zipfile
data = base64.b64decode(BUNDLE)
print("commit", COMMIT, "bundle", hashlib.sha256(data).hexdigest())
zipfile.ZipFile(io.BytesIO(data)).extractall("/kaggle/working/svara")
if GPU:
    import time, torch
    print("cards", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
    assert torch.cuda.is_available(), "no GPU: stopping before it costs anything"
    x = torch.randn(4096, 4096, device="cuda", dtype=torch.float16)
    began = time.time()
    for _ in range(50): y = x @ x
    torch.cuda.synchronize()
    print("fifty 4096 products in", round(time.time() - began, 2), "s")
    del x, y; torch.cuda.empty_cache()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--root-user-action=ignore", *NEEDS], check=True)
env = {**os.environ, "PYTHONPATH": "/kaggle/working/svara/backend/ml/src", **ENV}
os.makedirs("/kaggle/working/svara/backend", exist_ok=True)
job = subprocess.Popen(RUN, shell=True, cwd="/kaggle/working/svara/backend", env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for line in job.stdout:
    print(line, end="", flush=True)
assert job.wait() == 0
"""


def kaggle(*args: str) -> str:
    exe = os.environ.get("KAGGLE_EXE", "E:/chandan/.tools/trainenv/Scripts/kaggle.exe")
    env = {**os.environ, "PYTHONUTF8": "1"}
    run = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", env=env, check=False)
    return "\n".join(line for line in (run.stdout + run.stderr).splitlines() if "outdated `kaggle`" not in line)


def bundle(files: list[str]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            # a fixed date, so that the same files always give the same hash
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), (ROOT / name).read_bytes(), zipfile.ZIP_DEFLATED)
    return out.getvalue()


def commit() -> str:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

    return git("rev-parse", "HEAD") + (" with changes" if git("status", "--porcelain", "-uno") else "")


def push(a: argparse.Namespace) -> None:
    folder = OUT / a.name / "push"
    folder.mkdir(parents=True, exist_ok=True)
    data = bundle(a.files)
    settings = {
        "COMMIT": commit(),
        "RUN": a.run,
        "NEEDS": a.needs,
        "ENV": dict(e.split("=", 1) for e in a.env),
        "GPU": a.gpu,
        "BUNDLE": base64.b64encode(data).decode(),
    }
    source = "\n".join(f"{k} = {v!r}" for k, v in settings.items()) + "\n" + RUNNER
    cell: dict[str, Any] = {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": source,
    }
    kernel = {"display_name": "Python 3", "language": "python", "name": "python3"}
    note = {"cells": [cell], "metadata": {"kernelspec": kernel}, "nbformat": 4, "nbformat_minor": 4}
    (folder / "job.ipynb").write_text(json.dumps(note), encoding="utf-8")
    meta = {
        "id": f"{OWNER}/{a.name}",
        "title": a.name,
        "code_file": "job.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": a.gpu,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    reply = kaggle(
        "kernels",
        "push",
        "-p",
        str(folder),
        "-t",
        str(a.timeout),
        *(["--accelerator", "NvidiaTeslaT4"] if a.gpu else []),
    )
    print(f"bundle {hashlib.sha256(data).hexdigest()[:12]}, {len(data)} bytes\n{reply}")
    if "successfully pushed" not in reply.lower():
        sys.exit("push failed")


def status(a: argparse.Namespace) -> None:
    reply = kaggle("kernels", "status", f"{OWNER}/{a.name}")
    found = re.search(r"KernelWorkerStatus\.(\w+)", reply)
    print(found[1] if found else reply.strip()[-300:])


def pull(a: argparse.Namespace) -> None:
    folder = OUT / a.name / "output"
    folder.mkdir(parents=True, exist_ok=True)
    print(kaggle("kernels", "output", f"{OWNER}/{a.name}", "-p", str(folder), "-o"))


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(required=True)
    x = sub.add_parser("push")
    x.add_argument("name")
    x.add_argument("--run", required=True)
    x.add_argument("--files", nargs="+", required=True)
    x.add_argument("--needs", nargs="*", default=["wasmtime>=40"])
    x.add_argument("--env", nargs="*", default=[])
    x.add_argument("--timeout", type=int, default=14_400)
    x.add_argument("--gpu", action="store_true")
    x.set_defaults(go=push)
    for name, go in (("status", status), ("pull", pull)):
        x = sub.add_parser(name)
        x.add_argument("name")
        x.set_defaults(go=go)
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    a = p.parse_args()
    a.go(a)


if __name__ == "__main__":
    main()
