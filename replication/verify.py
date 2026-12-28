"""Independent check of SREGym v4 figures 7 and 8 from a user-supplied PDF."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from io import BytesIO
from fractions import Fraction
from itertools import product
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
PDF_SHA256 = "3e99f9eb63ffac4580734f29042b2993c47183a78c2e7da5c9e6343f36f0f8b3"
COHORT_SHA256 = "abb49fd0acb44aa1d11a5b4f3f7b96f829fce347525929c3ca8a2ac2155a68a9"
ORDER = ("Claude Code", "Stratus-S", "Codex", "Stratus-K")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalize(name):
    return re.sub(r"[-_ ]+", "_", name.strip())


def cohort():
    file = ROOT / "cohort.csv"
    require(hashlib.sha256(file.read_bytes()).hexdigest() == COHORT_SHA256, "Unexpected cohort")
    with file.open(encoding="utf-8") as f:
        lookup = {normalize(r["id"]): (r["group"], r["id"]) for r in csv.DictReader(f)}
    require(Counter(g for g, _ in lookup.values()) == {"Ported":34, "Similar":43, "New":13},
            "Bad cohort grouping")
    return lookup


def colors(page, dpi, content):
    """Locate cells by PDF text coordinates and read their centers in an RGB raster."""
    from PIL import Image
    flags = ["-f", str(page), "-l", str(page)]
    raw = subprocess.check_output(["pdftoppm", *flags, "-singlefile", "-png", "-r", str(dpi), "-"],
                                  input=content)
    raster = Image.open(BytesIO(raw))
    pixels = raster.load()
    xml = subprocess.check_output(["pdftotext", *flags, "-bbox", "-", "-"], input=content)
    words = ET.fromstring(xml).findall(".//{*}word")
    labels, axis, ticks = defaultdict(list), [], {}
    for word in words:
        x, y, r, b = [float(word.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]
        name = word.text
        if x < 233 and 73 < y < 687 and b-y < 6:
            labels[round(y, 1)].append((x, name))
        if 690 < y < 693 and 240 < x < 460:
            axis.append((x, r, name.rstrip("*")))
        if re.fullmatch("[0-3]/3", name):
            ticks[int(name[0])] = (y+b)/2
    axis.sort()
    require([w[2] for w in axis] == ["Claude","Code","Stratus-S","Codex","Stratus-K"],
            "Unexpected x-axis")
    centers = [(axis[0][0]+axis[1][1])/2] + [(x+r)/2 for x,r,_ in axis[2:]]
    require(len(ticks)==4 and len(labels)==90, f"Ticks or rows missing {len(ticks)}, {len(labels)}")

    def patch(x, y):
        u, v = round(x*dpi/72), round(y*dpi/72)
        return Counter(pixels[u+i, v+j] for i,j in product(range(-3,4),repeat=2))

    # Move one point inside either end of the color bar, away from the frame.
    offset = {0: -1, 1: 0, 2: 0, 3: 1}
    legend = {i: patch(472, y + offset[i]).most_common(1)[0][0] for i,y in ticks.items()}
    require(len(set(legend.values())) == 4, "Legend color collision")
    cells = {}
    for y, words in sorted(labels.items()):
        name = normalize(" ".join(s for _,s in sorted(words)))
        require(name not in cells, f"Duplicate {name}")
        values = []
        for x in centers:
            sample = patch(x, y+2.5)
            require(len(sample)==1, f"Non-uniform center at {x},{y}")
            color = next(iter(sample))
            errors = sorted((sum((a-b)**2 for a,b in zip(color,ref)), k)
                            for k,ref in legend.items())
            require(errors[0][0] < 500 and errors[1][0] > 1000,
                    f"Ambiguous cell {name} {color} {errors} {legend}")
            values.append(errors[0][1])
        cells[name] = tuple(values)
    return cells


def table_summaries(content):
    """Check the raw text stream, independently of layout-based table extraction."""
    text = subprocess.check_output(
        ["pdftotext", "-raw", "-f", "7", "-l", "8", "-", "-"], input=content
    ).decode()
    table_rows = [(line[0] == "■", re.findall(r"(\d+\.\d)%", line))
                  for line in text.splitlines() if line.startswith(("□ ", "■ "))]
    require(len(table_rows) == 16, "Expected 16 table rows")
    # Map paper row order to heatmap column order. Tables repeat each agent twice.
    counts = {}
    for i in range(8):
        col = (1, 3, 0, 2)[i//2]
        noise = bool(i % 2)
        for index, denominator, label, column in [
            (i, 270, "All", 0), (8+i, 102, "Ported", 0),
            (8+i, 129, "Similar", 3), (8+i, 39, "New", 6)
        ]:
            marker, rates = table_rows[index]
            require(marker == noise, "Unexpected row order")
            values = []
            for pct in rates[column:column+3]:
                raw = Fraction(pct) * denominator / 100
                k = round(raw)
                # For n <= 270 the possible half-width is under 0.135 count.
                require(abs(raw-k) < Fraction(denominator, 2000), "Inconsistent rate")
                values.append(k)
            require(len(values) == 3, "Expected three rates")
            counts[noise, col, label] = tuple(values)
    return counts


def residual_slots(joint_counts):
    """Enumerate (M only, D only, neither) totals reachable from per-fault E2E cells."""
    allowed = {(0, 0, 0)}
    for joint in joint_counts:
        slots = 3-joint
        per_fault = [(m, d, slots-m-d) for m in range(slots+1) for d in range(slots-m+1)]
        allowed = {(a+m,b+d,c+z) for a,b,c in allowed for m,d,z in per_fault}
    return allowed


def ranges(pair, other, counts):
    d, m, j = counts
    target = (m-j, d-j, 39-m-d+j)
    require(sum(pair) + sum(other) == j, "Joint count mismatch")
    right = residual_slots(other)
    left_margins = set()
    for x in residual_slots(pair):
        if tuple(a-b for a,b in zip(target, x)) in right:
            left_margins.add(x[0])
    require(left_margins, "No joint allocation satisfies all margins")
    lo, hi = min(left_margins), max(left_margins)
    require(set(range(lo,hi+1)) == left_margins, "Disconnected range")
    return dict(pair_joint=sum(pair), pair_M_only_min=lo, pair_M_only_max=hi,
                other_joint=sum(other), other_M_only_min=m-j-hi, other_M_only_max=m-j-lo)


def compare_cells(readings, file=ROOT.parent / "bounds" / "joint.csv"):
    """Compare by the original ID and condition, independent of row order."""
    agents = ("claude", "stratus_s", "codex", "stratus_k")
    columns = [a + suffix for suffix in ("_clean", "_noisy") for a in agents]
    with file.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        require(rows.fieldnames == ["figure_row", "problem_id", *columns], "Bad cell schema")
        expected = {}
        for row in rows:
            fault = row["problem_id"]
            require(None not in row, "Extra column")
            for column in columns:
                key = (fault, column)
                require(key not in expected and row[column] in ("0", "1", "2", "3"),
                        f"Duplicate or invalid cell {key}")
                expected[key] = int(row[column])
    require(len(expected) == 720 and readings.keys() == expected.keys(),
            f"Missing or unexpected cells {readings.keys() ^ expected.keys()}")
    differences = [f"{f}/{c}: reader 1={expected[f,c]}, reader 2={readings[f,c]}"
                   for f, c in sorted(expected) if readings[f,c] != expected[f,c]]
    require(not differences, "Cell disagreement: " + " | ".join(differences))


def analyze(pdf, dpi):
    content = pdf.read_bytes()
    require(hashlib.sha256(content).hexdigest() == PDF_SHA256, "Supply the exact SREGym v4 PDF")
    lookup = cohort()
    tables = table_summaries(content)
    selected = {"faulty_image_correlated", "update_incompatible_correlated"}
    require({name for name in lookup if name.endswith("_correlated")} == selected, "Selection changed")
    require(all(lookup[name][0] == "New" for name in selected), "Incorrect group")
    output = []
    new_fault_rows = []
    readings = {}
    for page in (24, 25):
        noise = page == 25
        matrix = colors(page, dpi, content)
        require(matrix.keys() == lookup.keys(), f"Unmatched IDs: {matrix.keys() ^ lookup.keys()}")
        for name in sorted(matrix):
            label, original = lookup[name]
            for k, v in zip(("claude", "stratus_s", "codex", "stratus_k"), matrix[name]):
                readings[original, k + ("_noisy" if noise else "_clean")] = v
            if label == "New":
                new_fault_rows.append(dict(id=original, noise=noise,
                                           **dict(zip(ORDER, matrix[name]))))
        for column, agent in enumerate(ORDER):
            for group in ("Ported", "Similar", "New", "All"):
                actual = sum(values[column] for name,values in matrix.items()
                             if group == "All" or lookup[name][0] == group)
                expected = tables[noise, column, group][2]
                require(actual == expected, f"{page}, {agent}, {group}: {actual} vs {expected}")
            pair = [matrix[name][column] for name in sorted(selected)]
            rest = [values[column] for name,values in matrix.items()
                    if lookup[name][0] == "New" and name not in selected]
            counts = tables[noise, column, "New"]
            require(len(rest) == 11, "Wrong complement")
            output.append(dict(agent=agent, noise=noise, faulty_image_joint=pair[0],
                               update_incompatible_joint=pair[1], new_D=counts[0],
                               new_M=counts[1], new_joint=counts[2], **ranges(pair, rest, counts)))
    compare_cells(readings)
    sums = {k: sum(r[k] for r in output) for k in output[0] if k not in ("agent","noise")}
    output.append(dict(agent="Combined", noise="both", **sums))
    return output, new_fault_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--dpi", type=int, choices=[240,300,360], default=300)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    main_rows, fault_rows = analyze(args.pdf, args.dpi)
    for filename, rows in [("independent.csv", main_rows), ("new_faults.csv", fault_rows)]:
        file = ROOT / filename
        if args.check:
            with file.open(encoding="utf-8") as f:
                expected = list(csv.DictReader(f))
            require(expected == [{k:str(v) for k,v in r.items()} for r in rows],
                    f"Mismatch in {filename}")
        else:
            with file.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    print("Matched all 720 keyed cells and matched all 32 joint totals.")
    print("Checked both CSVs." if args.check else "Rebuilt both CSVs.")


if __name__ == "__main__":
    main()
