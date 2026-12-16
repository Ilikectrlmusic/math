# 复现指南 · Reproduction guide

[研究目录](README.md) · [线性序的 Lean 工程](orders/formal/) · [历史轨迹](#历史轨迹)

## 先核对分发文件

在 Linux 或 WSL 的仓库根目录运行。使用 Bash、GNU Coreutils、diffutils 与 Python 3.12 标准库。关闭 Python 优化模式，保留断言。

```bash
bash tools/check.sh
```

成功时最后一行是 `Offline checks passed.`。脚本核对两组各六份 PDF 及 `motion`、`orders`、`dwell` 三个项目清单内的文件。另行执行以下计算。

- 线性序检查八个对象上的 56 种比较记录、增加第九个对象后的全部 64 种记录，以及前 13 个维数中各前缀的记录数。
- 短窗标定重新核验 140 组有理数证书、数据行数和异常清单，并比较五点反例的输出。

散列校验只能确认与分发版本一致。一般定理的形式化范围见 [Lean 说明](orders/formal/README.md)。安装 elan 后，可从 `orders/formal/` 运行 `lake exe cache get` 和 `bash check.sh`。工具链和依赖首次下载需要网络。

## 选择一项复算

在仓库根目录创建 Python 环境。下列依赖覆盖表中五条命令。仅复算一个项目时也可以使用对应目录的 requirements.txt，机械臂的这项测试使用 [pressure 的依赖](motion/pressure/requirements.txt)。需要 GNU tar，惯性网络测试另需 PATH 中有支持 C++17 的 `c++`。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r dwell/requirements.txt
bash tools/replay.sh orders
```

| 仓库根目录下的命令 | 计算与预期结果 |
| --- | --- |
| `bash tools/replay.sh orders` | 重新计算 1 至 27 维的表格，与 [optimal.csv](orders/results/optimal.csv) 逐行比较。成功时 diff 无输出。 |
| `bash tools/replay.sh universal` | 用已有数据运行两组[测试](universal/tests/)，包括有限图与响应检查。 |
| `bash tools/replay.sh inertial` | 运行 [9 项单元测试](inertial/tests/test_main.py)，其中滚动基线会临时编译 C++ 共享库。 |
| `bash tools/replay.sh motion` | 检查反馈批数证书和七点算例，再独立核对[全部 32,768 种标签](motion/chain/notes/finite.md)。 |
| `bash tools/replay.sh dwell` | 耗时较长。重算设计、时延、有限信道、锥优化和模拟统计。脚本逐字节比较五份精确数据，浮点表需另行比较。 |

每次调用都把项目复制到 `replay/` 下的新目录。首行显示该目录，便于保留结果和检查日志。`dwell` 还会打印内层输出位置。各项目的原生脚本可能覆盖生成文件，完整重算请在新副本中操作。

| 在对应子目录运行 | 用途 |
| --- | --- |
| [inertial](inertial/) 内运行 `bash reproduce.sh --numeric` | 证书、仿真、统计与测试 |
| [universal](universal/) 内运行 `bash run.sh experiments` | 重新求解有限图问题，生成模拟和图表 |
| [motion](motion/) 内运行 `bash rerun.sh full` | 基础五臂实验。其他课题各有自己的依赖和脚本，部分需要 networkx 或 C++17 |

旧版 PDF 和实验笔记中出现的打包脚本、检索快照和旧路径可在[历史目录](https://github.com/Ilikectrlmusic/math/tree/b083b0bb6ef666bf1288268a9d6be9997677e5c1)对照。原根目录的惯性网络项目现位于 `inertial/`。不同平台的浮点舍入、耗时、图表元数据及字体可能不同。

## 历史轨迹

[数据清单](tools/motion-files.tsv)逐行记录相对路径、字节数和 SHA-256。共 1,165 份文件，约 777 MiB。上面的核验命令无需这些文件。下载 ZIP 的读者如需历史数据，请先按[首页](README.md)说明进行 Git 克隆。

```bash
python3 tools/restore_motion.py list
# 浅克隆需要取得历史提交。这一步可能下载整个旧快照。
git fetch --depth=1 origin b083b0bb6ef666bf1288268a9d6be9997677e5c1
python3 tools/restore_motion.py base ../motion-base
```

把 `base` 换成列表中的其他名称可以提取单个子课题，用 `all` 提取全部。输出目录必须尚不存在。程序从本地 Git 历史读取文件并逐一验证尺寸与散列。单选只减少提取量。检查旧五臂数据时，把代码复制进刚生成的副本。

```bash
cp -R motion/. ../motion-base/motion/
(cd ../motion-base/motion && bash rerun.sh check)
```

## English quick start

Run `bash tools/check.sh` on Linux with Python 3.12 for the offline integrity checks, finite examples and rational certificates. For a numerical replay, activate the environment above and run `bash tools/replay.sh PROJECT` with a project name from the table. Each run writes to a fresh directory under `replay/`. The inertial tests require a C++17 compiler. For the formal proofs, install elan, enter `orders/formal`, then run `lake exe cache get` and `bash check.sh`. The optional commands above fetch a historical snapshot and extract verified motion data to a new directory. A shallow clone keeps the initial download small.
