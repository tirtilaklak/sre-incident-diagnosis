# How to reproduce the release

From a clean Git checkout or its unpacked source ZIP, start in the directory containing `verify.py`. The default command needs Python 3.9 or newer and only the standard library. It checks the exact path roster, SHA-256 digests, numerical results and regression tests. Two oracle tests need upstream snapshots and skip offline.

```sh
python3 -B verify.py
```

## Check public inputs and the published paper

Install curl, Poppler command-line utilities and Tectonic. The local verification environment used macOS arm64, Python 3.9.6, Pillow 11.3.0, Poppler 26.10.0 and Tectonic 0.17.0. The release workflow specifies Ubuntu 24.04 and Python 3.11. The script compares both PDFs with the same local Poppler installation.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r verification/requirements.txt
.venv/bin/python -B verify.py --sources --paper 1.1
```

* `--sources` retrieves the pinned SREGym v4 PDF, the two source snapshots and cohort manifest, the MeldHQ attachment and Radar leaderboard source. It works in a temporary copy. It compares both readers cell by cell, reconstructs the grader tables and checks all 255 later submission pairs. No Kubernetes installation, model account or benchmark run is needed.
* `--paper 1.1` downloads the [fifteen-page revision](https://zenodo.org/records/25703136), checks the archived digest and rebuilds [the matching source](../manuscript/v1.1/). Supply `--reference-pdf /path/to/paper.pdf` to use a local copy of that edition.
* `--paper` obtains [the version 1.0 PDF](https://zenodo.org/records/25697234), verifies its published SHA-256 and rebuilds `manuscript/paper.tex` in a clean temporary directory. An existing PDF can be supplied with `--reference-pdf /path/to/paper.pdf`. Tectonic may still need a network connection on first use. The comparison checks extracted text, page count and every page rendered at 120 dpi. Both editions use the same text and page comparison. Build metadata can change the binary digest.
* You can run the source check and the paper check separately. Network failures, source changes and mismatched artifacts fail verification. Temporary downloads are discarded automatically. If a public input becomes unavailable the offline checks still work, but cannot independently validate that input.

## Maintainers

Stage every intended source file before running `python3 -B verify.py --freeze`. Review the changes to `RELEASE-FILES` and `SHA256SUMS`, stage both and rerun verification. Freezing records the paths from Git and hashes the corresponding working-tree bytes. Do not use this command to verify someone else's archive. Check that all intended changes are staged before committing.

`RELEASE-FILES` names the complete payload including itself. `SHA256SUMS` hashes every file in the roster and is exempt from hashing itself. The verifier also compares the roster against Git when available and enforces required paths in source ZIPs. This catches accidental omissions, altered files and duplicate entries. An author who changes all manifests and verifier code could create a different internally consistent package. Authenticate the tag or obtain the published release digest independently.

On tag pushes, published releases and manual dispatch, the release workflow checks public inputs and the original v1.0 manuscript. Run the v1.1 command above to compare that revision separately. Pull requests and ordinary branch pushes use the offline checks.
