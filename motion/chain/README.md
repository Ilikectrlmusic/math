# 链式系统的反馈排程

[端点模型](notes/wing.md) · [消元次序](notes/order.md) · [长度界](notes/length.md) · [十五台设备的排程证书](notes/finite.md)

从当前目录运行 `python3 tests/verify_finite.py`。验证器使用 Python 标准库，读取[设计参数](results/design.json)和[对称约化后的排程表](results/schedules.csv)，用有理数检查 32,768 种标签组合。有限算例允许预先共享标签，适用条件见证书说明。

原始 F8 笔记曾损坏，现有说明依据保存的程序、数据和核验结果重建。阅读时请对照[独立验证器](tests/verify_finite.py)。
