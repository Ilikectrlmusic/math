# v2026.12.18 复算记录 · Verification report

[研究目录](README.md) · [逐项复现](REPRODUCE.md) · [附件校验](DATA.md) · [论文](PAPERS.md)

以下记录本版整理期间在同一台 Linux x86-64 主机上的检查。复算时保留断言，数值试验限制 BLAS 线程。主要环境为 Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、pandas 2.2.3、SymPy 1.14.0、Clang 19.1.7、Lean 4.19.0 与 Tectonic 0.15.0。各项目的依赖清单见复现指南。结果说明同环境下的可重复性，尚待独立团队评议。

## 证书、枚举与数值实验

| 项目 | 执行范围与观察结果 |
|---|---|
| [三轴链](relay/REPRODUCE.md) | 完整枚举 25,401,600 组末端排列，得到的 2,232 项存活名单与对称展开一致。重建 141 个公式，检查 626,767 步精简反证，正提示 LRAT 独立重放通过。35 个可满足测试、整链轨迹、边界算例和局部 Lean 引理均已复核。 |
| [双图标定](networks/REPRODUCE.md) | 完整枚举与留存表一致。核过 84 份原始与对偶证书，另从头生成分数证书与长环见证。双连杆仿真重算并比较了 1,083 个数组及汇总。 |
| [短窗标定](dwell/REPRODUCE.md) | 核过 140 份分数证书、56 个等式和 6 个严格分离。重算后，13 份数据与 13 份结果均匹配，比较时忽略 gzip 头和求解耗时字段 `solver_seconds`。 |
| [线性序](orders/REPRODUCE.md) | 全部前缀检验至 13 维，秩表重算至 27 维。构建 [Lean 工程](orders/formal/README.md)并检查 12 条声明的公理输出。指定序型的进一步分类未全部形式化。 |
| [切换系统](universal/REPRODUCE.md) | 运行 `run.sh experiments`，重新求解 78 个有限图问题，完成统计与绘图。两组共 9 项测试通过，另核对分发 PDF、书目与校验表。 |
| [惯性网络](inertial/REPRODUCE.md) | 运行 `reproduce.sh --numeric`，完成区间、网络、曲率、记忆和压力场景计算，9 项单元测试通过。两项切换系统的整套再生成图表均未要求逐字节相同。 |
| [十五点排程](motion/chain/REPRODUCE.md) | 对 32,768 个标签各做名义和舍入检查，保留预期失败的精度对照。重算 2,688 行参数、32,256 行反馈记录和 16,128 行网格记录。三份解压表与分组统计一致。原始 [F8 说明](motion/chain/notes/finite.md)正文缺失，本版依据程序和数据重建。 |

## 七组机械臂实验

每组在独立副本中先移开参考结果与图，再从空输出目录运行原生脚本。对照[仓库表格与附件](DATA.md)时使用[严格比较程序](tools/compare_motion.py)。下表按文件计数。

| 复算项目 | 源码内 | 附件 | 内容一致 | 仅计时不同 | 其他差异 |
|---|---:|---:|---:|---:|---:|
| [五臂巡航](motion/REPRODUCE.md) | 23 | 13 | 28 | 8 | 0 |
| [邻居通信](motion/network/REPRODUCE.md) | 17 | 157 | 172 | 2 | 0 |
| [单程时延](motion/latency/REPRODUCE.md) | 42 | 228 | 270 | 0 | 0 |
| [双向回传](motion/roundtrip/REPRODUCE.md) | 21 | 314 | 335 | 0 | 0 |
| [因果次序](motion/causal/REPRODUCE.md) | 21 | 125 | 146 | 0 | 0 |
| [同步约束图](motion/topology/REPRODUCE.md) | 19 | 132 | 151 | 0 | 0 |
| [反馈批数](motion/pressure/REPRODUCE.md) | 12 | 196 | 208 | 0 | 0 |
| **合计** | **155** | **1,165** | **1,310** | **10** | **0** |

五臂实验中 5 份表仅 `elapsed_main` 有差别，3 份仅 `elapsed` 有差别。邻居通信中 2 份仅 `elapsed_batch` 有差别。比较时按解压内容核验 gzip 文件，NPZ 容器字节不同时再逐个比较数组成员。计时差异不参与科学结论。平台和数值库变化时需重新检查差异。

[反馈批数的 195 份轨迹](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑)采用重建后的分发版本。另查损坏前保留的 13 份表格与配置散列，以及当时可读的 11 个 NPZ，全部匹配。原来无法解压的 184 个 NPZ 无法与重算版本直接比较。

## 无 Git 历史的检查

- 从不含 `.git` 的源码副本运行 `bash tools/check.sh`，另行执行全部排版入口。核对 26 份 PDF 的文件内容、页数、未解析引用和本地跳转。两项切换系统部分原稿的排版环境与现有统一入口不同。
- 在离线浏览器中核对论文条目和交互选择器。五跳每跳取 1 至 12 的 248,832 个预算与 [Python 判定器](relay/region.py)结果一致，其中 13,126 个可行。这一比较检验两个实现的一致性，数学判据须另查证明。
- 九个数据包共 1,352 份记录，均完成整包和解压后逐文件校验。测试中，故意损坏的包和已占用的目标目录均被拒绝。[早期对照](DATA.md#早期对照)从正式统计中排除。

## English summary

The same-host reruns compared 155 source references and 1,165 optional motion records. Ten files differed only in their timing columns. The rational certificates, relay proof replays, specified Lean checks and numerical tests above passed within their documented scope. One historical note was reconstructed and 184 unreadable trajectory archives could only be checked against regenerated data. Independent review and hardware validation remain open.
