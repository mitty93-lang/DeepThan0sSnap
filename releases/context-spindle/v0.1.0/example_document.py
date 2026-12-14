"""Generate the public demonstration document; no third-party content."""
from pathlib import Path
import sys

def fixture():
    lines=["Mock community-library stock log. Each record tracks a shelf inspection, not personal data.\n"]
    for i in range(132):
        lines.append(f"Record {i+1:03d}: Annex shelf {i%29+1}, review week {i%52+1}. The inventory crew checked labels, measured shelf space, and entered the count on the ledger. No relay locker code appears in this record.\n")
    lines.append("Final inventory addendum: The relay locker code is AMBER-COVE. It applies to the library Annex inventory route only.\n")
    return "".join(lines)

if __name__=="__main__":
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as file:
        file.write(fixture())
