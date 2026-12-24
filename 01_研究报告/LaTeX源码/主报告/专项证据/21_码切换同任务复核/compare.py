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
def make(bare):
 seq=[];echo=[]
 for r in read(root/'switch.csv'):
  s=float(r['start_us']);e=float(r['stop_us']);op=r['event'];a=r['site_id49']
  if op=='CZ_blank':seq.append((s,'C',*map(int,a[1:-1].split(','))))
  if op=='H':seq.append((s,'H',int(a)))
  if op=='pi22.5':seq.append((s,'T',int(a)))
  if op=='push':end=s
 for r in read(root/'switch_echo.csv'):echo.append((float(r['start_us']),float(r['end_us']),int(r['degree'])))
 if bare:
  # replay first full excursion 4 -> 100, with identical margins
  seq=[(0,'H',4),(20,'T',4),(120,'H',100),(1078,'C',4,100),(2026,'H',100),(2046,'H',4),(2066,'H',100)]
  echo=echo[:4];end=2086
 return seq,echo,end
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
def drift(bare,j,t,div):
 st,sp,ph=echoes[bare]
 # quadrature and square Rabi pulse adopted from R2 mild
 w=(gamma.ppf((np.arange(32)+.5)/32,3)-3)*math.sqrt(math.expm1(2/3))/3800/div
 L=st.searchsorted(j);U=st.searchsorted(t)
 if U==L:return (0.,0.,np.mean(np.sin(w*(t-j)/2)**2))
 # vectorized cumulative SU(2) rotations lookup, from time 0 to endpoint
 def at(k):
  aa,bb=prefix(bare,div)[k]
  f=np.exp(-.5j*w*(t-sp[k-1] if k else t)) if k==U else np.exp(-.5j*w*(j-sp[k-1] if k else j))
  return aa*f,bb*f
 x,y=at(U);a,b=at(L)
 z=x*a.conj()+y*b.conj();v=-x*b+y*a
 return tuple(np.mean(r*r) for r in (v.imag,v.real,z.imag))
@lru_cache(None)
def prefix(bare,div):
 st,sp,ph=echoes[bare]
 w=(gamma.ppf((np.arange(32)+.5)/32,3)-3)*math.sqrt(math.expm1(2/3))/3800/div
 a=np.ones_like(w,dtype=complex);b=0*a
 r=[(a,b)];last=0
 for l,h,p in zip(st,sp,ph):
  f=np.exp(-.5j*w*(l-last));a=a*f;b=b*f
  om=math.pi*1.02/42*(-1 if p else 1);z=w+.0006*math.pi
  n=np.hypot(om,z);q=-1j*np.sin(21*n)/n
  u=np.cos(21*n)+z*q;v=om*q
  a,b=u*a-v*b.conj(),u*b+v*a.conj()
  last=h;r.append((a,b))
 return r
echoes={b:np.array(make(b)[1]).T.copy() for b in [True,False]}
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
  if delay:pauli(k,drift(bare,last[k],t,4 if better else 1))
  last[k]=t
 for k in ids:pauli(k,(i,0,0))
 # use simultaneous common random numbers for XX and YX, store final B X
 cut=max(m for m,r in enumerate(seq) if r[1]=='C')
 final={k:max(m for m,r in enumerate(seq) if k in r[2:]) for k in B}
 acc=1.
 if not bare:
  owner={int(r['id49']):r['block'] for r in roles}
  cross=next(i-1 for i,a in enumerate(seq) if a[1]=='C' and owner[a[2]]!=owner[a[3]])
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
 for j,tag in enumerate(['ideal','gate','gate_read_T1','echo_read_T1','better_echo_read_T1','gate_read','better_read_T1','scale0.1','scale0.2','scale0.3','scale0.5']):
  for b in [True,False]:
   samples=[run(b,tag,512 if not j else 32768,5312+100*j+k) for k in range(6)]
   a=np.array([s[0] for s in samples])
   print(tag,'bare' if b else 'code','yield Pxx PYX and 95% half widths',a.mean(0).round(6),(2.571*a.std(0,ddof=1)/math.sqrt(6)).round(6),'block min',np.min([s[1] for s in samples],axis=0),flush=True)
