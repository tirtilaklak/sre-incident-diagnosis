"""Print a fresh public-source snapshot to stdout. Never update the pinned copy."""
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone

SREGYM = "https://arxiv.org/pdf/2605.07161v4"
SWEOPS = "https://arxiv.org/pdf/2611.06099v1"
BOARD = "https://www.sregym.com/leaderboard"
CONFIGS = [
    ("Stratus", "Claude Sonnet 4.6"),
    ("Stratus", "Kimi K2.5"),
    ("Claude Code", "Claude Sonnet 4.6"),
    ("Codex", "GPT-5.4"),
]


def read_public(url):
    body = subprocess.check_output(["curl", "-fsSL", "--max-time", "90", url])
    return body, dict(url=url, retrieved_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      response_sha256=hashlib.sha256(body).hexdigest())


def tables(pdf):
    pages = subprocess.check_output(["pdftotext", "-layout", "-", "-"], input=pdf).decode().split("\f")
    rates = []
    for number, page_num, size, decimals in [(3, 7, 3, 1), (4, 8, 9, 1), (5, 9, 2, 3), (12, 21, 4, None)]:
        page = pages[page_num-1].split(f"Table {number}:", 1)[1]
        rows = []
        for line in page.splitlines():
            marker = re.search("[□■]", line)
            if not marker:
                continue
            nums = re.findall(r"\b\d+\.\d+\b", line[marker.end():])
            if number in (3, 5):
                nums = nums[:size]
            if len(nums) != size:
                continue
            precisions = [decimals]*size if decimals else [2, 2, 1, 1]
            if any(len(x.split(".")[1]) != n for x, n in zip(nums, precisions)):
                raise ValueError(f"Unexpected precision in table {number}")
            if marker.group() != "□■"[len(rows) % 2]:
                raise ValueError(f"Noise order changed in table {number}")
            rows.append(nums)
            if len(rows) == (4 if number == 12 else 8):
                break
        if len(rows) != (4 if number == 12 else 8):
            raise ValueError(f"Missing rows in table {number}")
        rates.append(rows)
    return [dict(agent=CONFIGS[i//2][0], model=CONFIGS[i//2][1], noise=bool(i%2),
                 table3=rates[0][i], table4=[rates[1][i][j:j+3] for j in (0, 3, 6)],
                 table5=rates[2][i], table12=rates[3][i] if i < 4 else None)
            for i in range(8)]


def leaderboard(html):
    # Decode the public page's embedded JSON as data. Never execute its scripts.
    markers = []
    for literal in re.findall(r'self\.__next_f\.push\((\[.*?\])\)</script>', html):
        chunk = json.loads(literal)
        if chunk[0] == 1 and len(chunk) == 2:
            markers.append(chunk[1])
    text = "".join(markers)
    obj = json.JSONDecoder().raw_decode(text.split('"benchmarks":', 1)[1])[0]
    result = []
    for board in obj:
        entries = []
        for row in board["entries"]:
            item = {k: row[k] for k in ("agent","model","noise","diagPct","mitPct","e2ePct")}
            item["third_party_mark"] = bool(row.get("thirdParty"))
            entries.append(item)
        result.append(dict(id=board["id"], summary=board["summary"],
                           cohort_url="https://www.sregym.com"+board["cohortHref"], entries=entries))
    if "Third-party submissions. Results verified by the SREGym team." not in html:
        raise ValueError("Check leaderboard status legend")
    return result


def capture():
    pdf, sregym = read_public(SREGYM)
    sregym.update(rows=tables(pdf), pages=[7,8,9,21], scenarios=[34,43,13], trials=3)
    _, sweops = read_public(SWEOPS)
    # Manual read from the rendered page. Columns follow the Figure 7b legend.
    sweops.update(page=14, rows=[
        dict(agent="Codex", model="GPT-5.6 Luna", cells=[27,11,8,9]),
        dict(agent="Claude Code", model="Claude-Sonnet-5", cells=[22,4,12,17])])
    html, board = read_public(BOARD)
    board["boards"] = leaderboard(html.decode())
    return dict(sregym=sregym, sweops=sweops, leaderboard=board)


if __name__ == "__main__":
    print(json.dumps(capture(), ensure_ascii=False, indent=2))
