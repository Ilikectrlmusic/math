# 复现 · 树深、直径与反馈轮数

[项目首页](README.md) · [论文](topology.pdf) · [总索引](../../REPRODUCE.md) · [数据与校验](../../DATA.md)

## 先核对参考结果

固定质量比大于 3，每张图先取尺度极限。图族的通信增益一致为正当且仅当树深有界。本项目的具体模型和信息限制见论文。建议对照 [路径顺序](results/path_orders.csv) · [树的枚举](results/trees.csv) · [冻结后对照](results/validation_tests.csv)。

以下命令从**完整源码根目录**运行，源码 ZIP 即可。离线检查只使用 Python 标准库和系统命令，保留相邻项目的相对路径。还会核对前置依赖。

~~~bash
bash tools/check.sh motion topology
~~~

## 从头重算

建议使用 Linux x86-64、Python 3.12、Bash、GNU tar 与[本项目依赖](requirements.txt)。确认 NumPy 的 longdouble 精度高于 binary64。工具在 `replay/` 下建立新副本，先将本项的参考结果和图移出输出目录，再执行 [rerun.sh](rerun.sh)。默认对照 19 份仓库内的结果表或证书。完成时检查最后的 `0 failed`。在已有依赖的环境中可直接执行最后一行。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/topology/requirements.txt
bash tools/replay.sh motion topology
~~~

## 对照原始文件

[下载 motion-topology.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-topology.zip) 包含 132 份记录，72.6 MiB。若要同时检查原始文件，使用下面这组命令即可，无需先跑上面最后一行。输出目录 `../ref-topology` 须尚不存在。已下载附件时，在 `get` 命令末尾加 `--archives ../downloads`。

~~~bash
python3 tools/datasets.py get topology ../ref-topology
bash tools/replay.sh motion topology --data ../ref-topology
~~~

已经跑完时，可单独运行 `python3 tools/compare_motion.py topology /path/to/results --data ../ref-topology`。将路径换为工具打印的 `Working copy` 下的 `topology/results`。比较器忽略 gzip 头、ZIP 容器元数据和明确列出的耗时字段，保留数值及样本次序。不同环境的浮点差异会使严格比较失败，应检查首个差异和原始量纲。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion topology`。依赖和缓存选项见[统一说明](../../REPRODUCE.md#重建论文)。

先核对 [冻结项](logs/frozen.sha256) 再比较预先固定的随机试验。[设计说明](notes/validation.md) 包含复验的独立种子。

## 文件约定

* [jobs.json](results/jobs.json) 为 j000–j100 的配置，每作业一个 [NPZ 文件](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-topology.zip)，[raw.csv.gz](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-topology.zip) 以 job、sample 对应 NPZ 中的场景号。paired 是六种策略的主比较（单中心消融只在奇直径），stress 是敏感性。第一版诊断表位于 [phase1](logs/phase1)，场景和控制器按原编号重新执行，不把重复作业计入样本。
* [validation.csv.gz](results/validation.csv.gz) 对应 [validation](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-topology.zip) 中以直径、额外叶数、质量比、种子和控制器命名的文件。脚本 [validate.py](src/validate.py) 使用默认参数及 [二次复验说明](notes/validation.md)。生成与编号都只保留每批的随机层。[主表](results/paired.csv)、[分层](results/strata.csv)、[主样本估计](results/contrasts.csv)、[探索性检验](results/paired_tests.csv)、[第二批](results/validation_tests.csv)、[敏感性](results/stress.csv) 由同一批原始结果汇总。
* NPZ 内 P 为场景 × 台数 × 5 的物理参数，times 为各事件结束时间。commands、states、observed 和 errors 按事件 × 场景 × 台数排列，最后一维各是两轴实际命令、位置与速度四分量、两轴速度读数和两轴误差。记录事件终点，不保存 RK4 的所有内部子步。peaks 保存逐事件截至当时的两轴采样最大边峰值，order 为动作层，edges 为两行边端点。packet 为预测记录，NaN 代表无广播。D5 附 published、width，为首斜率公开值和二分得到的阈值。estimate 为最终物理参数估计。
* peak 是两轴边速度差的最大采样值除以 $\epsilon$。init1、init2、reset 分别记录启动两轴及回零结束的累计峰值。all_pairs 包括未约束的所有点对。width 是所有位置对的差除以 $2\epsilon T$，与 D5 的 NPZ 同名字段含义不同。absolute、position 分别为绝对速度、位置除以 $\rho$。torque 是最大绝对力矩分量，work 是力矩平方的时间积分，error 为最大参数误差，risk 是 $\mathrm{error}\cdot T/\nu$。motion_ok 同时检查运动与力矩。力矩命令间隔另有代码断言。
* [policy.py](src/policy.py) 为 D2、D2a、D1 基本动作；[messages.py](src/messages.py) 实现 D5；[eliminate.py](src/eliminate.py) 为 D4 固定次序独立判定器。D1、D2a、D3、D6、D7 有单独的代数或图检验，未把它们全部搬入 [plant.py](src/plant.py) 仿真。[experiments.md](notes/experiments.md) 中的表列出了各自的证据。
* [图表脚本](src/figures.py) 从精确公式、separation.csv、validation_tests.csv 和 stress.csv 输出 PDF 与 PNG。图表不依赖网络。
* [检索](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/evidence/search_graph.py) 和 [公开稿读取](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/evidence/read_graph.py) 为另行运行的来源程序，复用仓库 motion/evidence 的公开元数据访问代码，读取临时目录 /tmp/topology-reading。数据库会变，归档保存查询与实际阅读层级。不得仅因下载成功就自动标记读过。
