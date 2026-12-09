# analysis/

Scripts that rebuild the tables, figures and numbers of the data descriptor
(Paper B) from the public dataset and this repository. Added in code release 1.0.1.

## Rebuild everything

```
pip install -r analysis/requirements.txt
python3 analysis/rebuild_all.py --data <unpacked dataset folder>
```

`<unpacked dataset folder>` is the folder of the Zenodo archive that holds
`index/`, `provenance/` and `catalog/`. Output goes to `rebuild_out/` (change with
`--out`). The run ends with two lines: how many of the paper's numbers were
reproduced, and how many figure files are identical to the tested run.

The scripts read only the dataset and this repository. They make no network
call, call no model and read no course description.

## What each script makes

`MAP_tables_figures.csv` has one row for every table and figure of both papers:
the script, its inputs, its outputs and its status.

| script | makes |
|---|---|
| `scripts/numbers_paperB.py` | 148 numbers of the data descriptor (its tables of counts, agreement, precision and stability, and the counts in the text), each printed beside the paper's value with OK or DIFFERS |
| `scripts/figures_paperB.py` | Figures 1 to 8 |
| `scripts/r1_sens.py` | round-one agreement among coders, with and without the excluded coder |
| `scripts/r2_raw.py` | round two: kappa, raw agreement and counts of marks by measure |
| `scripts/r2_sens.py` | audience under the final definition (a sensitivity check, not printed in the paper) |

## Tested against

| | Dataset 1.2.0 (10.5281/zenodo.24989914) | Dataset 1.1.0 (10.5281/zenodo.24850385) |
|---|---|---|
| numbers reproduced | 148 of 148 | 123 of 123 |
| figures identical to the paper's | 8 of 8 | 8 of 8 (the paper's earlier draft) |

The scripts tell the two versions apart by the presence of `DATA_DICTIONARY.csv`.
On 1.2.0 they run further checks on the columns and files that version added,
and Figure 3 draws the join between the two course files. `expected_output/`
holds the output of both runs.

Versions used are in `VERSIONS.txt`. Under another matplotlib version a figure
may differ by a few pixels of text.

## What is not rebuilt here

- **Hand-made items of the data descriptor:** the tables of definitions, files
  and departures, and the layout of Figures 1 and 3. The map marks them.
- **Paper A** (the companion paper): its two figure scripts are in
  `paper_a/scripts/` as they were run, with paths to a working folder. Several
  of its numbers were computed interactively, three figures need inputs that
  are in neither the dataset nor this repository, and one figure counts words
  in course descriptions, which are not distributed. The map gives the status
  of each item.
- **The edition itself.** Reclassifying the catalogs needs the course
  descriptions and model access; see "Reproducing the edition" in the top README.
