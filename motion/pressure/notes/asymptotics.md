# E4　一比特增益为何很小

[E3](star.md) 处理至少两片叶的星形，固定 $L>5$，取完 [E0](game.md) 的小尺度极限后再改变 $L$。这里证明两端的等价无穷小，不使用数值解的活动约束猜想。

**命题 E4。** 记 $\Delta H=H_{\rm star}^{(1)}-H_{\rm sil}$。有
$$
 \boxed{\Delta H\sim\frac{(L-5)^3}{73728}\quad(L\downarrow5),
 \qquad \Delta H\sim\frac{1}{4L^2}\quad(L\to\infty).} \tag{13}
$$
一比特与全首段共享策略的等价是关于信息量的结论。尤其在上述两端，不能解释为明显延长了保持时间。

记 $w=\sqrt{L-1}$，则
$$
 r=\frac{w-1}{w^2+w-1},\quad q=\frac1{1+w^2},\quad
 S=\frac{4w^2}{w^2+2w-1},\quad Z=S/2-1 .
$$
写 $x=Z-c,\ \delta=Z-v,\ i=2/(1-q),\ \alpha=4qD/(1-q),\ k=4D/(1-q)$。对任意改进点令 $g=S-\max(I,A,J)>0$。最优 $g_*=S-G_1$。由 I、J 在 $(Z,Z)$ 的切平面、A 在 D 处的一条直线，
$$
 \begin{split}
 g&\le i(x-q\delta),\\
 g&\le \beta\big((q+b_0)\delta-x\big),\\
 g&\le T+\alpha x-k\delta,\qquad T=S-4D(1-Z)=
 \frac{4(w-2)^2 w^2}{(w^2+2)(w^2+2w-1)} .
 \end{split} \tag{14}
$$
$\beta,b_0$ 定义见 E3 第 5 节。

## 1　阈值右侧的三次起始

令 $s=w-2\downarrow0$。因
$$
 b_0=\frac{s(s+1)(s+2)}{(s+3)(s^2+4s+5)(s^2+5s+5)}
$$
和 $k-\alpha(q+b_0)>0$ 在此邻域成立，(14) 联立给出
$$
 \delta\le\delta_0:=\frac{T}{k-\alpha(q+b_0)},\qquad
 g\le\frac{i\beta b_0}{i+\beta}\delta_0
    =\frac{2}{441}s^3+O(s^4).
$$
选 $\delta=(1-\sqrt{s})\delta_0$，$x=[q+\beta b_0/(i+\beta)]\delta$。二者都是 $O(s^2)$。在 $s=0,c=v=1/7$ 时 $P'_c(D)+N'_v(D)>0$，故这些点的 A 恰在 D 取得。其余量为 $T\sqrt{s}-O(s^3)$，大于所需三次量。J 的两条负支均取内点，因为 $r-q$ 为正的一阶量，移动 $O(s^2)$ 不会触及边界。具体地，(12) 的正根对 $v,q$ 光滑，负支的无截断最优半径为
$1-\sqrt{2t/(2+y+t)}$，$t=4qz/(1-q)$，这些表达在 $s=0$ 的邻域有有界二阶导数。故 J 的线性化残差至多 $O(s^4)$，I 精确线性，两者的改善同时为 $(2/441+o(1))s^3$。从 $L-5=4s+s^2,\ S\to16/7,\ \Delta H=g_*/(SG_1)$ 得第一式。

## 2　大质量比的平方衰减

本节另取 $s=1/w\downarrow0$，$q=s^2/(1+s^2)$。J 随 $c$ 非增，$x\ge q\delta$，所以
$$
 g\le \phi_s(\delta)=S-J(Z-q\delta,Z-\delta).
$$
$\phi_s$ 凹且 $\phi_s(0)=0$。以下展开只需 $0\le\delta=su\le5s$。在 $v,c$ 接近 1 且目标接近零时，负支最优半径离 1 的距离为 $2s\sqrt{z}(1+o(1))$，大于 $1-D=O(s^2)$。直接取其极值，
$$
 W_z(y)=2+y+12s^2z-2\sqrt{8s^2z(2+y+4s^2z)} .
$$
对 $v\le Z$ 从 $P_v(D)-Dy=W_v(y)$ 解得
$y(v)=4s\sqrt v+O(s^2)$，展开对 $v$ 作两次求导仍有效。理由是把平方根中的 $s$ 提出后方程光滑，在 $s=0,y=0$ 对 $y$ 的导数是 $-2$。这里及下文均使用内点表达的平滑延拓。

在该区域 $c,v=1+O(s)$。从
$J=P_v(D)-D y(v)+W_c(y(v))$ 得
$$
 \begin{aligned}
 J_{vv}&=(\partial_y W_c-D)y''+\partial_{yy}W_c(y')^2
          =2s^2+O(s^3),\\
 J_{cv}&=O(s^2),\qquad J_{cc}=O(s).
 \end{aligned}
$$
第一式用 $\partial_y W_c-D=-2s+O(s^2)$、$y''=-s+O(s^2)$、$\partial_{yy} W_c=O(s)$。再由 $\phi_s'(0)=\beta b_0=4s^3+O(s^4)$，积分两次得到一致展开
$$
             \phi_s(su)=s^4(4u-u^2)+O(s^5).
$$
在 $u=5$ 已为负，凹性排除所有更大 $\delta$。全局上界为 $4s^4+O(s^5)$。

反过来取 $\delta=2s,x=q\delta+4s^4/i$。I 的改善恰为 $4s^4$，J 因 $J_c=O(s)$ 有同阶主项。检验 A 时令 $d=1-sz$。目标
$$
 4d+4(1+s^2)c\,d(1-d)/(1+d)-4s^2v\,d(1+d)/(1-d)
$$
对 $d$ 的导数为 $2-8/z^2+O(s)$ 于 $z$ 接近 2。隐函数定理和严格凹性给出唯一极大点 $z=2+O(s)$，在 $0<d<D$。代入 $d=1-2s$ 和真极值之差仅 $O(s^3)$，因为一阶系数在 $z=2$ 驻定。在 $\delta=su,\ x=q\delta+4s^4/i$ 时得到 $S-A=(12-4u)s^2+O(s^3)$。故 $u=2$ 可行，$g_*\sim 4s^4$。由 $S\to4$ 得第二式。

## 3　独立的有限点界

见 [有理数核验程序](../src/certify.py)。对每个有理 $w$，先从候选参数求一个比特的两个分支下四个半径的上界。对每个关于 $d$ 的凹函数使用一条有理切线，两端最大值支配全区间，再直接验证判别阈值。反向用 I、A 的任一 $d$ 和 J 的三个固定半径 $a,b,D$。令 $f=(a+b)/(D+b)$，则
$$
 J(c,v)\ge N_c(a)+fP_v(D)+(1-f)N_v(b).
$$
由 E3 的最小化式可见，三个目标斜率加权正好抵消。将三条仿射下界以非负有理权重相加，在更大的单位方形上求精确最小值，允许不为零的残余梯度。两向都只用四则运算和序比较，独立于求根器的正确性。候选表 IB、IAB、IAB-D 中字母 B 表示 J，这是数值求解时的分类，尚未证明全局的分段结构或转折点数。CSV 为十进制摘要，精确数据是 JSON 中的整数和核验程序重建的有理数。
