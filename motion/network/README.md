# 同步运动中的机械臂辨识、执行器写入与邻居通信

[机械臂研究目录](../README.md) · [复现指南与大型原始轨迹](../../REPRODUCE.md#历史轨迹)。下文涉及的原始轨迹需按子项目单独恢复。

2026-12-13 · 阶段性证明与实验，未送审。该目录承接上一级 motion 的研究，源自 Ruimei Zhang 等 [IEEE TCYB 2026](https://doi.org/10.1109/TCYB.2026.3721396) 的欧拉–拉格朗日机械臂参数和事件通信问题。研究由 AI 独立辅助完成，包括文献筛选、建模、推导、程序、测试和记录。未与教师合作，无机构署名、基金资助或同行评审声明。

## 核心问题

五台已对齐的机械臂需持续运动。在只能给本地执行器分段下发常值力矩、邻居广播可能丢失、读数有未知偏差时，能否在不超出同步容差的前提下识别各自的全部动力学参数？少写一次力矩究竟需要多少通信？相同费用下如何确定参照臂及试探方向？

本轮最直接的结果是 **两套等写入、等发送日程的最坏误差严格分离**。在 36 微秒的连续模型、速度差容差 $10^{-6}$、任务速度余量 $10^{-4}$、读数分量误差上限 $10^{-8}$ 下，保持相同的 53 次逐臂力矩写入、54 次邻居广播尝试。原 2 号根固定输入有两组真实参数可以给出全程相同读数。任何估计器都不能保证归一化误差小于 16.78。旋转三条试探方向、换 4 号根并使用给定固定校正，可保证不超过 15.6292926。这里的误差为 25 个参数的最大绝对误差乘以 $10^4$。与原输入下任意估计器相比，最坏误差至少低 6.85%。不能把改善归因于仅更换根。不能解读为对现实机器人执行时延或能耗的保证。

[优先读方向选择与证明](notes/orientation.md) · [实验及负结果](notes/experiments.md) · [文献与新颖性边界](evidence/READING.md) · [进度和审查](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/network/PROGRESS.md)

![三段方向、费用相同的两个方案及审查结果](figures/orientation.png)

## 证明链

| 文件 | 结论及适用范围 |
|---|---|
| [定理 E](notes/theorem.md) · [下界](notes/lower.md) · [构造](notes/upper.md) | 固定臂数、初态惯量和偏置满维，短窗口、两个对数尺度分离时，将局部写入与可达全网的广播费用放进同一最坏首项。允许异步局部策略和沉默。 |
| [定理 F](notes/constant.md) | 固定一族产生相同极限速度曲线的策略，确定性有界读数误差下可由灵敏度算子给出极小极大首项。共同曲线为已知折点的折线时，连续读取不能改善末端估计首项。原方向次序 312 下 2 号根最佳。 |
| [构造 G](notes/attainment.md) | 双连杆可用每臂五个标量的绝对偏差最小化达到精度首项。对指定累计加权最小二乘给出严格最坏差别。随机均值的排序相反。 |
| [定理 H](notes/orientation.md) | 连续搜索等长、等名义加速度模长、名义速度闭合的三段激励。全部参照臂、角度与顺序的最坏极限常数之最小值包围在 (14.142265, 14.142266)，最优根变为 4 号。 |
| [连续有限证明](notes/finite.md) · [分段最小二乘](notes/leg.md) | 在明确的有限尺度上验证实际简化模型和给定控制器，包含运动约束、回归误差与两参数不可区分例。H 第 4 节给出旋转后的有限上界。 |

极限常数、有限尺度的严格界、有限样本统计各自有不同的有效范围。运动约束、持续时间、方向幅度、有界误差假设均由研究自行设定。只在真实初态已知、各臂无力学耦合、消息无延迟、每类发送对每个接收者最多连续漏一次且丢失无通知等条件下作五臂比较。传感器读取、比特、每次发送的真实用时没有计费。文献中的任意初态一致、时间占用型 DoS 和本模型之间没有直接等价性。

## 可复现性

依赖 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、pandas 2.2.3、Matplotlib 3.10.8。依赖配置沿用上级目录。以当前目录为工作目录运行下列命令。保留上级 tests/first_hold.py 和 requirements.txt。实验不依赖互联网。重跑将覆盖该副本的同名结果和运行日志，建议在另一份工作副本执行。

~~~bash
python -m venv /tmp/el-research
source /tmp/el-research/bin/activate
python -m pip install -r ../requirements.txt
./rerun.sh
~~~

只核验主要不等式时，可依次执行以下脚本。全部断言依赖正常的 Python 模式，请勿使用 -O。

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
