"""Compile cross-referenced reading notes from public bibliographic metadata, without redistributing papers."""
import csv, hashlib, json
from pathlib import Path
D=Path('/tmp/motion-EL')
notes={
'set1':'已讨论有界误差下通过周期激励使离散 SISO 不确定集合体积收缩。集合体积思路已有先例。',
'set2':'条件集合辨识与最坏无穷范数半径、脉冲激励最优性条件。需补全文。',
'set3':'有界误差非线性动力学的最优输入与灵敏度准则。需仔细排除相同信息增长界。',
'set4':'集合自适应机械臂控制，椭球方法和学习增益上下界。反馈估计方向。',
'set5':'非线性集合辨识的试验设计，信息半径及最坏误差。重点查不同计费方式是否等价。',
'set7':'出版社书介。已有带噪和收费信息的连续问题复杂度理论，需查自适应查询的最坏界。',

'zhang26':'式(2)(6)(21)(80)、定理1–2、实验、结论。两层事件通信与非 Zeno 分析。本阶段抽取相同机械模型，另立保持成本和辨识问题。',
'zhang24':'无领导 EL 在 DoS 下的分布式采样、逻辑处理与自适应联合控制。只作方向依据。',
'zhang25':'多 DoS 下 EL 群体安全一致性与双连杆算例。通信中断与执行端冻结需要区分。',
'safe':'RSS 2025 作者 Bohao Zhang 等。假设12、定理13、算法1、实机章节。读数误差通道与本研究相反，已有安全辨识和区间估计。',
'sample':'定理1和2。概率精度下线性系统的观测样本复杂度下界。与按执行端保持段计费不同。',
'rate':'假设1–4、定理1。离散稳定线性系统，独立有界过程噪声，基于轨迹分布距离的概率界。',
'traces':'假设1、定理1–2。未知安全约束场的 GP 建模及探索样本界。未知对象和反馈信息不同。',
'finite':'假设1、式(5)、定理1–2。有限候选 LTI，已知协方差的高斯噪声和输入。',
'design':'第2–4节及定理3、5所在段。能量或功率受限的线性辨识与最坏参数设计。minimax 设计本身已有先例。',
'opt':'引理6和式(29)。一阶 LQ 的渐近采样密度与最优输入导数相关，目标函数不同。',
'high':'式(1)–(12)附近。确定信号分段常值重建的均方代价，与相对状态一致约束不同。',
'spl':'自由结点样条最佳逼近特征，定理2.1与后续讨论。非动力学联合位置速度约束。',
'tac':'引理1–2、定理1。事件间隔与 Lp 性能保证。特定协议的最小间隔不同于必要更新量。',
'active':'预印本。已有任务相容激励、惯性自标定与终端可行性的区分。需优先补读正文。',
'minimal':'DREM 与初始激励量及有限时间精确估计。不能将有限激励本身称为本研究创新。',
'none':'不依赖持续激励的机械臂参数辨识与跟踪。需核对观测条件及代价。',
'bounded':'有界误差下非线性模型试验设计，集合估计盒及最坏情形。需补全文。',
'worst':'最坏噪声和建模不确定性下辨识试验时间下界。时间与执行器刷新次数不同。',
'dis':'平均一致的可设计最小触发间隔。排除病态触发方向。',
'el':'未知外扰与不确定 EL 群的一致性。作为系统类背景。',
'eld':'有向图动态事件触发和不确定扰动。拓扑条件的相邻工作。',
'event':'外扰下网络化 EL 事件触发一致与辅助变量。通信背景。',
'evt':'未知 EL 领导跟随、动态补偿与模糊自适应。控制目标不同。',
'id':'关节动力学参数缩减及激励轨迹设计。提示局部可辨识假设不可省略。',
'inertia':'能量回归与二自由度实机试验。回归形式不同。',
'inter':'扰动下最小事件间隔的存在性。讨论更新速率概念。',
'obs':'分布式状态估计与正最小事件间隔。状态观察和惯量辨识需区分。',
'optimal':'含摩擦机械臂的激励轨迹与粒子群优化。实际误差项参照。',
'ripple':'多速率跟踪与连续内模，涉及采样间纹波。',
'rips':'异构 LTI 的无纹波输出一致及允许采样周期。系统和保持器不同。',
'rob':'有向异构 EL 的分布式任意轨迹跟踪。后续需核准其执行端是否零阶保持。',
'stats':'统计线性化和优化采集配置辨识关节刚度。模型不同。',
'track':'联合事件采样与非线性跟踪。需核对有限精度代价定义。',
'zero':'读数噪声下积分器链 ZOH 事件触发参考跟踪。相关但对象不同。',
'zoh':'非线性系统的 ZOH 事件触发反馈线性化。保持器背景。'}
def export():
    rows=[]
    for p in sorted(D.glob('*.json')):
        k=p.stem
        r=json.loads(p.read_text())
        name='、'.join((a.get('given','')+' '+a.get('family',a.get('name',''))).strip() for a in r.get('author',[]))
        date=r.get('published',{}).get('date-parts',[[None]])[0][0]
        item={s:(D/(k+'.'+s)) for s in ('abs','url','pdf')}
        pdf=item['pdf'].exists()
        level='公开全文选段核读' if pdf else ('摘要' if k in notes else '仅书目')
        if k=='zhang26':level='接收稿正文及关键公式复核'
        if k=='safe':level='公开全文OCR选段'
        if level=='摘要':assert item['abs'].exists()
        rows.append([k,r['DOI'],r['title'][0],name,date,(r.get('container-title') or [''])[0],level,
            notes.get(k,'只保留追查线索，不据此推断具体定理。'),'https://doi.org/'+r['DOI'],
            item['url'].read_text() if pdf else '',hashlib.sha256(item['pdf'].read_bytes()).hexdigest() if pdf else ''])
    with open('evidence/catalog.csv','w',encoding='utf-8-sig') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['key','DOI','title','authors','crossref_published_year','venue','evidence','relation','link','public_manuscript','sha256_pdf'])
        wr.writerows(rows)
    print(len(rows),'works')
    for level in sorted(set(r[6] for r in rows)):print(level,sum(r[6]==level for r in rows))
if __name__=='__main__':export()
