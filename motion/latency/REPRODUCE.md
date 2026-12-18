# 复现 · 单程时延与保持时间

[项目首页](README.md) · [论文](latency.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

质量比 10 时，原始静默极限为 7/18。所述短单程时延下，依次响应达到 283/648。本项目的具体模型和信息限制见论文。建议对照 [时延与条件值](results/positive.csv) · [提升检验](results/lift_solver.csv) · [五臂证书](results/full_hold.json)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。

~~~bash
bash tools/check.sh motion latency
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。确认 NumPy 的 longdouble 精度高于 binary64。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 42 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/latency/requirements.txt
bash tools/replay.sh motion latency
~~~

## 对照原始文件

[下载 motion-latency.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-latency.zip) 包含 228 份记录，126.0 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-latency` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get latency ../ref-latency
bash tools/replay.sh motion latency --data ../ref-latency
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py latency /path/to/results --data ../ref-latency`。将路径换为工具打印的 `Working copy` 下的 `latency/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion latency`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

## 任务与数组

从 [依赖清单](logs/dependencies.sha256) 追查基础模型。读取 NPZ 时采用 `numpy.load(path, allow_pickle=False)`。下表中省略目录的数据名都位于所选实验的 `results/`。

| 入口 | 输出及索引 |
|---|---|
| tests/phase.py、relay.py、positive.py | phase、relay、positive 开头文件。随机参数、边界对、约束 LP 和符号式检查。positive_raw.npz 每个 case 的前五层为逆质量、负载加速度、力矩改变量、逆质量估计、回零输入，接着是七次噪声和五个端点速度，末两层保存跟随命令、次序和两次转发斜率。 |
| src/lift.py、tests/lift_check.py | lift.csv 按 id 对应 lift_XX.npz。state 为仿真真值，控制和估计只用本地读数。peak 为逐段累计峰值。另存配对统计及 DOP853 重放。 |
| tests/holdout.py、model_check.py | heldBB_MM.npz 以 BB 表示参数层、MM 表示毫秒，held.csv 内 sample 为预先指定的纳入标志。nonlinear 保存事后完整模型比较。 |
| tests/full_hold.py、src/full.py | full_hold.json 为连续证书，full.csv 与 full_XX.npz 为八组重放。 |
| tests/millisecond.py、src/longer.py、tests/dwell.py | millisecond、hold 和 dwell_bound 的有理检验，ms 与 dwell 同名轨迹及指标，horizon 为充分性扫描。 |
| src/figures.py、src/phase_plot.py | 只读结果重新生成四组 PDF 和 320 dpi PNG。 |
