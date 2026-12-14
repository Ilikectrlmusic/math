"""Crossref metadata, open copy status and section-level notes. No publisher text."""

from read_graph import reader, codes, source, base
import json, csv, hashlib
from collections import Counter
from urllib.parse import quote

remarks = {
    "00.1": "定义 3、定理 2 与星形例。仅用于图参数查重。本文不使用其路径距离宽度结论。",
    "00.2": "题名涉及有界扩张类的分布式分解，未核具体复杂度。",
    "03.0": "公开稿定义 1、TD2–TD4。森林闭包、顶点排序着色与删点递推均属已知。",
    "03.1": "有界高度树与树深的书章，列作定义来源线索。",
    "03.3": "树深和子图着色的早期文献，未从题名推断具体定理。",
    "05.2": "作者稿引理 3.1、定理 3.2 式 (8)。以平均度和平均距离控制结构脆弱性，树达上界。",
    "05.5": "记忆项、扰动到一致误差的二范数增益和不重新调参的可扩展性。",
    "06.1": "预印本定理 3，特定高阶协议在拉普拉斯第二特征值实部趋零时的限制，按原假设 A1–A3。",
    "06.2": "预印本定义 1、定理 3.1，规则网络稳态单点方差的尺度律，含动态反馈。",
    "06.3": "公开稿引理 3.1，式 (24) 和附录的输出方差计算。维度及局部反馈对大规模一致性的限制。",
    "10.0": "追逃博弈变体和概率方法的背景书章。",
    "12.1": "查询计划的并行步数与边排序着色，勿与顶点排序着色混同。",
    "12.4": "路径端点同色则中间有更高颜色，优化生成树的顶点排序着色数。",
    "13.0": "异质接收概率、随机混合系统及小增益下的随机串稳定性。",
    "14.0": "概率分布集上的有限时域极小极大滤波，非确定性独立参数盒。",
    "15.0": "期刊公开 PDF 的式 (11)、(13)–(16) 及定理 1，障碍函数与初始跟踪误差区域。",
    "16.0": "题名是有限容量渠道下的非线性观测数据率界，未核具体界。",
    "17.3": "Xueqi Zhang 与 Xianwei Li。事件传输、有时延 EL 无领导一致及小增益分析。同姓异人。",
    "17.7": "约束下的异质 EL 同步及可重构控制，仅检索线索。",
    "19.0": "作者稿命题 2、定理 3 和式 (27)。给定条件下车队受扰时的误差界与通信范围。",
    "19.7": "讨论双向异质车队、领导耦合与规模增大时的稳定性。",
    "20.5": "已清区域保持连通的搜索代价与连通树宽。D6 的连通限制概念相邻，博弈和代价不同。",
    "23.5": "两阶段决策依赖的信息揭示和多面体不确定性。与前一轮目录重合。",
    "24.0": "粒子群优化与含摩擦的机械臂动力学参数辨识。",
    "24.12": "公开稿式 (10)、优化器与表 I，虚拟约束、自碰撞、标定及机械臂验证。",
    "24.16": "遗传算法优化激励，条件数或 Fisher 信息目标，SCARA 双连杆实验。",
    "26.4": "题名涉及确定性共识的轮数下界，未核故障模型和证明。",
}
detail = set("00.1 03.0 05.2 06.1 06.2 06.3 15.0 19.0 24.12".split())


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
            for p in (".", "latency", "roundtrip", "causal")
        ):
            print(z["id"], z["doi"])
