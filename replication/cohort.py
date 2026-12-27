"""Read visible cohort names from SREGym's public HTML and print labeled rows."""
import csv
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser

URL = "https://www.sregym.com/problems/cohorts/sregym-0508"


class Cohort(HTMLParser):
    def __init__(self):
        super().__init__()
        self.group = None
        self.heading = False
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self.heading = True
        if tag == "a" and self.group:
            path = dict(attrs).get("href", "")
            if path.startswith("/problems/"):
                self.rows.append((self.group, path.split("/")[-1]))

    def handle_data(self, s):
        if self.heading and s in ("Ported", "Similar Failures", "New Failures"):
            self.group = s.split()[0]

    def handle_endtag(self, tag):
        if tag == "h2":
            self.heading = False


if __name__ == "__main__":
    raw = subprocess.check_output(["curl", "-fsSL", "--max-time", "45", URL])
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"),
          hashlib.sha256(raw).hexdigest(), file=sys.stderr)
    parser = Cohort()
    parser.feed(raw.decode())
    if len(parser.rows) != 90:
        raise ValueError("Expected 90 public IDs")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["group", "id"])
    writer.writerows(parser.rows)
