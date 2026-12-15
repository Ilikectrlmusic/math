# 给下一位 AI 的交接指引 · 2026-12-15

**从这里开始。当前问题在 [dwell](dwell/)，最后断点在 [NEXT_RANK.md](dwell/research_notes/NEXT_RANK.md)。** 用户因从云电脑迁往 Windows 10 下的 WSL2 Ubuntu 主动暂停。此刻没有待运行的云任务。无需旧会话、旧虚拟环境或临时目录。不要把仓库根目录旧版 PDF 当成当前成果。

## 第一次接手

1. 先确认用户当前是要迁移核查还是已要求继续科研。只要求恢复时，完成下面的只读检查即可。已要求继续时，先把五点反例跑通，然后从有限排序问题接力。不要从空白课题开始，也不用先交研究计划等用户批准。
2. 用户追求贴近四川大学网络空间安全学院张瑞梅（Ruimei Zhang）老师欧拉–拉格朗日多智能体、安全控制和通信限制研究的原创理论工作，以 IEEE Transactions 质量为目标。研究进度、失败记录、实验与证明比抢先出稿更重要。尚无人工评审、投稿、录用、突破认定、合作或项目资助。不得自称全球首创，不得虚构读过的文献、数据或证明。
3. 用中文汇报关键发现与风险。用户允许将阶段检查点和可供审阅的成果推到其 **Ilikectrlmusic/math** 仓库。尽量用独立分支和非强制推送，校验远端提交。只用这个获准的仓库，避免在聊天粘贴整套成果。未经另行授权，不发邮件、不投稿、不另行发布、不上传第三方论文全文。只做本地隔离的数学信道和机械仿真，不触碰第三方网络。无需付费。
4. 主线尚未整理成最终论文。证据足够后再写中文 LaTeX 正文（含英文题名、摘要、关键词）、BibTeX、两至四页简报、结果图表、独立证明册、文献与创新性审查、源码与复现包、完整归档。保留全部原始数据和负结果，明确 AI 的贡献及未获人工审阅。旧版各项目有自己的交付目录。

## WSL2 恢复

推荐在 Ubuntu 的 Linux 主目录中使用 Linux 版 Git 和 Python，避免把工作树置于 /mnt/c。建议 Ubuntu 24.04、Python 3.12，云端实际为 3.12.14。不要复制旧的 .git 或 .venv。已有完整克隆时仅运行下面相应的校验命令，先保护本地改动。

~~~bash
sudo apt-get update
sudo apt-get install -y git python3 python3-venv unzip
mkdir -p ~/research
cd ~/research
git -c core.autocrlf=false clone --single-branch --branch main https://github.com/Ilikectrlmusic/math.git
cd math
git config --local core.autocrlf false
git status --short --branch
git log -1 --oneline
bash dwell/restore_check.sh
python3 verify_archives.py
~~~

只读检查用标准库及系统自带的 Git、Bash、sha256sum、cmp，不需安装计算依赖。预期有 140 个原始与对偶证书、56 个闭式等值核验、35 对中的 6 个严格分离、原始记录计数和五点例一致。归档检查会读取历史压缩文件，预期 errors 0。若未通过，先核对分支、检出完整性和换行，再调查差异，不得删除旧结果掩盖问题。MIGRATION.sha256 针对迁移时点，后续改动请在新分支记录。可从仓库中保留的固定迁移分支 **backup/wsl-20261215** 重新取得快照。

只下载当前课题也可以使用下列替代方法。需远端支持部分克隆。此方式先不运行全库归档检查。

~~~bash
git -c core.autocrlf=false clone --depth 1 --filter=blob:none --sparse --single-branch --branch backup/wsl-20261215 https://github.com/Ilikectrlmusic/math.git math-checkpoint
cd math-checkpoint
git sparse-checkout set dwell evidence motion/chain motion/evidence
bash dwell/restore_check.sh
python3 verify_archives.py dwell
~~~

科研续作时再装依赖。在 Ubuntu 24.04 的仓库根目录执行。Python 低于 3.12 的旧 Ubuntu 应先准备 3.12 虚拟环境。不要关闭 Python 断言。只读检查与完整重算分开。

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r dwell/requirements.txt
bash dwell/restore_check.sh --replay
~~~

最后一行是可选全量数值重算，写到 dwell/replay/run-* 新目录，原始快照不变。它不联网检索论文、不重建故意保留的失败中断样本、不覆盖旧数据。原来各实验模块单独执行会覆盖同名文件，优先使用隔离脚本。浮点差异、机器时间和求解器状态需单独检查。旧课题按各自 README 使用独立环境。编译旧版中文稿另需 XeLaTeX、BibTeX、Noto CJK 等，当前恢复不依赖它们。

## 科学问题和证据范围

静止起步的独立标量机械设备满足 $m_i\ddot Q_i+m_i\xi_i=U_i$，增益 $k_i=1/m_i\in[q,1]$，$q=1/L$，$L>3$，$|\xi_i|\le1$。未知固定参数，各次改写至少保持一单位，归一时窗 [0,4]，限幅 $200L$。目标为辨识、恢复静止并限制整个窗口的最大邻边速度差 G。静默值 S。改善量是 S−G，不能把改善量的倍数写成峰值缩小的倍数。终点位置自由。强服务、单向树和通信 DAG 的信息假设不同，严禁混用。主要研究对象是动态系统和网络控制。

| 入口 | 已做工作与待核查范围 |
|---|---|
| [模型](dwell/theory/model.tex) → [字母表](dwell/theory/alphabet.tex) → [全网反馈](dwell/theory/global.tex) | 假设、条件响应包络、静默值、小质量比有限解与星形例外。注意下限 2 和下确界的实现方式。 |
| [切口](dwell/theory/cut.tex) → [构造与误差](dwell/theory/control.tex) → [共同试探](dwell/theory/common.tex) | 物理时延、按层先导、一位通信及传感误差。树半径 d，分层改善量级 r^d，共同输入量级 κ^d。L>5 时二者不等，单次逐边通信用共同试探还多出深度代价。须复核早动点与信息时序。 |
| [信道](dwell/theory/channel.tex) | 单入口树的有限关系分离、有限码长收益、容量反推及翻转擦除。容量反推有未截断条件。不可无证推广到多入口。 |
| [证书](dwell/theory/certificates.tex) → [空档消除](dwell/theory/reduction.tex) | 后一份续证了前一份留下的必要性，任意质量比下一位或实数下行的最优值各自可化为一个线性规模二阶锥问题。优先复核四顶点代数与真实历史的量词。旧进度中的“只有内界”是历史状态。 |
| [二级代价](dwell/theory/energy.tex) | 无误差下保持消息与证书，逐台二次控制代价不增。并非保证每一条轨迹的峰值必降，积分平方输入也不是物理焦耳。 |
| [有限排序](dwell/theory/rank.tex) → [断点](dwell/research_notes/NEXT_RANK.md) | 最新、最需审查。任意单向无环通信与独立速度约束图。初步有限化证明已写，能否以最小消息数同时实现是开放问题。 |

这些 TeX 文件是分节的推导手稿，尚未统一成独立可编译稿件。不要依照文件名字母序拼接。按上表顺序读。若旧时间线与推导不一致，按最新论证逐条复核，不能只相信本指引。

## 下一步做什么

首先读 [NEXT_RANK.md](dwell/research_notes/NEXT_RANK.md) 和 [五点重放](dwell/logs/transfer_example.txt)。最重要的负结果是按局部最长路等级直接合并，合并图即使无环，也可能无法用接收消息和新位确定下一次发字。先验证路径和闭环假设、给出可执行反例或充分条件，再考虑新系统。保留原始脚本，不把 n≤7 的结果写成全称定理。

随后再完成三个独立工作。

* 用独立论证审阅有限排序及单锥化。研究消息容量时分清信道混淆图 C5 和五台机械臂的物理环。两者是不同对象。
* 对照张瑞梅等的双连杆例，核验工作点提升的物理意义及步长误差。当前 dwell 尚未运行多轴非线性检验。可用 motion/config.json 的五组参数，参照 motion/src/probes.py 的动力学实现。新模型的静止初值、未知负载、输入标定与可能的重力补偿都应明确区别于原论文。不要把断环路径当成原论文复现。
* 补齐查新和证据层级，尤其有限信息动态团队、零差错反馈控制、点分离排序、图消元、在线标号与精确识别。核实发表年份和 DOI，标明仅元数据、摘要、正文选读或通读。原文获取受限时保留限制。新检索不得覆盖既有响应。

## 验证记录和文件地图

* [当前进度](dwell/PROGRESS.md)、[失败记录](dwell/research_notes/failures.md)、[代码与数据说明](dwell/README.md)。证据为 Python 程序实际运行结果。按历史时间保留早期错误和修订。历史工作区曾丢失临时对象，正式结果只依赖已重建的程序和保存的输出。
* [140 组证书](dwell/logs/check.txt) 的最大相对间隙小于 10⁻⁶。最大分离比约 7.117，对应 L=65、d=7 的改善下界约 1.32×10⁻⁸，实际绝对收益很小。双精度求解器不单独作为证据。[时序检验](dwell/logs/timing.txt) 是 210 组充分条件，不给出最大允许时延。
* [配对实验](dwell/logs/stats.txt) 共 35,840 次。五组均匀抽样的原始一位策略平均峰值均比静默高。按位不变的二级动作在 23,040 台次的自由一位比较中有 11,502 台次严格降低控制代价。另有 [压力试验](dwell/logs/stress.txt) 73,728 次，含 8,192 条证书条件下的检查及明显越界的域外情形。保留反例，不混淆符号检验与均值区间。
* [作者和项目核验](evidence/background/official_profile.md)、[作者索引](evidence/background/author_index.csv)、[初始入口](evidence/background/entry_links.csv)、[上一轮证据](motion/evidence/READING.md)。老师的项目 62376171 仅为背景，研究未受其资助。动机论文为 [Zhang 等 TCYB](https://doi.org/10.1109/TCYB.2026.3721396)。具体开放稿位置和校验值见 [dwell 说明](dwell/README.md)。
* [motion](motion/README.md) 是先前的机械系统工作，过渡顺序为 motion 根、latency、network、roundtrip、causal、topology、pressure、chain。各子目录有独立证据与进度。chain 另读 [F8 重建](motion/chain/notes/finite.md)、[F9](motion/chain/notes/resolution.md)、[F10](motion/chain/notes/grid.md)。F8 原文因存储损坏未恢复，重跑精确验证输出与旧日志相同。
* 根目录旧材料及 universal 属于更早的切换系统方向，仅作历史。另有 [独立旧档恢复说明](https://github.com/Ilikectrlmusic/math/blob/backup/early-20261215/prior_migration/README.md)。只在需要更早的惯性网络两套项目时取回该分支。当前工作不依赖它们。
* 迁移分支 backup/wsl-20261215 与交接时的 main 指向同一提交，以此为准。先前的 backup/dwell-20261215 和 backup/el-20261215 是整合前快照，后者不含迁移修复。GitHub 上的固定链接适合交接，请勿强制重写这些备份。
