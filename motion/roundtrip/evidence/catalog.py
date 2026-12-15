"""Generate a local bibliographic record, without redistributing the source texts."""
from read_round import reader,codes,source,base
import json,csv,hashlib
remarks={
'25.0':'非经典信息下极小极大决策及鞍点，模型为受扰向量信道。',
'25.3':'双成员非经典信息的团队决策，摘要描述信息状态与动态规划。',
'26.2':'不稳定二阶系统的时延一致裕度上下界，以极点和图特征比刻画。',
'27.0':'最小费用时间比有向环与负环，Z4 使用的图方法已有经典来源。',
'28.2':'题名提示 Diliberto–Straus 算法推广的困难，结论未核。',
'29.0':'少变量函数之和逼近的潜在前史。与 29.1 标题和作者相同，避免重复计数。',
'29.1':'与 29.0 同作者同题名的另一 DOI，未据此认定为独立论文。',
'00.0':'异步事件触发，无领导 EL 协同，小增益分析，主题相邻。',
'00.1':'恒定通信时延下协调，通信和本地执行器均按事件更新。最接近的机制比较之一。',
'02.0':'部分历史共享的有限不确定集和公共信息动态规划，提示条件博弈的前史。',
'03.1':'公开稿定理 1 的嵌套 LQG 控制律及非对称延迟，代价和先验不同。',
'03.3':'延迟共享下的随机动态博弈和公共信息均衡，本文为共同最坏目标。',
'04.3':'给出最小事件间隔和延迟鲁棒性，单积分器渐近一致。',
'06.1':'有界建模误差和集合体积缩减的周期输入设计，本研究衡量最坏运动峰值。',
'07.3':'题名涉及采样周期变化和执行器饱和，结论待核。',
'10.0':'离线输出分区和反馈输入树，提示按实际响应分支的思想已有先例。',
'10.2':'受输出方差约束的自回归模型判别，比较目标和输入形式不同。',
'11.1':'切换拓扑、非均匀时变时延下的不确定 EL 领导跟随，场景比固定时限更广。',
'12.0':'题名涉及集合观测器和闭环诊断输入设计，定理待核。',
'12.3':'题名涉及非线性保证诊断的输入设计，样本与保证方式未核。',
'13.0':'连续和二元自适应鲁棒决策规则，不能把二元分支本身作为新贡献。',
'15.0':'受阻通信下周期性间歇控制和事件触发跟踪，未在本文复现实验。',
'15.3':'正文假设 1、定理 1、式 (18)–(19) 与六臂算例。关注渐近一致和 Zeno 排除。',
'17.3':'正文定义 2、定理 1 与定理 4。异步任务闭包与近似一致轮数下界。',
'17.5':'公开稿定义 1 和 10，异步有向网络里的有效性、终止和集合传播。',
'18.0':'公开稿定义 1 和定理 1，有限不确定集的无损信息状态、最坏动态规划。',
'19.4':'间歇移动网络的信息传播速度上界，本文用固定最慢时序的因果不可见期。',
'20.2':'两人 LQG 的时变传输时延和分段线性最优控制律。',
'21.2':'无向连通 EL 的比例阻尼与事件触发，给出触发间隔下界。',
'21.5':'公开稿定理 3.1、算法 2 和附录引理 3.3，局部 Byzantine 与图鲁棒性。',
'23.6':'预览信息、执行器速率和峰值跟踪误差的显式性能极限，与 V 的代价问题相关。'}
detail={'03.1','15.3','17.3','17.5','18.0','21.5'}
def read(name):
    src=source(name)
    m=json.loads((reader.D/(name+'.json')).read_text())
    doi=m['DOI'].lower()
    assert doi==src['doi']
    authors=' | '.join(' '.join([r.get('given',''),r.get('family',r.get('name',''))]).strip() for r in m['author'])
    status='正文选读' if name in detail else '摘要' if (reader.D/(name+'.abs')).exists() else '仅书目'
    pdf=reader.D/(name+'.pdf')
    url=(reader.D/(name+'.url')).read_text() if pdf.exists() else ''
    if name in detail:assert pdf.exists()
    return dict(id=name,title=m['title'][0],authors=authors,venue=(m.get('container-title') or [''])[0],
                year=m.get('published',{}).get('date-parts',[['']])[0][0],doi=doi,
                link='https://doi.org/'+doi,reading=status,public_copy=url,
                sha256=hashlib.sha256(pdf.read_bytes()).hexdigest() if pdf.exists() else '',
                relation=remarks[name])
if __name__=='__main__':
    from collections import Counter
    rec=[read(n) for n in codes]
    with (base/'catalog.csv').open('w',encoding='utf-8',newline='') as output:
        w=csv.DictWriter(output,fieldnames=list(rec[0]),lineterminator='\n');w.writeheader();w.writerows(rec)
    data=[row for p in sorted((base/'queries').glob('*.json')) for row in json.loads(p.read_text())['records']]
    print('records',len(data),'unique DOI',len({r['doi'] for r in data}))
    print('focus',Counter(z['reading'] for z in rec))
    print('same work in previous catalogs')
    for z in rec:
        if z['doi'] in (base.parents[1]/'evidence'/'catalog.csv').read_text().lower() or z['doi'] in (base.parents[1]/'latency/evidence/catalog.csv').read_text().lower():
            print(z['id'],z['doi'])
