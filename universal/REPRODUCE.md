# 复现 · 切换系统

[项目首页](README.md) · [主论文](deliverables/00_IEEE_Manuscript.pdf) · [中文附册](deliverables/04_理论推导与证明.pdf) · [复现索引](../REPRODUCE.md)

## 先核对，再重算

从源码根目录执行。第一行仅核对 [项目文件](CHECKSUMS.sha256) 和 [六份 PDF](deliverables/SHA256SUMS)，后续两条复算命令各用一份全新副本。使用 Linux 或 WSL、Bash、Python 3.12、GNU 工具与 `c++`（C++17）。已安装依赖即可离线运行，不用另取 Release 数据。

~~~bash
bash tools/check.sh universal
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r universal/requirements.txt
bash tools/replay.sh universal
bash tools/replay.sh universal full
~~~

常规复算执行 [tests/check.py](tests/check.py) 与 [tests/extra.py](tests/extra.py)。完整复算执行 `bash run.sh experiments`，重新求解 78 个有限图问题、模拟、生成统计表并重绘图。结果保留在 `Working copy` 打印的目录。使用单线程 BLAS、保留 Python 断言。检查断言和关键数值，编译器、舍入与图形元数据会影响逐字节对照。原生运行的[环境记录](logs/replay/environment.txt)与[各阶段用时](logs/replay/time.txt)可用来估算复算开销。

## 从结果追溯证书

先读[有界预算区间](results/enclosures.csv)，区分有限变化词问题与实际在线改动率的上下界。再看[请求博弈](src/finite_game.py)和[无序族](src/unordered.py)能否给出反例。[分组说明](README.md#如何追查一条记录)列出各模型的原始输入。完整求解会构建临时 C++ 共享库，建议预留 2 GB 可用内存。

## 重建论文和原生脚本

在源码根目录执行 `bash tools/papers.sh universal` 即可在新目录排版。该入口使用 Tectonic，另需 Noto Serif CJK SC、Noto Sans CJK SC 与 DejaVu Sans Mono 字体。旧版英文稿原用 pdfLaTeX，Tectonic 的字体替代可能改变分页。本版修复了证明附册中一条 DOI 的点击地址，英文主稿保留原排版。

以下命令和选项均相对 `universal/`，适合在副本中运行，会更新同名文件。沿用原排版环境时按下面的 TeX Live 说明执行。

原生 `bash run.sh experiments` 会构建临时共享库，重算全部 78 个有限图优化问题、九项离线检查、模拟和统计表，重绘 PDF 与 360 dpi PNG。使用单线程 BLAS，脚本依赖 Python 断言，不要启用优化删除断言。使用仓库附带的结果时，可先跳过求解，直接运行 `bash run.sh test`。无参数运行 `bash run.sh` 等价于实验复算。再次运行会覆盖生成表和重放日志。

要重建论文，还需 TeX Live（含 IEEEtran 类和 BibTeX 样式、XeLaTeX、pdfLaTeX、xurl、titlesec、enumitem 等）、Noto Serif CJK SC、Noto Sans CJK SC、DejaVu Sans Mono 和 Poppler。验证过的环境为 Debian 上的 TeX Live 2025/dev。以下命令分别执行完整重算和成品验证。

```bash
bash run.sh all
python verify_release.py
```


已有实验结果时，可用 `bash run.sh paper` 重绘图表并编译论文。核对六份原始 PDF 时，请在覆盖前运行 `python verify_release.py --manifest`。使用仓库附带的文献表，复算无需查询书目服务。
