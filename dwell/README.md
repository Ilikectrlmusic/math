# 保持时间约束下的短窗标定与通信代价

**Short-horizon calibration under a minimum dwell time** · [论文 PDF](dwell.pdf) · [LaTeX](paper/dwell.tex) · [复现指南](REPRODUCE.md) · [研究目录](../README.md)

设备从静止起步，只有四个最短保持时间来辨识未知增益和常值负载，随后必须制动并维持静止。要求树上相邻设备在整个窗口内的速度差尽量小。**先试探什么、何时知道邻居的响应，会一起影响同步代价。**

## 一组可以手算的结果

取质量比 $L=4$、深度 $d=1$，令 $S$ 为静默的最坏峰值， $G$ 为指定消息条件下的最优峰值下确界。把 $q=1/4$ 代入[有限字母表公式](theory/alphabet.tex)可得

| 单向信息条件 | 峰值 $G$ | 改善量 $S-G$ |
| --- | ---: | ---: |
| 静默 | $24/11$ | 0 |
| 每边一位 | $27/13$ | $15/143$ |
| 实数下行 | 2 | $2/11$ |

这里的实数下行只向子节点传递信息。论文另研究允许全网实数交互、免费公开首斜率且有一段隔离期的强服务。三类信息条件必须分开比较。

## 主要发现

- 在固定 $L>3$、允许各层选择首输入、树以中心为根时，一位方案和强服务的最优改善量与最大有益时延均按 $r^d$ 同阶衰减。 $r$ 的定义见[模型](theory/model.tex)。限制[共同首输入](theory/common.tex)且 $L>5$ 时，改善量衰减更快。
- 固定深度，单向一位和实数下行各能用一个线性规模的二阶锥问题表示。[分数证书](data/certificates.jsonl)覆盖 140 组问题。[35 组对照](results/dominance.csv)中有 6 组能证明自由首输入的一位方案优于共同首输入的实数方案。
- 在 $L=65,d=7$ 时，两种峰值约为 3.240506316 和 3.240506327。**超过 7 的比值指改善量之比。** 无扰动的正时延[充分证书](results/timing.csv)只给出约 $1.39\times10^{-10}$ 的逐边归一化交付预算。

## 阅读证据

| 关注点 | 推导 | 可以重查的记录 |
| --- | --- | --- |
| 保持与等待 | [全网反馈](theory/global.tex) · [等待下界](theory/cut.tex) · [一位实现](theory/control.tex) | [星形树](results/star.csv) · [时延](results/timing.csv) |
| 字母表和不可靠链路 | [有限字母表](theory/alphabet.tex) · [信道](theory/channel.tex) | [量化](results/alphabet.csv) · [比特错误](results/binary.csv) |
| 凸归约与计算误差 | [证书](theory/certificates.tex) · [先导符号](theory/reduction.tex) | [精确界](results/certificates.csv) · [850 次浮点对照](results/soc.csv) |
| 抽样与二级代价 | [控制代价](theory/energy.tex) · [失败记录](research_notes/failures.md) | [配对比较](results/pairs.csv) · [逐台统计](results/device.csv) · [压力测试](results/stress.csv) |
| 两张图 | [有限判别](theory/rank.tex) | [五点反例](logs/transfer_example.txt) · [一般通信网络论文](../networks/) |

在 5 组均匀抽样中，原始自由一位策略的平均峰值和平均二次控制代价都高于静默策略。配对实验以整棵树为单位。二级动作保证只针对原策略的积分平方输入，实际电机能耗还需要专门模型。

从仓库根目录运行 `bash tools/check.sh dwell` 即可离线复核。AI 参与推导、编程和写作。工作未经独立同行评审或硬件验证。[机械臂同步辨识](../motion/)讨论运动中的另一类任务。
