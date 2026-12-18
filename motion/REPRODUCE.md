# 复现 · 五臂同步巡航

[项目首页](README.md) · [论文](motion.pdf) · [总索引](../REPRODUCE.md) · [数据与校验](../DATA.md)

## 先核对参考结果

64 个留出场景中，逐级重估在采样点全部通过，固定 140 ns 合并通过 63 个。本项目的具体模型和信息限制见论文。建议对照 [留出样本](results/holdout.csv) · [压力组](results/stress.csv) · [首段证书](results/first_hold.json)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会重算首段有理区间和留出组论文表。

~~~bash
bash tools/check.sh motion base
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。需要可从 PATH 调用的 C++17 编译器。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 23 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/requirements.txt
bash tools/replay.sh motion base
~~~

## 对照原始文件

[下载 motion-base.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-base.zip) 包含 13 份记录，92.9 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-base` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get base ../ref-base
bash tools/replay.sh motion base --data ../ref-base
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py base /path/to/results --data ../ref-base`。将路径换为工具打印的 `Working copy` 下的 `results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion base`。依赖和缓存选项见[统一说明](../REPRODUCE.md#重建论文)。

## 单独检查参考轨迹

`rerun.sh full` 包含早期试验与独立求解器，`new` 重算新主实验、压力组、同次数对照和结构核验。`check` 只基于已经恢复的轨迹重新检查结构与统计。用上面的 `get base` 取得数据后可以执行以下命令，原生脚本的输出写在副本中。

~~~bash
cp -R motion/. ../ref-base/motion/
(cd ../ref-base/motion && bash rerun.sh check)
~~~

`tests/limits.py` 以 DOP853 重放留出试探，`tests/second_solver.py` 核对主段。另见 [64 组留出试验的论文表生成器](paper/holdout.py) 与 [同机重放记录](logs/replay.txt)。旧一轮 `new` 的对照覆盖 5 个压缩档、6,652 个数组、9 张 CSV 和 3 个 JSON，CSV 去除耗时后数值相同。
