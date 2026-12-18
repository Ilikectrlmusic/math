# 复现 · 线性序的比较剖面

[项目首页](README.md) · [论文](profiles.pdf) · [形式化范围](formal/README.md) · [复现索引](../REPRODUCE.md)

## 八点与九点

从源码根目录运行。Python 3.12 标准库足以核对项目清单、八点和九点例子、前 13 维各前缀和留存秩表。最后一行可单独重建和比对[六位记录图](results/profiles.svg)。

~~~bash
bash tools/check.sh orders
python3 orders/src/profile_grid.py | cmp - orders/results/profiles.svg
~~~

八点有 56 个有序对，六个序得到 56 种不同记录。插入第九点后应覆盖全部 64 种。命令不下载外部数据。

## 将有限枚举扩大到 27 维

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r orders/requirements.txt
bash tools/replay.sh orders
~~~

工具在新副本里执行 `python -m src.check_optimal 27` 并与[已存结果](results/optimal.csv)逐行比较，`diff` 通过时没有输出。`classes` 把每对互补记录合为一个无向类，第 27 行共 67,108,864 类。复跑会生成部分秩表。在该副本内运行 `python -m src.draw_profile` 可重画论文用的 [construction.pdf](construction.pdf)。枚举验证的是有限实例。

## Lean 核验

安装 elan，使用 [Lean 4.19.0](formal/lean-toolchain) 和[固定版本的 mathlib](formal/lake-manifest.json)。首次取工具链和缓存需要网络。在源码根目录运行

~~~bash
(cd orders/formal && lake exe cache get && bash check.sh)
~~~

[脚本](formal/check.sh) 构建 Orders 并检查 12 个声明的公理输出。对照[公开记录](formal/axioms.log)及[定理范围](formal/README.md)。形式化核验没有涵盖 [types.tex](types.tex) 的全部分类结论。

## 排版

从源码根目录执行 `bash tools/papers.sh orders`。该命令在独立目录读取 `profiles.tex`、`types.tex` 和论文插图。详见[排版说明](../REPRODUCE.md#重建论文)。
