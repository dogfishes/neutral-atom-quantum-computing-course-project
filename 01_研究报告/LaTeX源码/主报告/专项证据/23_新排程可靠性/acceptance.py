from review import *
def check(mode,n):
 seq,_,end=make(False)
 p=table(False,mode,n) if mode!='off' else {}
 acc=.5;parts=[]
 for block,ds in blocks.items():
  ms=[int(r['id49']) for r in roles if r['block']==block and int(r['id49']) in mon]
  size=1<<len(ms)
  x={k:np.zeros(size,bool) for k in ds+ms};z={k:a.copy() for k,a in x.items()}
  w=np.ones(size)
  def wait(k,t):
   a,b,c=p.get((k,t),(0,0,0))
   w[:]*=1-2*(a*x[k]+b*(x[k]^z[k])+c*z[k])
  for j,k in enumerate(ms):
   x[k][:]=(np.arange(size)>>j)&1
   w[x[k]]*=1-2*ro
   wait(k,end)
  for t,o,k,*rest in reversed(seq):
   if k not in x:continue
   if o=='C':
    l=rest[0]
    if l not in x:continue
    w[x[k]|z[k]|x[l]|z[l]]*=1-16*.0106583161925569/15
    x[l]^=z[k];x[k]^=z[l];wait(l,t)
   if o=='H':
    w[x[k]|z[k]]*=1-4*.003816/3
    x[k],z[k]=z[k],x[k]
   wait(k,t)
  for k in x:w[x[k]]*=1-2*.00495
  parts.append(w.mean());acc*=w.mean()
 print(mode,n,parts,acc,'including bg',acc*np.exp(-.350978))
for m in ['off','single','tracked','partial','raw']:
 check(m,64)
for n in [128,256,512]:check('tracked',n)
check('matched',64)
