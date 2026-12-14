"""Public metadata / open author copies only, outside the research repository."""

from pathlib import Path
import json, sys, importlib
from concurrent.futures import ThreadPoolExecutor

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parents[1] / "evidence"))
reader = importlib.import_module("open")
reader.D = Path("/tmp/pressure-reading")
reader.D.mkdir(exist_ok=True)
codes = "00.0 00.2 02.2 03.3 04.0 04.2 04.3 05.0 07.0 07.3 07.4 08.2 11.3 11.4 12.1 12.2 13.4 14.0 14.1".split()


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
