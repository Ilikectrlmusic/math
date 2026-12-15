# 研究迁移检查点 · 2026-12-15

**新接手的 AI 请先读 [HANDOFF.md](HANDOFF.md)**，再到 [dwell 当前项目](dwell/README.md) 和 [最后的数学断点](dwell/research_notes/NEXT_RANK.md)。在 Ubuntu 仓库根目录运行 `bash dwell/restore_check.sh`。本次仅做研究留档与迁移，尚未生成这一阶段的完整论文。

前序机械系统工作在 [motion](motion/README.md)。下方为此前的切换系统研究及其论文入口。

---

# 切换系统在瞬态约束下的最小干预与转换代价

**历史研究稿 · 2026 年 12 月 12 日 · 未经同行评议**

当每个时间区间都要控制放大时，最少的额外干预取决于哪些长期运行阶段值得访问，以及以什么顺序访问。新稿给出一阶变分公式，证明两阶段近似的误差倍数可以无界，并通过有限图的上下界证书及六维一致性算例检验结果。

[研究首页与假设](universal/README.md) · [两页简报](universal/deliverables/01_研究成果简报.pdf) · [英文双栏稿](universal/deliverables/00_IEEE_Manuscript.pdf) · [中文论文](universal/deliverables/02_研究论文初稿.pdf) · [完整审阅包](universal/deliverables/研究成果完整包.zip)

[实验报告](universal/deliverables/03_实验结果与图表.pdf) · [证明附册](universal/deliverables/04_理论推导与证明.pdf) · [近邻文献与内部审稿](universal/deliverables/05_文献调研与创新性分析.pdf) · [复算代码](universal/deliverables/06_实验源代码及复现说明.zip)

新稿位于 [universal/](universal/) 子目录，复算入口为 `cd universal && bash run.sh experiments`。下文及根目录原有材料保留前一版二阶网络研究的独立复算路径。

---

# 切换惯性网络中最小干预的瞬态代价

**The Transient Cost of Minimal Intervention in Switched Inertial Networks**

独立研究初稿 · 2026 年 12 月 12 日 · 未经同行评议

在采样次数完全相同的前提下，如果调度器尽量少改动其他任务的时隙请求，系统需要承受多大的瞬态？本文给出一个必要下界、与其首项相同的可行策略，以及有限状态控制器达到该精度的算术条件。结果适用于文中定义的二阶矩阵对和相应的采样惯性网络。

## 阅读与下载

| 文件 | 用途 |
| --- | --- |
| [01　研究成果简报](deliverables/01_研究成果简报.pdf) | 两页中文导读 |
| [00　IEEE 双栏英文稿](deliverables/00_IEEE_Manuscript.pdf) | 完整主定理、证明、应用与比较 |
| [02　研究论文初稿](deliverables/02_研究论文初稿.pdf) | 中文稿及英文摘要 |
| [03　实验结果与图表](deliverables/03_实验结果与图表.pdf) | 基线、配对统计、消融、失败案例与数值误差 |
| [04　理论推导与证明](deliverables/04_理论推导与证明.pdf) | 分步证明、区间证书与私有随机位扩展 |
| [05　文献调研与创新性分析](deliverables/05_文献调研与创新性分析.pdf) | 近邻比较、初始论文与项目核查 |
| [06　实验源代码及复现说明](deliverables/06_实验源代码及复现说明.zip) | 独立运行的代码、配置、测试及文稿源文件 |
| [完整审阅包](deliverables/研究成果完整包.zip) | 含全部成品、源码、原始数据、失败记录与图表 |
| [校验清单](deliverables/SHA256SUMS) | 对上述交付文件作 SHA-256 核验 |

![平均和瞬态模态的分离](figures/modes.png)

## 结果如何理解

- **两个指标要分开看。** 加权改动率是实际改动率乘以信息权重。因果策略权重为 1，完全预知权重为 2。原始实验表报告实际改动率。
- **理论结论有严格条件。** 任意起点约束和扰动增益均须对全部输入及全部固定模态成立。调度器仅看到请求。增长率、瞬态上界、指定轨迹的强迫峰值是三个不同的量。
- **有限状态定理有特定口径。** 只讨论单模态、无外部时钟的确定性时间齐次因果机。计数对象是内部状态，二进制存储位数按状态数的对数增长。
- **平均表现有反例。** 同一充分预算的滚动基线在独立公平请求下平均改动更少，在线放行方案的平均对数峰值更低。较严格滚动策略在该分布的两项均值都更低。研究核心是最坏情形的可证边界。
- **验证范围有限。** 实验均为本地合成计算，未接入控制设备。论文没有真实机器人或真实网络安全试验，也没有宣称对一般非线性欧拉–拉格朗日系统或任意切换对成立。

## 一键复现

建议在新的副本中运行，脚本按固定文件名重新生成结果。已测试 Linux、Python 3.12.14、g++ 14.2 和单线程 BLAS。安装依赖后数值工作不需要联网。不要启用 Python 的断言禁用选项。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash reproduce.sh
```

- `bash reproduce.sh --numeric` 运行区间证书、符号和枚举核验、网络、半定规划、鲁棒性、施压输入和测试。
- `bash reproduce.sh --archive` 还复算早期两版主实验与全部正式图表。旧版的额外试探日志以快照保存。
- `bash reproduce.sh --pdf` 另编译中英文稿和附件。已有数据时可单独运行 `python -m experiments.plots`、`bash paper/build.sh`。
- PDF 需 TeX Live 的 XeLaTeX、pdfLaTeX、BibTeX、IEEEtran 类与同名文献样式、latex-extra、推荐字体、Noto Serif CJK SC、Noto Sans CJK SC 及 DejaVu Sans Mono。Debian 常用包为 texlive-xetex、texlive-latex-extra、texlive-publishers、texlive-fonts-recommended、fonts-noto-cjk 和 fonts-dejavu-core。以 `kpsewhich IEEEtran.cls` 和 `kpsewhich IEEEtran.bst` 检查安装。若发行版未提供，可安装 [CTAN 的 IEEEtran](https://ctan.org/pkg/ieeetran)。使用期刊模板不表示已投稿。
- 完整仓库含归档与文献证据，在根目录运行 `python package_review.py` 可重新生成交付压缩包。已生成的 LaTeX 表格和矢量图可直接用于编译。

## 复核入口

| 位置 | 内容 |
| --- | --- |
| [paper/](paper/) | ieee.tex、zh.tex、brief.tex、proof.tex、results.tex、search.tex 及 [BibTeX](paper/references.bib) |
| [src/restart.py](src/restart.py) | 精确保持流、标准形、投影展开、日历和有限界 |
| [src/guard.cpp](src/guard.cpp) | 在线放行、三项删减、所有后缀滚动检查 |
| [experiments/](experiments/) | 证书和实验程序。复现顺序见 [reproduce.sh](reproduce.sh) |
| [实验配置](configs/experiment.json) | 种子段、谱、策略顺序、保持参数和扫描范围 |
| [原始数据](data/) 与 [结果](results/) | 参见 [字段说明](DATA.md) 和 [复核记录](PROGRESS.md) |
| [文献主表](evidence/catalog.csv) | 79 条阅读与核对记录，阅读层级、DOI、贡献、适用性与来源 |
| [查新记录](evidence/queries/) | 新增检索的题名、DOI 和日期。查询命中量与阅读量分列 |
| [归档](archive/) 与 [日志](logs/) | 早期两版、正式数值运行与排版记录 |

由 AI 助手参与全流程研究与写作，包括文献核查、选题、证明、程序、试验与复核。所有核验在同一计算环境内完成。未经独立人工审查，没有署名、合作、资助、优先权或录用声明。张瑞梅老师的公开论文和项目仅为学术背景。
