# 机械系统短窗标定的通信、信息时序和峰值代价

**阶段冻结，2026-12-15。** 先读 [跨环境交接](../HANDOFF.md) 和 [最后断点](research_notes/NEXT_RANK.md)。当前没有正式论文或审阅包，理论分节是研究手稿。当前版本没有硬件或真实网络试验。

## 恢复与复核

在仓库根目录执行以下命令。默认检查只需 Python 3 标准库、Bash 和系统校验工具。第二项为可选，需安装本目录 requirements.txt，原记录保留不动。

~~~bash
bash dwell/restore_check.sh
bash dwell/restore_check.sh --replay
~~~

下表列出单独运行时的模块。工作目录为 dwell，示例命令为 python3 -m src.check。直接运行各模块通常会写入 data 和 results，建议先复制到独立目录，或使用上面的隔离重放。环境 Python 3.12.14，数值库版本见 requirements.txt。不要设置 PYTHONOPTIMIZE。

| 入口 | 主要证据 |
|---|---|
| src.design → src.check | 分数切面和整数枢轴，独立核验原始与对偶证书。data/certificates.jsonl 含全部有理数解、切面、历史、对偶乘子。results/dominance.csv 比较一位自由试探与共同实数试探 |
| src.timing → src.symbolic | data/timing.jsonl 正时延和噪声充分界。results/symbolic.json 载明空档消除余量多项式系数 |
| experiments.finite → experiments.star | data/alphabet.jsonl、pentagon.json、star.jsonl。有限字母表、混淆图、翻转擦除及固定观测星形博弈。区分闭式全称证明和有限个检验 |
| experiments.soc | 独立锥建模与浮点误差。data/soc.jsonl 含状态、结果、警告及部分不可行状态，不能取代精确证书 |
| experiments.study → experiments.stats | src/policy.py、src/plant.py、baselines/local.py。输入、逐运行和逐节点原始记录在 data/study_*.csv.gz，统计见 results/study.csv、pairs.csv、device.csv |
| experiments.stress | data/stress_*.csv.gz 和 results/stress.csv。失败中断另存 data/failed，不重复纳入统计。具体见 research_notes/failures.md |
| research_notes/rank_scratch/ | 仅探索，无自动纳入结论。postest、posthigh、postmid、postopp 的交接重放位于 logs/transfer_*.txt |

随机种子、样本量、噪声场景和数值容差在 configs/*.json。统计单位为整网，精确二项符号检验按族 Holm 校正。百分位区间为配对均值的重抽样结果。未经新的统计设计，不把后续方案与主要比较混为一组。

## 文献证据不随 PDF 迁移

身份、作者、项目和入口见 [上级证据](../evidence/background/official_profile.md) 及 [早期阅读笔记](../motion/evidence/READING.md)。本目录 literature/queries 保存公开检索的成功或失败响应，logs/query.txt 保留错误。本轮多条 OpenAlex 搜索返回 429。查询命中、下载成功、正文选读、通读严格区分。literature/query.py 会联网并写入文件，只有需要更新查新时才在另一个目录使用。

* 张瑞梅等，[IEEE Transactions on Cybernetics 论文](https://doi.org/10.1109/TCYB.2026.3721396)，[KCL 接收稿](https://kclpure.kcl.ac.uk/ws/files/384840138/Consensus_of_Euler-Lagrange_Multi-Agent_Systems_With_Distributed_Event-Triggered_Communications_Accepted_Version_.pdf)。先前选读，迁移时复查式 (80)、图 2 和五组参数。PDF 的 SHA-256 为 d831587812d01bbb760da1d08c476b1a1553b4234323a8265f14d8572e3ade7e。参数已抄录在 [motion/config.json](../motion/config.json)。原文研究分布式事件触发一致性。本目录以静止短时标定为题，不能把两者直接当成同一控制任务。
* Saberi、Farokhi、Nair，[Bounded Estimation over Finite-State Channels](https://arxiv.org/abs/2003.11954)，取到 v5 并提取文本，尚需深入核读，未登记为通读。PDF 的 SHA-256 为 e91a522e1b26d515b1dec4f8cb4c25e29552c5113a8810f81ec528213f06ab98。后续对照零差错容量和受约束状态估计的适用假设。

未上传第三方全文、登录凭据、机器缓存或虚拟环境。合法开放版本可按链接重新获取。下载版本变化时单独记录。无需外部 PDF 即可复算已有实验。
