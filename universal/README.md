# 切换系统在瞬态约束下的最小干预与转换代价

**Intervention Under Transient Constraints: A Variational Law for Switched Systems**

独立理论研究 · 2026 年 12 月 12 日 · AI 生成、未获人工同行评议

对每次请求，监督器可以放行或改写。如果约束任意时刻开始的放大，最少要比只要求长期衰减时多改动多少请求？本稿把前版的具体二阶问题推广到有序历史动力学，并给出序关系失效时的反例和可解族。

## 审阅入口

| 成品 | 内容 |
| --- | --- |
| [01 研究成果简报](deliverables/01_研究成果简报.pdf) | 两页，先读四阶段反例 |
| [00 English manuscript](deliverables/00_IEEE_Manuscript.pdf) | IEEE 双栏体例，完整英文稿 |
| [02 中文研究论文初稿](deliverables/02_研究论文初稿.pdf) | 模型、上下界、严格正矩阵实现、实验 |
| [03 实验结果与图表](deliverables/03_实验结果与图表.pdf) | 有限预算区间、算法证书、消融和失败情形 |
| [04 理论推导与证明](deliverables/04_理论推导与证明.pdf) | 独立证明，含无序族、价格公式与不可计算性 |
| [05 文献调研与创新性分析](deliverables/05_文献调研与创新性分析.pdf) | 直接近邻、优先权风险和内部审稿问题 |
| [06 实验源代码及复现说明](deliverables/06_实验源代码及复现说明.zip) | 可单独运行，含源码与论文源文件 |
| [完整审阅包](deliverables/研究成果完整包.zip) | 含全部成品、原始数据、证书、图表、检索快照和运行日志 |
| [交付文件校验表](deliverables/SHA256SUMS) | 在 deliverables 下运行 sha256sum -c SHA256SUMS |

![四阶段与双通道验证](figures/certificates.png)

### 哪些结论值得检查

* **首项的来源。** 对有序、可作 Hölder 加性表示的对数增长，额外改动率的一阶系数由最优遍历阶段之间的有向代价、停留速度及每个循环区间约束共同决定。单通道含中性测度。多个通道要求最优速度在有正价格的坐标上满足内部条件。先看 04 中的式 (A) 至 (E)。
* **两阶段限制的代价。** 用 2k 个临界阶段构造完整系数 1/6、最优两阶段系数 k/6。可把这一比值任意精确地实现于严格正可逆矩阵对。该构造需校准各周期均值，维数会增长。六维全矩阵代数算例是另一项双阶段应用。
* **有限预算的严格区别。** 变化词的整数最优值只给出在线改动率下界。上界另从扣减历史影响后的问题构造。见 [上下界及可执行词](results/enclosures.csv) 和 [两位记忆反例](src/finite_game.py)。无序的整数参数族也有全预算精确解。
* **一般矩阵的能力边界。** 有严格收缩词时得到无隙价格公式。即便两个有理输出矩阵稳定且正交共轭，仍不能统一近似其无预算最优值。死亡性归约使用非正矩阵，并允许维数增长。

优先权仍需领域专家复核。实验为本地合成离散模型，未对实际网络或机器人执行操作，未向期刊投稿。原有二阶网络应用和初始 18 篇论文、五项项目的核查保留在[上一版目录](../README.md)及仓库提交 `5f75ddc`。

## 复算

在本目录或 06 解压后的目录中操作。使用 Linux、Python 3.12 和支持 C++17 的编译器。本次环境及各阶段秒数见 [运行记录](logs/replay/environment.txt) 和 [耗时表](logs/replay/time.txt)。程序不使用 GPU。大型证书会占用数百 MB 内存，建议预留 2 GB 内存和临时编译空间。网络只在首次安装依赖或主动更新文献时需要。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash run.sh experiments
```

这会构建临时共享库，重算全部 78 个有限图优化问题、九项离线检查、模拟和统计表，重绘 PDF 与 360 dpi PNG。使用单线程 BLAS，脚本依赖 Python 断言，不要启用优化删除断言。若已下载含数据的完整包，可先跳过求解，直接运行 `bash run.sh test`。无参数运行 `bash run.sh` 等价于实验复算。再次运行会覆盖生成表和重放日志，原始工作记录另存于 logs 根目录。

要重建论文，还需 TeX Live（含 IEEEtran 类和 BibTeX 样式、XeLaTeX、pdfLaTeX、xurl、titlesec、enumitem 等）、Noto Serif CJK SC、Noto Sans CJK SC、DejaVu Sans Mono 和 Poppler。验证过的环境为 Debian 上的 TeX Live 2025/dev。以下命令分别执行完整重算和成品验证。

```bash
bash run.sh all
python verify_release.py
```

已有实验结果时 `bash run.sh paper` 只再生成文献表、图和论文。若需自行生成两套压缩包，运行 `python package.py`。校验已下载的原成品请在覆盖之前执行 `python verify_release.py --manifest`。完整包为避免自嵌套，在压缩包内部使用独立的 `ARCHIVE_SHA256SUMS`，在解压后的项目根目录执行 `sha256sum -c ARCHIVE_SHA256SUMS`。不同平台的字体、图表元数据和压缩时间可导致 PDF、ZIP 字节不同。

## 如何追查一条记录

| 对象 | 算法、输入和结果 |
| --- | --- |
| 定向环 | [历史图](src/phase_graph.py) 先列出纯词和接缝，再构造前缀机并合并等价类。按 k 选确定性本原词，例子不要求采用证明中同一组代表。 |
| 原预算 | [C++ 搜索](src/exact.cpp) 与 [独立整数验证](src/oracle.py)。[四阶段](results/oracle.csv)、[其他阶段数](results/extra.csv) 和 [双通道](results/vector.csv) 保存每个最优周期。 |
| 安全上界 | [bracket.py](src/bracket.py) 对每个选中容量扣减历史裕度。safe_word 字段从首位周期重复，1 放行，0 沿用上次输出。 |
| 证书 | data 下 9 份 proof 或 vector 的 NPZ 文件，含 p、q、h、pol。全部运行逐边验证，另保存代表预算的完整标签。原预算周期和备用词全部独立按原始历史复算。 |
| 请求博弈 | [finite_game.py](src/finite_game.py) 和 [unordered.py](src/unordered.py)，分别生成 [有限差距](results/game.csv) 与 [无序族](results/nonorder.csv)。 |
| 一致性模拟 | [参数](config.json)、[矩阵及响应](src/positive.py)、[配对与精度核对](src/extended.py)、[校正检验](src/statistics.py)。[配对原表](data/paired.csv) 为 6720 行。 |
| 原始数组 | data/positive.npz 中 x 为请求数组，末组由上次输出的补位生成，存储的零行为占位。phase 加宽度为按最后一轴 np.packbits 压缩的输出，按 np.unpackbits 解码。initial 为 64 组节点初值，measures 加宽度依次为对数峰值、单位正向量归一化累计最大上升和终端对数范数。 |
| 文献 | [数据库](evidence/catalog.csv)、[BibTeX](paper/references.bib) 和 120 份查询快照。核心复算离线读取目录。可选在线更新脚本不属于实验流程，排名和下载可用性会随时间变化。 |
| 文稿 | 英文入口为 [ieee.tex](paper/ieee.tex)，中文入口为 [zh.tex](paper/zh.tex)。中文主稿与附册共用 mainproof.tex、special.tex 等以避免公式漂移。[绘图](src/figures.py) 直接读取结果表。 |

`logs/initial_*_error.txt` 记录两次失败。选题、假设修正与尚未解决的问题见 [NOTES](NOTES.md) 和 [进度记录](PROGRESS.md)。所有代码、推导与写作由 AI 完成。未虚构作者、资助、合作或同行评审。
