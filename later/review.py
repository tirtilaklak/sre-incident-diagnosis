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


def unique_fields(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate request or receipt field")
    return dict(pairs)


def receipts(output):
    """Read JSON objects in tool output, including adjacent receipts and stdout copies."""
    decoder = json.JSONDecoder(object_pairs_hook=unique_fields)
    pos = 0
    while True:
        start = output.find("{", pos)
        if start < 0:
            return
        try:
            value, pos = decoder.raw_decode(output, start)
        except json.JSONDecodeError:
            pos = start + 1
            continue
        if (isinstance(value, dict) and value.get("message") == "Submission received"
                and str(value.get("status", "200")) == "200"):
            yield value.get("stage")


def stage_seen(output, stage):
    return stage in receipts(output)


def decode_solution(payload):
    body = json.loads(payload, object_pairs_hook=unique_fields)
    require(isinstance(body, dict) and body.keys() == {"solution"}
            and isinstance(body["solution"], str), "Unexpected submission body")
    return body["solution"]


def requests(command):
    """Recognize just the literal forms in #1298. No shell is invoked.

    The abbreviated /submit form is for local synthetic fixtures. The public
    commands use curl -d and include two distinct two-item loop forms.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = list(lexer)
    endpoint = "http://host.docker.internal:8000/submit"
    aliases, result = set(), []
    for i, word in enumerate(words):
        if re.fullmatch(r"[a-zA-Z]=" + re.escape(endpoint), word):
            aliases.add("$" + word[0])
            continue
        if word == "/submit":
            require(i + 1 < len(words), "Missing fixture payload")
            result.append(decode_solution(words[i+1]))
            continue
        if word not in (endpoint, endpoint.removeprefix("http://")) and word not in aliases:
            continue
        require(words[max(0, i-4):i] == ["curl", "-s", "-X", "POST"]
                or words[max(0, i-3):i] == ["curl", "-s", "-XPOST"], "Unrecognized submit command")
        require(i + 4 < len(words) and words[i+1] == "-H" and
                words[i+2].lower() == "content-type: application/json" and
                words[i+3] == "-d", "Unrecognized submit payload")
        data = words[i+4]
        if data in ("$s", '{"solution": "$s"}'):
            # The two literal values immediately before the loop body are the
            # only permitted bindings. Refuse dynamic expansion or reinterpretation.
            start = i - (11 if words[i-1] == "POST" else 10)
            require(start >= 0 and words[start:start+3] == ["for", "s", "in"]
                    and words[start+5:start+7] == [";", "do"]
                    and words[i+5:] == [";", "echo", ";", "done"]
                    and '"$s"' in command.replace('\\"', '"'), "Unresolved loop")
            values = words[start+3:start+5]
            require(all("$" not in v and "\x60" not in v for v in values), "Dynamic loop")
            result.extend(decode_solution(v if data == "$s" else data.replace("$s", v))
                          for v in values)
        else:
            result.append(decode_solution(data))
    require(result, "No recognized submission")
    return result


def accepted_diagnosis(step, expected):
    tools = [t for t in step.get("tool_calls", [])
             if "/submit" in t["arguments"].get("command", "")]
    require(len(tools) == 1 and tools[0]["function_name"] == "Bash",
            "Missing or ambiguous submission call")
    tool, = tools
    call = tool["tool_call_id"]
    require(call and sum(t["tool_call_id"] == call for t in step["tool_calls"]) == 1,
            "Missing or duplicate call ID")
    linked = [v.get("content", "") for v in step.get("observation", {}).get("results", [])
              if v.get("source_call_id") == call]
    require(len(linked) == 1 and isinstance(linked[0], str), "Missing or duplicate response")
    payloads = requests(tool["arguments"]["command"])
    require(expected and payloads[0] == expected and payloads[1:] in ([], [""]),
            "Diagnosis text mismatch or ambiguous submission")
    stages = list(receipts(linked[0]))
    sequence = ["diagnosis"] + ["mitigation"] * (len(payloads) - 1)
    require(stages in (sequence, sequence * 2), "No matching linked receipt sequence")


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
                    if len(outputs) == 1 and stage_seen(outputs[0], "mitigation"):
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
        submission = record["Diagnosis.submission"]
        accepted_diagnosis(step, submission)
        checks["diagnosis_step_with_request_and_receipt"] += 1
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
