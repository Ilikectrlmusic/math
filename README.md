# 网络控制与离散数学研究

**Networked control and discrete mathematics** · [复现指南 / Reproduction guide](REPRODUCE.md) · [快速核验](#快速核验)

这个仓库收录五项研究的手稿、证明、程序和参考数据。前三项讨论机械系统的辨识与控制，以及有限消息能传递多少比较信息。后两项研究切换系统中干预次数与瞬态放大的关系。

所有工作均由 AI 参与推导、编程与写作，尚未经独立同行评议。实验采用数学模型与合成数据，未进行硬件验证。英文稿使用期刊模板不代表已投稿或录用。

## 研究目录

| 研究问题 | 建议先读 | 可复核材料 |
| --- | --- | --- |
| [短窗标定与有限通信](dwell/) · Dwell-constrained calibration | [机械模型](dwell/theory/model.tex) · [有限信道](dwell/theory/channel.tex) | [140 组原始与对偶证书](dwell/results/certificates.csv) · [独立验证器](dwell/src/check.py) |
| [机械臂同步辨识](motion/) · Synchronized identification | [五臂实验](motion/README.md) · [首段保持界](motion/notes/first_hold.md) | [实验配置](motion/config.json) · [十五台设备的排程证书](motion/chain/notes/finite.md) |
| [线性序的比较剖面](orders/) · Comparison profiles | [English manuscript](orders/profiles.pdf) · [八点例子](orders/results/example8.log) | [Lean 4 工程](orders/formal/) · [排列生成程序](orders/src/optimal.py) |
| [切换系统的干预与转换代价](universal/) · Switched systems | [中文简报](universal/deliverables/01_研究成果简报.pdf) · [English manuscript](universal/deliverables/00_IEEE_Manuscript.pdf) | [证明附册](universal/deliverables/04_理论推导与证明.pdf) · [实验报告](universal/deliverables/03_实验结果与图表.pdf) |
| [切换惯性网络的瞬态代价](inertial/) · Inertial networks | [中文简报](inertial/deliverables/01_研究成果简报.pdf) · [English manuscript](inertial/deliverables/00_IEEE_Manuscript.pdf) | [证明附册](inertial/deliverables/04_理论推导与证明.pdf) · [实验报告](inertial/deliverables/03_实验结果与图表.pdf) |

## 快速核验

Linux 或 WSL 下使用 Python 3.12、Bash 和 GNU Coreutils 即可。推荐浅克隆，避免下载历史版本中的大体积轨迹。

```bash
git clone --depth=1 https://github.com/Ilikectrlmusic/math.git
cd math
bash tools/check.sh
```

该命令离线核对两组论文 PDF 和其余三个项目清单内的文件，重放八点排序例子与五点转移反例，并重新检查标定证书。计算只写临时目录。分项目数值复算、Lean 构建和历史原始轨迹的取回方式见[复现指南](REPRODUCE.md)。

## 阅读结果时的三个区别

- **峰值与改善量**　短窗标定报告相对静默基准的差值。改善量之比不能解释成速度峰值缩小的倍数。原始策略在部分均匀抽样下平均表现较差，详见[失败记录](dwell/research_notes/failures.md)。
- **解析证明与数值证据**　机械臂仿真覆盖有限参数和读数场景。每个项目分别给出信息结构、误差假设及适用范围。
- **形式核验与人工评议**　线性序项目的 [Lean 声明](orders/formal/Orders.lean) 给出机器核查范围。指定序型的进一步分类和物理应用需要另行审阅。

### For readers of English

The table links to the English drafts, proof material and independent checks. The two mechanics projects are technical notes in Chinese. Run `bash tools/check.sh` from the repository root for an offline check without third-party Python packages. See [Reproduction](REPRODUCE.md) for numerical tests and optional large datasets. These are AI-assisted research drafts, with no claim of peer review or hardware validation.
