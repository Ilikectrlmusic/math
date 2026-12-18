# 复现 · 邻居通信与试探方向

[项目首页](README.md) · [论文](network.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

36 μs 内，两种方案同为 53 次写入、54 次广播尝试，归一化最坏误差界从至少 16.78 到至多 15.6292926。本项目的具体模型和信息限制见论文。建议对照 [方向证书](results/orientation.json) · [旋转与重排](results/rotated.json) · [配对表](results/design_paired.csv)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。

~~~bash
bash tools/check.sh motion network
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](../requirements.txt)。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 17 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/requirements.txt
bash tools/replay.sh motion network
~~~

## 对照原始文件

[下载 motion-network.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-network.zip) 包含 157 份记录，162.8 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-network` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get network ../ref-network
bash tools/replay.sh motion network --data ../ref-network
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py network /path/to/results --data ../ref-network`。将路径换为工具打印的 `Working copy` 下的 `network/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion network`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

## 关键不等式与数据字段

在上面运行产生的 `network/` 副本内，可以进一步审查。只核验主要不等式时，可依次执行以下脚本。全部断言依赖正常的 Python 模式，请勿使用 -O。

~~~bash
python tests/twins.py
python tests/orientation.py
python tests/rotated.py
python tests/primal.py
~~~

用 OPENBLAS_NUM_THREADS=1 python src/explore.py 可另行重建候选角度和固定权重搜索。角度候选是浮点网格、局部搜索及两项误差平衡的结果。接受条件来自有理区间证明。重放核查命令为 python tests/compare.py /path/to/another/network。干净目录重建结果见 logs/replay.txt，共 176 个结果和图形逐字节相符，另两表去掉耗时后精确一致。跨平台浮点与 PDF 字体栈可能产生差别。MANIFEST.sha256 用于检查本次归档，重新计时后的散列会变化。

| 数据入口 | 含义 |
|---|---|
| config.json，logs/before.sha256 | 五臂物理值与第一批预设。各后续实验的日程另列在 tests/certify.py 的 cases、tests/orientation.py 的 TRIAL 与 tests/rotated.py 的 TUNED。 |
| results/development.csv，development.npz，sweep.csv | 开发试跑和级数扫描。前者包含历史，扫描只存逐例指标。 |
| results/batch.csv，summary.csv，raw_00 至 raw_75 | 第一批完整表与按 id 汇总。编号为同目录的 .npz 文件后缀，root=0 表示静默，其余为 1–5。 |
| results/verified.csv，proof_00 至 proof_44，paired.csv | 可证明日程的实际试验及配对统计。ablation.csv 与 ablation_stats.csv 为前 15 组上九个估计器的重拟合。 |
| results/signs.csv，signs_00 至 signs_03 | 极端符号扰动，按精度从大到小四组。 |
| results/design.csv，design_paired.csv，rot_00 至 rot_24 | 旋转、重排和根的五种对照，含参数角点及确定性符号测试。 |
| results/first_hold.json，certificate.json，cumulative.json，twins.json，rotated.json | 有限尺度上界、不可区分参数和逐步包围。 |
| results/minimax.json，orientation.json，arcs.json | 原次序下各根的极限常数、旋转候选上界和 201 段下界见证。 |
| results/graphs.csv，solver.csv，primal.csv，order_primal.csv | 费用子集枚举、独立积分、直接灵敏度 LP 与顶点核验。 |
| figures，logs，evidence | 矢量 PDF 及 320 dpi PNG、程序输出、文献清单与逐查询记录。 |

轨迹档案的主要字段为 times、command、writes、deviation、obs、initial_obs、peaks、plants、seeds 和 hs。状态偏差前两列为位置减 $Q+tV$，后两列为速度减 $V$。每个更新边界提供带噪观测记录，内部 RK 阶段未逐步落盘。非静默试验另有 attempts 与 delivered。尝试记录的四列为帧序号、超边序号、该类型累计尝试序号和接收者位掩码，底层索引从零起。估计器只用本地带噪历史，附带真实物理参数仅用于仿真和评价。
