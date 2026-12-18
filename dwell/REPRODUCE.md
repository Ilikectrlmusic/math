# 短窗标定的复验

[项目首页](README.md) · [论文](dwell.pdf) · [复现索引](../REPRODUCE.md)

## 证书与完整实验

在仓库根目录先执行第一行。只需 Python 3.12 标准库、Bash、GNU Coreutils 和 diffutils。其余命令用于完整复算，脚本保留原记录。

~~~bash
bash dwell/restore_check.sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r dwell/requirements.txt
bash dwell/restore_check.sh --replay
~~~

第一步核对 140 份有理数证书、56 个解析等式、6 个严格分离、原始记录数及异常表。另行重放五点转移反例，由 [exhibits.py](paper/exhibits.py) 从归档数据重作论文图表。全量复算在 `dwell/replay/run-…` 下生成日志、原始记录和汇总，自动逐字节比较五组精确解。

脚本末尾给出可复制的严格比对命令。若在仓库根目录运行，用 `python3 dwell/compare_replay.py <脚本打印的绝对路径>`。比较 [data](data/) 与 [results](results/) 下的全部 26 份文件，只跳过 gzip 容器头并排除两个锥优化记录中的 `solver_seconds`。跨平台复算可能因浮点舍入、求解器状态或数值库而不能逐字节匹配，需结合原始残差审阅。

## 结果与代码对照

下表列出单独运行时的模块。工作目录为 dwell，示例命令为 python3 -m src.check。直接运行各模块通常会写入 data 和 results，建议先复制到独立目录，或使用上面的隔离重放。环境 Python 3.12.14，数值库版本见 requirements.txt。不要设置 PYTHONOPTIMIZE。

| 入口 | 主要证据 |
|---|---|
| src.design → src.check | 分数切面和整数枢轴，独立核验原始与对偶证书。data/certificates.jsonl 含全部有理数解、切面、历史、对偶乘子。results/dominance.csv 比较一位自由试探与共同实数试探 |
| src.timing → src.symbolic | data/timing.jsonl 正时延和噪声充分界。results/symbolic.json 载明空档消除余量多项式系数 |
| experiments.finite → experiments.star | data/alphabet.jsonl、pentagon.json、star.jsonl。有限字母表、混淆图、翻转擦除及固定观测星形博弈。区分闭式全称证明和有限个检验 |
| experiments.soc | 独立锥建模与浮点误差。data/soc.jsonl 含状态、结果、警告及部分不可行状态，不能取代精确证书 |
| experiments.study → experiments.stats | src/policy.py、src/plant.py、baselines/local.py。输入、逐运行和逐节点原始记录在 data/study_*.csv.gz，统计见 results/study.csv、pairs.csv、device.csv |
| experiments.stress | data/stress_*.csv.gz 和 results/stress.csv。中断记录另存于 [pilots 包](../DATA.md#早期对照)，不重复纳入统计。具体见 [失败记录](research_notes/failures.md) |
| [五点反例](research_notes/rank_scratch/postest.py) | 复核指定参数的转移轨迹，输出与 [参考记录](logs/transfer_example.txt) 比对。 |

随机种子、样本量、噪声场景和数值容差在 configs/*.json。统计单位为整网，精确二项符号检验按族 Holm 校正。百分位区间为配对均值的重抽样结果。未经新的统计设计，不把后续方案与主要比较混为一组。

## 论文与判读

在仓库根目录运行 `bash tools/papers.sh dwell`。入口为 [dwell.tex](paper/dwell.tex)，直接引入 [theory/](theory/) 的 11 节推导。图表由 [dominance.csv](results/dominance.csv) 和 [pairs.csv](results/pairs.csv) 生成。全量复算与排版互相独立。

- [证书表](results/certificates.csv) 每行对应质量比、深度、共同首输入开关和每边一位开关。`gain_lb` 与 `gain_ub` 夹住最优改善量。`attainable_peak_inf` 由静默值减可行改善量得到。
- [分离表](results/dominance.csv) 的 `ratio_lb` 是自由一位下界除以共同实数上界。`advantage_certified=1` 代表前者严格较大。
- [时延表](results/timing.csv) 的 `step` 是层间时间增量，`tau` 是单边交付预算。`fraction` 衡量正等待后保留的改善量比例。
- [压力表](results/stress.csv) 中 `certificate` 留空表示该条件下未引用充分界。`above_S` 以名义静默值加 $10^{-9}$ 为阈值。另见[失败记录](research_notes/failures.md)。
