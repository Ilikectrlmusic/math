# 复现索引 · Replication

[首页](README.md) · [English](README.en.md) · [论文](PAPERS.md) · [本版复算记录](VERIFICATION.md) · [数据与下载](DATA.md) · [源码 ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip)

## 离线核验

解压完整源码，在根目录运行。使用 Linux 或 WSL、Bash、GNU Coreutils、diffutils 和带 gzip、lzma 的 Python 3.12 标准库。无需 Git、额外数据或第三方 Python 包。保留相邻目录，部分项目会使用已有的模型或证书。

~~~bash
bash tools/check.sh
~~~

末行应为 `Offline checks passed.`。这一步核对文件清单、论文目录和引用，重算部分精确证书、反例和图表。两项切换系统在此步骤仅检查分发文件。完整模拟、三轴链的全量证明重放与 Lean 构建需单独执行。

## 按项目选择

第一列链接到每篇论文自己的复现指南，列出依赖、运行位置、预期结果与核验范围。第二列是 `bash tools/check.sh` 后的参数。例如只核对链式排程时运行 `bash tools/check.sh motion chain`。第三列为进一步复算的入口，在安装相应依赖后将参数接在 `bash tools/replay.sh` 之后。

| 指南 | 离线检查参数 | 复算参数 | 重点核对 |
|---|---|---|---|
| [三轴机械标定链](relay/REPRODUCE.md) | `relay` | `relay` | 从头生成 141 个布尔公式并重放精简证明。另有 `--raw`、`--lrat` 和 `--lean` |
| [通信图与同步图](networks/REPRODUCE.md) | `networks` | `networks --full` | 树、路径及有序图枚举。数值重算用 `--numeric`，重建分数证书用 `--regenerate` |
| [保持时间与标定](dwell/REPRODUCE.md) | `dwell` | `dwell` | 140 组原始与对偶证书，26 份数据与结果文件 |
| [线性序](orders/REPRODUCE.md) | `orders` | `orders` | 1 至 27 维的秩表，另有 [Lean 4 工程](orders/formal/README.md) |
| [切换系统](universal/REPRODUCE.md) | `universal` | `universal full` | 78 个有限图问题、统计与图。去掉 `full` 只运行测试 |
| [惯性网络](inertial/REPRODUCE.md) | `inertial` | `inertial full` | 区间、曲率、网络和压力场景。去掉 `full` 只运行单元测试 |
| [五臂同步巡航](motion/REPRODUCE.md) | `motion base` | `motion base` | 首段区间、64 组留出试验和对照 |
| [邻居通信](motion/network/REPRODUCE.md) | `motion network` | `motion network` | 等写入与广播预算的误差界 |
| [单程时延](motion/latency/REPRODUCE.md) | `motion latency` | `motion latency` | 静默极限与顺序反馈 |
| [双向回传](motion/roundtrip/REPRODUCE.md) | `motion roundtrip` | `motion roundtrip` | 回传时机、力矩与团队规模 |
| [因果次序](motion/causal/REPRODUCE.md) | `motion causal` | `motion causal` | 完全图和星形图 |
| [同步约束图](motion/topology/REPRODUCE.md) | `motion topology` | `motion topology` | 树深、直径及反馈轮数 |
| [反馈批数](motion/pressure/REPRODUCE.md) | `motion pressure` | `motion pressure` | 星形图分数界、七点反证与重算轨迹 |
| [链式排程](motion/chain/REPRODUCE.md) | `motion chain` | `motion chain` | 两次 32,768 个标签检查、48,384 条方案记录 |

## 复算与参考数据

[复算脚本](tools/replay.sh)使用临时目录或在 `replay/` 中创建新副本。后者会打印保留结果的路径，需要 GNU tar。各项目的 `requirements.txt`、C++17 编译器及可选 Lean 依赖见上表链接。数值复算采用单线程 BLAS，保留 Python 断言。跨平台末位差异应根据原始误差和残差判断。

以下用五臂实验演示。第一种方式从头生成数据并核对仓库内的结果表。第二种另下载原始记录，一次重算同时完成两类比对。选择一种即可。输出目录须尚不存在。

~~~bash
bash tools/replay.sh motion base
~~~

~~~bash
python3 tools/datasets.py get base ../ref-base
bash tools/replay.sh motion base --data ../ref-base
~~~

七组轨迹均支持 `--data`。可到[数据页](DATA.md)选择其中一包，或使用 `get motion` 取得全部七包。链式排程的压缩表已在源码内。额外的 LRAT 证明与早期失败对照另包提供。

## 重建论文

从源码根目录执行。排版与数值复算相互独立，使用已有图表。[排版脚本](tools/papers.sh)将工作文件和成品分别放在 `replay/papers-…/work` 和 `replay/papers-…/pdf`。可只运行需要的一行。

~~~bash
bash tools/papers.sh relay
bash tools/papers.sh motion chain
bash tools/papers.sh motion all
bash tools/papers.sh all
~~~

使用 Tectonic 0.15.0 测试，首次运行可能联网下载排版资源。缓存齐全时可用 `CACHED_ONLY=1 bash tools/papers.sh dwell`。新中文稿使用 Fandol。两项切换系统的中文材料还需 Noto Serif CJK SC、Noto Sans CJK SC 和 DejaVu Sans Mono。原始 TeX Live 流程见[切换系统](universal/REPRODUCE.md)与[惯性网络](inertial/REPRODUCE.md)。引擎、字体和元数据可影响分页或文件散列。

`motion` 默认只编五臂主稿，`motion all` 编该系列八篇。`all` 还会试编惯性网络的背景材料，公开合集只收[论文目录](PAPERS.md)中的 26 份 PDF。要验证目录并从收录版本生成离线合集，运行 `python3 tools/publications.py pack ../math-papers.zip`，目标文件须尚不存在。

## English quick start

From the extracted source root on Linux or WSL, run `bash tools/check.sh` with Python 3.12, Bash, GNU Coreutils and diffutils. No external Python packages or Git history are required for this step. The table links to individual guides. Append column two to `bash tools/check.sh` for a subset, or column three to `bash tools/replay.sh` after installing that project's dependencies. The latter runs the computations listed, with separate options for formal proofs and large reference datasets. See [downloads and validation](DATA.md#english-quick-start). Run `bash tools/papers.sh all` to rebuild the collection with Tectonic in a fresh working directory.
