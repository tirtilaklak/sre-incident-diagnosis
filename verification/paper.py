"""Build the requested manuscript in isolation and compare all pages to the archived PDF."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple


class Edition(NamedTuple):
    directory: str
    record: str
    sha256: str
    page_count: int


EDITIONS = {
    "1.0": Edition("manuscript", "25697234",
                   "2d7fc2a13a85134a30bcb77b320fb55f25a915c87314bcf2bbae8589a8947b6d", 10),
    "1.1": Edition("manuscript/v1.1", "25703136",
                   "11b1cf2d7ec80e9b20abec0337041c073a68bb38ec65e94ec04748ad9a582f7b", 15),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pages(path, expected=10):
    env = dict(os.environ, LC_ALL="C")
    result = subprocess.check_output(["pdfinfo", path], env=env).decode()
    count, = re.findall(r"^Pages:\s+(\d+)$", result, re.M)
    check(int(count) == expected, f"Expected {expected} pages")
    text = subprocess.check_output(["pdftotext", "-layout", path, "-"], env=env)
    yield "text", digest(text)
    for n in range(1, expected + 1):
        ppm = subprocess.check_output(["pdftoppm", "-r", "120", "-singlefile",
                                       "-f", str(n), "-l", str(n), path], env=env)
        check(ppm.startswith(b"P6") and len(ppm) > 100_000, f"Empty page {n}")
        yield f"page {n}", digest(ppm)


def build(root, files, reference=None, edition="1.0"):
    paper = EDITIONS[edition]
    url = f"https://zenodo.org/api/records/{paper.record}/files/paper.pdf/content"
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        ref = work / "published.pdf"
        if reference:
            shutil.copyfile(reference, ref)
        else:
            subprocess.run(["curl", "--retry", "2", "--max-time", "120", "-fsSL", url, "-o", ref],
                           check=True)
        check(digest(ref.read_bytes()) == paper.sha256, f"Unexpected reference paper for v{edition}")
        print("Published SHA-256", paper.sha256, flush=True)
        for name in files:
            path = Path(name)
            if path.parent == Path(paper.directory) and (path.suffix == ".tex" or path.name == "build.sh"):
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / name, work / name)
        source = work / paper.directory
        subprocess.run(["sh", "build.sh"], cwd=source, check=True)
        rebuilt = source / "paper.pdf"
        print("Clean build SHA-256", digest(rebuilt.read_bytes()))
        original = dict(pages(ref, paper.page_count))
        current = dict(pages(rebuilt, paper.page_count))
        check(len(original) == len(current) == paper.page_count + 1, "Incomplete text or raster comparison")
        for key, value in original.items():
            check(value == current[key], f"Rebuilt {key} differs from v{edition}")
            print(value, key, "matches")
        print(f"Paper v{edition} matches in extracted text and {paper.page_count} rendered pages at 120 dpi.")
