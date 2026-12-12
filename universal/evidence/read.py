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


D = Path("/tmp/cycle-papers")
D.mkdir(exist_ok=True)
items = {
    "fluid": "10.1109/cdc.2002.1184668",
    "groot": "10.1017/etds.2017.27",
    "poll": "10.1002/nav.22108",
    "sw25": "10.46298/lmcs-21(2:19)2025",
    "hy26": "10.1016/j.laa.2025.06.024",
    "hd25": "10.1016/j.laa.2024.09.016",
    "edge24": "10.1016/j.isatra.2023.12.027",
    "sched24": "10.1287/moor.2023.1376",
    "cal": "10.1007/s00574-009-0028-6",
    "ergo": "10.1017/etds.2017.142",
    "well": "10.1017/etds.2016.57",
    "flat": "10.1007/s10955-012-0497-7",
    "rot": "10.4064/fm-146-2-189-201",
    "geom": "10.1007/s11856-013-0053-4",
    "opt": "10.1080/14689367.2024.2318200",
    "mort": "10.1002/sapm1970491105",
    "hard": "10.1007/bf01219774",
    "energy": "10.1016/j.ic.2015.03.001",
    "window": "10.1016/j.ic.2015.03.010",
    "entropy": "10.1007/s00224-019-09925-z",
    "queue": "10.1109/cdc.2010.5717885",
    "cones": "10.1080/03081087.2021.1988885",
    "winner": "10.3233/fi-2014-1037",
    "risk": "10.1016/j.geb.2007.07.011",
    "toll": "10.1016/j.tcs.2014.04.021",
    "select": "10.3934/dcds.2018218",
    "games": "10.1016/j.orl.2014.12.003",
    "zero": "10.1090/tran/7659",
    "cone2": "10.1137/090759896",
    "peri": "10.1016/j.amc.2019.05.025",
    "weak": "10.1016/j.ifacol.2025.11.026",
    "synth": "10.1145/2933575.2934513",
}
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as p:
        for o in p.map(query, items.items()):
            print(str(o)[:160], flush=True)
