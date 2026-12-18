# 三轴标定链的文献对照与创新性边界

整理于 2026-12-17。以下是有针对性的题录、摘要和选段核对。没有完成覆盖全部语种、会议、专利和未公开研究的系统查新。手稿的优先性尚未确认。引用的文献没有为本工作背书。

## 逐项对照

| 核对的文献 | 该文研究的对象 | 本稿要另行证明的内容 |
| --- | --- | --- |
| Zhang、Liu、Park、Zeng、Lam，[IEEE Trans. Cybern. 56(12), 6780–6793](https://pubmed.ncbi.nlm.nih.gov/42606974/)，另见 [KCL 机构记录与接收稿](https://kclpure.kcl.ac.uk/portal/en/publications/consensus-of-eulerlagrange-multiagent-systems-with-distributed-ev/) | Euler–Lagrange 多智能体系统中的分布式事件触发通信与一致性。机械臂仿真提供了通信受限下速度协调的应用背景。 | 在简化的独立惯量模型中，任务仅持续四个归一化时间单位，同时要求辨识、保持与制动。每条边发一个符号，优化其可选值数。不能把本文的门槛解释成原文机器人的通信需求。 |
| Yüksel、Başar，[IEEE Trans. Autom. Control 52(6), 1060–1066](https://experts.illinois.edu/en/publications/communication-constraints-for-decentralized-stabilizability-with-/)，[作者所列 PDF](https://tamerbasar.csl.illinois.edu/YukselBasar-TAC-June2007.pdf) | 在不同信息结构、无差错数字信道和有界噪声下研究时不变策略的分散稳定化与估计误差。 | 本稿的容量是单次标定中每条边允许的一个字的字母数。严格改善所需的单次容量无法从渐近速率直接读出。 |
| Nair，[A Nonstochastic Information Theory for Communication and State Estimation](https://arxiv.org/abs/1112.3471) | 无概率假设的不确定量、通信和状态估计。 | 给定动作与同一首斜率，两个增益端点受同一向量命令约束。由此导出的两类严格比较和交替轨迹针对本稿的模型。 |
| Saldi、Yüksel、Linder，[Finite Model Approximations and Asymptotic Optimality of Quantized Policies in Decentralized Stochastic Control](https://arxiv.org/abs/1511.04657) | 通过量化构造有限模型，研究随机团队策略的渐近最优性。 | 这里要求在全部参数上有统一正余量。上界由固定大小的表覆盖完整连续区间，下界须允许一般确定性策略。 |
| Huang、Tan、Yang、Guang，[Comments on Cut-Set Bounds on Network Function Computation](https://arxiv.org/abs/1501.01084) | 重新审视网络函数计算中的割集上界。 | 单边最少字母数与全链共同可行性是两个逻辑命题。本稿用六类联合排除刻画相同入字必须共用后继决策造成的限制。 |
| Cruz-Filipe 等，[Efficient Certified RAT Verification](https://arxiv.org/abs/1612.02353) | 带提示的布尔反证格式与验证。 | 本地求解后保留了只有正编号提示的推导。压缩版移去提示后再检查反向单位传播。文献支撑核验方法，具体有限式和证书都来自本工作。 |

## 研究贡献和复查要点

1. 工作区前序结果已经有标量理论、单跳排列条件和三轴两跳可行表。本次接续把两跳的五字排除闭合到六字，并把单边阈值和联合可行域推到任意有限长路径。早期两跳表保留在 [previous_4_6.json](results/previous_4_6.json)。
2. 三轴路径出现五个单边最低值不能同时达到的现象。末跳七字时，一般策略必须满足的六项联合排除与显式上界相合。可行的 $(4,7,9,7,7)$ 推翻了原先对第四跳更强的猜测。这里的极小性针对集合的逐坐标序。
3. 最值得独立审阅的是两个方向的量词。其一是允许增益辨清后发字、在辨清前必须共用同一增量的时序。其二是从一般策略到末端网格、跨越无容量限制的一层时保留的比较。上界的成对交换只用于充分性。
4. 精确分类针对能否严格改善静默值。它没有求出每套容量的最优峰值，没有给出固定正时延下限、测量噪声下的容量判据，也没有进行硬件试验。文中给出的正时间预算可能很小。

检索采用有限字母表分散控制、无概率通信与估计、零差错网络函数计算、有限时域辨识与最小保持时间等关键词组合。所列资料用于核对模型、指标和证明技术。本稿没有据此断言不存在等价结果。BibTeX 题录在 [references.bib](paper/references.bib)，复验材料不附带第三方论文全文。
