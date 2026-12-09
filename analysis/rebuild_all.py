#!/usr/bin/env python3
"""Rebuild every scripted table, figure and number of the data descriptor (Paper B).

Usage:
    python3 analysis/rebuild_all.py --data <unpacked dataset folder> [--repo <repository root>] [--out rebuild_out]

Reads only the dataset and this repository. Makes no network call, calls no model,
reads no course description. Writes its output under --out and nothing elsewhere.
MAP_tables_figures.csv says which script makes which table or figure.
"""
import argparse, hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True, help="unpacked dataset folder (holds index/, provenance/, catalog/)")
ap.add_argument("--repo", default=os.path.dirname(HERE), help="repository root (default: the folder above analysis/)")
ap.add_argument("--out", default="rebuild_out")
a = ap.parse_args()
data, repo, out = (os.path.abspath(p) for p in (a.data, a.repo, a.out))
if not os.path.isfile(os.path.join(data, "index", "index.csv")):
    sys.exit(f"{data} is not the dataset folder: index/index.csv not found")
os.makedirs(out, exist_ok=True)
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg")

STEPS = [  # (script, extra arguments, file its printed output is saved to)
    ("numbers_paperB.py", ["--out", os.path.join(out, "numbers")], "numbers_paperB.txt"),
    ("figures_paperB.py", ["--out", os.path.join(out, "figures")], "figures_paperB.log"),
    ("r1_sens.py", [], "r1_sens.txt"),
    ("r2_raw.py", [], "r2_raw.txt"),
    ("r2_sens.py", [], "r2_sens.txt"),
]
failed = []
for script, extra, log in STEPS:
    cmd = [sys.executable, os.path.join(HERE, "scripts", script), "--data", data, "--repo", repo] + extra
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=out)
    with open(os.path.join(out, log), "w", encoding="utf-8") as fh:
        fh.write(r.stdout + (("\n--- stderr ---\n" + r.stderr) if r.stderr.strip() else ""))
    print(f"{script:22s} {'ok' if r.returncode == 0 else 'FAILED'}  -> {log}")
    if r.returncode: failed.append(script)

# numbers: every line ends OK or DIFFERS
txt = open(os.path.join(out, "numbers_paperB.txt"), encoding="utf-8").read().splitlines()
ok = sum(l.rstrip().endswith("OK") for l in txt); dif = [l.strip() for l in txt if l.rstrip().endswith("DIFFERS")]
print(f"\nnumbers: {ok} match the paper, {len(dif)} differ")
for l in dif: print("  " + l)

# figures: compare with the md5 list of the tested run
exp = {}
v120 = os.path.isfile(os.path.join(data, "DATA_DICTIONARY.csv"))   # present from dataset version 1.2.0
print("dataset version: " + ("1.2.0 or later" if v120 else "1.1.0"))
for l in open(os.path.join(HERE, "expected_output", "figures_md5.txt" if v120 else "figures_md5_dataset_1.1.0.txt"), encoding="utf-8"):
    p = l.split()
    if len(p) == 2: exp[p[1].lstrip("*")] = p[0]
fd = os.path.join(out, "figures"); same, other = 0, []
for name, m in sorted(exp.items()):
    f = os.path.join(fd, name)
    got = hashlib.md5(open(f, "rb").read()).hexdigest() if os.path.isfile(f) else None
    if got == m: same += 1
    else: other.append(name + (" (not written)" if got is None else ""))
print(f"figures: {same} of {len(exp)} identical to the tested run" + (f"; not identical: {', '.join(other)}" if other else ""))
if other: print("  (a different matplotlib version changes a figure file by a few pixels without changing what it shows; see analysis/README.md)")
sys.exit(1 if failed else 0)
