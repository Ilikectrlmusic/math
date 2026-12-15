"""Independent combinatorial checks for finite alphabets, C5 and error/erasure channels."""
from pathlib import Path
from itertools import product,combinations
from fractions import Fraction as F
import argparse, csv, json, math
from . import __doc__ as _experiment_doc
from src.exact import finite_peak,Constants,H


def groups(q,M,T,target):
    if M is None:
        return [(-target,-target),(target,target)]
    # Construct from the centre out. Clip a common scaling to the desired halfwidth.
    w=F(0) if M%2==0 else T/(1+q)
    points=[w]
    for _ in range(M//2):
        w=q*w+T
        points.append(w)
    assert target<=w
    pos=[p*target/w for p in points]
    p=[-x for x in pos[::-1]]+pos[(M%2==0):]
    assert len(p)==M+1
    return list(zip(p[:-1],p[1:]))


def alphabet(q,d,M):
    G=finite_peak(q,d,M)
    A=(1-q)*(4-G)
    T=(1+q)*G-A
    z=(G-2)/2
    assert z<=q/(1+2*q)
    c=2*(1+q)*z/(1-q)
    half=A/(1+q)
    assert H(q,z,c-half)==c+half
    raw=[]
    for j in range(1,d+1):
        nxt=(half+A-G)/q
        pts=groups(q,M,T,half)
        for a,b in pts:
            assert q*b-a<=T and b-q*a<=T
            t=max(-nxt,b-G)
            y=H(q,z,c+t)-c
            assert y<=min(nxt,a+G) and t>=b-G
        raw.append([[str(x) for x in pair] for pair in pts])
        half=nxt
    return dict(q=str(q),depth=d,M=M,peak=str(G),peak_float=float(G),groups=raw)


def maximum_code(n):
    """Exact maximum clique of distinguishability graph by coloring upper bounds."""
    words=list(product(range(5),repeat=n))
    m=len(words)
    adj=[]
    for v in words:
        adj.append(sum(1<<j for j,w in enumerate(words)
                       if any(abs(x-y) in [2,3] for x,y in zip(v,w))))
    def coloring(P):
        order=[]
        color=[]
        k=0
        while P:
            k+=1
            avail=P
            while avail:
                bit=avail&-avail
                i=bit.bit_length()-1
                order.append(i)
                color.append(k)
                P^=bit
                avail=(avail^bit)&~adj[i]
        return order,color
    best=[]
    nodes=0
    def clique(P,chosen):
        nonlocal best,nodes
        nodes+=1
        if len(chosen)>len(best):
            best=chosen[:]
        order,bound=coloring(P)
        for v,c in zip(reversed(order),reversed(bound)):
            if len(chosen)+c<=len(best):
                return
            clique(P&adj[v],chosen+[v])
            P^=1<<v
    # Transitivity lets us translate any nonempty optimum to include the zero word.
    clique(adj[0],[0])
    code=[words[i] for i in best]
    # Explicitly verify disjoint output sets of the cyclic channel x -> x or x+1 (mod 5).
    outputs=set()
    for word in code:
        for choices in product([0,1],repeat=n):
            out=tuple((x+t)%5 for x,t in zip(word,choices))
            assert out not in outputs
            outputs.add(out)
    return code,nodes


def codecheck(n,e,f):
    """Brute-force error balls. No graph theorem or closed formula used to enumerate."""
    words=list(product('01',repeat=n))
    outputs=list(product('01?',repeat=n))
    balls=[]
    for w in words:
        ball=set()
        for u in outputs:
            if u.count('?')<=e and sum(y!='?' and x!=y for x,y in zip(w,u))<=f:
                ball.add(u)
        balls.append(ball)
    count=0
    for i,j in combinations(range(len(words)),2):
        dist=sum(a!=b for a,b in zip(words[i],words[j]))
        overlap=bool(balls[i]&balls[j])
        assert overlap==(dist<=2*f+e)
        count+=int(not overlap)
    assert (count>0)==(n>=2*f+e+1)
    if count:
        for i,b in [(0,'0'),(-1,'1')]:
            for out in balls[i]:
                assert out.count(b)>out.count('1' if b=='0' else '0')
    return dict(n=n,e=e,f=f,threshold=2*f+e+1,pairs=len(words)*(len(words)-1)//2,
                disjoint=count,bit_possible=int(count>0))


def write_table(path,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,rows[0])
        w.writeheader()
        w.writerows(rows)


def main(a):
    a.out.mkdir(parents=True,exist_ok=True)
    a.data.mkdir(parents=True,exist_ok=True)
    records=[]
    for L,d in product([4,5],range(1,8)):
        values=[alphabet(F(1,L),d,M) for M in [2,3,4,5,8,16,32,None]]
        assert all(F(u['peak'])>=F(v['peak']) for u,v in zip(values,values[1:]))
        records.extend(values)
    (a.data/'alphabet.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in records))
    for r in records:
        r.pop('groups')
    write_table(a.out/'alphabet.csv',records)
    print('alphabet cases',len(records))
    codes=[]
    q=F(1,4)
    for n in range(1,4):
        code,nodes=maximum_code(n)
        M=len(code)
        peak=finite_peak(q,2,M)
        product_peak=finite_peak(q,2,2**n)
        print(f"C5^{n} code={M} product={2**n} nodes={nodes} peak={peak} product-peak={product_peak}")
        codes.append(dict(n=n,code=code,M=M,nodes=nodes,peak=str(peak),product_peak=str(product_peak)))
    assert [r['M'] for r in codes]==[2,5,10]
    (a.data/'pentagon.json').write_text(json.dumps(codes,indent=2)+'\n')
    rows=[codecheck(n,e,f) for n in range(1,7) for e in range(min(3,n)+1)
          for f in range(min(2,n-e)+1)]
    print('binary channels',len(rows),'pair tests',sum(r['pairs'] for r in rows))
    write_table(a.out/'binary.csv',rows)
    # Estimate normalized log-log residuals by a product construction on C5.
    vals=[]
    for n in range(1,41):
        for kind,M in [('symbol',2**n),('pair',5**(n//2)*2**(n%2))]:
            # Evaluate the log of the formula directly, never form a tiny difference.
            a0=float(q)
            Rstar=(1+a0)/(1-a0)
            D=1+2/a0
            omega=(3-a0)/(1+a0)
            k=M//2
            coeff=Rstar if M%2==0 else Rstar-1
            R=Rstar-coeff*a0**k
            den=(1+omega)*R+omega*D-1
            log_inv=-math.log(omega*(D+1)*coeff/((Rstar-1)*den))-k*math.log(a0)
            if n<=3:
                e=(finite_peak(q,2,M)-finite_peak(q,2,None))/(Constants.make(4).S-finite_peak(q,2,None))
                assert abs(log_inv+math.log(float(e)))<1e-12
            vals.append(dict(n=n,scheme=kind,words=M,log_inv=log_inv,stat=math.log1p(log_inv)/n))
    write_table(a.out/'rate.csv',vals)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('results'))
    p.add_argument('--data',type=Path,default=Path('data'))
    main(p.parse_args())

