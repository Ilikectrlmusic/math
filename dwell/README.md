# 机械系统短窗标定的通信、信息时序和峰值代价

在一棵树上，每台设备需要在四个最短保持时间内辨识自身参数并恢复静止。研究稿以相邻设备的最坏速度差峰值 $G$ 衡量代价，以静默基准 $S$ 衡量通信带来的改善 $S-G$。比较单向每边一位与可交换实数的两种信息条件。尚未经独立同行评议或硬件验证。

从[模型与静默基准](theory/model.tex)读起，再看[一位编码的等价性](theory/reduction.tex)、[有限信道](theory/channel.tex)与[证书推导](theory/certificates.tex)。数值结果可从 [140 组证书](results/certificates.csv)追溯到[原始有理数解](data/certificates.jsonl)和[验证程序](src/check.py)。[失败记录](research_notes/failures.md)说明抽样表现与最坏情况保证的差别。

## 复核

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
| experiments.stress | data/stress_*.csv.gz 和 results/stress.csv。中断数据仅在历史提交保留，不重复纳入统计。具体见 research_notes/failures.md |
| [五点反例](research_notes/rank_scratch/postest.py) | 复核指定参数的转移轨迹，输出与 [参考记录](logs/transfer_example.txt) 比对。 |

随机种子、样本量、噪声场景和数值容差在 configs/*.json。统计单位为整网，精确二项符号检验按族 Holm 校正。百分位区间为配对均值的重抽样结果。未经新的统计设计，不把后续方案与主要比较混为一组。

## 研究背景

张瑞梅等的 [IEEE Transactions on Cybernetics 论文](https://doi.org/10.1109/TCYB.2026.3721396)讨论分布式事件触发一致性。[同步辨识实验](../motion/)沿用其中的[机械臂参数](../motion/config.json)。本目录单独研究从静止开始的短窗标定，复核数据无需获取第三方论文全文。
