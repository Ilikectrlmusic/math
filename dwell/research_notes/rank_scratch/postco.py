from itertools import product
def test(exp,report=False):
 n=len(exp)
 lb,ub={},{}
 parents={}
 for i in range(n):
  for h in product((0,1),repeat=i):
   predecessors=[h[:j] for j in range(i) if exp[j]>=i]
   lb[h]=[p for p in predecessors if h[len(p)]==1]
   ub[h]=[p for p in predecessors if h[len(p)]==0]
 for h in lb:
  for p in ub[h]: lb[p].append(h)
 # every lower chain extends by using sorted branch strings low-first
 order=sorted(lb,key=lambda h:tuple(2*j for j in h)+(1,))
 counts={}
 ranks={}
 for h in order:
  c=[max([counts[p][i] for p in lb[h]]+[0]) for i in range(n)]
  ranks[h]=1+max([ranks[p] for p in lb[h]]+[0])
  c[len(h)]+=1
  counts[h]=c
 if report:
  for h in sorted(counts,key=len):print(h,counts[h])
 levels={h:c[len(h)] for h,c in counts.items()}
 if report:
  for i in range(n):
   print('i',i,'lev',[levels[h] for h in levels if len(h)==i])
   print('   rank',[ranks[h] for h in levels if len(h)==i])
 trans={}
 transok=True
 for h in levels:
  if not h:continue
  key=(len(h),levels[h[:-1]],h[-1])
  if key in trans and trans[key]!=levels[h]:
   if report: print('trans error',key,h,levels[h],trans[key])
   transok=False
  trans[key]=levels[h]
 rs={}
 shr=lambda h:(len(h),levels[h])
 for h in lb:
  rs.setdefault(shr(h),set()).update(shr(p) for p in lb[h])
 seen=set()
 while True:
  new={k for k,v in rs.items() if v<=seen}-seen
  if not new:break
  seen |= new
 shape=[max(v for h,v in levels.items() if len(h)==i) for i in range(n)]
 if report: print('sizes',shape,'acyclic',len(seen)==len(rs),'H',max(ranks.values()))
 return transok,len(seen)==len(rs),shape
if __name__=='__main__':
 for n in range(3,8):
  used=0;cnt=cyc=0
  for e in product(*[range(i+1,n) for i in range(n-1)]):
   ex=e+(n-1,)
   a,b,k=test(ex)
   if not a:
    cnt+=1
    if cnt==1 and n<=6:
     print('counterexample',ex)
     test(ex,True)
   if not b:cyc+=1
   used+=1
  print(n,used,cnt,cyc)
