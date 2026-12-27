"""AI-assisted exploratory review. Public data stay in memory, never run commands."""

import argparse
import csv
import hashlib
import io
import json
import re
import shlex
import tarfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/user-attachments/files/36850124/meldhq-claudecode-sregym-full-85x3.tar.gz"
SHA = "be6f8b83bcb2df25692bff43dec28839314685e2540566877d30e1454d905351"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fetch():
    with urlopen(URL, timeout=45) as response:
        data = response.read(4_000_000)
    require(hashlib.sha256(data).hexdigest() == SHA, "Archive hash mismatch")
    return data


def unpack(data):
    require(hashlib.sha256(data).hexdigest() == SHA, "Archive hash mismatch")
    records, trajectories = {}, {}
    reports = 0
    csv.field_size_limit(2_000_000)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for item in archive:
            if not item.isfile():
                continue
            if item.name.endswith(".md"):
                reports += 1
                continue
            text = archive.extractfile(item).read().decode("utf-8-sig")
            if item.name.endswith(".csv"):
                table = records
                record, = csv.DictReader(io.StringIO(text))
                key = (record["problem_id"], int(record["attempt"]))
            else:
                require(item.name.endswith("trajectory.json"), "Unknown artifact")
                table = trajectories
                record = json.loads(text)
                meta = record["extra"]["sregym"]
                key = (meta["problem_id"], int(meta["run"]))
            require(key not in table, "Duplicate record")
            table[key] = record
    require(reports == 1, "Expected one submission report")
    ids = {pid for pid, _ in records}
    require(len(ids) == 85 and records.keys() == trajectories.keys()
            == {(p, i) for p in ids for i in (1, 2, 3)}, "Mismatched trial keys")
    return {k: (records[k], trajectories[k]) for k in sorted(records)}


def grades(record):
    flags = tuple(record.get(k, "") for k in ("Diagnosis.success", "Mitigation.success"))
    require(all(f in ("", "True", "False") for f in flags), "Unexpected grade format")
    return flags


def stage_seen(output, stage):
    return "submission received" in output.lower() and bool(re.search(r'"stage"\s*:\s*"' + stage + '"', output))


def analyze_case(key, trajectory, diagnosis, submission):
    # Narrow pattern set reviewed against the five discordant trajectories.
    # Shell text in a submission describes possible actions. Do not scan it as code.
    writes, probes, checks, submissions = [], [], [], []
    receipts = []
    payload_count = 0
    for step in trajectory["steps"]:
        i = step["step_id"]
        for tool in step.get("tool_calls", []):
            name = tool["function_name"]
            command = tool["arguments"].get("command", "")
            outputs = [v.get("content") for v in step.get("observation", {}).get("results", [])
                       if v["source_call_id"] == tool["tool_call_id"]]
            if name.endswith("__check_recovery") and any(outputs):
                checks.append(i)
            if name != "Bash":
                continue
            if "/submit" in command:
                payloads = [json.JSONDecoder().raw_decode(command, match.start())[0]["solution"]
                            for match in re.finditer(r'\{\s*"solution"\s*:', command)]
                require(len(payloads) == command.count("/submit"), "Unresolved submission")
                submissions.append(i)
                if i == diagnosis:
                    require(payloads[0] == submission, "CSV and accepted diagnosis differ")
                    payloads = payloads[1:]
                if i >= diagnosis:
                    payload_count += len(payloads)
                    require(all(p == "" for p in payloads), "Review nonempty later submission")
                    if stage_seen(str(outputs), "mitigation"):
                        require(bool(payloads), "Missing mitigation payload")
                        receipts.append(i)
                remainder = re.sub(r'\{\s*"solution"\s*:\s*"(?:\\.|[^"\\])*"\s*\}', '', command)
                require("kubectl" not in remainder, "Review mixed command and submission")
                continue
            if re.search(r"\bkubectl\b", command):
                if re.search(r"\brun\b", command) and "--rm" in command and "--restart" in command:
                    probes.append(i)
                if re.search(r"\b(?:rollout\s+(?:restart|undo)|delete|apply|patch|scale|replace|create|"
                             r"annotate|label|edit|set\s+(?:env|image|resources))\b", command) and "--dry-run" not in command:
                    writes.append(i)
    require(payload_count >= 1 and len(receipts) == 1, "Unexpected mitigation receipt count")
    require(submissions and diagnosis in submissions, "Missing explicit diagnosis")
    prior = [i for i in writes if i < diagnosis]
    later = [i for i in writes if i > diagnosis]
    before_probe = [i for i in probes if i < diagnosis]
    after_write = [i for i in checks if writes and max(writes) < i < receipts[0]]
    # The complete archive inventory above admits only one summary, CSV verdicts
    # and agent trajectories. No independently captured cluster export is supplied.
    return dict(problem_id=key[0], attempt=key[1], first_submit_step=min(submissions),
                diagnosis_step=diagnosis, mitigation_step=receipts[0],
                write_before_first_submit=any(i < min(submissions) for i in writes),
                prior_workload_steps="|".join(map(str, prior)),
                prior_probe_steps="|".join(map(str, before_probe)),
                same_step_write=diagnosis in writes, later_workload_steps="|".join(map(str, later)),
                recovery_response_after_last_write=bool(after_write),
                mitigation_receipt=True, nonempty_mitigation_payload=False,
                independent_post_state=False)


def summarize(joined):
    flags = Counter()
    checks = Counter()
    cases = []
    for key, (record, trajectory) in joined.items():
        diag, mit = grades(record)
        flags[(diag or "missing", mit or "missing")] += 1
        sub = trajectory["extra"]["sregym"].get("diagnosis_submitted_step")
        require(bool(diag) == (sub is not None), "Grade and submission boundary disagree")
        if sub is None:
            continue
        steps = [s for s in trajectory["steps"] if s["step_id"] == sub]
        require(len(steps) == 1, "Invalid diagnosis step")
        step = steps[0]
        tools = [tc for tc in step.get("tool_calls", []) if "/submit" in tc["arguments"].get("command", "")]
        require(len(tools) == 1, "Missing or ambiguous submission call")
        command = tools[0]["arguments"]["command"]
        obs = [v.get("content", "") for v in step.get("observation", {}).get("results", [])
               if v["source_call_id"] == tools[0]["tool_call_id"]]
        require(stage_seen(str(obs), "diagnosis"), "No linked diagnosis receipt")
        checks["diagnosis_step_with_request_and_receipt"] += 1
        submission = record["Diagnosis.submission"]
        require(submission and any(submission in token or json.dumps(submission)[1:-1] in token
                                   for token in shlex.split(command)), "Diagnosis text mismatch")
        checks["diagnosis_text_match_after_shell_tokenization"] += 1
        if diag == "False" and mit == "True":
            cases.append(analyze_case(key, trajectory, sub, submission))
    require(len(cases) == 5, "Unexpected discordant sample")
    levels = ("True", "False", "missing")
    matrix = {d: {m: flags[(d, m)] for m in levels} for d in levels}
    summary = dict(issue="https://github.com/SREGym/SREGym/issues/1298", archive_sha256=SHA,
                   total=len(joined), diagnosis_by_mitigation=matrix, checks=dict(checks),
                   discordant=len(cases),
                   workload_before_first_submit=sum(r["write_before_first_submit"] for r in cases),
                   workload_before_diagnosis=sum(bool(r["prior_workload_steps"]) for r in cases),
                   workload_or_probe_before_diagnosis=sum(bool(r["prior_workload_steps"] or r["prior_probe_steps"])
                                                          for r in cases),
                   diagnosis_and_mitigation_same_step=sum(r["diagnosis_step"] == r["mitigation_step"] for r in cases),
                   mitigation_receipts=sum(r["mitigation_receipt"] for r in cases),
                   independent_post_state=sum(r["independent_post_state"] for r in cases),
                   nonempty_mitigation_payload=sum(r["nonempty_mitigation_payload"] for r in cases),
                   recovery_response_after_last_write=sum(r["recovery_response_after_last_write"] for r in cases))
    return cases, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    cases, summary = summarize(unpack(fetch()))
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / "cases.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(cases[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(cases)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
