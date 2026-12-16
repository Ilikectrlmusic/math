# 复现说明

在完整 math 仓库的 motion/topology 下运行。独立拷贝本目录缺少前序的双关节模型和积分估计器。Python 3.12，Linux x86-64，NumPy 的 longdouble 精度须高于 binary64。版本见 [环境](logs/environment.txt)。新环境可执行

~~~bash
python -m venv /tmp/el-topology
source /tmp/el-topology/bin/activate
python -m pip install -r requirements.txt
sha256sum -c MANIFEST.sha256
./rerun.sh
~~~

脚本校验 [依赖](logs/dependencies.sha256) 和 [冻结项](logs/frozen.sha256) 后依次进行有理数、符号、图递推、两批非线性仿真、独立重放与绘图。不运行联网检索，不使用登录态、硬件或付费服务。脚本会覆盖同名实验文件和运行日志，建议在单独工作副本运行。MANIFEST 对应归档时的文件，运行时间等会变化。重复计算的跨平台浮点差异可能触发量化阈值，两次运行无须以文件散列代替数值检查。本机由空结果目录复跑，全部结果与图表相同，[日志](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/logs/rerun.txt) 含 D7 的补跑。正式复跑脚本已包含 D7。

## 文件约定

* [jobs.json](results/jobs.json) 为 j000–j100 的配置，每作业一个 [NPZ 文件](results/tapes)，[raw.csv.gz](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/results/raw.csv.gz) 以 job、sample 对应 NPZ 中的场景号。paired 是六种策略的主比较（单中心消融只在奇直径），stress 是敏感性。第一版诊断表位于 [phase1](logs/phase1)，场景和控制器按原编号重新执行，不把重复作业计入样本。
* [validation.csv.gz](results/validation.csv.gz) 对应 [validation](results/validation) 中以直径、额外叶数、质量比、种子和控制器命名的文件。脚本 [validate.py](src/validate.py) 使用默认参数及 [二次复验说明](notes/validation.md)。生成与编号都只保留每批的随机层。[主表](results/paired.csv)、[分层](results/strata.csv)、[主样本估计](results/contrasts.csv)、[探索性检验](results/paired_tests.csv)、[第二批](results/validation_tests.csv)、[敏感性](results/stress.csv) 由同一批原始结果汇总。
* NPZ 内 P 为场景 × 台数 × 5 的物理参数，times 为各事件结束时间。commands、states、observed 和 errors 按事件 × 场景 × 台数排列，最后一维各是两轴实际命令、位置与速度四分量、两轴速度读数和两轴误差。记录事件终点，不保存 RK4 的所有内部子步。peaks 保存逐事件截至当时的两轴采样最大边峰值，order 为动作层，edges 为两行边端点。packet 为预测记录，NaN 代表无广播。D5 附 published、width，为首斜率公开值和二分得到的阈值。estimate 为最终物理参数估计。
* peak 是两轴边速度差的最大采样值除以 $\epsilon$。init1、init2、reset 分别记录启动两轴及回零结束的累计峰值。all_pairs 包括未约束的所有点对。width 是所有位置对的差除以 $2\epsilon T$，与 D5 的 NPZ 同名字段含义不同。absolute、position 分别为绝对速度、位置除以 $\rho$。torque 是最大绝对力矩分量，work 是力矩平方的时间积分，error 为最大参数误差，risk 是 $\mathrm{error}\cdot T/\nu$。motion_ok 同时检查运动与力矩。力矩命令间隔另有代码断言。
* [policy.py](src/policy.py) 为 D2、D2a、D1 基本动作；[messages.py](src/messages.py) 实现 D5；[eliminate.py](src/eliminate.py) 为 D4 固定次序独立判定器。D1、D2a、D3、D6、D7 有单独的代数或图检验，未把它们全部搬入 [plant.py](src/plant.py) 仿真。[experiments.md](notes/experiments.md) 中的表列出了各自的证据。
* [图表脚本](src/figures.py) 从精确公式、separation.csv、validation_tests.csv 和 stress.csv 输出 PDF 与 PNG。图表不依赖网络。
* [检索](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/evidence/search_graph.py) 和 [公开稿读取](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/topology/evidence/read_graph.py) 为另行运行的来源程序，复用仓库 motion/evidence 的公开元数据访问代码，读取临时目录 /tmp/topology-reading。数据库会变，归档保存查询与实际阅读层级。不得仅因下载成功就自动标记读过。
