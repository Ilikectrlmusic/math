"""Build the two local review bundles, with an explicit allow-list and integrity checks."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import csv
import re
import os

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
OUT = Path("deliverables")
SMALL = OUT / "06_实验源代码及复现说明.zip"
FULL = OUT / "研究成果完整包.zip"
pdfs = sorted(OUT.glob("0[0-5]_*.pdf"))
assert len(pdfs) == 6 and all(p.read_bytes().startswith(b"%PDF") for p in pdfs)


def allowed(*directories):
    return {
        p
        for name in directories
        for p in Path(name).rglob("*")
        if p.is_file()
        and not p.is_symlink()
        and "__pycache__" not in p.parts
        and p.suffix.lower() in {
            ".py", ".sh", ".json", ".txt", ".cpp", ".md", ".npz", ".csv", ".svg",
            ".png", ".pdf", ".tex", ".bib", ".sty", ".sha256",
        }
        and not (name == "paper" and p.suffix == ".pdf")
    }


def write(destination, files):
    with ZipFile(destination, "w", compression=ZIP_DEFLATED, compresslevel=7) as z:
        for p in sorted(files):
            entry = ZipInfo("math/" + p.as_posix(), date_time=(2026, 12, 12, 0, 0, 0))
            entry.external_attr = (0o100755 if p.suffix == ".sh" else 0o100644) << 16
            z.writestr(entry, p.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        for p in files:
            assert z.read("math/" + p.as_posix()) == p.read_bytes()
    print(destination, len(files), destination.stat().st_size)


def audit_sources():
    bib = Path("paper/references.bib").read_text()
    keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    records = list(csv.DictReader(Path("evidence/catalog.csv").open()))
    assert len(records) == len(keys) == len({r["doi"].lower() for r in records}) == 79
    assert keys == {r["key"] for r in records}
    for r in records:
        assert r["doi"].lower() in bib.lower(), r["key"]
    for f in Path("paper").glob("*.tex"):
        for group in re.findall(r"\\cite\{([^}]+)\}", f.read_text()):
            assert set(group.split(",")) <= keys, (f, group)


if __name__ == "__main__":
    audit_sources()
    docs = {Path(s) for s in ("README.md", "PROGRESS.md", "DATA.md", "requirements.txt", "reproduce.sh")}
    core = allowed("src", "experiments", "configs", "tests", "paper") | docs
    write(SMALL, core)
    extended = allowed("evidence", "figures", "archive", "data", "results", "logs")
    write(FULL, core | extended | set(pdfs) | {SMALL, Path("package_review.py")})
    (OUT / "SHA256SUMS").write_text("".join(
        sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n" for p in pdfs + [SMALL, FULL]
    ))
