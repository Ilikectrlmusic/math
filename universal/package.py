"""Create a self-contained replay bundle and a separate full review archive."""

from pathlib import Path
from hashlib import sha256
import zipfile
import sys

root = Path(__file__).resolve().parent
d = root / "deliverables"
d.mkdir(exist_ok=True)
code = d / "06_实验源代码及复现说明.zip"
complete = d / "研究成果完整包.zip"


def checksum(f):
    return sha256(f.read_bytes()).hexdigest()


def select(where, ext):
    return sorted(
        f
        for f in (root / where).rglob("*")
        if f.is_file() and not f.is_symlink() and f.suffix in ext
    )


def pack(path, files):
    names = []
    with zipfile.ZipFile(
        path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=7
    ) as z:
        for f in sorted(set(files)):
            name = f.relative_to(root).as_posix()
            info = zipfile.ZipInfo("universal/" + name, (2026, 12, 12, 0, 0, 0))
            info.external_attr = (0o100755 if f.suffix == ".sh" else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
            names.append(checksum(f) + "  " + name + "\n")
        info = zipfile.ZipInfo("universal/ARCHIVE_SHA256SUMS", (2026, 12, 12, 0, 0, 0))
        z.writestr(info, "".join(names))
    print(path.name, len(names), "files,", path.stat().st_size, "bytes")


common = [
    root / f
    for f in [
        "README.md",
        "NOTES.md",
        "PROGRESS.md",
        "requirements.txt",
        "config.json",
        "verify_release.py",
        "run.sh",
        "package.py",
        ".gitignore",
    ]
]
common += select("src", {".py", ".cpp"}) + select("tests", {".py"})
common += select("paper", {".tex", ".sty", ".bib", ".sh"})
common += select("evidence", {".py", ".csv", ".bib", ".json"})
pack(code, common)
if "--code-only" not in sys.argv:
    files = select("deliverables", {".pdf"})
    assert len(files) == 6
    extra = select("figures", {".png", ".pdf"}) + select("data", {".npz", ".csv"})
    extra += select("results", {".csv", ".json"}) + select("logs", {".txt", ".md"})
    pack(complete, common + extra + files + [code])
    (d / "SHA256SUMS").write_text(
        "".join(checksum(f) + "  " + f.name + "\n" for f in files + [code, complete])
    )
