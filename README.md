# 网络控制与离散数学

[English](README.en.md) · [成果简报（PDF）](research-brief.pdf) · [论文目录](PAPERS.md) · [按项目复现](REPRODUCE.md) · [本版复算记录](VERIFICATION.md) · [数据与校验](DATA.md) · [BibTeX](CITATION.bib)

本仓库汇集机械臂同步辨识、有限通信条件下的协同控制、切换系统与离散数学研究。重点是刻画控制性能与通信、力矩更新及调度资源之间的理论极限，并提供可复核的证明、算法和实验数据。

**7 个研究项目 · 14 篇论文主稿 · 发布版论文及附册共 26 份 PDF、322 页**

## 研究成果

### [七项研究项目成果简报（PDF）](research-brief.pdf)

8 页中文导读：一页总览，每个项目各一页，包含研究问题、主要结果、关键证据、模型假设和适用边界，附原论文与复现入口。适合首次了解本仓库或进行学术交流。

[在线阅读](research-brief.pdf) · [下载 PDF](https://github.com/Ilikectrlmusic/math/raw/refs/heads/main/research-brief.pdf) · [查看全部 14 篇论文](PAPERS.md)

简报基于研究版本 [v2026.12.18](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18)，单独提供，不计入该历史发布版的 26 份 PDF。

### 论文与研究项目

| 项目 | 研究问题 | 主要成果（限于各论文假设） | 论文与证据 |
|---|---|---|---|
| **[机械臂同步辨识](motion/)** · motion | 已同步的多台欧拉–拉格朗日机械臂如何在限制速度与位置偏差时辨识参数、减少力矩更新？ | 五台双连杆模型、参数扰动 ±5% 时，首段保持 650 ns 有鲁棒可行证书，660 ns 不保证；逐级重估在 64 个新样本中的全程采样检查为 64/64，固定 140 ns 合并基线为 63/64。系统研究时延、图结构与反馈批数。 | [主稿 · 17 页](motion/motion.pdf) · [七篇配套研究](motion/README.md#七项配套研究) · [实验与推导](motion/) · [复现](motion/REPRODUCE.md) |
| **[短窗标定与保持时间](dwell/)** · dwell | 在有限标定窗口和最小输入保持时间下，邻居信息可将最坏速度差降低多少？ | 质量比 4、树深 1 时，静默、一位下行、实数下行的峰值下确界分别为 24/11、27/13、2；给出树深与通信收益的衰减规律，以及单锥优化归约。 | [主稿 · 36 页](dwell/dwell.pdf) · [140 组分数证书](dwell/results/certificates.csv) · [复现](dwell/REPRODUCE.md) |
| **[通信图与同步图](networks/)** · networks | 信息传递关系与实际同步约束不同时，哪些历史必须被传递、容量瓶颈如何影响性能？ | 标量五点环、路径通信、首边二字且后续达到四字门槛时，继续提高后续精度不再降低最优峰值；给出可达性与秩判据、树上联合可行协议及五轴零差错信道反例。 | [主稿 · 37 页](networks/networks.pdf) · [路径容量证书](networks/results/chain.csv) · [复现](networks/REPRODUCE.md) |
| **[三轴机械标定链](relay/)** · relay | 每跳只允许发送一个字母时，严格改善同步性能所需的最小容量能否同时实现？ | 前四跳的单边最小值兼容；五跳首次出现冲突，完整刻画六组逐坐标极小分配；任意有限长度 $d$ 的最少定长位数为 $3d-1$。首个可行构造在质量比 4 时的保证改善量很小。 | [主稿 · 14 页](relay/path.pdf) · [三页简报](relay/brief.pdf) · [证明核验册](relay/audit.pdf) · [141 个公式的反证](relay/results/proofs.csv) · [复现](relay/REPRODUCE.md) |
| **[切换惯性网络](inertial/)** · inertial | 降低调度器的干预频率会付出多大的瞬态放大代价？ | 指定谱带及二阶网络中，额外加权预算 $\delta\to0^+$ 时，$\log G_{\min}(\delta)=\kappa_G/\delta+O(1)$；给出首项系数的区间证书与有限状态控制器的算术条件。 | [英文主稿 · 8 页](inertial/deliverables/00_IEEE_Manuscript.pdf) · [中文简报](inertial/deliverables/01_研究成果简报.pdf) · [区间证书](inertial/results/certified.json) · [复现](inertial/REPRODUCE.md) |
| **[切换系统的最小干预](universal/)** · universal | 一般切换系统中，满足瞬态约束的最小干预与临界阶段的转换代价有什么关系？ | 在构造的 $2k$ 阶段族上，完整优化的一阶系数为 $1/6$，只保留两阶段时升至 $k/6$；并讨论有序历史动力学的变分规律、有限预算上下界及一般矩阵的能力边界。 | [英文主稿 · 10 页](universal/deliverables/00_IEEE_Manuscript.pdf) · [中文简报](universal/deliverables/01_研究成果简报.pdf) · [整数核验](universal/results/oracle.csv) · [复现](universal/REPRODUCE.md) |
| **[线性序比较剖面](orders/)** · orders | 多个全序对同一批对象的两两比较，最多能产生多少种不同记录？ | 有限最大值为 $\min\lbrace m(m-1),2^p\rbrace$；讨论无限集合的分离与拓扑稠密性，对应 [2021 年提出的问题](https://arxiv.org/abs/2104.00292)。主要有限与无限结论附 Lean 4 形式化证明，进一步指定序型的分类未完全形式化。 | [英文主稿 · 7 页](orders/profiles.pdf) · [Lean 4 工程](orders/formal/README.md) · [公理输出](orders/formal/axioms.log) · [复现](orders/REPRODUCE.md) |

机械臂同步辨识系列含 8 篇主稿：除上述主稿外，七项配套研究分别涉及[邻居通信](motion/network/)、[单程时延](motion/latency/)、[双向回传](motion/roundtrip/)、[因果次序](motion/causal/)、[同步约束图](motion/topology/)、[反馈批数](motion/pressure/)和[链式排程](motion/chain/)。每篇均有自己的论文与复现指南；详细题名与下载见[论文目录](PAPERS.md#机械臂同步辨识系列)。

## 下载与复现

| 资源 | 用途 |
|---|---|
| [完整论文合集 · 10.2 MiB](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/math-papers.zip) | 发布版 26 份 PDF、322 页。解压打开 `index.html`，支持离线阅读并试算五跳消息容量。 |
| [发布版源码 ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip) | 证明、代码、证书及轻量参考结果，无需下载 Git 历史。 |
| [数据与分包下载](DATA.md) | 原始机械臂轨迹、额外 LRAT 证明、校验值及已知数据缺口。 |
| [逐项目复现指南](REPRODUCE.md) | 依赖环境、运行命令、完整枚举、数值复算、Lean 核验及论文重建。 |
| [本版复算记录](VERIFICATION.md) | 同环境重算的范围、文件一致性结果与未覆盖事项。 |
| [引用信息](CITATION.bib) · [版本发布](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18) | 主稿的 BibTeX 与固定版本；引用数值时请同时注明假设及相应表格行。 |

### 快速核验

在 Linux 或 WSL 的源码根目录运行以下命令。需要 Python 3.12、Bash、GNU Coreutils 和 diffutils，无需额外数据或第三方 Python 包。

~~~bash
bash tools/check.sh
~~~

该命令核验分发文件、论文目录及链接，并运行部分精确证书与对照检查；预期末行是 `Offline checks passed.`。逐项目核验和全量复算的范围见[复现索引](REPRODUCE.md)，快速检查不等同于独立验证全部定理。

## 研究状态与适用边界

全部为 AI 辅助研究稿，尚未经独立同行评议或真实硬件验证。期刊模板不表示已投稿或录用，数学结论与数值保证只适用于各自声明的模型和条件。

- **理论与仿真：** 最坏情形峰值、相对静默的改善量和样本均值不可混为一谈。见[短窗标定负结果](dwell/research_notes/failures.md)和[双图标定配对实验](networks/results/refinement.csv)。
- **形式化核验：** 见[线性序 Lean 声明](orders/formal/README.md)及[三轴链局部引理与反证重放](relay/REPRODUCE.md)。物理模型到离散问题的归约仍需独立审阅。
- **数据可追溯性：** 有限轨迹仅覆盖所列参数和采样时刻；[反馈批数数据恢复](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑)与[十五点排程笔记重建](motion/chain/notes/finite.md)记录历史缺失与重建范围。
