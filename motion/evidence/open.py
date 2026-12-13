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
items={
'zhang24':'10.1109/tsmc.2024.3373560','zhang25':'10.1109/tits.2025.3554274','zhang26':'10.1109/tcyb.2026.3721396',
'zoh':'10.1080/00207721.2026.2680478','zero':'10.1002/rnc.70525','el':'10.1002/rnc.7786',
'eld':'10.1002/rnc.6310','rob':'10.1002/rnc.7498','evt':'10.1109/tcyb.2022.3177443',
'inter':'10.1109/cdc.2013.6761059','tac':'10.1109/tac.2019.2930223','track':'10.1109/cdc.2018.8619070',
'ripple':'10.1080/00207170110075342','rips':'10.23919/ccc50068.2020.9189534',
'spline':'10.1137/0705051','spl':'10.1090/tran/6863','obs':'10.1137/25m1728016','dis':'10.23919/acc.2019.8815227',
}
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(query,items.items()):print(str(r)[:165],flush=True)
