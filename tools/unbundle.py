"""Write many files from one bundle text (authoring helper, not part of the benchmark).

Format: a line '=== relative/path ===' starts a new file; following lines are its content.
Usage: python tools/unbundle.py <root_dir> <bundle_file>
"""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
text = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
cur, buf, n = None, [], 0


def flush():
    global n
    if cur is not None:
        p = root / cur
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(buf), encoding="utf-8", newline="\n")
        n += 1


for line in text.splitlines(keepends=True):
    m = re.match(r"^=== (.+?) ===\s*$", line)
    if m:
        flush()
        cur, buf = m.group(1), []
    else:
        buf.append(line)
flush()
print(f"wrote {n} files under {root}")
