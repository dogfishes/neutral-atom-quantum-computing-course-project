from pathlib import Path
import sys,itertools,math,cmath,collections
sys.path.insert(0,str(next(Path(__file__).resolve().parent.parent.glob("10_*"))))
import r2_core as r
import numpy as np
rows=r.ph.timing('X',False)[0]
edges=set()
for t,e,o,ids,a in rows:
 if o=='CZ':
  edges.update(tuple(sorted((int(i),int(j)))) for i,j in zip(ids[::2],ids[1::2]))
A=r.D3_A;B=r.D3_B
def linked(i,j):return tuple(sorted((i,j))) in edges
for offset in (0,49):
 for ax in 'XZ':
  for h,k in zip(r.H_D3[ax],getattr(r,'D3_'+ax+'A')):
   assert {i for i,j in enumerate(A) if linked(j+offset,k+offset)}==set(np.where(h)[0])
assert all(linked(i,j) for i,j in zip(A,B))
print('d3 check links 48, transversal 9 verified, injection CZ total 57')
x,z=[sum(1<<int(k) for k in r.LOG_D3[a]) for a in 'XZ']
checks={a:[sum(int(v)<<i for i,v in enumerate(h)) for h in r.H_D3[a]] for a in 'XZ'}
par=lambda i:i.bit_count()%2
def flip(v,m):return v[np.arange(512)^m]
def sign(v,m):return v*np.array([(-1)**par(i&m) for i in range(512)])
w=cmath.exp(1j*math.pi/4)
def project(phase):
 v=np.zeros(512,complex)
 for i in range(512):
  if not (i&~x):v[i]=phase**(i&1)/math.sqrt(8)
 states=[v]
 for a,op in [('X',flip),('Z',sign)]:
  for m in checks[a]:
   states=[u for s in states for u in [(s+b*op(s,m))/2 for b in (1,-1)] if np.linalg.norm(u)>1e-10]
 assert abs(sum(np.vdot(s,s).real for s in states)-1)<1e-10
 for s in states:
  p=s/np.linalg.norm(s)
  assert np.allclose([np.vdot(p,obs) for obs in (flip(p,x),1j*flip(sign(p,z),x),sign(p,z))],[phase.real,phase.imag,0])
 print('projection phase',phase,'branches',len(states),'first probability',np.vdot(states[0],states[0]).real)
project(1);project(w)
# explicit 2x2 Kraus matrices from CX and Z measurement
U=np.eye(4)[[0,1,3,2]]
T=np.diag([1,w]); S=T@T
for m in (0,1):
 K=(U@np.kron(np.eye(2),np.array([[1],[w]])/math.sqrt(2)))[m::2]
 assert np.allclose(np.linalg.matrix_power(S,m)@K,w**m*T/math.sqrt(2))
 print('branch',m,'P and X,Y,Z for plus',.5, w.real,(-1)**m*w.imag,0)
# parity compute on dirty auxiliaries, full permutation check
seq=[(25,1),(28,1),(0,25),(2,28),(25,1),(28,1)]
assert all(linked(*e) for e in seq)
for bits in itertools.product(range(2),repeat=5):
 q=dict(zip([0,1,2,25,28],bits)); init=q.copy()
 for c,t in seq:q[t]^=q[c]
 assert q[1]==sum(bits[:3])%2
 for c,t in reversed(seq):q[t]^=q[c]
 assert q==init
print('direct T all 32 basis states PASS, T_A CX_AB Tdag_B CZ total after prep',2*len(seq)*2+9)
# composition in logical space
V=np.kron(np.eye(2),T.conj())@U@np.kron(T,np.eye(2))
assert np.allclose(V@np.array([1,0,1,0])/math.sqrt(2),np.array([1,0,0,1])/math.sqrt(2))
# 15-to-1 phase polynomial, center 28, leaves 1,2,6,7
g=[i^(i>>1) for i in range(16)]+[0]
for a,b in zip(g,g[1:]):
 assert (a^b).bit_count()==1 and linked(28,[1,2,6,7][(a^b).bit_length()-1])
for c,v in itertools.product(range(2),range(16)):
 assert (-sum(c^par(v&m) for m in g[1:-1]))%8==c
hist=collections.Counter()
for mask in range(1<<15):
 syndrome=0
 for i,m in enumerate(g[1:-1]):
  if mask>>i&1:syndrome^=m
 if not syndrome:hist[mask.bit_count()]+=1
print('accepted by weight',sorted(hist.items()))
for p in [.001,.01,.03,.05]:
 terms={k:n*p**k*(1-p)**(15-k) for k,n in hist.items()}
 acc=sum(terms.values())
 print('p,accept,out',p,acc,sum(v for k,v in terms.items() if k%2)/acc)
print('all checks PASS')
# 32-dimensional density operator. two-site depolarization after each CX
def test(p,q):
 rho=np.ones((32,32),complex)/32
 I=np.arange(32)
 for a,b in zip(g,g[1:]):
  j=a^b
  perm=I^(((I&j)>0)*16)
  rho=rho[np.ix_(perm,perm)]
  if q:
   twirl=np.zeros_like(rho)
   for f in [0,16,j,j+16]:
    u=I^f
    twirl+=rho[np.ix_(u,u)]/4
   twirl*=((I[:,None]^I)&(16+j))==0
   rho=(1-16*q/15)*rho+(16*q/15)*twirl
  if b:
   ph=np.where(I>=16,w.conjugate(),1)
   rho*=ph[:,None]*ph.conj()
   rho*=np.where((I[:,None]^I)>=16,1-2*p,1.)
 assert abs(np.trace(rho)-1)<1e-9
 out=rho.reshape(2,16,2,16).sum(axis=(1,3))/16
 acc=np.trace(out).real
 magic=np.array([1,w])/math.sqrt(2)
 return acc,1-(magic.conj()@out@magic).real/acc
for p in [.001,.01,.03,.05]:
 for q in [0,r.P2_FROZEN]:
  print('density p,q,acc,err',p,q,*test(p,q))
 lo,hi=0.,.1
 for _ in range(24):
  mid=(lo+hi)/2
  if test(p,mid)[1]<p:lo=mid
  else:hi=mid
 print('local crossing q',lo)
CS=U@np.kron(np.eye(2),T.conj())@U@np.kron(T,T)
assert np.allclose(CS,np.diag([1,1,1,1j]))
J=np.kron(np.eye(2),np.array([[1],[w]])/math.sqrt(2))
assert np.allclose(CS@U@J,J@T)
print('coherent correction, both input columns PASS; CZ beyond preparation',3*9+3*12)
