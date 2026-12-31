# Which version reproduces which claim?

ScienceToStartup published Musa Emin Ozdem’s [What a Mitigation Pass Tells Us About Diagnosis](https://doi.org/10.5281/zenodo.25703136) as a working paper. Zenodo archives [both editions](https://doi.org/10.5281/zenodo.25697233). The author reviewed each edition. The work includes AI-assisted extraction, analysis and drafting. It has not undergone peer review or independent human replication.

| Paper · 27 December 2026 | What to check |
|---|---|
| [v1.1](https://doi.org/10.5281/zenodo.25703136) · [source](manuscript/v1.1/) · [BibTeX](manuscript/v1.1/citation.bib) | Fifteen pages, including three pages of contributor credits. The revision checks all 78 pairs and compares the same eleven fault identifiers across submissions. Page 12 cites the [v0.3.0 analysis](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/06e3b0d9ce57fed551535dd7cdca1867de5f24d0). Run `python3 -B verify.py --paper 1.1` in this checkout. |
| [v1.0](https://doi.org/10.5281/zenodo.25697234) · [source](manuscript/) · [BibTeX](manuscript/citation.bib) | Ten pages. The original paper gives the bounds, sensitivity to diagnosis grades and the checkout exercise. Run `python3 -B verify.py --paper`. |

Page 10 of v1.0 points to an earlier, narrower set of files. The following links distinguish the snapshots. The historical tags and the ten-page paper are unchanged.

| Software | What a reader can reproduce |
|---|---|
| [v0.1.0 · 27db2a0](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/27db2a068aac2396a0875d8192720ce07300222a) | The original allocation bounds. This is the reference printed on page 10 of v1.0. It predates the diagnosis-label sensitivity program. |
| [v0.2.0 · c838fc8](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/c838fc8a0ed83987e053c790b58b9df98f372121) | The manuscript source and the minimum of 27 changes in diagnosis labels. |
| [v0.2.1 · 3722b52](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/3722b525fc98a543f18e3e6fe3c70a0d6844c4b2) | The revised title page and the hash for the ten-page paper, before DOI metadata. |
| [a935715](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/a93571517a0a38e87ab6376c6d7390ce362fb532) | Added the Zenodo DOI to the repository. |
| [v0.3.1](https://github.com/tirtilaklak/sre-incident-diagnosis/releases/tag/v0.3.1) | Includes both paper sources and a synthetic checkout timeline. The original software is available under MIT. |
| [v0.3.0](https://github.com/tirtilaklak/sre-incident-diagnosis/releases/tag/v0.3.0) | The complete v1.0 source, paper citation, both figure readers, 720 cell comparisons, adverse tests and replay. Additional checks cover every pair and the same eleven identifiers in two later submissions. The v1.1 paper reports these comparisons. Its source was added after this software release. |

## Reading the correction

The launch in the checkout exercise assigns each new order the same repeated identifiers under both explanations. Repeated IDs establish extra attempts but cannot identify their origin. A trustworthy queue or client origin field could resolve that question. Otherwise isolate a fresh group from queued work and count attempts before deduplication. See [the model](decision/README.md). The phrase about linking retries on page 8 of v1.0 requires that extra evidence. Page 10 of v1.1 makes this explicit.

The application image problem was [retired on 4 October](https://github.com/SREGym/SREGym/pull/999). A separate [18 October change](https://github.com/SREGym/SREGym/pull/1107) revised the image check. The snapshot on page 9 of v1.0 includes both changes. Page 11 of v1.1 separates the dates. The precise grader revision on every historical attempt remains unknown.

The reconstructed conditional fraction 164/196 rounds to 0.837. SREGym Table 5 prints 0.836. This open discrepancy has no role in the subset bounds. The two hotel faults were selected after inspection. The method is a partial identification calculation on recorded labels, with no new agent trials.

Cite the DOI of the paper version you used. For the calculations, cite Musa Emin Ozdem, *SRE and incident diagnosis*, the software version and the release commit. Give the relevant table and source cohort. [Reuse and source credits](REUSE.md)
