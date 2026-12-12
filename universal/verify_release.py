"""Audit rendered artifacts, the source bibliography and per-run data offline."""

from pathlib import Path
import re, sys, csv, hashlib, subprocess, json
import zipfile

p = Path(__file__).resolve().parent


def main():
    df = list(csv.DictReader((p / "evidence/catalog.csv").open()))
    bib = (p / "paper/references.bib").read_text()
    entries = {e.split("{", 1)[1].split(",")[0]: e for e in bib.split("@") if e.strip()}
    assert len(entries) == len(df) == len(set(r["doi"].lower() for r in df))
    for row in df:
        entry = entries[row["key"]]
        assert row["doi"].lower() in entry.lower()
        assert "year = {" + row["date"][:4] + "}" in entry
    print(len(df), "unique DOI matched and years consistent")
    for i, (f, name) in enumerate(
        zip(
            ["ieee", "brief", "zh", "results", "proof", "search"],
            ["Unreviewed", "两个长期", "切换", "核验", "定理", "创新"],
        )
    ):
        (pdf,) = list((p / "deliverables").glob(f"{i:02}_*.pdf"))
        text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"]).decode()
        assert name.lower() in text.replace(" ", "").lower(), f
        assert "[?]" not in text and "??" not in text and "\ufffd" not in text
        sizes = [len(x.strip()) for x in text.split("\f") if x.strip()]
        print(pdf.name, len(sizes), "pages, shortest text", min(sizes))
        assert min(sizes) > 90
        log = p / "paper" / (f + ".log")
        if log.exists():
            assert not re.search(
                r"^(?:!|Overfull|Missing character|LaTeX Warning:.*undefined)",
                log.read_text(),
                flags=re.M,
            )
    for path in sorted((p / "deliverables").glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            print("Checked", path.name, len(z.namelist()), "members")
    if "--manifest" in sys.argv:
        for row in (p / "deliverables/SHA256SUMS").read_text().splitlines():
            sha, file = row.split("  ", 1)
            assert (
                hashlib.sha256((p / "deliverables" / file).read_bytes()).hexdigest()
                == sha
            )
        print("Archive hashes match.")


if __name__ == "__main__":
    main()
