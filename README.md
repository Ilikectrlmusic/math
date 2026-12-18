# 网络控制与离散数学

[English](README.en.md) · [论文目录](PAPERS.md) · [按项目复现](REPRODUCE.md) · [本版复算记录](VERIFICATION.md) · [数据与校验](DATA.md) · [BibTeX](CITATION.bib) · [版本 v2026.12.18](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18)

**七个项目，十四篇主稿。** 这里研究设备能从有限消息中学到什么，何时需要更新控制，以及减少干预会带来多大的瞬态放大。每篇主稿均附推导、代码或证书，以及单独的复现说明。

- **阅读论文**　下载 [PDF 合集 · 10.2 MiB](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/math-papers.zip)，解压后打开 `index.html`。含主稿和附册共 26 份 PDF、322 页，可离线阅读和试算。
- **核验结论**　下载 [源码 ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip)，解压后在根目录运行 `bash tools/check.sh`。大体积轨迹与第二套证明可[分包下载](DATA.md)，无需 Git 历史。

## 先看一个例子　五跳通信各要多少个字母

六台三轴设备沿单向链依次标定，每台的三个轴共用一个未知增益，负载可独立变化。每跳只能发一个无差错的字。要让全程最坏相邻速度差严格小于静默时的下确界，能否把每一跳都压到单独所需的最小字母数？

![逐跳下界 4、6、7、7、7 无法同时达到。第五跳增加一个字母，或同时增加第二、三跳的预算，就有可行方案。](relay/budgets.svg)

**五跳是首次出现冲突的长度。** 第五跳从 7 增至 8，就能达到唯一的最小字母数之和 32。若第五跳只能用 7 个字母，前三跳改成 4、8、8 也可行。两种方案按边定长编码都只需 14 位。[完整的六组最小分配](relay/README.md)给出了任意五跳预算的判据。

这个结论要求质量比 $3<L\leq 5$、精确本机读数、可任意缩短的正传输时间，且不能用时刻或沉默传信。取 $L=4$ 时，首种可行构造保证的改善量只有约 $1.30\times10^{-10}$。在合集中点击“五跳容量”可以自行修改预算。

[三页简报](relay/brief.pdf) · [完整论文](relay/path.pdf) · [证明核验册](relay/audit.pdf) · [141 个公式的证书摘要](relay/results/proofs.csv) · [复验步骤](relay/REPRODUCE.md)

## 按问题选读

| 研究问题与项目 | 在文中条件下得到的结果 | 论文与复现 |
|---|---|---|
| [三轴标定链](relay/) · 单跳下界能同时实现吗 | 前四跳可以。五跳有六种逐项极小分配，第六跳起每跳至少八个字母。 | [PDF](relay/path.pdf) · [复现](relay/REPRODUCE.md) |
| [通信图与同步图](networks/) · 谁能看见谁的响应 | 标量五点环沿路径通信，入口只能区分两个字时，后续三跳都达到四字后，再增加精度也不降低最优峰值。 | [PDF](networks/networks.pdf) · [复现](networks/REPRODUCE.md) |
| [短窗标定](dwell/) · 一位下行能改善多少 | 深度 1、质量比 4 时，静默与一位下行的峰值下确界分别为 24/11 和 27/13。另附 [140 组分数证书](dwell/results/certificates.csv)。 | [PDF](dwell/dwell.pdf) · [复现](dwell/REPRODUCE.md) |
| [同步运动中的辨识](motion/) · 如何分配力矩更新 | 五臂留出组中，逐级重估通过 64/64 个采样检查，固定 140 ns 合并方案通过 63/64 个。另有 [七篇配套研究](motion/README.md#七项配套研究)。 | [PDF](motion/motion.pdf) · [复现](motion/REPRODUCE.md) |
| [线性序](orders/) · 比较记录最多有几种 | $m$ 个对象、 $p$ 个全序可得到 $\min\lbrace m(m-1),2^p\rbrace$ 种记录。[八点到九点的图解](orders/results/profiles.svg)展示如何补齐最后八格。 | [PDF](orders/profiles.pdf) · [复现](orders/REPRODUCE.md) |
| [切换系统](universal/) · 限制切换阶段有何代价 | 在给出的 $2k$ 阶段族上，只保留两个阶段将一阶代价系数从 $1/6$ 提高至 $k/6$。 | [英文稿](universal/deliverables/00_IEEE_Manuscript.pdf) · [中文简报](universal/deliverables/01_研究成果简报.pdf) · [复现](universal/REPRODUCE.md) |
| [惯性网络](inertial/) · 改动率接近下界时瞬态有多大 | 在指定谱带，最小增益的对数按额外预算的倒数增长。[区间证书](inertial/results/certified.json)给出首项系数的上下界。 | [英文稿](inertial/deliverables/00_IEEE_Manuscript.pdf) · [中文简报](inertial/deliverables/01_研究成果简报.pdf) · [复现](inertial/REPRODUCE.md) |

## 快速核验

在 Linux 或 WSL 的源码根目录运行。推荐 Python 3.12、Bash、GNU Coreutils 和 diffutils。前两条命令分别检验图中的前两行，最后一条检查全部项目。均可离线执行，只用 Python 标准库。

~~~bash
python3 relay/region.py 4 6 7 7 7
python3 relay/region.py 4 6 7 7 8 --L 4
bash tools/check.sh
~~~

[复现索引](REPRODUCE.md)把文件校验、完整枚举、数值重算和 Lean 核验分开列出。[数据说明](DATA.md)记录每个附件的用途、来源与已知缺失。引用数值时请标明版本、假设和表格行。

## 证据的范围

所有材料均由 AI 参与推导、编程和写作，尚未经独立同行评议。研究基于数学模型与合成数据，没有硬件验证。期刊模板不表示已投稿或录用。

- 峰值、相对静默的改善量和样本均值是不同的量。见[短窗标定的负结果](dwell/research_notes/failures.md)与[双图标定的配对实验](networks/results/refinement.csv)。
- 有限轨迹检验只覆盖所列参数、读数和采样时刻。参见[反馈批数数据的恢复记录](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑)和[十五点排程笔记的重建说明](motion/chain/notes/finite.md)。
- 形式化范围以[线性序的声明](orders/formal/README.md)和[三轴链的局部引理](relay/REPRODUCE.md)为准。模型到离散问题的归约和适用条件仍需独立审阅。
