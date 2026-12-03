"""Generate the benchmark conditions B-E and the release/adapter outputs from one source (seniorgate/).

  python tools/build_conditions.py          # (re)build conditions/{B,C,D,E}/<role>, dist/, adapters/
  python tools/build_conditions.py --check  # verify the generated trees are current (exit 1 if not)

Conditions (PREREG §2; one Claude Code plugin per role, loaded with --plugin-dir):
  B  alirezarezvani/claude-skills @ ea7b5ab8, the role-matched skill folder UNCHANGED (fetched once, blob-verified);
     this script only adds the plugin manifest around it.
  C  SeniorGate: seniorgate-core + the role module, with checks/ and hooks. Gate markers are stripped.
  D  Persona only: SKILL.md files with C's names and descriptions; body = the PREREG persona sentence.
  E  C without gates: checks/ and hooks/ removed, and the marked sentences that invoke them removed. All other bytes
     are identical to C (asserted below).

Gate markers in source SKILL.md files: a line `<!-- gate -->` ... `<!-- /gate -->` wraps text that invokes checks or
hooks. C drops only the two marker lines; E drops the whole block.
"""
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC_WT = ROOT / "seniorgate"
SRC = SRC_WT  # (rebound while building) the working tree: source of condition F (SeniorGate 0.4)
OLD_TAG = "seniorgate-v0.3.1"  # source of C, D and E: they are built from this tag, never from the working tree
COND = ROOT / "conditions"
ROLES = {"backend": "backend", "data-engineer": "data engineer", "devops": "DevOps"}  # dir -> persona wording
VERSION = "0.3.1"  # (rebound while building F to 0.4.0)
GATE_OPEN, GATE_CLOSE = "<!-- gate -->", "<!-- /gate -->"
PERSONA = "You are a senior {role} engineer. Apply senior-level judgement, care and rigour to this task."


def old_source(dst: pathlib.Path) -> pathlib.Path:
    """Extract seniorgate/ at OLD_TAG into dst (git archive) and return it."""
    import subprocess
    import tarfile
    import io
    data = subprocess.run(["git", "archive", OLD_TAG, "seniorgate"], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(dst)
    return dst / "seniorgate"


def strip_markers(text: str, keep_gates: bool) -> str:
    out, inside = [], False
    for line in text.splitlines(keepends=True):
        s = line.strip()
        if s == GATE_OPEN:
            inside = True
            continue
        if s == GATE_CLOSE:
            inside = False
            continue
        if inside and not keep_gates:
            continue
        out.append(line)
    assert not inside, "unclosed gate block"
    return "".join(out)


def frontmatter(text: str) -> dict:
    head = text.split("---", 2)[1]
    fm = {}
    for line in head.splitlines():
        if line and not line.startswith(" ") and ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm


def manifest(dst: pathlib.Path, name: str, desc: str):
    write(dst / ".claude-plugin" / "plugin.json",
          json.dumps({"name": name, "version": VERSION, "description": desc}, indent=1) + "\n")


def write(p: pathlib.Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def copy_skill(name: str, dst_skills: pathlib.Path, gates: bool):
    src = SRC / "skills" / name
    for p in src.rglob("*"):
        if p.is_dir() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(src)
        if rel.parts[0] == "checks" and not gates:
            continue
        if p.suffix == ".md":
            write(dst_skills / name / rel, strip_markers(p.read_text(encoding="utf-8"), keep_gates=gates))
        else:
            (dst_skills / name / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst_skills / name / rel)


def build_seniorgate(dst: pathlib.Path, skills, gates: bool):
    manifest(dst, "seniorgate", "SeniorGate: checks and gates for senior-quality engineering work")
    for s in skills:
        copy_skill(s, dst / "skills", gates)
    if gates:
        (dst / "hooks").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SRC / "hooks" / "hooks.json", dst / "hooks" / "hooks.json")


def build_persona(dst: pathlib.Path, skills, role_words: str):
    manifest(dst, "seniorgate", "SeniorGate: checks and gates for senior-quality engineering work")
    for s in skills:
        fm = frontmatter((SRC / "skills" / s / "SKILL.md").read_text(encoding="utf-8"))
        write(dst / "skills" / s / "SKILL.md",
              f"---\nname: {fm['name']}\ndescription: {fm['description']}\n---\n\n{PERSONA.format(role=role_words)}\n")


def build_b(role_dir: str):
    dst = COND / "B" / role_dir
    skill = dst / "skills" / f"senior-{role_dir}" / "SKILL.md"
    if not skill.is_file():
        raise SystemExit(f"condition B source missing: {skill} (fetch it from the pinned commit first)")
    manifest(dst, "claude-skills", "alirezarezvani/claude-skills @ ea7b5ab8 (MIT), loaded unchanged (PREREG §2, B)")


def tree(d: pathlib.Path) -> dict:
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def assert_e_is_c_minus_gates(role_dir):
    c, e = tree(COND / "C" / role_dir), tree(COND / "E" / role_dir)
    for rel, data in c.items():
        if rel.startswith("hooks/") or "/checks/" in rel:
            assert rel not in e, rel
            continue
        if rel.endswith(".md"):
            src = (SRC / "skills" / rel.split("/", 2)[1] / rel.split("/", 2)[2]).read_text(encoding="utf-8")
            assert data.decode() == strip_markers(src, True) and e[rel].decode() == strip_markers(src, False), rel
        else:
            assert e[rel] == data, rel
    assert set(e) <= set(c), set(e) - set(c)


def build(out_root: pathlib.Path):
    """C, D, E from the 0.3.1 tag; F from the working tree."""
    global SRC, VERSION
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        SRC, VERSION = old_source(pathlib.Path(td)), "0.3.1"
        for role_dir, words in ROLES.items():
            skills = ["seniorgate-core", f"seniorgate-{role_dir}"]
            for cond in "CDE":
                d = out_root / cond / role_dir
                if d.exists():
                    shutil.rmtree(d)
            build_seniorgate(out_root / "C" / role_dir, skills, gates=True)
            build_seniorgate(out_root / "E" / role_dir, skills, gates=False)
            build_persona(out_root / "D" / role_dir, skills, words)
        if out_root == COND:
            for role_dir in ROLES:
                assert_e_is_c_minus_gates(role_dir)
    SRC, VERSION = SRC_WT, "0.4.0"
    for role_dir in ROLES:
        d = out_root / "F" / role_dir
        if d.exists():
            shutil.rmtree(d)
        build_seniorgate(d, ["seniorgate-core", f"seniorgate-{role_dir}"], gates=True)  # hooks ship but are inert unless opted in
    SRC, VERSION = SRC_WT, "0.3.1"


def main(argv):
    if "--check" in argv:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            build(pathlib.Path(td))
            stale = [f"{c}/{r}" for c in "CDEF" for r in ROLES
                     if tree(pathlib.Path(td) / c / r) != tree(COND / c / r)]
        print("conditions current" if not stale else f"STALE: {stale}")
        return 1 if stale else 0
    build(COND)
    for role_dir in ROLES:
        build_b(role_dir)
    try:
        import build_adapters  # noqa: E402  (same source -> release plugin + other agents)
    except ImportError:
        build_adapters = None
    if build_adapters:
        build_adapters.main()
    print("built conditions B-E for", ", ".join(ROLES))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    sys.exit(main(sys.argv[1:]))
