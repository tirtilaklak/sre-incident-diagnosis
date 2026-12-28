"""The expected path roster is independent of the file-digest listing."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess

ROSTER = "RELEASE-FILES"
SUMS = "SHA256SUMS"
ESSENTIAL = set("""
    .github/workflows/check.yml README.md CITATION.cff verify.py RELEASE-FILES
    demo/index.html benchmark/example.json benchmark/fixture.jsonl benchmark/after_recovery.py
    bounds/joint.csv bounds/results/pair_sensitivity.csv decision/replay.py
    later/comparison.json later/shared.csv manuscript/paper.tex manuscript/build.sh
    manuscript/check-labels.py manuscript/citation.bib verification/inventory.py
    verification/paper.py verification/test_inventory.py verification/README.md
    verification/test_paper.py manuscript/v1.1/paper.tex manuscript/v1.1/build.sh
    manuscript/v1.1/citation.bib manuscript/v1.1/README.md
""".split())


def check(ok, message):
    if not ok:
        raise ValueError(message)


def safe(root, name):
    rel = PurePosixPath(name)
    check(name == rel.as_posix() and rel.parts and not rel.is_absolute()
          and ".." not in rel.parts and ".git" not in rel.parts
          and not any(x in name for x in ("\r", "\n", "\\", "\x00")), f"Unsafe path {name!r}")
    path = root / name
    check(path.resolve() == path, f"Symlink in path {name}")
    return path


def indexed(root):
    check((root / ".git").exists(), "Freezing requires a Git checkout")
    return set(subprocess.check_output(["git", "ls-files", "--cached", "-z"],
                                       cwd=root).decode().split("\0")[:-1])


def freeze(root):
    root = root.resolve()
    expected = (indexed(root) | {ROSTER}) - {SUMS}
    check(ESSENTIAL <= expected, f"Missing essential paths {sorted(ESSENTIAL-expected)}")
    names = sorted(expected)
    for name in names:
        check(name == ROSTER or safe(root, name).is_file(), f"Missing file {name}")
    safe(root, ROSTER).write_bytes("".join(name+"\n" for name in names).encode())
    lines = [f"{hashlib.sha256((root/name).read_bytes()).hexdigest()}  {name}\n" for name in names]
    safe(root, SUMS).write_bytes("".join(lines).encode())
    print(f"Froze {len(names)} paths from the Git index. Stage {ROSTER} and {SUMS}.")


def integrity(root):
    root = root.resolve()
    names = safe(root, ROSTER).read_text(encoding="utf-8").splitlines()
    expected = set(names)
    check(names == sorted(expected) and SUMS not in expected and ESSENTIAL <= expected,
          f"Invalid roster or absent required files {sorted(ESSENTIAL-expected)}")
    if (root / ".git").exists():
        tracked = indexed(root)
        check(tracked == expected | {SUMS}, f"Roster differs from Git {sorted(tracked ^ (expected | {SUMS}))}")
    listed = {}
    for line in safe(root, SUMS).read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        check(name not in listed and re.fullmatch("[a-f0-9]{64}", digest),
              f"Duplicate or malformed checksum {name}")
        listed[name] = digest
    check(expected == listed.keys(), f"Inventory differs from roster {sorted(expected ^ listed.keys())}")
    for name, digest in listed.items():
        path = safe(root, name)
        check(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
              f"Missing or changed file {name}")
    print(f"{len(names)} paths match the complete release roster and checksums.", flush=True)
    return expected
