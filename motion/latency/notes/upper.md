# I 的构造 · 先争取时间，再逐轴加大激励

记 $a_i(U)=M_i(Q)^{-1}(U-F_i(Q,V))$。本文中没有状态自反馈的连续写入。协议在保持段内做本地观测和定时通信，执行器仅在指定端点改变。以下证明同时给 [K 的限幅情形](actuation.md) 使用。若规定 $\|U_i\|_\infty\le U_{i,*}$，假定 $\|F_i(Q,V)\|_\infty\le U_{i,*}-\xi$ 对全部参数成立，$\xi>0$ 固定。

## 一、预备估计

置
\[
 R=r/\log r,\qquad \tau=\rho/\sqrt r,\qquad h_0=c_0\epsilon .
\]
只考虑充分小尺度。$\log r=o(A)$，故 $\epsilon/\tau\to0$，$r^b\rho\to0$ 对每个固定 $b>0$ 成立，因为 $\rho=o(\epsilon/\rho)=o(e^{-A})$。$J\rho\to0$。最终将用 $O(\tau)=o(\rho)$ 的时间估计初态系数，误差达 $O(\rho+\nu/\tau)=o(\epsilon/\rho)$。

取先验上某一代表的 $\bar M_i,\bar F_i$。按 [E4 第 1 节](../../network/notes/upper.md) 预辨识。仿射无关零和方向 $w_1,\dots,w_d$ 取固定小幅，$U_{ij}=\bar F_i+\bar M_iw_j$ 保留限幅余量。每段 $h_0$，$c_0>0$ 够小，使所有偏差不超过 $\epsilon/32$。从 $d$ 个含噪速度割线解仿射方程得 $\hat M_i,\hat F_i$，误差 $\Delta=O(1/r+\rho)$。增广方向矩阵在紧先验上一致可逆，依据是 $a_i(U_{ij})$ 为 $w_j$ 在一致可逆仿射映射下的像。以下几何放大期间固定使用此 $\hat M_i$。

## 二、延迟反馈

令旧保持段长度为 $h$，下一段 $H$ 满足 $h\le H\le Rh$。预定下一段静默或挑选一台根 $b$。静默更新只用于尚未有根的时间阶段，取 $y_i=v_i-V$。有根时取 $y_i=v_i-v_b$，根保持旧输入。用旧段的起点和中点读数形成
\[
 s_i=2(\tilde y_{i,1/2}-\tilde y_{i,0})/h,\qquad
 Y_i=2\tilde y_{i,1/2}-\tilde y_{i,0},\qquad
 U_i^+=U_i-\hat M_i(s_i+Y_i/H). \tag{1}
\]
只对需要写入的臂执行。根切换发生在新的一段，所取 $b$ 的旧输入延续到新段，故 (1) 仍以同一冻结根斜率为参照。

取 $C=16(1+\sum_e k_e)$。只用快边中 $\ell_e\le h/C$ 的类型，求此图的最小价格，等价时优先静默。最小费用可达集可按从根逐次扩展的次序使用。自中点起把根的起点和中点观测作为同一时间标记帧，每类 $e$ 连发 $k_e$ 份，起点相隔 $h/C$，末份再留 $h/C$ 交付，串行转发。至 $3h/4$ 前必已完成。任一类型跨格相隔至少前一格长度的 $1/4$，满足发送间隔；按标签忽略重复。此构造容许乱序与逐接收者分别丢失。无需确认。静默时没有消息。实际费用由所选的 $P$ 给出。固定网络可枚举 $2^{|E|}$ 个集合做离线可达性检查，无需宣称多项式精确求解一般超图。

**误差和有界性。** 输入有界时，实际加速度等于冻结值加 $O(\rho)$。若两旧端点 $\|y_i\|=O(\epsilon)$，旧相对冻结斜率为 $O(\epsilon/h+\rho)$。$s_i$ 与其相差 $O(\nu/h+\rho)$，$Y_i$ 与真末值相差 $O(\nu+h\rho)$。代入 (1)，新末值至多
\[
 C'\{\nu+h\rho+H\rho+R\nu+R\Delta\epsilon\}=o(\epsilon) . \tag{2}
\]
这里 $H\le\tau$，$R\Delta=o(1)$。整段相对端点连线差 $O(H\rho)=o(\epsilon)$。故每步从固定的 $O(\epsilon)$ 邻域回到统一的 $o(\epsilon)$，不会逐级累加误差。换根后旧段任意两臂端点差仍为 $O(\epsilon)$。相对起点若为 $o(\epsilon)$，全段也为 $o(\epsilon)$。

## 三、时间方向

先额外写 $\hat F_i$ 一段 $h_0$，保持初始偏差小于 $\epsilon/16$。这段用于重置力矩，令新根也处在限幅内部。取
\[
 L=\lceil \log(\tau/h_0)/\log R\rceil,\quad D=(\tau/h_0)^{1/L},
 \qquad h_j=h_0D^j,\quad 1\le j\le L.
\]
$D\to\infty,\ D\le R,\ L/J\to1$。以前一段为旧段执行 (1)。资格只增不减，首次选择严格便宜的根之后始终有根。首步命令变化为 $O(\Delta+\nu/h_0+\rho+\epsilon/h_1)=o(1)$。此后各步变化量总和为 $O(\sum_{j\ge1}\epsilon/h_j+L\rho)=o(1)$，故各臂力矩相对 $F_i$ 一致趋零。形式上先在给定固定有界输入、两倍速度管内推导 (2)，若首次将离开力矩余量，前述增量估计在发出该条命令前即排除此事。总时间 $O(\tau)$、加速度有界同样排除离开绝对管。初始固定小误差和 (2) 保证全程任意臂间差小于 $\epsilon/2$。

以旧段 $\log(h/\epsilon)/A$ 为横坐标，等距网格从 $o(1)$ 至 $1-o(1)$。每类快边启用点趋于 $\alpha_e$（截在 $[0,1]$ 内）。有限阶梯函数的和除以 $J$ 收敛至 $\int_0^1P(x)\,dx$。记末段各臂输入为 $U_i^0$，由两端同步，
\[
 a_i(U_i^0)-a_j(U_j^0)=O(\epsilon/\tau+\rho).
\]

## 四、空间方向

若 $P_f=W$，直接从预辨识后改用 [E4 第 2 节](../../network/notes/upper.md) 的静默构造，每级做 $d$ 个固定小方向，最后一级长度改为每段 $\tau$，公比 $D$。无须另做上一节。真实组末误差 $O(\nu+h_j\rho+D\nu)=o(\epsilon)$，组内跟随公共折线。复位修正自第一级起都是 $O(\epsilon/h_j)=o(1)$，在负载裕量内。最后一级割线和输入同样给出下述估计，费用为 $dWJ+o(J)$。

否则在快边中固定一个末层最优根 $b$ 和最优传播路径。令所用类型最大指数为 $\beta<1$，取固定整数 $K\ge2$ 使 $1-1/K>\beta$。令
\[
 \lambda=(\tau/\epsilon)^{1/K},\quad n=\lceil\log\lambda/\log R\rceil+1,\quad
 S=\sum_{j=0}^n R^j,\qquad h_*=\tau/S.
\]
于是 $\lambda/S\le1/R$，$\log(h_*/\epsilon)/A\to1-1/K$，最短段也有传播时间。每轴 $l$ 取 $K$ 个长度 $\tau$ 的区间，各区间切成 $h_*,h_*R,\ldots,h_*R^n$。第 $k$ 个区间首段全体写入
\[
 U_{i,k}^{\rm start}=U_i^0+
 \begin{cases}
    \zeta\lambda^{1-K}\bar M_i e_l,&k=1,\\
    \lambda(\langle U_{i,k-1}\rangle-U_i^0),&2\le k\le K ,
 \end{cases} \tag{3}
\]
其中括号内为上一区间本臂实际输入的时间平均。$\zeta>0$ 固定够小。每换一轴重启 (3)。其余 $n$ 段根不写，其余臂用 (1)。根的整区间输入恰为 $U_b^0+\zeta\lambda^{k-K}\bar M_b e_l$。

**首段不需要及时获知新斜率。** 第一轮首段相对速度增量上界为
$O(h_*[\epsilon/\tau+\rho+\lambda^{1-K}])=o(\epsilon)$，因 $h_*\lambda^{1-K}=\epsilon\lambda/S$。若上一轮同步，则 $a_i(\langle U_{i,k-1}\rangle)$ 之差为 $O(\epsilon/\tau+\rho)$，由冻结映射对输入仿射和整个区间两端速度差得到。故下一轮首段相对增量为 $O(h_*\lambda[\epsilon/\tau+\rho])=o(\epsilon)$。误差核算没有把上一次估计误差递归乘上 $\lambda$。$\lambda\epsilon/\tau=o(1),\ \lambda\rho=o(1)$ 确保首段各臂冻结加速度距根 $o(1)$。选 $\zeta$ 使跟随根斜率所需力矩统一留有余量。区间内其余各次 (1) 的更新量总和 $O(\epsilon/h_*+n\rho)=o(1)$。由 (2) 归纳，首段和之后各段相对速度均为 $o(\epsilon)$。总时间 $O(\tau)$，不超绝对管。此部分费用为
\[
 mK(W+nP_f)=mJP_f+o(J).
\]

## 五、从低精度同步到共同的辨识轨迹

取时间阶段最后一段、每个速度轴的最后一个完整区间，得到 $d$ 对平均输入和割线，时长均为 $\tau$。根的后 $m$ 个冻结斜率减首个斜率恰为 $\zeta M_b^{-1}\bar M_b e_l$，一致满秩。其余臂的平均斜率与之相距 $O(\epsilon/\tau+\rho)=o(1)$。用各臂实际输入和本臂速度割线解局部仿射方程，系数误差 $O(\rho+\nu/\tau)=o(\epsilon/\rho)$。无需把参数送到其他臂即可执行任意事前约定、有限段数、有界斜率的共同折线。可另留 $o(\rho)$ 时间给 [K](actuation.md) 的集中选线，此期间写估计负载，新增相对漂移 $o(\epsilon)$。

在剩余时间内，将归一化速度折线 $x(0)=0,\ \|x\|\le1$ 的各段加速度按时间压缩比例放大，用本臂估计的 $F_i+M_i a$ 执行。先验限幅时选严格可行的折线。绝对管边界可预先向内缩小固定小比例，或在有限固定折线情形以大于 $O(\tau/\rho)+o(\epsilon/\rho)$ 的趋零余量内缩。保持期间真实加速度误差 $O(\rho+\nu/\tau)$，全段相对偏移仍为 $o(\epsilon)$。对位置积分即满足 $\epsilon\rho=o(p_*)$ 及绝对位置条件。追加有限次写入。取任一小幅增广点满秩的折线，用本地真实流的有界误差候选集估计（见 [J](precision.md)），得到充分大固定 $B$ 下的结果。此处的首项不计离线轨迹搜索或连续参数可行域求解的计算量。
