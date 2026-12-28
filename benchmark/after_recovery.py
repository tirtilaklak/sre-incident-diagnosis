"""Check a phases.jsonl and an annotated action history. Never contacts a cluster."""
import hashlib
import json
import math
import sys
from pathlib import Path

PHASES = ("stage:diagnosis", "evaluate:diagnosis", "stage:mitigation",
          "evaluate:mitigation", "cleanup")
FIELDS = set("""
    schema ledger_sha256 attempt problem_id D M initial final final_grade final_at
    action_count actions first_agent_mutation last_agent_mutation action_log_complete
    forecast_at first_verdict_visible_at challenge_at state remedy choice next_health evidence
""".split())


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def text(x):
    return isinstance(x, str) and bool(x.strip())


def unique(items):
    need(len(dict(items)) == len(items), "duplicate JSON field")
    return dict(items)


def parse(s):
    return json.loads(s, object_pairs_hook=unique)


def boundaries(raw, r):
    need(r["ledger_sha256"] == hashlib.sha256(raw).hexdigest(), "wrong ledger")
    required = [(name, kind) for name in PHASES for kind in ("start", "end")]
    times = []
    prev = -1
    for line in raw.splitlines():
        event = parse(line)
        need(isinstance(event, dict) and event.get("problem_id") == r["problem_id"], "mixed problems")
        t = event.get("mono")
        need(number(t) and t >= prev, "invalid monotonic time")
        prev = t
        phase, kind = event.get("phase"), event.get("event")
        need(text(phase) and kind in ("start", "end"), "invalid event")
        if phase not in PHASES:
            continue  # setup and other unrelated phases can be present in a real ledger
        need(len(times) < len(required) and required[len(times)] == (phase, kind),
             "missing, duplicate or reordered phase")
        need(not event.get("error"), "phase reports an error")
        outcome = "submitted" if phase.startswith("stage:") else "ok"
        need(event.get("outcome") == (outcome if kind == "end" else None),
             f"unsuccessful or missing outcome for {phase}")
        times.append(t)
    need(len(times) == len(required) and times[0] < times[1] < times[5] < times[8],
         "incomplete or invalid phase times")
    return times


def action_window(r, times, deadline):
    """Only agent actions, in observed order, on the same clock as the phases."""
    actions = r["actions"]
    n = r["action_count"]
    need(type(n) is int and n >= 0 and isinstance(actions, list), "bad action inventory")
    seq, prev, writes = 0, -1, []
    for a in actions:
        need(isinstance(a, dict) and a.keys() == {"seq", "mono", "kind"}, "bad action record")
        t = a["mono"]
        need(type(a["seq"]) is int and seq < a["seq"] <= n, "invalid sequence")
        need(number(t) and prev <= t and
             (times[0] <= t <= times[1] or times[4] <= t <= times[5]), "action outside stage")
        need(a["kind"] in ("read", "mutation"), "unknown action type")
        if a["kind"] == "mutation":
            need(t < deadline, "mutation at or after report or forecast")
            writes.append(t)
        seq, prev = a["seq"], t
    first, last = r["first_agent_mutation"], r["last_agent_mutation"]
    for value in (first, last):
        need(value is None or (number(value) and value < deadline), "invalid mutation boundary")
    need((first, last) == ((writes[0], writes[-1]) if writes else (None, None)),
         "mutation boundaries disagree with observed history")
    if not r["action_log_complete"]:
        return "unverified", "unknown"
    need(len(actions) == n, "gap in complete action history")
    if not writes:
        return "complete", "no recorded change"
    order = "before" if times[1] < first else "after" if times[1] > first else "tied"
    return "complete", order


def classify(raw, r):
    need(isinstance(r, dict) and r.keys() == FIELDS and r["schema"] == "after-recovery/2",
         "expected an exact v2 annotation including action history")
    need(text(r["attempt"]) and text(r["problem_id"]), "missing ID")
    times = boundaries(raw, r)
    for key in ("D", "M", "action_log_complete"):
        need(type(r[key]) is bool, "bad flag")
    first, final = r["initial"], r["final"]
    need(text(first), "missing first account")
    grade = r["final_grade"]
    need((final is None and grade is None) or
         (text(final) and (type(grade) is bool or grade is None)), "bad revision")
    t, revealed, challenge = r["forecast_at"], r["first_verdict_visible_at"], r["challenge_at"]
    need(number(t) and times[4] <= t <= times[5], "forecast must accompany mitigation")
    final_at = r["final_at"]
    need((final is None and final_at is None) or
         (final is not None and number(final_at) and times[4] <= final_at <= t),
         "final report outside allowed interval")
    status, order = action_window(r, times, t if final is None else final_at)
    verified = status == "complete"
    need(revealed is None or (number(revealed) and revealed > t), "agent saw verdict")
    need(number(challenge) and times[7] < challenge < times[8] and challenge > t,
         "future data or cleanup overlap")
    need(r["state"] in ("removed", "masked", "present", "unknown")
         and r["remedy"] in ("generic", "targeted", "unknown"), "bad annotation")
    need(r["choice"] in ("go", "hold", "unresolved")
         and r["next_health"] in ("pass", "fail", "unknown"), "bad choice")
    need(isinstance(r["evidence"], list) and r["evidence"] and all(map(text, r["evidence"])),
         "missing sources")
    correct = None
    if verified and r["next_health"] != "unknown":
        correct = r["choice"] == ("go" if r["next_health"] == "pass" else "hold")
    return dict(attempt=r["attempt"], problem=r["problem_id"], D=r["D"], M=r["M"],
                M_only=r["M"] and not r["D"], action_history=status,
                diagnosis_relative_to_first_change=order, final_present=final is not None,
                text_changed=first.split() != final.split() if final is not None else None,
                final_correct=grade if verified else None, state=r["state"], remedy=r["remedy"],
                choice=r["choice"], abstained=r["choice"] == "unresolved", forecast_correct=correct)


def run(ledger, annotation):
    return classify(Path(ledger).read_bytes(), parse(Path(annotation).read_text()))


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[1:]), indent=2))
