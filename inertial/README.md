# 切换惯性网络中最小干预的瞬态代价

**The Transient Cost of Minimal Intervention in Switched Inertial Networks**

[研究目录](../README.md) · [英文论文](deliverables/00_IEEE_Manuscript.pdf) · [中文论文](deliverables/02_研究论文初稿.pdf) · [复现指南](REPRODUCE.md) · [全部材料](deliverables/)

AI 辅助研究初稿 · 2026 年 12 月 12 日 · 未经同行评议

在采样次数完全相同的前提下，如果调度器尽量少改动其他任务的时隙请求，系统需要承受多大的瞬态？本文给出一个必要下界、与其首项相同的可行策略，以及有限状态控制器达到该精度的算术条件。结果适用于文中定义的二阶矩阵对和相应的采样惯性网络。

## 从一个数值界开始

令 $\delta$ 为相对最低加权改动率的额外预算。对本文指定的采样网络和谱带，当 $\delta$ 从正侧趋近零时，所需最小增益满足

$$
\log G_{\min}(\delta)=\frac{\kappa_G}{\delta}+O(1),\qquad
0.0010898006<\kappa_G<0.0010898008 .
$$

从[区间证书](results/certified.json)的 `kappaGain` 读取两个整数端点，同除以 `scale` 后与[简报](deliverables/01_研究成果简报.pdf)核对。[极值区间](results/curvature.json)和[配对统计](results/validation_stats.csv)分别用于检查解析界和给定分布上的平均表现。涉及更一般切换系统时可接读[转换代价研究](../universal/)。

## 阅读与下载

| 文件 | 用途 |
| --- | --- |
| [01　研究成果简报](deliverables/01_研究成果简报.pdf) | 两页中文导读 |
| [00　IEEE 双栏英文稿](deliverables/00_IEEE_Manuscript.pdf) | 完整主定理、证明、应用与比较 |
| [02　研究论文初稿](deliverables/02_研究论文初稿.pdf) | 中文稿及英文摘要 |
| [03　实验结果与图表](deliverables/03_实验结果与图表.pdf) | 基线、配对统计、消融、失败案例与数值误差 |
| [04　理论推导与证明](deliverables/04_理论推导与证明.pdf) | 分步证明、区间证书与私有随机位扩展 |
| [05　文献调研与创新性分析](deliverables/05_文献调研与创新性分析.pdf) | 近邻比较、初始论文与项目核查 |
| [校验清单](deliverables/SHA256SUMS) | 对上述交付文件作 SHA-256 核验 |

![平均和瞬态模态的分离](figures/modes.png)

## 结果如何理解

- **两个指标要分开看。** 加权改动率是实际改动率乘以信息权重。因果策略权重为 1，完全预知权重为 2。原始实验表报告实际改动率。
- **理论结论有严格条件。** 任意起点约束和扰动增益均须对全部输入及全部固定模态成立。调度器仅看到请求。增长率、瞬态上界、指定轨迹的强迫峰值是三个不同的量。
- **有限状态定理有特定口径。** 只讨论单模态、无外部时钟的确定性时间齐次因果机。计数对象是内部状态，二进制存储位数按状态数的对数增长。
- **平均表现有反例。** 同一充分预算的滚动基线在独立公平请求下平均改动更少，在线放行方案的平均对数峰值更低。较严格滚动策略在该分布的两项均值都更低。研究核心是最坏情形的可证边界。
- **验证范围有限。** 实验均为本地合成计算，未接入控制设备。论文没有真实机器人或真实网络安全试验，也没有宣称对一般非线性欧拉–拉格朗日系统或任意切换对成立。

## 复核入口

| 位置 | 内容 |
| --- | --- |
| [paper/](paper/) | ieee.tex、zh.tex、brief.tex、proof.tex、results.tex、search.tex 及 [BibTeX](paper/references.bib) |
| [src/restart.py](src/restart.py) | 精确保持流、标准形、投影展开、日历和有限界 |
| [src/guard.cpp](src/guard.cpp) | 在线放行、三项删减、所有后缀滚动检查 |
| [experiments/](experiments/) | 证书和实验程序。复现顺序见 [reproduce.sh](reproduce.sh) |
| [实验配置](configs/experiment.json) | 种子段、谱、策略顺序、保持参数和扫描范围 |
| [原始数据](data/) 与 [结果](results/) | 参见 [字段说明](DATA.md) |
| [文献主表](evidence/catalog.csv) | 79 条阅读与核对记录，阅读层级、DOI、贡献、适用性与来源 |

由 AI 助手参与全流程研究与写作，包括文献核查、选题、证明、程序、试验与复核。所有核验在同一计算环境内完成。未经独立人工审查，没有署名、合作、资助、优先权或录用声明。张瑞梅老师的公开论文和项目仅为学术背景。
