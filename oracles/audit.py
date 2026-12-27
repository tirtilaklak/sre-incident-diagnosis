"""Static, offline-by-default lookup of SREGym mitigation checks. Never imports SREGym."""

import argparse
import ast
import csv
import hashlib
import json
import re
import tarfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

from actions import illustration
from rubric import observation

ROOT = Path(__file__).resolve().parent
CURRENT = "de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97"
V1 = "8e993d4020eb611d13e1e1f254bb837714792316"
HASHES = {
    CURRENT: "99488d8feae26f8f0c922990ac5e2fdfc4888d342226af9d3627e150f967482b",
    V1: "60a1e7dc1d218ab964e27e14cce22d82079216dee019bace8b16658f3a7261be",
}
WEBSITE = "3e1bc26527af5c67a0fc23f74931336043c55b05"
MANIFEST = f"https://raw.githubusercontent.com/SREGym/SREGym-website/{WEBSITE}/public/data/sregym-0508-problems.csv"
COHORT_URL = "https://www.sregym.com/problems/cohorts/sregym-0508"
REG = "sregym/conductor/problems/registry.py"
SETS = "sregym/conductor/problem_sets.py"
APPS = "sregym/service/apps/app_registry.py"


def require(test, message):
    if not test:
        raise ValueError(message)


def members(snapshot):
    paths = {}
    with tarfile.open(snapshot, "r:gz") as tf:
        sha = tf.pax_headers["comment"]
        for m in tf:
            rel = m.name.partition("/")[2]
            if not m.isfile() or not rel.endswith((".py", "/fault.json")) or not rel.startswith("sregym/"):
                continue
            require(rel not in paths, f"Duplicate {rel}")
            paths[rel] = tf.extractfile(m).read()
    return sha, paths


def digest(paths):
    return hashlib.sha256(b"".join(key.encode() + b"\0" + hashlib.sha256(data).digest()
                                   for key, data in sorted(paths.items()))).hexdigest()


def ref(path, node):
    span = f"-L{node.end_lineno}" if node.end_lineno > node.lineno else ""
    return f"{path}#L{node.lineno}{span}"


def one(items, context):
    items = list(items)
    require(len(items) == 1, f"Expected one {context}, found {len(items)}")
    return items[0]


def is_assignment(node, name):
    return isinstance(node, ast.Assign) and any(ast.unparse(t) == name for t in node.targets)


def registry(tree):
    mapping = one((n.value for n in ast.walk(tree) if is_assignment(n, "self.PROBLEM_REGISTRY")), REG)
    rows = {}
    for key, value in zip(mapping.keys, mapping.values):
        if key is None:
            require(ast.unparse(value) == "PORTED_PROBLEMS", "Unexpected dictionary expansion")
            continue
        require(key.value not in rows, f"Duplicate ID {key.value}")
        rows[key.value] = (key, value)
    return rows


def lite(tree):
    value = one((n.value for n in tree.body if is_assignment(n, "SREGYM_LITE_PROBLEMS")), SETS)
    return {n.value: ref(SETS, n) for n in value.elts}


def get_cohort():
    with (ROOT / "cohort_0508.csv").open(encoding="utf-8", newline="") as f:
        ids = [r["problem_id"] for r in csv.DictReader(f)]
    require(len(ids) == len(set(ids)) == 90, "Unexpected 0508 roster")
    return ids


def crosscheck_web(ids):
    with urlopen(COHORT_URL, timeout=30) as response:
        links = re.findall(r'href="/problems/([\w-]+)"', response.read().decode())
    require(sorted(links) == sorted(ids), "Live roster differs from snapshot or site markup changed")


class Source:
    def __init__(self, path, sha):
        self.sha, self.files = members(path)
        require(self.sha == sha, f"Wrong archive for {sha}")
        require(digest(self.files) == HASHES[sha], f"Unexpected source file contents at {sha}")
        self.entries = registry(self.tree(REG))

    @lru_cache(None)
    def tree(self, path):
        return ast.parse(self.files[path], filename=path)

    def extra_ids(self):
        """Read destination IDs of the port definitions and SLO bundles.

        An alias in environment_ports.py reuses an existing destination. None
        of the audit rows should depend on a port or SLO registration.
        """
        found = set()
        for path, data in self.files.items():
            if path.endswith("/fault.json"):
                found.add(json.loads(data)["problem_id"])
            if not path.endswith("/ports.py") or "/problems/apps/" not in path:
                continue
            mapping = one((n.value for n in self.tree(path).body if isinstance(n, ast.AnnAssign)
                           and ast.unparse(n.target) == "SOURCE_PORTS"), path)
            for expr in mapping.values:
                target = expr.value if isinstance(expr, ast.DictComp) else expr
                found.add(ast.literal_eval(target.elts[0]))
        return found

    def symbol(self, path, name):
        for n in self.tree(path).body:
            if isinstance(n, ast.ImportFrom):
                for item in n.names:
                    if (item.asname or item.name) == name:
                        require(not n.level, f"Relative import: {path} {name}")
                        return self.symbol(n.module.replace(".", "/") + ".py", item.name)
            if isinstance(n, ast.ClassDef) and n.name == name:
                return path, n
        raise ValueError(f"Cannot resolve {name} in {path}")

    def method(self, path, cls, name, *, assignment=False):
        """Follow the single parent for inherited constructors, assignments and methods."""
        while True:
            local = next((m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == name), None)
            if local:
                if not assignment or any(is_assignment(n, "self.mitigation_oracle") for n in ast.walk(local)):
                    return path, cls, local
                require(any(isinstance(n, ast.Call) and ast.unparse(n.func) == "super().__init__"
                            for n in ast.walk(local)), f"No super call in {cls.name}")
            parent = one(cls.bases, f"parent of {cls.name}")
            path, cls = self.symbol(path, parent.id)

    def check(self, path, name):
        origin, cls = self.symbol(path, name)
        eval_path, _, method = self.method(origin, cls, "evaluate")
        return ref(eval_path, method)

    def endpoint_factory(self, path, args):
        """The three unscaled apps use AppDefinition's default RecoveryChecks.ENDPOINTS."""
        require(set(args) == {"app_name", "faulty_service"}, "Unexpected selector factory arguments")
        app = args["app_name"]
        apps = self.tree(APPS)
        definition = one((n for n in apps.body if isinstance(n, ast.ClassDef) and n.name == "AppDefinition"), APPS)
        default = one((n for n in definition.body if isinstance(n, ast.AnnAssign)
                       and ast.unparse(n.target) == "recovery_checks"), "recovery default")
        require(ast.unparse(default.value) == "RecoveryChecks.ENDPOINTS", "Unexpected default")
        call = one((n for n in ast.walk(apps) if isinstance(n, ast.Call)
                    and ast.unparse(n.func) == "AppDefinition" and len(n.args) >= 4
                    and app in ast.literal_eval(n.args[3])), app)
        require(len(call.args) == 4 and not any(k.arg == "recovery_checks" for k in call.keywords),
                f"Unexpected custom recovery for {app}")
        mapping = one((n.value for n in self.tree(path).body if is_assignment(n, "RECOVERY_ORACLES")), app)
        return one((v.id for k, v in zip(mapping.keys, mapping.values)
                    if ast.unparse(k) == "RecoveryChecks.ENDPOINTS"), "endpoint factory")

    def resolve(self, entry, registry_source):
        key, factory = entry
        call = factory.body if isinstance(factory, ast.Lambda) else factory
        args = {}
        if isinstance(call, ast.Call):
            name = call.func.id
            require(not call.args or name == "KhaosFaultProblem", "Unexpected positional arguments")
            args = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
        else:
            name = call.id
        path, cls = registry_source.symbol(REG, name)
        # Retired factories are used only to identify the surviving implementation.
        path, cls = self.symbol(path, cls.name)
        init_path, owner, init = self.method(path, cls, "__init__", assignment=True)
        inject_path, _, inject = self.method(path, cls, "inject_fault")
        sites = sorted((n for n in ast.walk(init) if is_assignment(n, "self.mitigation_oracle")),
                       key=lambda n: n.lineno)
        if len(sites) == 2 and name == "IncorrectPortAssignment":
            site = sites[int(args.get("unschedulable", False))]
        elif len(sites) == 2 and name == "DuplicatePVCMounts":
            site = sites[int(args["faulty_service"] != "frontend")]
        else:
            site = one(sites, f"{name} assignment")
        expr = site.value
        if isinstance(expr.func, ast.BoolOp) and name == "WrongServiceSelector":
            oracle = self.endpoint_factory(init_path, args)
        else:
            oracle = expr.func.id
        checks = [oracle]
        if oracle == "CompoundedOracle":
            for child in expr.args[1:]:
                if isinstance(child, ast.Starred):
                    children = one((n.value for n in ast.walk(init)
                                    if is_assignment(n, child.value.id)), "compound child list")
                    checks.extend(c.func.id for c in children.elts)
                else:
                    checks.append(child.func.id)
            require(len(checks) > 1 and not expr.keywords, "Unsupported compound oracle")
        return dict(factory=ast.get_source_segment(registry_source.files[REG].decode(), factory), registry=ref(REG, key), owner=owner.name,
                    assignment=ref(init_path, site), injection=ref(inject_path, inject),
                    checks="|".join(checks),
                    evaluate="|".join(self.check(init_path, check) for check in checks))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def records(current, v1):
    with (ROOT / "cohort_0508.csv").open(encoding="utf-8", newline="") as f:
        groups = {r["problem_id"]: r["group"] for r in csv.DictReader(f)}
    require(set(get_cohort()) == set(v1.entries), "1.0 registry and 0508 cohort differ")
    require(Counter(groups.values()) == {"Ported": 34, "Similar Failures": 43, "New Failures": 13},
            "Check the 0508 group sizes")
    retired = {m.group(1): f"{REG}#L{i}" for i, line in enumerate(current.files[REG].decode().splitlines(), 1)
               if (m := re.fullmatch(r"#   ([\w-]+)", line))}
    lite_ids = lite(current.tree(SETS))
    require(len(lite_ids) == 17 and lite_ids.keys() <= current.entries.keys(), "Check the Lite suite")
    require(not current.extra_ids() & (groups.keys() | lite_ids.keys()), "Check expanded registry entries")
    historical, now = [], []
    for src, roster, rows in [(v1, list(groups), historical),
                              (current, list(dict.fromkeys([*groups, *lite_ids])), now)]:
        for pid in roster:
            active = pid in src.entries
            origin = src if active else v1
            require(active or pid in retired, f"Unaccounted ID {pid}")
            fields = src.resolve(origin.entries[pid], origin)
            rows.append(dict(problem_id=pid, group=groups.get(pid, ""), status="active" if active else "retired",
                             commit=src.sha, registry_commit=origin.sha,
                             retirement="" if active else retired[pid],
                             lite_ref=lite_ids.get(pid, "") if src is current else "", **fields))
            row = rows[-1]
            row.update(observation(row, src is v1))
            case = illustration(row, src is v1)
            proposal, restart, conditions, helpers = case or ("unknown", "unknown", "Not assessed", [])
            locations = []
            for path, method in helpers:
                definition = one((n for n in ast.walk(src.tree(path))
                                  if isinstance(n, ast.FunctionDef) and n.name == method), method)
                locations.append(ref(path, definition))
            row.update(proposal=proposal, restart_alone=restart, conditions=conditions,
                       injector_refs="|".join(locations))
    return historical, now


def counts(rows):
    assigned = Counter(r["checks"] for r in rows)
    return {
        "n": len(rows),
        "plain_MitigationOracle": assigned["MitigationOracle"],
        "plain_AlertOracle": assigned["AlertOracle"],
        "either_plain": assigned["MitigationOracle"] + assigned["AlertOracle"],
        "observations": dict(sorted(Counter(r["category"] for r in rows).items())),
        "restart_assessment": dict(sorted(Counter(r["restart_alone"] for r in rows).items())),
    }


def summarize(v1, current):
    prior = {row["problem_id"]: row for row in v1}
    matched = [row for row in current if row["problem_id"] in prior]
    return {
        "repository": "https://github.com/SREGym/SREGym",
        "v1": V1, "current": CURRENT, "manifest": MANIFEST,
        "interpretation": "Static assignments. No trials, observed passes or validated repair rates.",
        "v1_0508": counts(v1),
        "current_0508_active": counts([r for r in matched if r["status"] == "active"]),
        "current_0508_retired_source": counts([r for r in matched if r["status"] == "retired"]),
        "current_0508_including_retired_source": counts(matched),
        "current_lite": counts([r for r in current if r["lite_ref"]]),
        "lite_0508_overlap": sum(bool(r["lite_ref"]) for r in matched),
        "changed_check_names_including_retired_source": [
            r["problem_id"] for r in matched if r["checks"] != prior[r["problem_id"]]["checks"]
        ],
    }


def fetch(folder):
    """Fetch under a file size cap. Never extract, execute or import downloaded files."""
    folder.mkdir(parents=True, exist_ok=True)
    for sha in (CURRENT, V1):
        path = folder / (sha + ".tar.gz")
        if not path.exists():
            with urlopen(f"https://codeload.github.com/SREGym/SREGym/tar.gz/{sha}", timeout=90) as response:
                data = response.read(30_000_001)
            require(len(data) <= 30_000_000, "Archive exceeds size limit")
            path.write_bytes(data)
    with urlopen(MANIFEST, timeout=30) as response:
        roster = response.read(100_000).decode().splitlines()
    expected = list(csv.reader((ROOT / "cohort_0508.csv").read_text().splitlines()))[1:]
    require(sorted(list(csv.reader(roster))[1:]) == sorted(expected), "Pinned cohort mismatch")


def build(folder):
    current, v1 = (Source(folder / (sha + ".tar.gz"), sha) for sha in (CURRENT, V1))
    return records(current, v1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Fetch pinned archives and verify pinned cohort")
    parser.add_argument("--check-live", action="store_true", help="Also compare IDs with the mutable cohort website")
    parser.add_argument("--cache", type=Path, default=ROOT / ".source")
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.fetch:
        fetch(args.cache)
    if args.check_live:
        crosscheck_web(get_cohort())
    v1, current = build(args.cache)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "v1.csv", v1)
    write_csv(args.out / "current.csv", current)
    summary = summarize(v1, current)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Resolved {len(v1)} historical and {len(current)} later rows including retired source.")


if __name__ == "__main__":
    main()
