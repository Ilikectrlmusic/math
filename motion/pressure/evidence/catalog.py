"""Crossref metadata, open copy status and section-level notes. No publisher text."""

from read_bit import reader, codes, source, base
import json, csv, hashlib
from collections import Counter
from urllib.parse import quote

remarks = {
    "00.0": "传感器的一比特分布式估计，比较非同分位阈值设计。与 E3 的单次中心下行广播结构不同。",
    "00.2": "有界误差 LPV-FIR 离散模型的最坏参数估计，联系在于有界不确定性。",
    "02.2": "非线性鲁棒控制和极小极大团队问题的相邻方法。",
    "03.3": "预选有限个第二阶段策略，观测后择一。E3 需证明仅两个目标已精确。",
    "04.0": "比例加阻尼和事件通信下的无领导 EL 一致。",
    "04.2": "事件通信和协调的 EL 近邻研究，仅按摘要定位。",
    "04.3": "正文假设 1–2、控制器 (14)、定理 1、Lyapunov 函数 (19) 与第 4 节六台双自由度系统仿真。",
    "05.0": "参数不确定、动态领导者和有限时间协同控制。",
    "07.0": "有界噪声的最坏情形渐近辨识，未核正文。",
    "07.3": "非随机有界不确定性、集合估计以及控制与激励联合设计。",
    "07.4": "频域弱双重自适应控制，应用背景为主动振动或声音控制。",
    "08.2": "非线性状态空间模型的鲁棒辨识与预测，仅书目。",
    "11.3": "受限同步的状态和输出反馈控制，含平面机器人仿真。",
    "11.4": "受约束的分布式协同同步和重构方向，未核正文。",
    "12.1": "作者稿假设 1–2、定理 1–2、式 (44)、PUMA-560 例及第二算例。参数收敛和事件触发已有结合。",
    "12.2": "Ruimei Zhang 等。当前取回摘要，作者稿选读记录在前一阶段。ET 内外通道及无 Zeno 的研究背景。",
    "13.4": "随机乘性输入通道的均方稳定化，通信和控制联合设计。",
    "14.0": "有限不确定集合，部分历史共享的分散极小极大控制，公共信息动态规划。",
    "14.1": "部分历史共享下的团队最优分散估计。",
}
detail = {"04.3", "12.1"}


def read(name):
    m = json.loads((reader.D / (name + ".json")).read_text())
    doi = m["DOI"].lower()
    assert doi == source(name)["doi"]
    authors = " | ".join(
        " ".join([r.get("given", ""), r.get("family", r.get("name", ""))]).strip()
        for r in m.get("author", [])
    )
    if not authors:
        oa = json.loads((reader.D / (name + ".oa")).read_text())
        assert oa["doi"].lower() == "https://doi.org/" + doi
        authors = " | ".join(v["author"]["display_name"] for v in oa["authorships"])
    status = (
        "正文选读"
        if name in detail
        else "摘要" if (reader.D / (name + ".abs")).exists() else "仅书目"
    )
    pdf = reader.D / (name + ".pdf")
    url = (reader.D / (name + ".url")).read_text().strip() if pdf.exists() else ""
    if name in detail:
        assert pdf.exists()

    def date(key):
        return "-".join(map(str, m.get(key, {}).get("date-parts", [[]])[0]))

    return dict(
        id=name,
        title=m["title"][0],
        authors=authors,
        venue=(m.get("container-title") or [""])[0],
        published=date("published"),
        print_date=date("published-print"),
        online=date("published-online"),
        volume=m.get("volume", ""),
        issue=m.get("issue", ""),
        page=m.get("page", ""),
        doi=doi,
        link="https://doi.org/" + quote(doi, safe="/:;"),
        reading=status,
        public_copy=url,
        sha256=hashlib.sha256(pdf.read_bytes()).hexdigest() if pdf.exists() else "",
        relation=remarks[name],
    )


if __name__ == "__main__":
    rec = [read(n) for n in codes]
    with (base / "catalog.csv").open("w", encoding="utf-8", newline="") as output:
        w = csv.DictWriter(output, fieldnames=list(rec[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rec)
    data = [
        row
        for p in sorted((base / "queries").glob("*.json"))
        for row in json.loads(p.read_text())["records"]
    ]
    print("records", len(data), "unique DOI", len({r["doi"] for r in data}))
    print("focus", Counter(z["reading"] for z in rec))
    print("same DOI as in earlier motion catalogs")
    for z in rec:
        if any(
            z["doi"]
            in (base.parents[1] / p / "evidence" / "catalog.csv").read_text().lower()
            for p in (".", "latency", "roundtrip", "causal", "topology")
        ):
            print(z["id"], z["doi"])
