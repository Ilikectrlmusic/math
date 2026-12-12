"""Retrieve public metadata, record availability. Third-party PDFs are only held outside the project."""

from search import request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, quote
import json, hashlib, subprocess

D = Path("/tmp/mathlit")
D.mkdir(exist_ok=True)
dois = {
    "peak": "10.1109/rcar.2018.8621632",
    "switch": "10.1109/tac.2024.3440348",
    "tier": "10.1109/rtss62706.2024.00025",
    "constr": "10.1016/j.automatica.2016.05.015",
    "hard": "10.1016/j.ejcon.2024.101056",
    "repair": "10.1016/j.tcs.2014.04.021",
    "dead": "10.1016/j.nahs.2016.03.001",
    "shield": "10.4204/eptcs.305.7",
    "gain": "10.1016/0167-6911(92)90064-y",
    "rtas": "10.1109/rtas68450.2026.00011",
    "overshoot": "10.1109/acc.1997.612008",
    "shuffled": "10.1016/j.automatica.2022.110434",
}


def query(x):
    name, doi = x
    links = []
    ab = ""
    try:
        meta = json.loads(request("https://api.crossref.org/works/" + quote(doi, safe="/")))[
            "message"
        ]
        (D / (name + ".json")).write_text(json.dumps(meta))
        ab = meta.get("abstract", "")
    except Exception as e:
        print(name, str(e))
    try:
        rec = json.loads(request("https://api.openalex.org/works/https://doi.org/" + doi))
        if rec.get("abstract_inverted_index"):
            ab = " ".join(
                v
                for j, v in sorted(
                    (j, v) for v, ps in rec["abstract_inverted_index"].items() for j in ps
                )
            )
        for l in rec["locations"]:
            if l.get("pdf_url"):
                links.append(l["pdf_url"])
            if "arxiv.org/abs/" in (l.get("landing_page_url") or ""):
                links.append(
                    l["landing_page_url"].replace("http:", "https:").replace("/abs/", "/pdf/")
                )
    except Exception:
        pass
    if not ab:
        try:
            rec = json.loads(
                request(
                    "https://api.semanticscholar.org/graph/v1/paper/DOI:"
                    + doi
                    + "?fields=title,abstract,openAccessPdf"
                )
            )
            ab = rec.get("abstract") or ""
            if rec.get("openAccessPdf", {}).get("url"):
                links.append(rec["openAccessPdf"]["url"])
        except Exception:
            pass
    if ab:
        (D / (name + ".abs")).write_text(ab)
    for link in dict.fromkeys(links):
        try:
            content = request(link)
            if content[:4] != b"%PDF":
                continue
            path = D / (name + ".pdf")
            path.write_bytes(content)
            (D / (name + ".url")).write_text(link)
            subprocess.run(
                ["pdftotext", "-layout", str(path), str(D / (name + ".txt"))], check=True
            )
            return name, link, "pdf"
        except Exception:
            continue
    return name, "abstract length", len(ab), links


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(query, dois.items()):
            print(r, flush=True)
