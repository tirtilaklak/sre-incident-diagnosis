# What a Mitigation Pass Tells Us About Diagnosis

Musa Emin Ozdem · ScienceToStartup · 27 December 2026 · [Working paper v1.1](https://doi.org/10.5281/zenodo.25703136) · [BibTeX](citation.bib) · [Study and exercise](https://sciencetostartup.com/research/sre-incident-diagnosis/)

How much of the gap between two hotel faults and the other eleven comes from the pair we selected? Working with each configuration separately raises the minimum gap by 2.04 percentage points. [The comparison across 78 pairs](../../bounds/results/pair_sensitivity.csv) shows where those constraints change which group must have the higher share.

The fifteen-page revision also checks two later submissions. [The recorded outcomes](../../later/shared.csv) and [the limits under missing or rounded observations](../../later/comparison.json) answer different questions. They cannot identify what caused a change across systems. Musa Emin Ozdem reviewed this secondary analysis. Page 12 describes AI assistance. The paper has not been peer reviewed.

## Check this edition

Run the following from this checkout’s root with Python 3.9 or newer, curl, Poppler and Tectonic installed.

```sh
python3 -B verify.py --paper 1.1
```

The verifier checks the SHA-256 of the archived PDF, rebuilds the TeX in an empty directory and compares the extracted text and all fifteen pages rendered at 120 dpi. To use a saved copy of the archived file, append `--reference-pdf /path/to/paper.pdf`. The published SHA-256 is `3148bef79afbdc92ded1f7bf07f0bbf9e4990be670c3215e947bd62467b9ac0f`. Build timestamps can change the hash of a recompiled PDF.

To typeset the paper alone, run `sh build.sh` in this folder. It writes `paper.pdf` and `manuscript.txt`. Tectonic may download a TeX bundle on first use.

## Reproduce the analysis

Page 12 links to the [v0.3.0 software snapshot](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/06e3b0d9ce57fed551535dd7cdca1867de5f24d0). That release contains the analysis used here and the [original v1.0 manuscript](../README.md). The TeX in this folder was added later. The unqualified `--paper` flag remains the check for [v1.0](https://doi.org/10.5281/zenodo.25697234) in both checkouts. See the [edition history](../../VERSIONS.md) and [verification instructions](../../verification/README.md).
