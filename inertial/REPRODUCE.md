# 复现 · 切换惯性网络

[项目首页](README.md) · [主论文](deliverables/00_IEEE_Manuscript.pdf) · [中文附册](deliverables/04_理论推导与证明.pdf) · [复现索引](../REPRODUCE.md)

## 先核对，再重算

从源码根目录执行。第一行仅核对 [项目文件](CHECKSUMS.sha256) 和 [六份 PDF](deliverables/SHA256SUMS)，后续两条复算命令各用一份全新副本。使用 Linux 或 WSL、Bash、Python 3.12、GNU 工具与 `c++`（C++17）。已安装依赖即可离线运行，不用另取 Release 数据。

~~~bash
bash tools/check.sh inertial
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r inertial/requirements.txt
bash tools/replay.sh inertial
bash tools/replay.sh inertial full
~~~

常规复算运行 9 项单元测试，含临时编译的 C++17 滚动基线。完整复算执行 `bash reproduce.sh --numeric`，计算区间、曲率、网络、记忆和压力场景，再次执行测试。结果保留在 `Working copy` 打印的目录。使用单线程 BLAS、保留 Python 断言。检查断言和关键数值，编译器、舍入与图形元数据会影响逐字节对照。

## 如何读出区间

~~~bash
python3 - <<'PYCODE'
from decimal import Decimal
import json
from pathlib import Path
data = json.loads(Path("inertial/results/certified.json").read_text())
lo, hi = [Decimal(i) / data["scale"] for i in data["kappaGain"]]
print(lo, hi)
assert Decimal("0.0010898006") < lo < hi < Decimal("0.0010898008")
PYCODE
~~~

其他整数列的缩放、压缩数组的列次序和数据筛选见[字段字典](DATA.md)。[测试定义](tests/test_main.py)与[实验配置](configs/experiment.json)给出明确输入。平均干预率与最坏增益分开检查。

## 重建论文和原生脚本

在源码根目录执行 `bash tools/papers.sh inertial` 即可在新目录排版。该入口使用 Tectonic，另需 Noto Serif CJK SC、Noto Sans CJK SC 与 DejaVu Sans Mono 字体。旧版英文稿原用 pdfLaTeX，Tectonic 的字体替代可能改变分页。收录版 PDF 保持原样。

以下命令和选项均相对 `inertial/`，适合在副本中运行，会更新同名文件。沿用原排版环境时按下面的 TeX Live 说明执行。

- `bash reproduce.sh --numeric` 运行区间证书、符号和枚举核验、网络、半定规划、鲁棒性、施压输入和测试。
- `bash reproduce.sh --archive` 还复算早期两版主实验与全部正式图表。
- `bash reproduce.sh --pdf` 另编译中英文稿和附件。已有数据时可单独运行 `python -m experiments.plots`、`bash paper/build.sh`。
- PDF 需 TeX Live 的 XeLaTeX、pdfLaTeX、BibTeX、IEEEtran 类与同名文献样式、latex-extra、推荐字体、Noto Serif CJK SC、Noto Sans CJK SC 及 DejaVu Sans Mono。Debian 常用包为 texlive-xetex、texlive-latex-extra、texlive-publishers、texlive-fonts-recommended、fonts-noto-cjk 和 fonts-dejavu-core。以 `kpsewhich IEEEtran.cls` 和 `kpsewhich IEEEtran.bst` 检查安装。若发行版未提供，可安装 [CTAN 的 IEEEtran](https://ctan.org/pkg/ieeetran)。使用期刊模板不表示已投稿。
