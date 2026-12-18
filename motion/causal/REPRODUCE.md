# 复现 · 因果次序与约束图

[项目首页](README.md) · [论文](causal.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

质量比 4 且快速广播时，四臂完全图的极限为 311/672，四臂星形图为 1/2。本项目的具体模型和信息限制见论文。建议对照 [递推核对](results/history.csv) · [全对](results/summary.csv) · [星形](results/hub_summary.csv) · [延迟](results/delay_summary.csv)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。

~~~bash
bash tools/check.sh motion causal
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。确认 NumPy 的 longdouble 精度高于 binary64。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 21 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/causal/requirements.txt
bash tools/replay.sh motion causal
~~~

## 对照原始文件

[下载 motion-causal.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-causal.zip) 包含 125 份记录，72.0 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-causal` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get causal ../ref-causal
bash tools/replay.sh motion causal --data ../ref-causal
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py causal /path/to/results --data ../ref-causal`。将路径换为工具打印的 `Working copy` 下的 `causal/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion causal`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

## 实验分组

| 分组 | 作业与索引 | 主表 |
|---|---|---|
| 全对同步 | [jobs.json](results/jobs.json) | [summary.csv](results/summary.csv) |
| 星形同步 | [hub_jobs.json](results/hub_jobs.json) | [hub_summary.csv](results/hub_summary.csv) |
| 最迟交付 | [delay_jobs.json](results/delay_jobs.json) | [delay_summary.csv](results/delay_summary.csv) |

在 `results/traces` 内按作业号寻找轨迹。各组共 119 个配置、12,134 条运行记录，包含复用的物理参数。检查 [积分差](results/dop853.csv)、[加密步长](results/refine.csv) 与 [配对统计](results/paired.csv)。[实验记录](notes/experiments.md) 给出数据字段及压力条件，[旧版同机重放记录](logs/clean_replay.txt) 记载 146 个结果文件和 4 张图的对照。不同字体和 PDF 元数据会改变图的字节。
