# 复现 · 双向回传与团队规模

[项目首页](README.md) · [论文](roundtrip.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

质量比 9、单程时延比 0.65 时，两臂精确值为 24611/57920，五臂及以上静默最优。本项目的具体模型和信息限制见论文。建议对照 [有理系数](results/certificate.json) · [两臂任务](results/jobs.json) · [汇总](results/summary.csv) · [积分核对](results/replay.csv)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。

~~~bash
bash tools/check.sh motion roundtrip
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。确认 NumPy 的 longdouble 精度高于 binary64。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 21 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/roundtrip/requirements.txt
bash tools/replay.sh motion roundtrip
~~~

## 对照原始文件

[下载 motion-roundtrip.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-roundtrip.zip) 包含 314 份记录，175.0 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-roundtrip` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get roundtrip ../ref-roundtrip
bash tools/replay.sh motion roundtrip --data ../ref-roundtrip
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py roundtrip /path/to/results --data ../ref-roundtrip`。将路径换为工具打印的 `Working copy` 下的 `roundtrip/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion roundtrip`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

## 数据索引

| 路径 | 含义 |
|---|---|
| src/oracle.py、tests/identity.py、tests/cube.py | Z 的闭式构造、势函数图、直接优化以及精确运算。结果为 identity、potential、cube、decay 表 |
| src/teams.py、tests/teams.py、tests/windows.py、tests/three.py | X、Y 的参数分配、时序验证和小团队放宽问题，结果为 team_*、windows、three、four |
| src/envelope.py、src/budget.py、tests/certificate.py、tests/corners.py | T–W 的解析计算、严密系数认证与端点 LP |
| src/analysis.py、src/experiments.py、src/run_all.py | 基线初始输入、双关节仿真与全部主任务。results/jobs.json 的索引为任务号，runs.csv 为逐例数据，summary.csv 为聚合 |
| src/noise.py、src/guard.py | 短割线扫描与留出消融。noise_runs.csv、guard_runs.csv 的 idx 对应各自前缀的轨迹文件 |
| results/trace_*.npz、noise_*.npz、guard_*.npz | P 是物理系数，time 是各段右端点，force、state、obs、noise、peaks 为实际力矩、真实状态、速度读数、误差和两轴历史峰值。leader 为排序索引，五臂静默时未使用。estimate 为最终系数 |
| tests/replay.py、src/figures.py | 不同动力学求解器重放、配对统计、PDF 与 320 dpi PNG 图 |
| [修正前的对照包](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/pilot-records.zip) | 修正前的历史版本、失败轨迹和反例。以正文指向的最终脚本为准 |
| evidence | 书目、来源和阅读范围。历史检索脚本不参与数值流程。公共稿件临时存于仓库外 |

[物理轨迹审计](tests/archive.py) 另查 58,944 条记录的命令、观测和峰值。按 [实验记录](notes/experiments.md) 分开主组、噪声组及余量组。
