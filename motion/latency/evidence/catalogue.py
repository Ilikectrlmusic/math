"""Build the selected record table from public metadata, after related.py."""
from related import codes,record,reader,D
import json,csv,hashlib,re,html
from collections import Counter
from urllib.parse import quote
remarks="""时延与间歇信息的 EL 一致性，定理 1、证明起点与六台仿真
EL 时延一致性背景
有限精度及平均数据率的事件触发稳定
传感与执行器稀疏调度的性能界
离散自治系统，分布条件、定理 1 与最小二乘的概率下界
最坏输入设计线索，题名的数学字符可能不完整
约束线性系统最坏实验设计，需要优先补读正文
非线性有界误差估计的包围盒和实验设计
有限参数化输入的非线性模型设计
条件集合辨识与全局误差半径
Hammerstein 模型的有界误差输入设计
非线性集合辨识的信息半径
FIR 最坏辨识样本复杂度线索
机械臂激励和粒子群设计
不用加速度信息的惯性参数辨识线索，未核实载体评审状态
离散冲激响应的有限样本最坏辨识
有界测量误差下的共识
集合不确定性估计的文献入口
线性参数和加性噪声下的最优辨识
马尔可夫跳变、量化触发控制与时延
有限状态信道，定义 2、定理 1、2 中的有界估计阈值
容量受限的估计与稳定化
滑窗擦除模型及零错误容量界，正文模型节选
含反馈信道的估计和稳定，定义 1 和定理 1、2
分布式动作与轮式控制协议，定义 2.1
非对称一步信息共享，随机 LQG 的结构
最坏辨识输入设计章节线索
二值传感器与最坏集合辨识输入设计
均匀量化输入设计线索
约束多输入线性系统的最坏设计
非随机多址通信，定理 1 的块长表述
张瑞梅等多种 DoS 下 EL 安全一致性，核对研究联系
多 EL 受阻通信下完全分布式二分一致性
极小极大分布式一比特量化
非随机信息与控制概念
分布式函数压缩和零错误
多阶段有限可适应性，有限决策集的前史
分布鲁棒与有限可适应性
非随机信息，定义 3.1 重叠连通和分划
两阶段鲁棒规划的 K-adaptability
零错误容量定义
局部历史共享的公共信息协调器及其策略
非线性仿射控制的最大采样周期及近似最优控制
补充视频的书目，摘要指向多 EL 固定时间一致性文章，非论文 DOI
可设计最小通信间隔的线性 MAS 文献线索
含扰动的周期检查、输入到状态稳定及事件间隔保证
分布式平均一致性和可指定的最小事件间隔
外界扰动和最小事件间隔的必要条件背景
有界噪声最坏辨识线索
以泊松过程刻画异步输入的采样系统最坏分析
嵌套系统的极小极大动态团队，预印本问题 1、定理 4
部分历史共享的极小极大控制与可行集合信息状态
依赖决策的不确定集合与两阶段鲁棒规划
最坏辨识输入设计，待补正文
多速率非线性采样系统的稳定性充分界
58.0 对应主文，EL 领导跟随事件触发与机械系统实验""".splitlines()
assert len(remarks)==len(codes)
def clean(x):return re.sub('<[^>]+>','',html.unescape(x))
def build():
    out=[]
    for key,note in zip(codes,remarks):
        p=lambda ext:reader.D/(key+'.'+ext)
        z=record(key);m=json.loads(p('json').read_text())
        assert z['doi']==m['DOI'].lower()
        authors=[' '.join(filter(None,[a.get('given'),a.get('family'),a.get('name')])) for a in m.get('author',[])]
        level='正文选读' if p('pdf').exists() else '摘要或节选' if p('abs').exists() else '书目'
        out.append(dict(id=key,doi=z['doi'],url='https://doi.org/'+quote(z['doi'],safe='/'),
           title=clean(m.get('title',[''])[0]),authors=' | '.join(authors),venue=clean((m.get('container-title') or [''])[0]),
           year=m.get('published',{}).get('date-parts',[[None]])[0][0],level=level,
           pdf=p('url').read_text() if p('url').exists() else '',
           pdf_sha256=hashlib.sha256(p('pdf').read_bytes()).hexdigest() if p('pdf').exists() else '',
           relation=note))
    with (D/'catalog.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
    print(len(out),Counter(q['level'] for q in out))
    seen=[r['doi'] for f in (D/'queries').glob('*.json') for r in json.loads(f.read_text())['records']]
    print('records',len(seen),'unique',len(set(seen)))
if __name__=='__main__':build()
