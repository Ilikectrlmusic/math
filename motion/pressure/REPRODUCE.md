# 复现实验与证书

请在 math 仓库中的 motion/pressure 目录操作。双关节动力学与估计器沿用上层目录 ../latency/src 的两个文件；依赖和前置论证的散列在 [dependencies.sha256](logs/dependencies.sha256)。新副本示例

~~~bash
sha256sum -c MANIFEST.sha256
python -m venv /tmp/el-batches
source /tmp/el-batches/bin/activate
python -m pip install -r requirements.txt
./rerun.sh verify
./rerun.sh
~~~

核验已有证书只需 Python 3.12 标准库，无须预装数值包。完整流程用 Linux、Python 3.12.14、单线程 BLAS、支持高于 binary64 精度的 longdouble，见 [环境](logs/environment.txt)。不要关闭 Python 断言。安装依赖后不联网。运行覆盖同名文件，在副本操作。清单反映存档时的状态，时间日志和不同机器的求解器选基可能不同，应以核验结果为准。

* [src/optimum.py](src/optimum.py) 在 85 位工作精度下用二分和方程求解候选。每个候选以固定十进制比例的整数保存到 [candidates.json](results/candidates.json)。[src/certify.py](src/certify.py) 从零核验两向有理界，十进制输出见 [bounds.csv](results/bounds.csv)。分支名只是猜测的活动集。G_width 是峰值界的宽度。
* [src/find_seven.py](src/find_seven.py) 通过 [seven.py](src/seven.py)、[linear.py](src/linear.py) 生成放松约束，为每类选取两组或四组观测，组合稀疏 LP 寻找非负权重。[tests/seven.py](tests/seven.py) 从增益区间和首段观测重建真正的两批场景，独立消去命令，验 [seven.json.gz](results/seven.json.gz)。[seven.csv](results/seven.csv) 为每类的系数上界，不应用电子表格低精度数值代替脚本的整数比较。
* [tests/symbols.py](tests/symbols.py)、[tests/rounds.py](tests/rounds.py) 分别检查符号恒等式和构造。E5 的有限尺度边界以 [tests/grid.py](tests/grid.py) 抽查，数据见 [grid_exact.csv](results/grid_exact.csv)。
* [src/bench.py](src/bench.py) 生成 195 组 [作业配置](results/jobs.json)，驱动 [src/plant.py](src/plant.py)；[样本表](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/results/raw.csv.gz) 中 job、sample 对应 [tapes](results/tapes) 的文件及样本下标。每个 NPZ 含初始参数 P、事件时间、各段命令、状态、带噪速度、误差、先导力矩、估计斜率、比特、目标、边和累积峰值、终估。第一段有一次中间观测，前两个事件的作用命令相同。未保存 RK4 每个子步的状态，可由命令重建。
* [主表](results/summary.csv) 和 [按工况表](results/scenes.csv) 仅含 paired；[各作业](results/byjob.csv) 含 pilot、grid、noise、over、step 等。w 是 $\sqrt{L-1}$，N 含中心，bits 是第二段增量二进制小数位（与中心消息位数不同）。relative 相对理想静默值，peak_all 为全对额外诊断，未纳入合格条件。pilot 与对应正式数据可能重复，不可合并统计。
* [tests/audit.py](tests/audit.py) 核对原始记录与命令，输出 [独立重放](results/replay.csv)、[步长比较](results/steps.csv) 和 [配对统计](results/paired_tests.csv)。[src/figures.py](src/figures.py) 从表重建 [PDF 和 PNG](figures)。[探索脚本](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/exploration/README.md) 不在正式流程中。

## 数据恢复与清洁复跑

在会话恢复后检查发现，184 个最初的 NPZ 无法解压，绘图源码也含空字节。未推断具体原因。可读文件和失败名单、表格散列见 [恢复记录](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/logs/restoration.txt) 与 [原表](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/logs/original_tables.sha256)。用保留的代码、原始配置和种子重跑 195 个作业并重建绘图脚本。所有可读的 11 个轨迹、原样本表、作业配置与统计表完全匹配。不能声称与损坏的 184 个旧文件逐字节比较。当前目录提供重新计算的全部 195 个有效 NPZ。

随后又在空结果目录从求根、搜索对偶权重开始完成 [清洁复跑](https://github.com/Ilikectrlmusic/math/blob/b083b0bb6ef666bf1288268a9d6be9997677e5c1/motion/pressure/logs/rerun.txt)，历时约 92 秒，212 个结果和图表文件的 SHA-256 全部与重建的存档一致。脚本在同一环境执行，这不是第三方复现。
