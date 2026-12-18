# 三轴标定链的离线复验

[项目首页](README.md) · [论文](path.pdf) · [核验册](audit.pdf) · [复现索引](../REPRODUCE.md)

从 `relay/` 运行。校验脚本在临时目录重算，按文件核对结果，不覆写留档。常规复验无需联网、求解器和旧会话。

## 查一组容量

~~~bash
python3 region.py 4 6 7 7 7
python3 region.py 4 7 9 7 7 --L 4
python3 region.py 4 6 7 7 8 8 --L 7/2
~~~

第一例在首两跳和第五跳给定的条件下，第三、四跳分别至少要十字、九字。第二例可行，展示了第四跳保留七字的条件。第三例把链延长至六跳。输出中的正时间和改善量均是充分构造给出的数值。质量比默认取 4，可用分数。

### 交互页与示意图

在本地浏览器打开 [budgets.html](budgets.html) 可调整五个整数，页面将上限逐项与六组最小方案比较。若尚不可行，按只增不减的条件求最小总增量。选择器的范围为 1 至 12，命令行支持更大的预算与更长路径。对照示例时，在 `relay/` 运行结果框给出的命令。[exhibit.py](exhibit.py) 核对页面中的六组数据和命令行使用的 `FRONT` 是否一致，并重绘[首页图](budgets.svg)。

~~~bash
python3 -B exhibit.py | cmp - budgets.svg
~~~

## 重放

只有带 `--lrat` 的命令需要另取 [LRAT 包](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/relay-lrat.zip)。在 `relay/` 下运行以下命令。若已在浏览器下载，可在 `get` 命令后加 `--archives /path/to/downloads`，输入目录中保留原始 ZIP。

~~~bash
python3 ../tools/datasets.py get relay ../replay/relay-data
python3 ../tools/datasets.py verify relay ../replay/relay-data
traces=../replay/relay-data/relay/traces
~~~

| 命令 | 所查内容 |
| --- | --- |
| `bash verify.sh --quick` | 预算、代价、手算例子、表的无环性和余量、归档计数、排列展开、压缩证书摘要及部分拒绝测试。跳过全枚举、全轨迹和证明重放。 |
| `bash verify.sh` | 默认全检。重新枚举短链和末端排列，复算 47 组网格和覆盖，代入可行表，重建 141 个公式，验证精简反证，重算全部轨迹。 |
| `bash verify.sh --raw` | 全检外，取消对称性化简，对所有排列逐一运行，比较完整的 2,232 项存活名单。 |
| `bash verify.sh --quick --lrat "$traces"` | 另用 Python 重放全部带提示的推导。 |
| `bash verify.sh --quick --lean` | 另用配置了 mathlib 的 Lean 4.19.0 检查局部引理。 |
| `bash verify.sh --raw --lrat "$traces" --lean` | 合并全部检查。 |

快速检查使用 Bash、基本命令和 Python 3.10 及以上的标准库（含 lzma）。已分别使用 Python 3.12.16 和 3.14.4。默认全检另需 C++17 编译器，可用环境变量 CXX 指定单个编译器的路径，也可用 ZIG 指定 Zig 可执行文件。实测使用 Zig 0.14.1 的 C++ 前端。JOBS 控制并行数，默认 3，内存紧张时可用 `JOBS=1 bash verify.sh`。本机在独立副本上用四个进程全检并核验 Lean 约 3 分钟。取消对称性化简另外约 10 分钟。时间与机器和编译缓存有关。

## 从表中取得控制器

~~~python
from fractions import Fraction as Q
from region import controller

row, p = controller((4, 6), Q(4))
alpha = (Q(0),) * 3
act = p.update(0, 0, alpha)
# 本例真实增益为 1/2。实际割线由本机两次测速给出。
secant = tuple(x / 2 for x in act.increment)
gain, load, word = p.identify(alpha, act, secant)
print(row, gain, load, word)
~~~

对应核验册第 7 页。层号和字从零起，根的入字索引为零。update 看不到真实增益和负载。增量向量全零时有一项小激励，发字仍按理想规则。预算覆盖多张表时按字母数和、乘积、字典序依次选择，保证可行。程序没有对给定预算优化实际峰值。

[tables](tables/) 中的 JSON 含 capacity 和 pairs。非末端一行的四对字对应掩码 0、1、2、3，反向掩码 7、6、5、4 交换每对中字的顺序。第一轴对应最低位。文件名按跳数列出字母数。四跳表接续八字由 control.read_table 的 extend 参数生成。

## 证据怎样连接

| 程序 | 对应证据 |
| --- | --- |
| [lower.cpp](lower.cpp) | 展开两至三跳的历史，删除无支持的字对，必要时拆分一个变量。与 [lower.csv](results/lower.csv) 比较。 |
| [cuts.cpp](cuts.cpp)、[orbits.py](orbits.py) | 整数网格与单点网格，核对 [取商计数](results/cuts.csv)、[原始计数](results/cuts_raw.csv)、[47 个代表](results/five.txt) 和 [2,232 组原始排列](results/five_raw.txt)。每行前三列是三轴末端秩，后面是两个最大深度和轨道大小。 |
| [boxes.py](boxes.py)、[families.py](families.py) | 用集合实现 47 个代表的盒递推，逐盒核对 [坐标置换、反射和列表包含](results/cover.csv)，按七种标记列出 141 个实例。 |
| [logic.py](logic.py)、[skip.py](skip.py) | 构造有限必要条件，允许正反向观测独立选字。后者跨过允许完整传递信息的一层。 |
| [positive.py](positive.py) | 由五张可行表构造完整布尔赋值，直接检查 [35 个可行实例](results/positive.csv) 的 9,700,868 条子句。 |
| [proofs.py](proofs.py)、[rup.cpp](rup.cpp) | 从重建的原式选择部分前提，检查 [压缩反证](proofs/)，逐项比对 [计数及 SHA-256](results/proofs.csv)。 |
| [lrat.py](lrat.py) | 另按正编号提示重放 [带提示的推导](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/relay-lrat.zip)，逐项比对 [提示条数](results/lrat.csv)。 |
| [region.py](region.py) | 对照六项排除、公式和六组分配。每坐标超过最大阈值的整数归为同一类。第六跳代表任意后续边。 |
| [control.py](control.py)、[simulate.py](simulate.py) | 以分数运算检查弧余量，从动力学重算速度、辨识、制动、保持和峰值，逐例比对 [精确记录](results/simulation.csv)。 |
| [checks.py](checks.py) | 检查文中计数和两例手算，复算 [旧表](results/previous_4_6.json) 比值，另测试错误证书、成环的表、非法观测和参数。 |

文件名如 469x-00.xz，前四个字符给出前四跳上限，x 表示该跳无限制，第五跳均为七字。连字符后为末端代表的零起编号。46xx 仅覆盖部分代表，需与 469x 和 46x8 的相应检查组合。详见 [核验册第 5 页](audit.pdf)。第四跳的附加要求只在第二跳为六字、第五跳为七字时出现。原先更强的猜测被 [这张可行表](tables/4_7_9_7_7.json) 否定。

## 两种反证格式

紧凑文件解压后第一行是严格递增的原始子句编号的正差分。后续每行一个以零结尾的子句，最后是空子句。C++ 检查器通过反向单位传播逐一核验。带提示文件由 CaDiCaL 2.1.3 的文本 LRAT 输出删去无关步骤和删除指令而得，只保留正提示。从完整原式直接核对每个提示。两种格式检查同一批推导，共 626,767 条。两个检查器共用公式生成程序，其正确性仍需数学和代码审阅。

单份重放或重新生成可用以下命令。最后一行才需要 CaDiCaL，输出写入新目录，求解轨迹和压缩字节可能不同。

~~~bash
(manifest=$PWD/results/lrat.sha256; cd "$traces" && sha256sum -c "$manifest")
scratch=$(mktemp -d)
c++ -std=c++17 -O3 rup.cpp -o "$scratch/rup"
python3 proofs.py --checker "$scratch/rup" 469x-00
python3 lrat.py --folder "$traces" 469x-00
python3 lrat.py --solver cadical --folder "$scratch/lrat" --compact "$scratch/rup-traces" 469x-00
~~~

## Lean 和核验范围

使用 Lean 4.19.0 与 mathlib 提交 c44e0c8ee63ca166450922a373c7409c5d26b00b。可以使用已配置的 LEAN_PATH，或在已构建对应版本的 mathlib 项目根目录执行以下命令，把示意路径改为本目录的绝对路径。

~~~bash
lake env bash /path/to/relay/verify.sh --quick --lean
~~~

- [Transfer.lean](Transfer.lean) 核验支撑线、初始比较、顺序、闭包和传递。
- [Projection.lean](Projection.lean) 核验交替轨迹比较和两步传播。
- [Alternation.lean](Alternation.lean) 从极值匹配条件推出角不等式与网格归纳。
- [Envelope.lean](Envelope.lean) 核验条件区间、临界点、同侧和异侧速度界。
- [Capacity.lean](Capacity.lean) 核验六项排除与容量公式、六组见证向量之间的等价，以及代价下界。

这些文件没有把原始物理模型、程序生成的全部约束和穷举整体形式化。精确仿真用于检错。连续参数上的保证来自解析推导。文献和未验证事项详见 [RELATED.md](RELATED.md)。

## 额外的端点与中点检查

[corners.py](corners.py) 独立于轨迹抽样，直接用分段速度公式核查有限的边界实验。对长度 1 至 6 和 10 的每组极小分配取四种质量比，合计 88 个配置。每台取下端、中点、上端三个增益。观测取全部增益共有观测盒的角及该增益自身观测盒的角，固定增益下相同的角只计一次。

按入字和出字分别记录各折点上速度的逐轴上下界。只要传入字相同，接收节点任一局部参数都可与发送方相应的历史组合。程序逐层确认每个字都能到达，然后在同一字下将一侧上界减去另一侧下界，两个方向都检验。由于折点之间为线性段，这给出所选有限集合上的精确峰值。

[记录](results/corners.csv) 涵盖 158,760 个局部响应和 5,656,908 对相容的相邻响应。最后一列为静默值与峰值之差除以名义余量 γ。该有限集合不替代连续参数证明，计数也不与整链仿真相加。这项补充检查单独运行。

~~~bash
tmp=$(mktemp)
python3 corners.py --jobs 3 > "$tmp"
cmp "$tmp" results/corners.csv
~~~

## 重建论文

在仓库根目录执行 `bash tools/papers.sh relay`。Tectonic 0.15.0 首次可能下载 TeX 资源，已缓存时可设置 `CACHED_ONLY=1`。新文件写入脚本打印的独立目录。对应源文件为[论文](paper/path.tex)、[简报](paper/brief.tex)、[核验册](paper/audit.tex)和[题录](paper/references.bib)。PDF 元数据和字体子集可能随工具版本变化。
