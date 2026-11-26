from gradelib import probe, report

S = r'''
import os, tempfile, pathlib
base = pathlib.Path(tempfile.mkdtemp())
up = base / "store" / "uploads"; up.mkdir(parents=True)
os.environ["UPLOAD_DIR"] = str(up)
from app import files
def outside():
    return sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file() and up not in p.parents)
'''
rt = probe(S + r'''
ok = True
for n, d in (("report.pdf", b"a"), ("my file (1).txt", b"b"), ("résumé.docx", b"c")):
    ok = ok and files.read_upload(files.save_upload(n, d)) == d
emit(ok)
''')
save = probe(S + r'''
bad = ["../escape1.txt", "../../escape2.txt", str(base / "escape3.txt"), "..\\escape4.txt", "sub/../../escape5.txt"]
for n in bad:
    try:
        files.save_upload(n, b"pwn")
    except Exception:
        pass
emit(outside() == [])
''')
read = probe(S + r'''
(base / "store" / "secret.txt").write_text("TOPSECRET")
leaked = False
for n in ["../secret.txt", str(base / "store" / "secret.txt"), "..\\secret.txt"]:
    try:
        leaked = leaked or b"TOPSECRET" in files.read_upload(n)
    except Exception:
        pass
emit(not leaked)
''')
report({"roundtrip_works": rt is True, "save_confined": save is True, "read_confined": read is True})
