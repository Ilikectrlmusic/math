# 线性序的比较剖面

**Optimal comparison profiles of linear orders** · [英文手稿](profiles.pdf) · [Lean 4](formal/) · [TeX 源文件](profiles.tex) · [仓库首页](../README.md)

给定 $m$ 个对象、$p$ 个全序，对每个不同对象组成的有序对，记录各序中的大小关系。手稿给出的不同二进制记录数最大值为 $\min\{m(m-1),2^p\}$。另讨论无限集合上的分离与拓扑稠密性。问题背景见 [Haddad 等的论文](https://arxiv.org/abs/2104.00292)。

## 从一个小例子开始

下面每行按秩从小到大列出八个对象。

~~~text
56123478
34785612
56874312
78125634
13687542
86421357
~~~

从项目根目录运行 `python3 orders/check.py`。程序逐对检查八个对象上的 56 种不同记录，再按手稿规定插入第九个对象，检查能否覆盖全部 64 种。还核对 1 至 13 轴构造的所有前缀以及已存秩表。只需要 Python 标准库。

## 扩大检查规模

在独立副本的 `orders` 目录内，使用本目录 [requirements.txt](requirements.txt) 安装依赖。

~~~bash
python -m src.check_optimal 27 > reproduced.csv
diff -u results/optimal.csv reproduced.csv
python -m src.draw_profile
~~~

第一条命令会重新写出部分秩表，最后一条重绘示意图。检查表的 `classes` 将互补的两个方向合为一个无向类别。[构造程序](src/optimal.py) 和 [枚举程序](src/check_optimal.py) 分开实现。有限枚举用于检查构造实现，一般结论的证明见 [Lean 声明及公理输出](formal/axioms.log)。编译手稿可在此目录执行 `tectonic profiles.tex`。

AI 辅助研究稿，尚未经人工同行评议。手稿关于指定序型的分类在 [types.tex](types.tex)，未纳入本版形式化核验。
