"""Public metadata / open author copies only, outside the research repository."""

from pathlib import Path
import json, sys, importlib
from concurrent.futures import ThreadPoolExecutor

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parents[1] / "evidence"))
reader = importlib.import_module("open")
reader.D = Path("/tmp/causal-reading")
reader.D.mkdir(exist_ok=True)
codes = "00.0 00.5 00.6 03.2 05.7 06.0 08.1 08.3 08.4 09.1 10.13 10.14 11.13 12.7 14.3 15.0 17.0 17.1 18.0 18.6 19.6 19.9 20.0 21.0".split()


def source(k):
    n, i = k.split(".")
    return json.loads((base / "queries" / (n + ".json")).read_text())["records"][int(i)]


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for ans in pool.map(
            reader.query,
            [
                (k, source(k)["doi"])
                for k in codes
                if not (reader.D / (k + ".json")).exists()
            ],
        ):
            print(str(ans)[:180], flush=True)
    # Shapiro's repository has moved. Use only the public author's manuscript.
    if not (reader.D / "12.7.pdf").exists():
        link = "https://optimization-online.org/wp-content/uploads/2010/12/2868.pdf"
        content = reader.request(link)
        assert content[:4] == b"%PDF"
        (reader.D / "12.7.pdf").write_bytes(content)
        (reader.D / "12.7.url").write_text(link)
    if not (reader.D / "18.0.oa").exists():
        src = (
            "https://api.openalex.org/works/https://doi.org/10.1109/tnnls.2017.2727223"
        )
        (reader.D / "18.0.oa").write_bytes(reader.request(src))
