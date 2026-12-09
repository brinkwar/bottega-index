#!/usr/bin/env python3
"""r1_sens.py: round-one agreement among human coders, with and without the excluded coder.

Reproduces, for the 357 round-one main-sample courses that have a description:
  - Fleiss' kappa and Krippendorff's alpha (nominal) per measure, three retained coders (R1, R2, R4);
  - the same with the excluded coder (R3) added as a fourth (the sensitivity row);
  - bootstrap 95% intervals for alpha (1,000 resamples of items, seed 20261204);
  - each coder's median seconds per item and answers under three seconds.

Inputs
  --repo  root of the code repository (brinkwar/bottega-index):
          results_round1/round1_main_{R1,R2,R4,R3_excluded}.csv
  --data  root of the dataset (Zenodo 10.5281/zenodo.24850385, version 1.1.0 or later):
          validation/round1/sealed_390_verdicts_16b.csv  (used only to find the three
          main items without a description, whose classifier label is UNCLASSIFIED)

No API calls, no course descriptions. Standard library and NumPy only.

Usage: python3 r1_sens.py --data <dataset folder> --repo <repository folder>
"""
import argparse, csv, os, sys
import numpy as np

AXES = "TPVSA"  # technology, employment (practice), venture, creative process (self), audience


def read(path):
    if not os.path.exists(path):
        sys.exit(f"missing input: {path}")
    with open(path, encoding="utf-8-sig") as f:
        return {r["item_id"]: r for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="dataset root folder")
    ap.add_argument("--repo", required=True, help="repository root folder")
    ap.add_argument("--boot", type=int, default=1000, help="bootstrap resamples (default 1000)")
    a = ap.parse_args()

    sealed = read(os.path.join(a.data, "validation", "round1", "sealed_390_verdicts_16b.csv"))
    C = {c: read(os.path.join(a.repo, "results_round1", f"round1_main_{c}.csv"))
         for c in ("R1", "R2", "R4", "R3_excluded")}

    blank = sorted(i for i, r in sealed.items() if r.get("axes") == "UNCLASSIFIED" and i.startswith("M"))
    ids = sorted(i for i in C["R1"] if i not in blank)
    print(f"main items without a description (excluded): {blank}")
    print(f"items analysed: {len(ids)}")

    def fleiss(names, ax):
        n = len(names)
        mat = np.array([[sum(int(C[c][i][ax]) == v for c in names) for v in (0, 1)] for i in ids])
        N = len(mat)
        p = mat.sum(0) / (N * n)
        P = ((mat ** 2).sum(1) - n) / (n * (n - 1))
        Pe = (p ** 2).sum()
        return (P.mean() - Pe) / (1 - Pe)

    def kalpha(names, ax, items):
        # Krippendorff's alpha, nominal, binary, no missing data
        n = len(names)
        vals = np.array([[int(C[c][i][ax]) for c in names] for i in items])
        N = vals.size
        k1 = vals.sum(1)
        Do = (2 * (n - k1) * k1 / (n - 1)).sum() / N
        n1 = vals.sum()
        De = 2 * (N - n1) * n1 / (N * (N - 1))
        return 1 - Do / De

    rng = np.random.default_rng(20261204)
    for label, names in (("three retained coders (R1, R2, R4)", ["R1", "R2", "R4"]),
                         ("four coders, excluded coder R3 added", ["R1", "R2", "R4", "R3_excluded"])):
        print(f"\n{label}")
        print("  measure  Fleiss_kappa  alpha   alpha_95CI     positives_per_coder")
        for ax in AXES:
            boots = [kalpha(names, ax, [ids[j] for j in rng.integers(0, len(ids), len(ids))]) for _ in range(a.boot)]
            lo, hi = np.percentile(boots, [2.5, 97.5])
            pos = [sum(int(C[c][i][ax]) for i in ids) for c in names]
            print(f"  {ax:7}  {fleiss(names, ax):.4f}        {kalpha(names, ax, ids):.4f}  [{lo:.2f}, {hi:.2f}]   {pos}")

    print("\nresponse times (all 360 main items)")
    for c in ("R1", "R2", "R4", "R3_excluded"):
        ms = [int(r["ms"]) for r in C[c].values()]
        x = sum(int(r["X"]) for r in C[c].values())
        print(f"  {c:12} median {np.median(ms) / 1000:.0f} s; under 3 s: {sum(m < 3000 for m in ms)}; cannot-tell flags: {x}")


if __name__ == "__main__":
    main()
