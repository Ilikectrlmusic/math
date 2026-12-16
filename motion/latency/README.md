# 同步辨识时，通信时延与两次力矩更新之间的最短间隔

[机械臂研究目录](../README.md) · [复现指南与大型原始轨迹](../../REPRODUCE.md#历史轨迹)。下文涉及的原始轨迹需按子项目单独恢复。

2026-12-13 阶段研究资料。由 AI 参与选题、检索、数学推导、编程、运行、审查与记录，未经独立人工审稿。没有声称与张瑞梅老师合作、受其指导或得到项目资助。所有试验均在本地内存中进行。未对真实网络或设备施加扰动。

**问题。** 初态对齐的未知参数机械系统需要一边维持同步一边辨识。若一台执行器两次动作至少隔 $h$，$h$ 最高能保证到多少？若一个控制器晚些时候能读到另一台的动作响应，这个上限能否上移？最短动作间隔越大，执行器越不需要快速改写。它与平均发送率、通信最短间隔、最长断联时间及最短采样周期含义不同。

## 建议先读的结果

| 文件 | 主要内容 |
|---|---|
| [P](notes/two-holds.md) | 无早期通信的全策略上限。未知质量使第一段可行但第二段不一定可行。质量比 3 和 5 是两处边界。 |
| [Q](notes/communication.md) | 同时决策与依次转发的极小极大解。给定首段资料后，末端的相对不确定性由两者较小值变成乘积。 |
| [R](notes/positive.md) | 两端可靠交付且最坏单程时延与 $h$ 的比小于 1/2。时延除影响第二次补偿的剩余时间，还产生一个无法回避的中间端点。 |
| [S](notes/lift.md) | 将 P、Q、R 的匹配上下界推广到两个关节惯量耦合、五参数未知的一族 EL 系统。传感误差能掩盖初段曲率且输入有界。 |
| [留出与完整模型对照](notes/comparison.md) | 2,048 个新参数对，另做事后非线性求解对照。校正有利于长时窗，未发现优于完整动力学求解的证据。 |
| [O](notes/full-hold.md) | 另用张瑞梅等 TCYB 算例五组名义参数，按本研究给定的先验和窗口计算，全程间隔上确界在 654.58 与 654.65 ns 之间。 |
| [N3](notes/millisecond.md) | 五台双关节自设系统中一比特分区与运动联合设计的有限尺度分离，10 ms 窗口，纳秒级首次保持限制。 |
| [检索和原创性边界](evidence/READING.md) | 公开元数据、选读范围与优先权风险。最近增加的工作列在文末。 |

![三种信息结构、单程时延与长窗口误差](figures/phase.png)

[图的矢量版](figures/phase.pdf)。左、中的曲线为渐近公式数值求解。右图仅是 256 对探索样本，显示最大误差。留出均值和强对照另见上表，勿混用样本或指标。

**主要限定。** 在 S 的参数族内，$L=10$ 时静默与及时转发的极限分别为 $7/18$ 与 $283/648$，相对提升约 12.3%。转发值能维持到单程时延小于 $h/2$ 的任意固定比例。它依赖较大力矩裕量、准确统一时钟、严格的读数尺度和保证交付。两臂转发结论没有推广到五臂任意拓扑。这里给出可复核的研究命题，全球优先性、物理可部署性和外部同行评价仍未知。

## 复现

从完整 math 工作树运行。Python 3.12.14，Linux x86_64，要求 NumPy longdouble 的机器精度优于 $10^{-18}$。使用支持扩展精度的系统。依赖及上层模块散列分别见 [requirements.txt](requirements.txt) 和 [dependencies.sha256](logs/dependencies.sha256)。先在副本中执行，脚本会覆盖相应结果和成功运行日志。运行实验不需要联网，检索脚本不在此流水线内。

~~~bash
cd motion/latency
python3 -m venv /tmp/el-dwell-env
source /tmp/el-dwell-env/bin/activate
python -m pip install -r requirements.txt
bash rerun.sh
~~~

[进度与复跑记录](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/latency/PROGRESS.md) 给出环境检查和未闭合问题。原始情况保存在 results，数组默认允许用 numpy.load 并设 allow_pickle=False。扩展精度轨迹若为字符串，转成 numpy.longdouble 后读取。安全界使用分数和区间运算，日志中的有限小数及浮点仿真均不承担严格证明。

| 入口 | 输出及索引 |
|---|---|
| tests/phase.py、relay.py、positive.py | phase、relay、positive 开头文件。随机参数、边界对、约束 LP 和符号式检查。positive_raw.npz 每个 case 的前五层为逆质量、负载加速度、力矩改变量、逆质量估计、回零输入，接着是七次噪声和五个端点速度，末两层保存跟随命令、次序和两次转发斜率。 |
| src/lift.py、tests/lift_check.py | lift.csv 按 id 对应 lift_XX.npz。state 为仿真真值，控制和估计只用本地读数。peak 为逐段累计峰值。另存配对统计及 DOP853 重放。 |
| tests/holdout.py、model_check.py | heldBB_MM.npz 以 BB 表示参数层、MM 表示毫秒，held.csv 内 sample 为预先指定的纳入标志。nonlinear 保存事后完整模型比较。 |
| tests/full_hold.py、src/full.py | full_hold.json 为连续证书，full.csv 与 full_XX.npz 为八组重放。 |
| tests/millisecond.py、src/longer.py、tests/dwell.py | millisecond、hold 和 dwell_bound 的有理检验，ms 与 dwell 同名轨迹及指标，horizon 为充分性扫描。 |
| src/figures.py、src/phase_plot.py | 只读结果重新生成四组 PDF 和 320 dpi PNG。 |

## 相关的前半阶段

[I 有向网络和时延计费](notes/theorem.md)、[J 全策略精度界](notes/precision.md)、[五台双连杆有限证书](notes/box.md)、[K 力矩限幅](notes/actuation.md)、[L 信道字母数](notes/slot.md)、[M 共用速度轨迹](notes/library.md)、[N 一比特前缀约束](notes/branch.md)、[N1 小时延展开](notes/symmetry.md) 和 [N2 双关节推广](notes/coupled.md) 的符号各自定义。I 的时延影响首项费用，R 的时延影响最坏最短动作间隔，N 的时延影响一比特分区及辨识风险。不能假定三种性能能由同一控制器同时最优达到。
