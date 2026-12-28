# Which version reproduces which claim?

[What a Mitigation Pass Tells Us About Diagnosis](https://doi.org/10.5281/zenodo.25697234) is Musa Emin Ozdem’s working paper, version 1.0, published by ScienceToStartup and archived on Zenodo on 27 December 2026. The author reviewed it. There has been no independent human replication or peer review. The author’s review and the AI-assisted extraction and analysis are distinct contributions.

Page 10 points to an earlier, narrower set of files. The following links distinguish the snapshots. The historical tags and the ten-page paper are unchanged.

| Software | What a reader can reproduce |
|---|---|
| [v0.1.0 · 27db2a0](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/27db2a068aac2396a0875d8192720ce07300222a) | The original allocation bounds. This is the reference printed on page 10. It predates the diagnosis-label sensitivity program. |
| [v0.2.0 · c838fc8](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/c838fc8a0ed83987e053c790b58b9df98f372121) | The manuscript source and the minimum of 27 changes in diagnosis labels. |
| [v0.2.1 · 3722b52](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/3722b525fc98a543f18e3e6fe3c70a0d6844c4b2) | The revised title page and the hash for the ten-page paper, before DOI metadata. |
| [a935715](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/a93571517a0a38e87ab6376c6d7390ce362fb532) | Added the Zenodo DOI to the repository. |
| [v0.3.0](https://github.com/tirtilaklak/sre-incident-diagnosis/releases/tag/v0.3.0) | The complete v1.0 source, paper citation, both figure readers, 720 cell comparisons, adverse tests and replay. Additional checks cover every pair and the same eleven identifiers in two later submissions. Those comparisons extend the analysis beyond paper v1.0. |

## Reading the correction

The launch in the checkout exercise assigns each new order the same repeated identifiers under both explanations. Repeated IDs establish extra attempts but cannot identify their origin. A trustworthy queue or client origin field could resolve that question. Otherwise isolate a fresh group from queued work and count attempts before deduplication. See [the model](decision/README.md). On page 8, the phrase about linking retries requires that extra provenance.

The application image problem was [retired on 4 October](https://github.com/SREGym/SREGym/pull/999). A separate [18 October change](https://github.com/SREGym/SREGym/pull/1107) revised the image check. The later snapshot on page 9 includes both. The precise grader revision on every historical attempt remains unknown.

The reconstructed conditional fraction 164/196 rounds to 0.837. SREGym Table 5 prints 0.836. This open discrepancy has no role in the subset bounds. The two hotel faults were selected after inspection. The method is a partial identification calculation on recorded labels, with no new agent trials.

For the paper, cite [the DOI](manuscript/citation.bib). For the extra calculations, cite Musa Emin Ozdem, *SRE and incident diagnosis*, software v0.3.0 and the release commit. Give the relevant table and source cohort. [Reuse and source credits](REUSE.md)
