# 复现 · 链式排程与有限精度

[项目首页](README.md) · [论文](chain.pdf) · [总索引](../../REPRODUCE.md)

本项目的全部核验输入和压缩数据都在源码中，不需要额外下载。以下命令均从源码根目录开始。建议 Linux 或 WSL、Bash、GNU 工具、Python 3.12。

## 离线复验

~~~bash
bash tools/check.sh motion chain
~~~

脚本先核对 [SHA-256 清单](MANIFEST.sha256)，再依次执行三个标准库程序。要看它们的原始输出，可单独运行以下命令。

~~~bash
(cd motion/chain && python3 -B tests/verify_finite.py)
(cd motion/chain && python3 -B tests/grid_check.py)
(cd motion/chain && python3 -B tests/summary.py)
~~~

1. [名义检查](tests/verify_finite.py) 从 [design.json](results/design.json) 和 [schedules.csv](results/schedules.csv) 重新构建物理包络，核对首段、盒端点、同批返回及反射覆盖，输出对应 [finite_check.txt](logs/finite_check.txt)。层号为消元编码，3 先行动，1 最后行动。
2. [网格检查](tests/grid_check.py) 把首输入舍入后重新计算两条条件线，输出对应 [grid_check.txt](logs/grid_check.txt)。前四项 `REJECT` 是有意保留的失败对照。46 位的 `PASS` 对应启动证明中的名义界。
3. [分组程序](tests/summary.py) 校对 `group, seed, rep` 主键、行数和超限符号，输出对应 [counts.csv](results/counts.csv)。`replays` 两列记录策略名与首输入小数位数，`-1` 表示未舍入。`grid` 两列是时间和噪声的十进制负指数，例如 18、40 表示 $10^{-18}$ 和 $10^{-40}$。

## 重算 48,384 条方案记录

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r motion/chain/requirements.txt
bash tools/replay.sh motion chain
~~~

[复跑入口](../../tools/replay.sh) 建立新副本。先运行 [有理消元](tests/rational.py)、[分层检查](tests/orders.py) 和 SymPy 的 [F2](src/identities.py)、[F6](src/middle.py) 符号核验。然后移出存档数据，使用 [六个种子与七类工况](configs/replay.json) 按 [replay.py](src/replay.py) 和 [grid.py](src/grid.py) 重新生成压缩表。三张表按解压后的字节比较，分组计数也单独对照。排程表是待检验的输入，复跑无需重新搜索该表。

| 表 | 行数 | 观察量 |
|---|---:|---|
| [parameters.csv.gz](data/parameters.csv.gz) | 2,688 | 每个工况的 15 个增益与 15 个负载 |
| [replays.csv.gz](data/replays.csv.gz) | 32,256 | 反馈模式、端点峰值、力矩平方积分和两种超限标志 |
| [grid.csv.gz](data/grid.csv.gz) | 16,128 | 网格更新、复位、初步增益估计和两种超限标志 |

按工况配对，多次运行复用同一组参数。`replays` 的舍入试验只改变首输入，`grid` 更新与复位也要落在网格上，二者的比较目标不同。论文中的数值是数学模型下的有限见证。原笔记的缺失范围见 [F8 重建说明](notes/finite.md)。

## 重建论文

在源码根目录执行 `bash tools/papers.sh motion chain`。所需排版环境见[统一说明](../../REPRODUCE.md#重建论文)。
