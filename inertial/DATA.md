# 数据、指标与复算路径

下列路径均相对 `inertial/`。[项目首页](README.md) · [复现指南](REPRODUCE.md)。CSV 以 UTF-8 编码，NPZ 为不需要 pickle 的 NumPy 数组。文中的中文方法名和输出键可以从下表相互定位。

| 文件 | 内容 |
| --- | --- |
| data/high.csv、low.csv | 高低谱带叶节点。l、r 是有理端点。其余带 lo、hi 的列及 norm_hi 均为放大 10 的 20 次方的整数。读取时避免浮点解析 |
| results/certified.json、curvature.json | 全域包络、极值候选区间和独立二阶导数界。active 与 burst 的端点为分数字符串 |
| results/band_design.csv | 有理锁长 r 和展示用浮点 mean。logK_upper 为简单日历的自然对数充分界 |
| data/all16.npz、expansion12.csv、open_pairs.csv、cone.csv | 标记串按二进字典序。mass 与 scalar 是归一化夹积。dominance 为自由段夹积，W 为展开权重，slack 是不等式余量 |
| results/laws.csv、misspecification.csv、outside.json | 两种约束的有限界、单模态误设和锥条件外的反例。B 为对数预算。upper 和 lower 是加权干预率超出无约束极限的部分 |
| results/memory.csv | 有理截距与无理截距的具体周期构造，列 states 含前一输出的存储。不是最少状态估计 |
| data/seed.*、validation.* | 两批主实验。各批 CSV 含 6912 行，另有 576 行补充策略，见同名前缀的 _match.csv |
| data/delay.npz、services.npz、jitter.npz、lag.npz | 延迟激励、不同自由长度、保持时间噪声和固定施压输入。噪声为未经缩放的共同 U。lag 的 x、y 按位压缩 |
| results/witness.json | 74 帧第 III 项反例。suffix_start 和 mode 从零开始 |
| data/multinorm.npz、results/multinorm.csv | 半定规划矩阵与直接核查的特征值余量。用原矩阵重算有效性，求解器返回成功不等于证明 |
| results/*_alltests.csv | 在同一批内对 72 组两个方向的符号检验做 Holm 校正，种子 1121 的 5000 次配对自助法给均值区间。早期 paired 表只含 60 项。各表的自助抽样次序不同 |
| results/*_ode.csv、*_guard.csv | 独立节点积分误差和前三项检查的事后扫描。事后扫描取每批前四个种子中的完整块 |
| figures/ | 五组可编辑 SVG、矢量 PDF、400 dpi PNG。英文图例，配套中英文图注 |

## 主实验策略

| 键 | 含义 |
| --- | --- |
| direct、lock | 原样接受、固定零相位 |
| dwell | 按公共衰减率算出最短驻留 10 帧 |
| prefix | 从起点检查归一化轨迹，使用当前相位的主投影 |
| previous | 前版增长块与余额策略，前 16 位私有随机数由各种子生成。只用于有限轨迹比较 |
| rolling、matched | 逐后缀检查，分别采用局部严格阈值和与 Guard 相同的充分全局上界 |
| last、vote | 因果末位锁定、预知多数投票。有限样本末块的投票只使用可见的剩余请求 |
| greedy | 论文中 Guard。按三个条件在线放行额外切换 |
| no_internal、no_whole、no_suffix | 依次删去 I、II、III。验证函数仍扫描全部三项 |

NPZ 的 requests 形状为 96 × 6 × 768，表示种子、请求类型、时间。U、L、x0 给出每个种子的正交基、拉普拉斯矩阵和七个模态的初始位移速度。策略输出展平前两维，先种子后请求类型。默认按高位在前压缩。例如

```python
import numpy as np
a = np.load("data/validation.npz", allow_pickle=False)
x = a["requests"].reshape(-1, 768)
y = np.unpackbits(a["greedy_phase"], axis=1)
print((x != y).mean(axis=1).reshape(96, 6).mean(axis=0))
```

策略 response 记录每隔 32 帧的相对分歧和指定单位输入的强迫响应，states 保留每批首种子六种输入每 128 帧的模态检查点。完整每帧状态可由 x0、相位及精确离散流还原。CSV 的 edit 是逐条改动比例，log10_end、log10_peak 是相对初始分歧的终值和峰值常用对数，log10_energy 是保持力能量常用对数，log10_gain 仅为给定模态、输入方向与有限时域的响应峰值常用对数。后者不能当作所有输入上的增益。不同 BLAS、数学库或求解器可能产生末位差异，尤其不宜对近阈值的浮点判断作硬件保证。
