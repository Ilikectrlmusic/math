"""Render a curated metadata snapshot. No access to third-party manuscripts is needed."""

import json, hashlib, csv, re
from pathlib import Path

D = Path("/tmp/cycle-papers")
root = Path(__file__).resolve().parent
paper = root.parent / "paper"
notes = {
    "fluid": (
        "单机两类工件有限缓冲，设置费用、积压与需求损失的流体优化，摘要说明采用动态规划。",
        "驻留切换费的直接邻域。会议年份取自会议题名，公开记录未给完整日期。",
    ),
    "poll": (
        "公开稿定理2.1、2.2的折扣值连续性问题，涉及库存容量与固定订购费用。",
        "比较容量、固定费用与折扣目标。",
    ),
    "groot": (
        "公开稿定理1讨论基态旋转向量的紧性及附加条件下的连通性。",
        "比较裸旋转集边界与本文的时序执行约束。",
    ),
    "zero": (
        "公开稿定理2按旋转集的面刻画测度支撑。",
        "局部常值最优面的支撑结构有先例。",
    ),
    "cal": (
        "定义14的 Mañé 势与 Peierls 屏障，核读邻域、轨道长度及子作用定义。",
        "有向代价理论先例。本文取非负余量的有限路径下确界，另加多坐标区间约束。",
    ),
    "well": (
        "定义1.1及定理1.2讨论双势阱的零温 Gibbs 测度选择。",
        "双井、屏障与选择已有基础。本文目标是预算放宽时的最小改动。",
    ),
    "ergo": (
        "第2节最大遍历平均及优化测度。",
        "支撑价格与最优面，长期平均部分的已有框架。",
    ),
    "opt": (
        "公开稿定理1在局部常值、有理内点条件下给出约束纤维内周期测度稠密性。",
        "本文需控制首阶误差、历史拼接和所有子区间。",
    ),
    "rot": (
        "定理3.4和3.5，有限型子移位的旋转向量多面体及周期逼近。",
        "均值约束的几何基础。",
    ),
    "energy": (
        "定理2、3，多能量博弈的有限记忆决定性及未知初始信用判定。",
        "比较信用约束和逐窗反射。",
    ),
    "window": (
        "一维固定窗口与有界窗口章节，时间限制下的平均收益。",
        "窗口长度与区间累计超额是两个不同参数。",
    ),
    "winner": ("定义3.5的双方轮流选字与胜利子移位。", "允许自由与强制选择的博弈先例。"),
    "queue": (
        "公开长稿引理1、2，虚队列的近似约束满足和漂移。",
        "块树标量化的漂移工具。",
    ),
    "mort": (
        "三阶整数矩阵集零乘积判定的不可解性。",
        "只引用此原始不可判定定理，本文另作稳定共轭矩阵对归约。",
    ),
    "sw25": (
        "定理6.5及6.9讨论随机窗口平均收益的阈值问题。",
        "对照随机性与固定、可变窗口期限。",
    ),
    "hy26": (
        "公开稿定理2.6及算法3.1，闭合树与多面体相结合计算联合谱半径。",
        "与本文的全部边势证书及控制树目标相区分。",
    ),
    "hd25": (
        "公开稿定理22、29等关于谱半径、最大 Lyapunov 指数的连续性。",
        "本文的扰动估计需要沿特定相位逐段计费。",
    ),
    "sched24": (
        "公开稿第3节，逼近性、后悔最小化与凸凹问题。",
        "价格与向量控制思想相关，不直接约束所有瞬态。",
    ),
    "weak": (
        "摘要提及用线性规划或 LMI 与多 Lyapunov 函数求稳定所需平均驻留时间。",
        "长期驻留与本文每个子区间的上界不同。",
    ),
    "edge24": ("摘要描述基于切换边的平均持续驻留时间。", "对照边依赖驻留约束。"),
}
earlier = "z01 z08 z11 asarin kozyakin12 hyper12 shield local percost constr dom12 karp".split()


def snapshot():
    db = list(csv.DictReader((root.parents[1] / "evidence/catalog.csv").open()))
    db = [x for x in db if x["key"] in earlier]
    ref = (root.parents[1] / "paper/references.bib").read_text()
    (root / "prior.bib").write_text(
        "\n".join(
            "@" + line.strip() + "\n"
            for line in ref.split("@")
            if line and line.split("{", 1)[1].split(",")[0] in earlier
        )
    )
    for k, (c, q) in notes.items():
        j = json.loads((D / f"{k}.json").read_text())
        clean = lambda x: x.title() if x.isupper() else x
        auth = " and ".join(
            clean(a["family"]) + ", " + clean(a["given"]) for a in j["author"]
        )
        dt = (
            [2002]
            if k == "fluid"
            else j.get("published-print", j["published"])["date-parts"][0]
        )
        e = D / f"{k}.pdf"
        url = "https://doi.org/" + j["DOI"]
        db.append(
            dict(
                key=k,
                level="公开稿相关章节核读" if e.exists() else "摘要核读",
                contribution=c,
                relation=q,
                doi=j["DOI"],
                title=" ".join(re.sub("<[^>]+>", "", j["title"][0]).split()).replace(
                    "‐", "-"
                ),
                authors=auth,
                journal=(
                    "Logical Methods in Computer Science"
                    if k == "sw25"
                    else j["container-title"][0]
                ),
                date="-".join(map(str, dt)),
                volume=21 if k == "sw25" else j.get("volume", ""),
                issue=2 if k == "sw25" else j.get("issue", ""),
                pages="19:1-19:41" if k == "sw25" else j.get("page", ""),
                url=url,
                read_source=e.with_suffix(".url").read_text() if e.exists() else url,
                source_pdf_sha256=(
                    hashlib.sha256(e.read_bytes()).hexdigest() if e.exists() else ""
                ),
            )
        )
    with (root / "catalog.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(db[0]))
        w.writeheader()
        w.writerows(db)


def render():
    out = (root / "prior.bib").read_text()
    for r in csv.DictReader((root / "catalog.csv").open()):
        k = r["key"]
        if k in earlier:
            continue
        typ = "inproceedings" if k in ["queue", "fluid"] else "article"
        fields = {
            "author": r["authors"],
            "title": "{" + r["title"].replace("3 × 3", r"3 $\times$ 3") + "}",
            "year": r["date"][:4],
            "volume": r["volume"],
            "number": r["issue"],
            "pages": r["pages"].replace("-", "--"),
            ("booktitle" if k in ["queue", "fluid"] else "journal"): r["journal"],
            "doi": r["doi"],
            "note": r"\href{" + r["url"] + r"}{\nolinkurl{" + r["doi"] + "}}",
        }
        out += (
            "@"
            + typ
            + "{"
            + k
            + ",\n"
            + "".join("  " + a + " = {" + b + "},\n" for a, b in fields.items() if b)
            + "}\n\n"
        )
    (paper / "references.bib").write_text(out.rstrip() + "\n")
    queries = [json.loads(x.read_text()) for x in (root / "queries").glob("*.json")]
    hits = [r for q in queries for r in q["records"]]
    print(
        len(queries),
        "queries,",
        len(hits),
        "items,",
        len(set(x["doi"] for x in hits)),
        "unique DOI,",
        out.count("@"),
        "references",
    )


if __name__ == "__main__":
    import sys

    if "--snapshot" in sys.argv:
        snapshot()
    render()
