# 数据与下载 · Research data

[研究目录](README.md) · [复现索引](REPRODUCE.md) · [本版全部附件](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18) · [SHA-256 清单](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/SHA256SUMS)

**整套流程可以从 [源码 ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip) 开始。** 普通离线核验、查阅论文、重算实验都不要求取得 Git 历史。只读文章可直接下载 [PDF 合集](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/math-papers.zip)。基础五臂实验的 `rerun.sh check` 读取参考轨迹，需要下表的 `base`。三轴链常规全检使用源码内的精简证明，仅第二种证明格式需要 `relay`。

## 按项目取文件

| 内容与复验指南 | 数据名 | 文件数 | ZIP 大小 | 直接下载 |
|---|---|---:|---:|---|
| [五臂同步巡航](motion/REPRODUCE.md) | `base` | 13 | 92.9 MiB | [motion-base.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-base.zip) |
| [邻居通信](motion/network/REPRODUCE.md) | `network` | 157 | 162.8 MiB | [motion-network.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-network.zip) |
| [单程时延](motion/latency/REPRODUCE.md) | `latency` | 228 | 126.0 MiB | [motion-latency.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-latency.zip) |
| [双向回传](motion/roundtrip/REPRODUCE.md) | `roundtrip` | 314 | 175.0 MiB | [motion-roundtrip.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-roundtrip.zip) |
| [因果次序](motion/causal/REPRODUCE.md) | `causal` | 125 | 72.0 MiB | [motion-causal.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-causal.zip) |
| [同步约束图](motion/topology/REPRODUCE.md) | `topology` | 132 | 72.6 MiB | [motion-topology.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-topology.zip) |
| [反馈批数](motion/pressure/REPRODUCE.md) | `pressure` | 196 | 76.3 MiB | [motion-pressure.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/motion-pressure.zip) |
| [三轴链的正提示 LRAT 证明](relay/REPRODUCE.md) | `relay` | 141 | 49.2 MiB | [relay-lrat.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/relay-lrat.zip) |
| [失败记录与修正前的对照](#早期对照) | `pilots` | 46 | 18.5 MiB | [pilot-records.zip](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/pilot-records.zip) |

前七包是 1,165 份机械臂实验记录，`motion` 一次取得这七包。`all` 取得表中全部九包。十五台链式排程、短窗标定正式数据、双图标定、线性序和两项切换系统研究的复验输入已放在源码中。每个 ZIP 都按仓库相对路径保存。

### 在源码根目录下载

仅需 Python 3.10 以上标准库，推荐 3.12。将 `base` 换成上表的名字即可按需下载。输出目录必须尚不存在。

~~~bash
python3 tools/datasets.py list
python3 tools/datasets.py get base ../five-arm
python3 tools/datasets.py verify base ../five-arm
~~~

程序先校验整包大小、SHA-256、条目集合和解压后总量，随后按源码内的清单逐文件核对。全部通过时才把临时目录改成目标目录。下载多个项目时可用 `python3 tools/datasets.py get motion ../motion-data`。只需要核对解压后的某一包时可在同一目录使用 `verify`。

### 已在浏览器下载

将选中的 ZIP 原样放进 `../downloads`。以下例子只读取本地文件。

~~~bash
python3 tools/datasets.py get relay ../proof-data --archives ../downloads
bash relay/verify.sh --quick --lrat ../proof-data/relay/traces
~~~

也可以将所选包解压到一份新源码副本的根目录，与已有的 `motion/` 或 `relay/` 合并，再运行 `python3 tools/datasets.py verify 数据名 .`。避免覆盖自己的复算结果。单独核对下载时，保存 [SHA256SUMS](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/SHA256SUMS) 后在下载目录执行 `sha256sum --check --ignore-missing SHA256SUMS`，同时确认输出列出了预期文件名。源代码自动生成的压缩包不在这份附件校验表里。

### 五臂旧轨迹的独立复验

已取得 `base` 后，在源码根目录使用已安装 [数值依赖](motion/requirements.txt) 的 Python 环境。命令将代码复制进数据副本，保留原工作树。

~~~bash
cp -R motion/. ../five-arm/motion/
(cd ../five-arm/motion && bash rerun.sh check)
~~~

从头再算并与下载的数据对照，可改用 `bash tools/replay.sh motion base --data ../five-arm`。该命令另建工作目录，输出中区分仓库内参考表和额外下载的原始记录。严格比较解压后的 gzip 内容、NPZ 数组成员和 CSV 字段，只忽略明确列出的耗时字段 `elapsed`、`elapsed_main`、`elapsed_batch`。跨平台的浮点差异也会报告。

## 早期对照

`pilots` 单独保存 [早期压力试验中断时的输入输出](dwell/research_notes/failures.md) 及 [回传策略修正前的代码、轨迹和统计](motion/roundtrip/notes/experiments.md)。它们分别解压到 `dwell/data/failed/` 和 `motion/roundtrip/logs/pilot/`，供追踪失败原因，不能并入最终统计。`pressure` 中的 195 份有效轨迹来自保留的代码、配置与种子重算，184 份最初的损坏文件无法逐字节对照，见[数据恢复说明](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑)。

## 来源与校验

- [压缩包的文件名、大小和 SHA-256](tools/datasets.json) · [机械臂逐文件清单](tools/motion-files.tsv) · [LRAT 逐文件清单](relay/results/lrat.sha256) · [早期对照清单](tools/pilot-files.tsv)
- `motion` 与 `pilots` 的数据取自同一公开快照 `b083b0bb6ef666bf1288268a9d6be9997677e5c1`。历史笔记中仍有指向当时检索快照、试错脚本或运行日志的链接，复现主结果不依赖这些页面。
- 已有全量 Git 对象的读者可以离线运行 `python3 tools/restore_motion.py base ../from-git` 做交叉核验。它是保留的旧入口，只覆盖前七包。
- 用已验证的全套数据重新打包时，在空目录执行 `python3 /path/to/math/tools/datasets.py pack /path/to/data --tag v2026.12.18`。工具按固定次序和时间戳写入 ZIP，生成的 `datasets.json` 可与分发清单比较。

## English quick start

Download the [source ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip), extract it and open a terminal there. Pick a key from the table. Run `python3 tools/datasets.py get KEY ../fresh-data` to download, check and extract one archive. For offline use, add `--archives ../downloads` with the original ZIPs in that directory. The destination must be new. Use `verify KEY ../fresh-data` on an existing extraction. The seven motion archives form the `motion` group. The optional `pilots` archive contains superseded experiments and must be kept out of the final statistics. The standard repository checks require no downloads.
