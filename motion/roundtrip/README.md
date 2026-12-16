# 通信对多臂同步辨识中最小力矩保持时间的影响

[机械臂研究目录](../README.md) · [复现指南与大型原始轨迹](../../REPRODUCE.md#历史轨迹)。下文涉及的原始轨迹需按子项目单独恢复。

2026-12-14 阶段研究记录。接续 [P–S 的任务和证明](../latency/README.md)。本文具体度量两次力矩改写之间**能保证的最小间隔**，没有对总改写次数取最优。对相同速度误差容限 $\epsilon$，最短保持时间 $h$ 越大，硬件需要支持的最快更新频率越低。记极限比 $H=h_*/\epsilon$，未知极限时只用上、下极限。

**核心结果。** 每台机械臂在第一次真正改变输入前，只能看见未知逆质量和负载的一个线性组合。为了在 $2h$ 前修正速度，一台臂至多能改写一次。即使实时通信让它知道其他所有臂的参数，它选这一次的力矩时仍无法辨认自己的逆质量。沿参数区间的相反翻转顺序比较，可以把这条信息限制转化为所有臂速度直径的下界。

- [Z，团队规模与信息上界](notes/cube.md) 给出任何通信速度下的增益上界，随人数至少指数趋零。还求解了一个允许每人预知其他所有人参数的放宽问题，给出任意参数盒的环比值表示与两组对称时的闭式解。$L=9,N=10$，任何通信机制相对静默的可保证保持比增幅至多约 0.0124%。这不限制平均收益。
- [X，异质传播时延](notes/teams.md) 给出足够团队规模下通信对该最坏指标的增益严格为零的条件。允许异步和自适应动作，也允许额外节点转发。[Y，三臂与四臂](notes/three.md) 进一步证明，对每个正时延比，至少三臂时保留首段极限 $1/2$ 的充要条件是 $L\le3$。两臂临界值随时延变化。
- [T，双向回传的精确条件值](notes/return.md) 覆盖两个方向的时延比各在 $[0,1]$ 内。[U，何时应等回传](notes/interval.md) 在连续参数矩形内用整数证书证明根据新响应决定是否等待，比预先选定的提前或等待路径最优值高 1% 以上。比较类允许自选首输入、先动臂和同时决策。
- [V，执行器峰值](notes/budget.md) 和 [W，局部精确折中](notes/trade.md) 给出达到保持比 $1/2$ 的峰值代价。$L=3.35,t=.59$ 时所需上限下确界约 9.8833，限幅到 7 的最优保持比相对只减少约 0.00757%。该小差异在有限噪声下可能被淹没。
- [实验、统计与失败记录](notes/experiments.md)、[文献分析](evidence/READING.md)、[进展与待审问题](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/roundtrip/PROGRESS.md) 可独立查阅。

## 一个有严格分离的例子

有效质量比 $L=9$，最坏单程交付为 $0.65h$，全部臂对受约束，初始对齐且静止。以下比较假设充分大的固定力矩上限。下界由静默构造统一给出。上界列按显示精度向上取整。

| 臂数 | 结论 | 依据 |
|---:|---|---|
| 2 | 精确值 $24611/57920\approx .424914$ | T、U |
| 3 | 下极限至少 .395526，上极限至多 .422756 | P、Y |
| 4 | 下极限至少 .395526，上极限至多 .405713 | P、Z |
| 至少 5 | 精确值 $.5-.25(1-1/\sqrt8)^2\approx .395527$ | P、X |

![相对静默增益的理论上界与不同规模的已证区间](figures/scale.png)

左图用 (Z2) 的均分取值，纵轴为百分数对数刻度。右图虚线为 Z 允许零延迟时仍然有效的上界，三角为加入时延后的可用上界，圆点为已得精确值。连线只引导读图，人数仅取整数。[回传与峰值图](figures/limits.pdf) 左侧两条曲线来自网格计算，阴影区域由 U 单独证明；右图来自 V。[噪声消融图](figures/guard.pdf) 同时给出随机和构造样本的失败数。

## 适用范围

标量模型为独立负载加速度和逆质量区间的平移 EL 关节。非线性提升只对 [S 明示的五参数双关节族](../latency/notes/lift.md) 与所列力矩、噪声尺度成立。允许最坏有界测量误差，首段无独立质量测量，参数独立，时钟和输入准确。通信内容可信。时延与保持间隔同比变化。结论涉及有限时窗内保持同步并完成本地参数辨识。没有解决一般图边约束、任意初态渐近一致、真实设备时序和恶意数据问题。所有计算在本地完成，未操作真实网络。由 AI 参与文献检索、建模、证明、编程、运行与自查。无外部人工审稿，无资助或合作署名，未投稿。

## 一键数值复现

在仓库的 motion/roundtrip 下，使用 Python 3.12.14。环境和 Python 包可在 [版本表](requirements.txt) 查看。新环境安装后不需要联网运行实验。

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash rerun.sh
~~~

脚本检查 [5 个前轮代码依赖](logs/dependencies.sha256)，逐项执行证明核对、LP、仿真、统计和出图，将覆盖同名输出。保存的原件可先用下式校验。

~~~bash
sha256sum -c MANIFEST.sha256
~~~

[隔离目录重放日志](logs/final_replay.txt) 来自同机新目录，只复制 src、tests、复现脚本、依赖文件和清单指向的代码，不复用原实验输出。不同平台上的 LP 基选择、浮点、字体和压缩库可能导致散列差异。历史试探和检索快照不由实验脚本覆盖。

### 数据索引

| 路径 | 含义 |
|---|---|
| src/oracle.py、tests/identity.py、tests/cube.py | Z 的闭式构造、势函数图、直接优化以及精确运算。结果为 identity、potential、cube、decay 表 |
| src/teams.py、tests/teams.py、tests/windows.py、tests/three.py | X、Y 的参数分配、时序验证和小团队放宽问题，结果为 team_*、windows、three、four |
| src/envelope.py、src/budget.py、tests/certificate.py、tests/corners.py | T–W 的解析计算、严密系数认证与端点 LP |
| src/analysis.py、src/experiments.py、src/run_all.py | 基线初始输入、双关节仿真与全部主任务。results/jobs.json 的索引为任务号，runs.csv 为逐例数据，summary.csv 为聚合 |
| src/noise.py、src/guard.py | 短割线扫描与留出消融。noise_runs.csv、guard_runs.csv 的 idx 对应各自前缀的轨迹文件 |
| results/trace_*.npz、noise_*.npz、guard_*.npz | P 是物理系数，time 是各段右端点，force、state、obs、noise、peaks 为实际力矩、真实状态、速度读数、误差和两轴历史峰值。leader 为排序索引，五臂静默时未使用。estimate 为最终系数 |
| tests/replay.py、src/figures.py | 不同动力学求解器重放、配对统计、PDF 与 320 dpi PNG 图 |
| logs/pilot | 修正前的历史版本、失败轨迹和反例。以正文指向的最终脚本为准 |
| evidence | 书目、来源、检索快照与阅读范围。可单独联网执行 search_round.py、read_round.py、catalog.py，需前轮检索助手与 pdftotext。公共稿件临时存于仓库外 |

在保有上游项目和本目录记录的完整仓库内，还可运行 `python tests/archive.py` 核对内部链接、NPZ 完整性、观测重构及 58,944 条记录的速度与力矩峰值。
