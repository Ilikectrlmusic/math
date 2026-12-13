"""Combinatorial routing and an in-memory, zero-delay erasure channel."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from plant import N,cfg,np

@dataclass(frozen=True)
class Edge:
    src:int
    dst:tuple
    k:int
    fee:float

def graph(kind='ring',price=.2,k=1):
    adj=[set() for _ in range(N)]
    for i,j in cfg['ring']:
        adj[i-1].add(j-1)
        adj[j-1].add(i-1)
    if kind=='bus':return tuple(Edge(i,tuple(j for j in range(N) if i!=j),k,price) for i in range(N))
    if kind=='ring':return tuple(Edge(i,tuple(sorted(adj[i])),k,price) for i in range(N))
    if kind=='pair':return tuple(Edge(i,(j,),k,price) for i in range(N) for j in sorted(adj[i]))
    if kind=='line':return tuple(Edge(i,(i+1,),k,price) for i in range(N-1))
    if kind=='split':return tuple(Edge(i,(i+1,),k,price) for i in (0,1,3))
    if kind=='hybrid':
        # Mixed per-link reliability, discounted two-way local broadcasts.
        return graph('pair',price,k)+tuple(Edge(i,tuple(sorted(adj[i])),[2,1,3,1,2][i],price*1.3) for i in range(N))
    raise ValueError(kind)

def route(edges,r):
    """Shortest path on the informed sets. Each selected message adds at least one recipient."""
    @lru_cache(None)
    def visit(S):
        if len(S)==N:return 0.,()
        options=[]
        for j,e in enumerate(edges):
            if e.src not in S:continue
            y=S.union(e.dst)
            if y==S:continue
            fee,rest=visit(y)
            options.append((fee+e.fee*e.k,(j,)+rest))
        return min(options,default=(float('inf'),()))
    return visit(frozenset([r]))

def verify_by_cut(edges,root):
    # Independent brute force over subsets. A rooted broadcast never needs >N-1 edges.
    cuts=[]
    for size in range(1,N):
        for S in combinations(range(N),size):
            if root not in S:continue
            cuts.append(sum(1<<j for j,e in enumerate(edges) if e.src in S and set(e.dst)-set(S)))
    best=float('inf')
    for size in range(1,N):
        for H in combinations(range(len(edges)),size):
            mask=sum(1<<j for j in H)
            if all(cut&mask for cut in cuts):
                best=min(best,sum(edges[j].fee*edges[j].k for j in H))
    return best

class Channel:
    """Only delivered payloads reach a receiver. A lost transmission produces no observation.
    'periodic' uses the latest admissible delivery; 'staggered' offsets receivers.
    'single' intentionally sends once even when repetitions are needed, using a local hold.
    A frame never reuses old data as if it were new at a relay.
    """
    def __init__(self,edges,root,loss='periodic',copies=True):
        self.edges=edges
        self.root=root
        self.fee,self.path=route(edges,root)
        if not np.isfinite(self.fee):raise ValueError('no route')
        self.loss=loss;self.copies=copies
        self.counters=[0]*len(edges)
        self.last=None
        self.attempts=[];self.gaps=[];self.output=[]

    def __call__(self,index,root,payload):
        assert root==self.root and len(self.gaps)==index
        if self.last is None:self.last=np.zeros((len(payload),N,payload.shape[-1]))
        stored={root:payload[:,0].copy()}
        for j in self.path:
            e=self.edges[j]
            if e.src not in stored:continue
            for attempt in range(e.k if self.copies else 1):
                self.counters[j]+=1
                received=0
                for i in e.dst:
                    offs=i if self.loss=='staggered' else 0
                    if self.loss=='clear' or (self.counters[j]+offs)%e.k==0:
                        received+=1<<i
                        if i in stored:assert np.array_equal(stored[i],stored[e.src])
                        stored[i]=stored[e.src].copy()
                self.attempts.append((index,j,self.counters[j],received))
        for i,x in stored.items():self.last[:,i]=x
        self.gaps.append([i not in stored for i in range(N)])
        if self.copies:
            assert len(stored)==N
            assert (self.last==payload).all()
        self.output.append(self.last.copy())
        return self.last.copy()
