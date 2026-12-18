# 欧拉–拉格朗日设备同步辨识中的反馈批数与一比特控制

[机械臂研究目录](../README.md) · [论文 PDF](pressure.pdf) · [LaTeX](paper/pressure.tex) · [复现指南](REPRODUCE.md) · [原始数据 ZIP](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-pressure.zip)

2026-12-14 · 阶段 E · AI 辅助研究记录，未经过独立人工审阅或同行评议。前序为 [D 阶段](../topology/README.md)。这里研究静止对齐后的短时参数校准，信息可经可信广播传送，图的边指定必须全程维持相对速度约束的设备对。物理系统包括独立标量平移关节和有明确相关参数范围的非线性双关节族。

## 什么情况下通信能放宽执行器更新频率

将可保证的最短保持间隔上限 $h_*$ 除以速度容差 $\epsilon$，讨论小尺度极限 $H$。数值越大，所允许的执行器强制保持时间越长。一次动作批内，设备不能依据同批其他设备新动作的响应来决定自身首次改写，首段斜率可以提前共享。问题是若只求**严格超过静默校准**，最少要几批。下表中 $L$ 为质量上下限之比， $n$ 为设备数，静默基准也随 $L$ 改变。

| 同步约束 | $3<L\le5$ | $L>5$ |
|---|---|---|
| 完全图 | $\lfloor n/2\rfloor+1$ | $\lceil n/2\rceil$ |
| 星形（含单边） | 2 | 1 |
| 路径 | $\lceil\log_2(n+1)\rceil$ | 公共首命令时 $\lfloor\log_2(n+1)\rfloor$，允许任意命令时至多再省一批 |
| 七点路径 | 3 | $L=10$ 及某个邻域内恰为 3，其余见路径界 |

若 $L\le3$，首段决定极限，通信在该指标上不能严格改善。对任意 $L>3$ 及最坏时延比 $t>0$，只要有一条简单路径含至少 $4\cdot 2^{\lceil1/t\rceil}-4$ 个点，就完全失去比静默更长的保持保证。该充分条件允许任意异质首力矩，解决了 [D7](../topology/notes/pilots.md) 中对首力矩种类的限制。

## 精确的一批结果

星形有至少两片叶、 $L>5$ 时，允许全体首段斜率免费公开的一批最优值，仅靠中心发送一次判别位即可达到。其余连通图（单边除外）一批不能改善。 $L=10$ 时，静默 $H=7/18$，一批星形 $H\approx0.38895016$，相对增加约 **0.01576%**。定理精确刻画信息量，实际增益小，力矩分辨率很容易抵消收益。非线性配对仿真中，随机层平均力矩平方积分反而增加。不能外推为大幅节能或全对约束均有改进。

![一比特保持增益与质量比](figures/one_bit.png)

## 证明与复核

* [E0 模型与必要检验](notes/game.md) · [E1 异质首命令及统一时延截断](notes/rounds.md) · [E2 完全图与路径](notes/batches.md)
* [E3 一批充要条件和星形凸优化](notes/star.md) · [E4 三次起始与平方衰减](notes/asymptotics.md) · [E5 量化和有界读数的有限启动余量](notes/grid.md)
* [E6 同号首命令的一般图有限判定](notes/linear.md) · [E7 七点路径双向约束及整数证书](notes/seven.md)
* [实验和失败记录](notes/experiments.md) · [复现入口](REPRODUCE.md) · [与张瑞梅等工作及近邻方法的关系](evidence/READING.md) · [阶段审查](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/PROGRESS.md)

## 结果与延伸阅读

[星形界](results/bounds.csv) · [七点证书](results/seven.csv) · [配对检验](results/paired_tests.csv)

[上一篇 · 树深、直径与反馈轮数](../topology/) · [下一篇 · 链式排程与有限精度](../chain/)
