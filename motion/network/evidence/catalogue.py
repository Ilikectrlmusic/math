"""Generate selected article metadata without redistribution of manuscripts."""
from access import doi,reader
from access_limit import extra
from access_orientation import picked
from pathlib import Path
from urllib.parse import quote
import json,csv,hashlib
D=reader.D
links={**doi,**extra,**picked}
notes={
'zhang':'双连杆 EL 一致性、内外事件分开；本研究沿用物理参数和图，增设短窗辨识。',
'actions':'协议、目标矩阵与控制代价；定理 5.1 讨论单轮双线性作用。',
'systems':'两智能体与通信带宽；控制通信复杂度是既有问题。',
'broadcast':'无线广播的能量路由；作为超边费用子问题的既有背景。',
'tree':'无线多跳网络广播树；不将路由优化声称为新结果。',
'timing':'定理 1 和 2 的速率界提示到达时间可带信息。',
'async':'异步更新与分散式触发；模型边界对照。',
'qasync':'量化周期触发通信的第 7 定理，实用稳定与增益。',
'scaled':'按题名列为动态触发相关候选。',
'sample':'马尔可夫源的采样与执行策略；资源定义不同。',
'direct':'EL 间歇通信与时延下的一致；定理 1 及证明起点。',
'delay':'带通信时延的 EL 一致，提示零延迟假设的限制。',
'message':'分布式通信复杂度下界的一般方法。',
'lower':'消息传递复杂度下界背景条目。',
'discrete':'按题名列入离散通信方法的后续核查。',
'event':'EL 比例加阻尼和无领导事件通信。',
'drop':'未知模型的安全控制，未把它当作本文的丢失假设来源。',
'silence':'沉默携带信息，Silent Choir 定理；相同静默分支的论证须区分。',
'podc':'与同题期刊论文为同一研究线，避免重复计新颖证据。',
'central':'集合辨识与条件中心，Chebyshev 中心是既有工具。',
'design':'有界误差下用灵敏度设计输入；需进一步核读正文。',
'nonlinear':'盒体积或边长目标与量化线性规划的实验设计。',
'excite':'激励规划与观测矩阵条件数。',
'guaranteed':'非线性连续时间系统的状态和参数保证包围。',
'ode':'有界未知噪声下连续模型的可行参数集。',
'radius':'定理 1 的信息半径与相交椭球模型。',
'optimal':'定理 10 的不精确数据恢复和正则化。',
'static':'按题名列入静态非线性模型的实验设计候选。',
'recent':'非参数集合辨识与自适应。',
'ortho':'按题名列入机器人集合辨识与故障检测候选。',
'multi':'最低代价辨识、精度要求和模型不确定性。',
'setexp':'用信息半径选择非线性集合辨识实验，接近本文的损失准则。',
'calibrate':'激励轨迹、测量、滤波及机械臂惯量与摩擦标定。',
'workspace':'2026 机器人动力学激励论文，具体结果未核实。',
'noise':'定理 1、2，随机过程噪声下辨识和普通最小二乘下界。',
'asym':'按题名列为有界噪声渐近最坏辨识候选。',
'least':'按题名列为最小二乘与有界噪声辨识候选。',
'fir':'按题名列为 FIR 系统最坏噪声辨识候选。',
'smi':'离散线性单输入单输出系统的周期输入设计。',
'hammer':'Hammerstein 模型、有界测量误差、最优输入。'}
def main():
    out=[]
    for tag,d in links.items():
        p=D/(tag+'.json')
        if not p.exists():
            print('missing',tag);continue
        m=json.loads(p.read_text())
        assert m['DOI'].lower()==d.lower()
        body=D/(tag+'.pdf')
        url=D/(tag+'.url')
        authors=' | '.join(' '.join(z.get(k,'') for k in ['given','family','suffix']).strip() or z.get('name','') for z in m.get('author',[]))
        level='书目'
        if (D/(tag+'.abs')).exists():level='摘要或摘要节选'
        if body.exists():level='公开版本正文选读'
        if tag=='zhang':level='接收稿模型、定理及实验重点核读'
        out.append(dict(id=tag,doi=m['DOI'],url='https://doi.org/'+quote(m['DOI'],safe='/'),
            title=m['title'][0],authors=authors,venue=m.get('container-title',[''])[0],
            year=m.get('published',{}).get('date-parts',[['']])[0][0],level=level,
            pdf=url.read_text().strip() if url.exists() else '',
            pdf_sha256=hashlib.sha256(body.read_bytes()).hexdigest() if body.exists() else '',
            relation=notes[tag]))
    with (Path(__file__).parent/'catalog.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0].keys())
        w.writeheader();w.writerows(out)
    from collections import Counter
    print('selected',len(out),Counter(q['level'] for q in out))
    queryfiles=sorted((Path(__file__).parent/'queries').glob('q*.json'))
    entries=[x['doi'] for p in queryfiles for x in json.loads(p.read_text())['records']]
    print('queries, records, distinct DOIs',len(queryfiles),len(entries),len(set(entries)))
if __name__=='__main__':main()
