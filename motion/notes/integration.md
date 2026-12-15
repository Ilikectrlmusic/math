# 从辨识接入主段控制

主段沿用 cruise.md 中的记号。此处仅解释固定公共参考与各臂份额为 1/2 的异步实现。离线公共表由名义参数编制，不使用被控臂的真实参数。未知模型不保证取到逐实例最优的参考表。程序将校准之后的剩余时间重新等分，表的时间坐标线性对应整个原区间。

## 局部校正

第 $k$ 个实际保持段长度为 $d_k$，参考段首惯量为 $M_k$。置 $g_k=\tau_k+(d_k/2)\dot\tau_k$，带帽表示按本臂估计参数计算。测得偏差为 $\tilde p,\tilde e$。以下迭代只用相邻事件读数，$D_0=0$。
\[
 U_k=\hat g_k+\hat M_k(m_k-\tilde e_k)/d_k+D_k,\qquad
 D_{k+1}=D_k+\hat M_k(m_k-\tilde e_{k+1})/d_k .
\]
$m_k=-\lambda p_{\rm use}-h_k^2\hat A_k/12$，普通格的 $h_k$ 为基准长度。策略 7 将位置读数变成 $p_{\rm use}=\tilde p-\operatorname{clip}(\tilde p,-\nu_q,\nu_q)$；若读数区间含零，不强行向某一方向校正。策略 6 和 7 均把 $m_k$ 逐坐标投影至 $\pm(1-0.8\eta)\epsilon/2$。若入口预测二次曲线在端点或内部驻点超过 $(1-\eta/2)\epsilon/2$，则把该格切半。该检查属于有限精度设计，不是完整的区间可达性验证。

启动把第一格 $h$ 分成 $h/2^J,h/2^J,h/2^{J-1},\ldots,h/2$，取最小 $J\ge1$ 使首段长度不超过 $0.25\epsilon$。除最后一段外将目标中的 $h_k^2$ 置零，最后半段以原格长设置目标。策略 5 还在每个粗段入口重复这一过程，用上限 $0.18\epsilon/H$。策略 4、6、7 只在启动做一次。策略 3 没有 $D$ 项也没有这个启动序列。

## 有条件的渐近误差推导

设速度噪声 $\nu_v=o(\epsilon)$，位置噪声 $\nu_q=o(\epsilon H)$。取校准上界 $\nu=\max(\nu_q,\nu_v)$。四段方向的加速度和及一阶矩皆零，故第 5 节给出校准结束时相对原任务的位置偏差 $O(\epsilon\rho)=o(\epsilon H)$，末级速度偏差 $o(\epsilon)$（使用程序的 $G=O(\sqrt{\epsilon/\nu})$）。以 (5) 得参数偏差
\[
 \Delta=O(\rho^2+\nu/\rho)=o(\epsilon^{1/3}).
\]
以下只论充分小容差、固定余量与固定正频率下限。估计后各粗段内 $d\asymp\delta=\sqrt\epsilon$，例外是启动序列，仍有 $d\gtrsim\epsilon$ 且相邻实际步长的增长倍数一致有界。

若局部 $e=O(\epsilon)$ 且 $p=O(\epsilon H)$，积分原方程并对 $M(q)\dot e$ 分部积分，得
\[
 U_k=g_k+M_k(e_{k+1}-e_k)/d_k+O(\epsilon).
\]
其中相对参考的负载偏差为 $O(\epsilon)$，参考梯形展开余项 $O(d_k^2)$，分部积分端点的惯量差项至多 $C(d_k+\epsilon)\epsilon/d_k=O(\epsilon)$。代入校正恒等式
$D_{k+1}=U_k-\hat g_k-\hat M_k(\tilde e_{k+1}-\tilde e_k)/d_k$，即
\[
 D_{k+1}-(g_k-\hat g_k)
    =O(\epsilon+(\Delta\epsilon+\nu_v)/d_k).
\]
真与估计的标称力矩偏差在同一粗段相邻步之间变化 $O(\Delta\delta)$，跨粗段因参考加速度跳变至多 $O(\Delta H)$。用下一步步长乘之均为 $o(\epsilon)$。又因相邻步长比例有界，下一步的残余速度扰动为 $o(\epsilon)$。首步 $d_0=O(\epsilon)$，也有 $d_0\Delta=o(\epsilon)$。

为避免先验假定本步误差，先从上一步的 $D$ 界出发，以本步初值 $e=O(\epsilon),\lambda p=O(\epsilon)$ 代入输入，得 $d\|U-\tau(t)\|=O(\epsilon)$。对 $\dot e$ 使用有界逆惯量和局部 Lipschitz 界，在首次退出固定邻域前积分并用 Grönwall，可得段内 $e=O(\epsilon)$。由上式端点更新，$e_{k+1}=m_k+o(\epsilon)$。段内扣去端点线性插值后，速度二次项仍为 $d_k^2 A_i s(1-s)/2$，一致余项 $O(d_k\epsilon+d_k^3)$。同一粗段估计的 $A_i$ 偏差 $O(\Delta)$，替换也只增加 $o(\epsilon)$。启动的零目标子段最长 $h/2$，曲率项不超过 $3/8$ 倍该臂的余量内份额。末半段按附录 D 的入口公式。

在 $\lambda\|p\|\le c\eta\epsilon$ 首次退出前，取 $c$ 足够小，位置投影偏差至多 $2\nu_q$，目标截断渐近不激活。普通格积分得到
\[
 p^+=(1-\lambda d)p+d\,o(\epsilon).
\]
每个粗段另有至多一格位移按 $O(\epsilon\delta)$ 估计，含启动的全部子段。其余格合成固定收缩，故 $\|p\|=O(\epsilon\delta)+o(\epsilon H)=o(\epsilon H)$。这排除首次退出，并给出 $\|p\|=o(\epsilon^{5/4})$。入口半格或通过带余量预测的整格亦满足速度管，段内结论由附录 D 同样的曲线界得到。总额外更新为每臂 $O(\log(1/\epsilon)+T/H)$，相对于主项 $\epsilon^{-1/2}$ 可以忽略。若主项为零，只能说缩放后额外代价趋零。

这段推导没有证明任意给定数值的阈值、脉冲长度和粗段系数一定可行。尤其 $\epsilon=10^{-6},\,\nu_q=10^{-8}$ 在有限尺度上不能当作小 $o$ 条件的验证。三段单纯形方案的公共位移一般为 $O(\rho^2)$，未直接套用上述四段接入证明。
