# 通信网络与短窗标定的复验

[项目首页](README.md) · [论文第 15 节](networks.pdf#page=36) · [复现索引](../REPRODUCE.md)

## 最小检查

在仓库根目录运行 `bash tools/check.sh networks`。该命令先验文件，再运行以下小规模检查。需要 Bash、GNU Coreutils 和带 gzip 的 Python 3.10 以上标准库。推荐 3.12。保留两个同级目录 [dwell/src](../dwell/src/) 和 [motion/config.json](../motion/config.json)，脚本会把所需文件复制到临时目录，退出后清理。

~~~bash
cd networks
bash verify.sh --quick
~~~

- 读入 [84 份原始与对偶证书](results/chain.jsonl)，独立核验区间包络、原始可行性和对偶消元，重建 [chain.csv](results/chain.csv) 与 [lift.csv](results/lift.csv)。
- 重建 2、3、4 轴三个不可能实例的子句，重放至空子句。核验两张五轴见证表的 32 个方向以及七层见证的物理区间。
- 核验 [12 组有限网格记录](results/grid/) 的可行性和 5,120 个舍入测试。这里没有为每个网格证明最优。
- 核对路径至 5 点、树和实数网络至 4 点，重建 [环](results/ring.json)、[五点图](results/five.json)和[四点图](results/diamond.json)。`posthigh differs` 记录旧规则首次与构造不同的实例，属于预期诊断。成功时末行含 `Network checks passed`。

## 完整枚举与数值复算

以下命令均从 `networks/` 运行。`--full` 包含上面的精确检查。其余两项独立运行。默认的 Python 可用 `PYTHON` 指定，校验期间保留断言。

~~~bash
bash verify.sh --full
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash verify.sh --numeric
bash verify.sh --regenerate
~~~

| 模式 | 结果与判断 |
| --- | --- |
| `--full` | [路径](results/order.csv)到 8 点枚举 5,040 个最远邻向量。[外树](results/tree.csv)到 7 点枚举 185,523 个实例和 23,746,944 个位向量。[完整祖先信息](results/real.csv)在 $L=4$ 到 6 点枚举 27,449 个无孤立点的有序图。三张表逐字节比对 |
| `--numeric` | 从[原始数组](results/arms.npz)重算 [12 行网格加密比较](results/refinement.csv)，再以种子 20261216 重跑 128 组参数、两种重力条件、六个保持时间、两种策略、三档分辨率。比对 [72 行汇总](results/arms.csv)与全部数组，NPZ 容器的时间戳忽略 |
| `--regenerate` | 用 [dwell 的分数单纯形](../dwell/src/simplex.py) 重建原始与对偶证书，再重建 [63 个长环见证](results/rates.csv)。`gmpy2` 加速大分数。对数用于选择指标，约束用整数幂和有理数检验 |

数值表采用严格比对。平台、数学库和指令集改变时，末位可能变化。此时可在独立副本上运行 `python -m src.arms > results/arms.csv` 和 `python -m src.check_arms` 检查实际差异。重复运行生成器会改写该副本的结果。数值基准采用 Python 3.12、NumPy 2.3.5 和单线程 BLAS。

## 重查推断链

1. [check_order.py](src/check_order.py) 从完整历史而非转移算法求各层高度。[check_tree.py](src/check_tree.py) 展开路径位，验证每条原始边。[check_real.py](src/check_real.py) 以独立的见证游走和整数网格核对端点。
2. [check_chain.py](src/check_chain.py) 不导入优化器。`free_lower` 等列的单位是静默峰值减可达峰值。`ratio_lower` 等于自由下界除以共同上界。`inner` 限定在给定列问题，其余标记 `exact_program` 的范围见论文。
3. [check_obstruction.py](src/check_obstruction.py) 使用独立生成的公式重放 RUP 记录。[check_pentagon.py](src/check_pentagon.py) 检验所有合法输出。寻找原始见证的 [PySAT 程序](src/pentagon.py)、[低维搜索](src/order_obstruction.py)和 [Z3 程序](src/grid.py)仅供审阅，复验不需要求解器。搜索版本记录为 python-sat 1.9.dev27、z3-solver 5.5.0.0。
4. [lift.py](src/lift.py) 从分数证书推有限时间余量。[arms.py](src/arms.py) 和 [check_arms.py](src/check_arms.py) 复算非线性轨迹与收敛性，后者会逐层核对控制器收到的编号。

在仓库根目录用 `bash tools/papers.sh networks` 重建论文。另见[主文件](paper/networks.tex)、[证据说明](paper/evidence.tex)和[参考文献](paper/references.bib)。
