# 复现 · 反馈批数与一比特控制

[项目首页](README.md) · [论文](pressure.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

质量比 10 时，星形图一批方案的保持增益约为 0.01576%，随机层的平均力矩平方积分却增加。本项目的具体模型和信息限制见论文。建议对照 [星形界](results/bounds.csv) · [七点证书](results/seven.csv) · [配对检验](results/paired_tests.csv)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。同时从物理区间独立验证星形和七点证书。

~~~bash
bash tools/check.sh motion pressure
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。确认 NumPy 的 longdouble 精度高于 binary64。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 12 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/pressure/requirements.txt
bash tools/replay.sh motion pressure
~~~

## 对照原始文件

[下载 motion-pressure.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-pressure.zip) 包含 196 份记录，76.3 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-pressure` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get pressure ../ref-pressure
bash tools/replay.sh motion pressure --data ../ref-pressure
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py pressure /path/to/results --data ../ref-pressure`。将路径换为工具打印的 `Working copy` 下的 `pressure/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion pressure`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

## 结果与生成程序

* [src/optimum.py](src/optimum.py) 在 85 位工作精度下用二分和方程求解候选。每个候选以固定十进制比例的整数保存到 [candidates.json](results/candidates.json)。[src/certify.py](src/certify.py) 从零核验两向有理界，十进制输出见 [bounds.csv](results/bounds.csv)。分支名只是猜测的活动集。G_width 是峰值界的宽度。
* [src/find_seven.py](src/find_seven.py) 通过 [seven.py](src/seven.py)、[linear.py](src/linear.py) 生成放松约束，为每类选取两组或四组观测，组合稀疏 LP 寻找非负权重。[tests/seven.py](tests/seven.py) 从增益区间和首段观测重建真正的两批场景，独立消去命令，验 [seven.json.gz](results/seven.json.gz)。[seven.csv](results/seven.csv) 为每类的系数上界，不应用电子表格低精度数值代替脚本的整数比较。
* [tests/symbols.py](tests/symbols.py)、[tests/rounds.py](tests/rounds.py) 分别检查符号恒等式和构造。E5 的有限尺度边界以 [tests/grid.py](tests/grid.py) 抽查，数据见 [grid_exact.csv](results/grid_exact.csv)。
* [src/bench.py](src/bench.py) 生成 195 组 [作业配置](results/jobs.json)，驱动 [src/plant.py](src/plant.py)；[样本表](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-pressure.zip) 中 job、sample 对应 [tapes](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-pressure.zip) 的文件及样本下标。每个 NPZ 含初始参数 P、事件时间、各段命令、状态、带噪速度、误差、先导力矩、估计斜率、比特、目标、边和累积峰值、终估。第一段有一次中间观测，前两个事件的作用命令相同。未保存 RK4 每个子步的状态，可由命令重建。
* [主表](results/summary.csv) 和 [按工况表](results/scenes.csv) 仅含 paired；[各作业](results/byjob.csv) 含 pilot、grid、noise、over、step 等。w 是 $\sqrt{L-1}$，N 含中心，bits 是第二段增量二进制小数位（与中心消息位数不同）。relative 相对理想静默值，peak_all 为全对额外诊断，未纳入合格条件。pilot 与对应正式数据可能重复，不可合并统计。
* [tests/audit.py](tests/audit.py) 核对原始记录与命令，输出 [独立重放](results/replay.csv)、[步长比较](results/steps.csv) 和 [配对统计](results/paired_tests.csv)。[src/figures.py](src/figures.py) 从表重建 [PDF 和 PNG](figures)。[探索脚本](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/exploration/README.md) 不在正式流程中。

## 数据恢复与清洁复跑

在会话恢复后检查发现，184 个最初的 NPZ 无法解压，绘图源码也含空字节。未推断具体原因。可读文件和失败名单、表格散列见 [恢复记录](logs/restoration.txt) 与 [原表](logs/original_tables.sha256)。用保留的代码、原始配置和种子重跑 195 个作业并重建绘图脚本。所有可读的 11 个轨迹、原样本表、作业配置与统计表完全匹配。不能声称与损坏的 184 个旧文件逐字节比较。Release 的 `pressure` 附件提供重新计算的全部 195 个有效 NPZ。

随后又在空结果目录从求根、搜索对偶权重开始完成 [清洁复跑](logs/rerun.txt)，历时约 92 秒，212 个结果和图表文件的 SHA-256 全部与重建的存档一致。脚本在同一环境执行，这不是第三方复现。


下载 `pressure` 后，可以用以下命令独立核对损坏前留存的 13 项表格与配置散列，以及 11 份当时可读的轨迹。工作目录从源码根目录开始。其余轨迹只能与重建后的分发清单比对。

~~~bash
cp -R motion/pressure/. ../ref-pressure/motion/pressure/
(cd ../ref-pressure/motion/pressure && sha256sum -c logs/original_tables.sha256)
(cd ../ref-pressure/motion/pressure && awk 'NF == 3 && $2 == "valid" {print $3 "  results/tapes/" $1}' logs/restoration.txt | sha256sum -c -)
~~~
