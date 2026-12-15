"""Public metadata / open author copies only, outside the research repository."""

from pathlib import Path
import json, sys, importlib
from concurrent.futures import ThreadPoolExecutor

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parents[1] / "evidence"))
reader = importlib.import_module("open")
reader.D = Path("/tmp/topology-reading")
reader.D.mkdir(exist_ok=True)
codes = "00.1 00.2 03.0 03.1 03.3 05.2 05.5 06.1 06.2 06.3 10.0 12.1 12.4 13.0 14.0 15.0 16.0 17.3 17.7 19.0 19.7 20.5 23.5 24.0 24.12 24.16 26.4".split()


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
