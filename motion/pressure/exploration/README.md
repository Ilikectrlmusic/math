# 探索记录

下列文件含证书形成之前的失败尝试和候选计算。复算以 ../rerun.sh 为准。这些草稿只保留形成过程，未作为证明使用。

* pathprobe 和 pathprobe2 在少量对称先导幅值上检查能否适应所有标签。search2 把两个端点场景生成的候选分离条件送到 Z3。超时的 unknown 结果没有证明力。其依赖 z3-solver 4.15.4.0 不属于正式证明的依赖。
* sep 和 sep2 试探把正向和逆向化为同一权重的可能性。signed、signed2、twoside 和 neg 探索改换符号时能否获得类似分离。multi 对未通过的三类改用四组场景。最终软件以 src/find_seven.py 构造权重、tests/seven.py 从物理斜率重建每个分支。旧脚本需要在此目录以 PYTHONPATH=../src 运行，原始输出在 ../logs。
* ../src/monotone.py 与 ../logs/mono_first.txt 是另一种充分性判定的早期探索。旧的星形 LP 负支极大值在无内部临界点时曾错取边界，见 ../logs/incorrect_negative_root.txt。修正后的探索程序是 ../src/probe.py，也未进入正式核验。
* 早期用 Fourier–Motzkin 消元直接检查七点以内完全图的所有构造，内存快速增长到约 950 MB 时主动终止。改以正向整数动作表对小图穷举响应，见 ../tests/rounds.py。第二版七点证书初验时严格拒收了负对偶权重，旧输出见 ../logs/seven_bad_weights.txt。
