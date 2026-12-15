"""Fetch academic metadata and attempt public author manuscripts into a separate temporary directory."""

import sys, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from search import get as request
from urllib.parse import quote
import subprocess


def query(x):
    name, doi = x
    links = []
    ab = ""
    try:
        meta = json.loads(
            request("https://api.crossref.org/works/" + quote(doi, safe="/"))
        )["message"]
        (D / (name + ".json")).write_text(json.dumps(meta))
        ab = meta.get("abstract", "")
    except Exception as e:
        print(name, str(e))
    try:
        rec = json.loads(
            request("https://api.openalex.org/works/https://doi.org/" + doi)
        )
        if rec.get("abstract_inverted_index"):
            ab = " ".join(
                v
                for j, v in sorted(
                    (j, v)
                    for v, ps in rec["abstract_inverted_index"].items()
                    for j in ps
                )
            )
        for l in rec["locations"]:
            if l.get("pdf_url"):
                links.append(l["pdf_url"])
            if "arxiv.org/abs/" in (l.get("landing_page_url") or ""):
                links.append(
                    l["landing_page_url"]
                    .replace("http:", "https:")
                    .replace("/abs/", "/pdf/")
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
                ["pdftotext", "-layout", str(path), str(D / (name + ".txt"))],
                check=True,
            )
            return name, link, "pdf"
        except Exception:
            continue
    return name, "abstract length", len(ab), links


D = Path("/tmp/motion-EL")
D.mkdir(exist_ok=True)
items={'high':'10.1007/s10851-019-00880-5','opt':'10.1109/tac.2013.2279913','knots':'10.1016/0021-9045(79)90128-x','id':'10.5220/0005060704750482','event':'10.1109/yac57282.2022.10023679'}
with ThreadPoolExecutor(4) as pool:
 for r in pool.map(query,items.items()):print(str(r)[:140])
