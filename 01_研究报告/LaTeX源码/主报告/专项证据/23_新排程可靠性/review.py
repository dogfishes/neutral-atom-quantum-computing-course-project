from pathlib import Path
import numpy as np, csv,math,sys
from scipy.stats import gamma
from functools import lru_cache
base=Path(__file__).resolve().parent
root=base.parent/'20_最后专项'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
roles=read(root/'roles.csv')
D=[int(r['id49']) for r in roles]
blocks={k:[D[i] for i,r in enumerate(roles) if r['block']==k and r['role']=='data'] for k in 'ARBC'}
mon=[j for j in D if not any(j in b for b in blocks.values())]
tab=read(next(base.parent.glob('13_*/t5_5.csv')))
ro=np.mean([(float(r['lost0'])+float(r['kept1']))/2 for r in tab])
print('read proxy',ro)
from ast import literal_eval as parse
plan=next(base.parent.glob('22_*'))
ev=read(plan/'events.csv')
ly=read(plan/'layers.csv')
def make(bare):
 seq=[];echo=[]
 for r in ev:
  s=float(r['start_us']);op=r['op'];ids=parse(r['wires'])
  if op in ('H','pi22.5'):seq.append((s,'H' if op=='H' else 'T',ids[0]))
  if op=='push':end=s
 for r in ly:
  for pair in parse(r['pairs']):seq.append((float(r['start_us'])+30,'C',*pair))
 for r in read(plan/'echo.csv'):echo.append((float(r['start_us']),float(r['stop_us']),int(r['degrees'])))
 assert len(seq)==422+169+15
 if bare:
  seq=[(0,'H',4),(20,'T',4),(100,'H',100),(1606,'C',4,100),(3092,'H',100),(3112,'H',4),(3132,'H',100)]
  echo=[(s-520,e-520,p) for s,e,p in echo[:4]];end=3152
 return sorted(seq),echo,end
def lookup(m):
 a=np.arange(2**(2**m-1));p=np.zeros_like(a);s=np.zeros_like(a)
 for j in range(1,2**m):
  b=(a>>(j-1))&1;p^=b;s^=b*j
 return s,1-2*p
s7,p7=lookup(3);s15,p15=lookup(4)
dec7=p7*np.where(s7, -1,1)
def coh(ex,ez):
 # Conditional on pre-T X mask. Hamming Fourier transform, no twirl of T.
 W=np.array([[(-1)**((i&j).bit_count()) for i in range(16)] for j in range(16)])/16
 masks=np.array([sum(((a&j).bit_count()%2)<<(j-1) for j in range(1,16)) for a in range(16)])
 weights=np.array([i.bit_count() for i in range(32768)])
 xs,inv=np.unique(ex,return_inverse=True)
 wt=weights[xs[:,None]^masks]
 f0=np.exp(-1j*np.pi/4*wt)@W
 f1=np.exp(-1j*np.pi/4*(15-wt))@W
 q=f0.conj()*f1
 return p15[ez]*(2*q[inv,s15[ez]]-q.sum(1)[inv])
a=np.arange(16)
assert np.allclose(coh(np.r_[0,1<<np.arange(15)],a*0),np.exp(1j*np.pi/4))
assert np.allclose(coh(a*0,np.r_[0,1<<np.arange(15)]),np.exp(1j*np.pi/4))
@lru_cache(None)
def table(bare,mode,n=64):
 seq,echo,end=make(bare)
 ids=[4,100] if bare else D
 A=np.ones((len(ids),n),complex);B=0*A
 w=(gamma.ppf((np.arange(n)+.5)/n,3)-3)*math.sqrt(math.expm1(2/3))/3800
 dw=np.zeros((len(ids),1));area=0*dw;sg=1;ans={}
 timeline=[]
 for t,o,*ks in seq:timeline.append((t,2,'reset',ks))
 timeline.append((end,2,'reset',ids))
 for l,h,p in echo:timeline.append((l,0,'pulse',p))
 for r in ev:
  op=r['op'];s=float(r['start_us'])-(520 if bare else 0)
  if bare and s>3092:break
  if op=='pick':timeline.append((s+105,0,'depth',parse(r['wires'])))
  if op=='release':timeline.append((s+105,0,'idle',0))
  if op=='gate':
   for i in (1,3):timeline.append((s+30,i,'dip',0))
 last=0;alpha=2*np.pi*4.8759/1000
 for t,_,op,k in sorted(timeline):
  assert t>=last
  A*=np.exp(-.5j*(w+dw)*(t-last));B*=np.exp(-.5j*(w+dw)*(t-last))
  area+=sg*dw*(t-last);last=t
  if op=='depth':
   d=np.array([.98945 if j in k else .45265 for j in ids])[:,None]
   dw=alpha*(.72105-d)
  elif op=='idle':dw*=0
  elif op=='dip':
   ph=alpha*d*.90373*(1 if mode=='single' else 4)/2
   A*=np.exp(-.5j*ph);B*=np.exp(-.5j*ph);area+=ph
  elif op=='pulse':
   om=math.pi*1.02/42*(-1 if k else 1);z=w+(0 if mode=="matched" else dw)
   h=np.hypot(om,z);q=-1j*np.sin(21*h)/h
   u=np.cos(21*h)+z*q;v=om*q
   A,B=u*A-v*B.conj(),u*B+v*A.conj()
   sg*=-1;last+=42
  else:
   assert sg==1
   for j in k:
    i=ids.index(j)
    phase=area[i,0]*(0 if mode=='raw' else .9 if mode=='partial' else 1)
    f=np.exp(.5j*phase);a=A[i]*f;b=B[i]*f
    ans[j,t]=tuple(np.mean(r*r) for r in (b.imag,b.real,a.imag))
    A[i]=1;B[i]=0;area[i]=0
 return ans
def run(bare,tag,N,seed):
 seq,echo,end=make(bare)
 rng=np.random.default_rng(seed)
 ids=[4,100] if bare else D
 R=[4] if bare else blocks['R']
 B=[4] if bare else blocks['B']
 X={j:np.zeros(N,np.uint8) for j in ids};Z={j:r.copy() for j,r in X.items()}
 last=dict.fromkeys(ids,0);phase={}
 ideal=tag=='ideal';better='better' in tag;delay='echo' in tag
 i,h,q=(.0015,.0005,.001825) if better else (.00495,.003816,.0106583161925569)
 if ideal:i=h=q=0
 if tag.startswith('scale'):
  k=float(tag[5:]);i*=k;h*=k;q*=k
 rd=ro if 'read' in tag else 0
 pt=.01 if 'T1' in tag else 0
 def word(d,L):return sum(d[k].astype(np.int32)<<l for l,k in enumerate(L))
 def pauli(k,p):
  t=sum(p)
  if t<=1e-15:return
  n=rng.binomial(N,t)
  if n==0:return
  u=rng.choice(N,n,replace=False);z=rng.random(n)*t
  X[k][u]^=(z<p[0]+p[1]).astype('uint8');Z[k][u]^=(z>=p[0]).astype('uint8')
 def advance(k,t):
  if delay:pauli(k,table(bare,tag.split('_')[0])[k,t])
  last[k]=t
 for k in ids:pauli(k,(i,0,0))
 # use simultaneous common random numbers for XX and YX, store final B X
 cut=max(m for m,r in enumerate(seq) if r[1]=='C')
 final={k:max(m for m,r in enumerate(seq) if k in r[2:]) for k in B}
 acc=1.
 if not bare:
  owner={int(r['id49']):r['block'] for r in roles}
  cross=next(i-7 for i,a in enumerate(seq) if a[1]=='C' and owner[a[2]]!=owner[a[3]])
  seq=seq[:cross]+[a for a in seq[cross:] if a[2] in mon]+[a for a in seq[cross:] if a[2] not in mon]
  split=cross+sum(a[2] in mon for a in seq[cross:])
  final={k:max(m for m,r in enumerate(seq) if k in r[2:]) for k in B}
 for m,(t,op,k,*args) in enumerate(seq):
  if not bare and m==split:
   for j in mon:
    advance(j,end);pauli(j,(rd,0,0))
   keep=[]
   for label,L in blocks.items():
    ind=np.flatnonzero(word(X,[q for q in mon if owner[q]==label])==0)
    keep.append(len(ind))
    acc*=len(ind)/N
    choose=rng.choice(ind,N)
    for j in L:X[j]=X[j][choose];Z[j]=Z[j][choose]
  advance(k,t)
  if op=='T':
   phase[k]=X[k].copy();pauli(k,(0,0,pt))
  elif op=='H':
   if k in B and final[k]==m:
    assert m>cut
    # S then H in alternative setting changes measured flip by X
    final[k]=X[k].copy()
   X[k],Z[k]=Z[k],X[k];pauli(k,(h/3,)*3)
  else:
   l=args[0];advance(l,t)
   Z[l]^=X[k];Z[k]^=X[l]
   n=rng.binomial(N,q);u=rng.choice(N,n,replace=False);e=rng.integers(1,16,n,dtype=np.uint8)
   for b,v in enumerate([X[k],Z[k],X[l],Z[l]]):v[u]^=(e>>b)&1
 for k in ids:
  if k in mon:continue
  advance(k,end);pauli(k,(rd,0,0))
 if bare:

  sx=1-2*(X[4]^X[100]).astype(int)
  sy=sx*(1-2*final[4].astype(int))
  ex=word(phase,R)
  vals=np.stack([sx,sy*(1-2*ex)],axis=1)/np.sqrt(2)
 else:
  accepted=np.ones(N,bool)
  def readsign(bits):return dec7[bits[accepted]]
  c=coh(word(phase,R)[accepted],word(X,R)[accepted])
  sx=readsign(word(X,B))*readsign(word(X,blocks['C']))
  sy=readsign(word(X,B)^word(final,B))*readsign(word(X,blocks['C']))
  vals=np.stack([sx*c.real,sy*c.imag],axis=1)
 # A is +, so the true a bit is uniform and independent, both branches identical.
 if ideal:assert np.allclose(vals,1/math.sqrt(2))
 mu=vals.mean(0);se=vals.std(0)/len(vals)**.5

 return np.array([acc/(1 if bare else 2),*(50+50*mu)]),([] if bare else keep)
if __name__=='__main__':
 for j,tag in enumerate(['ideal','gate','gate_read_T1','single_echo_read_T1','tracked_echo_read_T1','partial_echo_read_T1','raw_echo_read_T1','matched_echo_read_T1']):
  for b in [True,False]:
   samples=[run(b,tag,512 if not j else 32768,5312+k) for k in range(6)]
   a=np.array([s[0] for s in samples])
   print(tag,'bare' if b else 'code',a.mean(0),(2.571*a.std(0,ddof=1)/math.sqrt(6)).round(7),np.min([s[1] for s in samples],axis=0),flush=True)
