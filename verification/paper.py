"""Build a clean copy of the v1.0 manuscript and compare all pages to the archived PDF."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

PUBLISHED = "2d7fc2a13a85134a30bcb77b320fb55f25a915c87314bcf2bbae8589a8947b6d"
URL = "https://zenodo.org/api/records/25697234/files/paper.pdf/content"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pages(path):
    env = dict(os.environ, LC_ALL="C")
    result = subprocess.check_output(["pdfinfo", path], env=env).decode()
    count, = re.findall(r"^Pages:\s+(\d+)$", result, re.M)
    check(int(count) == 10, "Expected ten pages")
    text = subprocess.check_output(["pdftotext", "-layout", path, "-"], env=env)
    yield "text", digest(text)
    for n in range(1, 11):
        ppm = subprocess.check_output(["pdftoppm", "-r", "120", "-singlefile",
                                       "-f", str(n), "-l", str(n), path], env=env)
        check(ppm.startswith(b"P6") and len(ppm) > 100_000, f"Empty page {n}")
        yield f"page {n}", digest(ppm)


def build(root, files, reference=None):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        ref = work / "published.pdf"
        if reference:
            shutil.copyfile(reference, ref)
        else:
            subprocess.run(["curl", "--retry", "2", "--max-time", "120", "-fsSL", URL, "-o", ref],
                           check=True)
        check(digest(ref.read_bytes()) == PUBLISHED, "Unexpected reference paper")
        print("Published SHA-256", PUBLISHED, flush=True)
        for name in files:
            if name.startswith("manuscript/") and (name.endswith(".tex") or name.endswith("/build.sh")):
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / name, work / name)
        source = work / "manuscript"
        subprocess.run(["sh", "build.sh"], cwd=source, check=True)
        rebuilt = source / "paper.pdf"
        print("Clean build SHA-256", digest(rebuilt.read_bytes()))
        original, current = dict(pages(ref)), dict(pages(rebuilt))
        check(len(original) == len(current) == 11, "Incomplete text or raster comparison")
        for key, value in original.items():
            check(value == current[key], f"Rebuilt {key} differs from v1.0")
            print(value, key, "matches")
        print("Paper v1.0 matches in extracted text and 10 rendered pages at 120 dpi.")
