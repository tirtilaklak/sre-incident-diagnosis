# What a Mitigation Pass Tells Us About Diagnosis

Musa Emin Ozdem · 27 December 2026 · [Working draft for author review](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [Ten-page PDF](https://sciencetostartup.com/research/sre-incident-diagnosis/paper.pdf)

The starting point is a disagreement between two grades. The original trials do not tell us what the agent thought after the repair. This draft asks how much we can learn from the grades alone.

The [first code snapshot](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/27db2a068aac2396a0875d8192720ce07300222a) reproduces the main bounds. This directory adds the full paper and a sensitivity calculation. With mitigation outcomes and fault membership fixed, at least 27 diagnosis grades would need to change among the 135 passing mitigations for the two hotel faults to match or exceed the other eleven faults’ share of failed diagnoses. The pair was chosen after inspecting the grades. The threshold does not estimate grader accuracy.

## Reproduce the new calculation

Run `python3 -B check-labels.py` from this directory. The script compares an exact fraction with every relevant combination of grade changes for each feasible allocation. The expected minima are 30, 29, 29, 29, 28, 28, 27, 27 and 27. It needs only Python 3.9 or newer.

To build the paper, install Tectonic and Poppler. From a writable copy of this directory run `sh build.sh`. Tectonic may download TeX dependencies on first use. Build timestamps and tool versions can change the PDF checksum. The distributed draft has SHA-256 `2d7fc2a13a85134a30bcb77b320fb55f25a915c87314bcf2bbae8589a8947b6d`.

## Research status

OpenAI Codex and parallel AI agents extracted public measurements, derived the bounds, reviewed the traces, wrote tests and produced the text and figures. ChatGPT and Claude critiqued the initial proposal. The authors of SREGym ran the original benchmark. This draft adds no new agent trials, independent human validation or peer review.

For replication, please try to find any assignment consistent with the [eight configurations](../bounds/results/image_split.csv) where 26 or fewer diagnosis changes would close the gap. Include the assignment and which checks changed.
