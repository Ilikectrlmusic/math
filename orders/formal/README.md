# 线性序的比较剖面

本目录是独立 Lean 4 工程。阅读顺序从 [英文推导](../profiles.pdf)、[待核定理](Orders.lean) 和 [内核检查输出](axioms.log) 开始。源码由 AI 在本次研究中编写，尚无专家复核。

## 重建

固定使用 Lean 4.19.0 和 mathlib 提交 `c44e0c8ee63ca166450922a373c7409c5d26b00b`，其他依赖见 `lake-manifest.json`。在 Linux 中进入本目录。若已装 elan 且可以联网获取依赖，可运行

~~~bash
lake exe cache get
bash check.sh
~~~

若希望减少 mathlib 缓存下载量，可将第一行换成

~~~bash
lake exe cache get $(awk '/^import Mathlib\./{print $2}' Orders/*.lean | sort -u)
~~~

缓存只涉及上游依赖。本目录不附编译产物。核查所用环境为 Linux 原生 Lean 发行包，mathlib 和依赖按清单在外部缓存，再在独立工程调用 `lake build Orders` 及 `lake env lean Orders.lean`。检查脚本要求列出的主要定理的依赖均严格等于 Lean 的三个标准逻辑公理 `propext`、`Classical.choice` 与 `Quot.sound`。不必将首次下载工具链或缓存的失败解读成定理失败。

## 对照

* `FiniteOrders` 以任意有限类型为对象，输入为真实 `LinearOrder`。比较位为第一对象严格排在第二对象之前。其分离谓词与无限版相同。
* `Conclusion` 使用轴上无重值的整数坐标，比较方向相反。反转有序对实现两种约定之间的等价。最大值、分离门槛、覆盖门槛均包含空类型和零轴。
* `Setup` 到 `Induction` 证明构造。每个无向类别除第一轴外记录相对于第一轴的异或值。多出的点只在下一步需要时受重数约束。中间证明负责将局部后缀指定实现为实际排名。
* `Infinite` 用有限限制定义稠密。注入二进制立方体后，有限坐标集与有限赋分表足以在任意有限子集上实现给定顺序。按任意固定良序解开并列，所得关系仍是良序。
* `Density` 对布尔关系用真正的乘积拓扑闭包。结论以“存在按 I 编号的族，当且仅当对象基数不超过 2 的 I 基数次幂”表述。没有加入广义连续统假设。

英文稿关于指定序型的进一步分类、算法复杂度、数值实验和物理推导不在这些定理的核查范围内。编译通过只能保证给定定义下的形式证明。
