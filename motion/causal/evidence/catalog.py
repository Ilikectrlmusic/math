"""Keep publication metadata and the reading level separate from PDF availability."""

from read_stage import reader, codes, source, base
import json, csv, hashlib
from collections import Counter

remarks = {
    "00.0": "DDID 选择可观测的代价项，多面体不确定性与混合整数表述。",
    "00.5": "arXiv 公开版定理 1、7，按观测建立可调整策略、等价多阶段表示。比 C1 的线性响应更一般。",
    "00.6": "Crossref 建档于 2026-12-04，卷期列 2027-03。仅作信息揭示的后续检索线索。",
    "03.2": "定义 1、定理 1 中用支配集构造近似策略和目标界。C3 在固定顺序上组合首增量。",
    "05.7": "最坏渐近收敛率的动态平均一致估计，目标区别于同步辨识保持时间。",
    "06.0": "仅凭标题定位序贯反馈误差指数，未据此声称双指数机理相同。",
    "08.1": "双层参考模型、动态触发和有向图 EL 协同，强调避免连续传输与 Zeno。",
    "08.3": "张瑞梅等作者稿，假设 1、2，定理 1、2，式 (6)、(21)，仿真图 3–5。理论问题背景与作者核对。",
    "08.4": "图联合连通和有限区间激励，式 (19)、(27)，引理 3、定理 1。参数收敛和事件触发一致性的重要相邻工作。",
    "09.1": "无领导情形的输入饱和与有限时间一致，未核精确条件。",
    "10.13": "arXiv 稿定理 1，锥上极小极大控制，假设一步极值具有线性结构。",
    "10.14": "arXiv 稿定理 1、3，未知系统矩阵符号的极小极大自适应控制与扩展状态。",
    "11.13": "椭球集鲁棒轨迹约束与分布式多智能体优化，关注计算规模。",
    "12.7": "Optimization Online 预印本式 (2.6)–(2.9)、命题 2.2，动态规划与多阶段鲁棒问题对应。",
    "14.3": "仅题名，事件触发 EL 最优一致。未核最优性指标。",
    "15.0": "切换拓扑下异质 EL 的个体代价最优调节，含自适应和鲁棒形式。卷期年份 2015。",
    "17.0": "非均匀有界时变时延和联合连通，领导跟随，有别于物理约束图。",
    "17.1": "采用势函数与自适应技术保持连通并跟随。领导者和 C7 的中心承担不同任务。",
    "18.0": "全状态约束、误差变换、障碍 Lyapunov 函数和连续光滑控制。",
    "18.6": "领导跟随、分段滑模和事件触发的预设性能，2025 年在线，2026 年卷期。",
    "19.6": "题名涉及带宽有限与量化一致性，未核定理、对象与总比特量。",
    "19.9": "离散标量系统的丢包与动态量化，有限比特率渐近一致。",
    "20.0": "半分散最优一致策略章节，仅题名，待核信息结构。",
    "21.0": "集合辨识估计参数变化范围，结合投影自适应律与鲁棒控制。",
}
detail = {"00.5", "03.2", "08.3", "08.4", "10.13", "10.14", "12.7"}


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
        link="https://doi.org/" + doi,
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
            for p in (".", "latency", "roundtrip")
        ):
            print(z["id"], z["doi"])
