"""S126-R conditional branch, python 3.10+, standard library only."""
from itertools import product
from collections import Counter
from pathlib import Path
import math,csv,cmath
base=Path(__file__).resolve().parent
def par(x):return x.bit_count()&1
def span(g):
 s=[0]
 for a in g:s+=[a^b for b in s]
 return s
def bits(x):return [i for i in range(x.bit_length()) if x>>i&1]
def reduced(g,n):
 g=g[:]; piv=[]
 for j in range(n):
  i=len(piv)
  for k in range(i,len(g)):
   if g[k]>>j&1:
    g[k],g[i]=g[i],g[k];piv.append(j)
    for l in range(len(g)):
     if i!=l and g[l]>>j&1:g[l]^=g[i]
    break
 return g,piv
def code(m):
 n=2**m-1
 return [sum(1<<(j-1) for j in range(1,n+1) if j>>i&1) for i in range(m)]
def syn(x,s):return sum(par(x&t)<<i for i,t in enumerate(s))
def verify(m):
 n=2**m-1; mask=2**n-1
 gx,p=reduced(code(m)+[mask],n)
 gz=[(1<<k)+sum(1<<j for j,r in zip(p,gx) if r>>k&1) for k in range(n) if k not in p]
 assert not any(par(x&z) for x in gx for z in gz)
 enc=[(j,k) for j,r in zip(p,gx) for k in bits(r) if j!=k]
 def syndrome(x,z):return syn(x,gz)|(syn(z,gx)<<len(gz))
 good={0}|{syndrome(a<<j,b<<j) for a,b in [(1,0),(0,1),(1,1)] for j in range(n)}
 def test(sel):
  # encoded +. Z checks with data controls, X checks with data targets.
  gates=enc[:];plus=p[:];readx=[];readz=[]
  for i,(axis,r) in enumerate(sel):
   c=n+i;f=n+len(sel)+i
   if axis=='Z':plus.append(f);readx.append(f);readz.append(c)
   else:plus.append(c);readx.append(c);readz.append(f)
   l=bits(r);l.insert(1,f);l.insert(-1,f)
   gates.extend((j,c) if axis=='Z' else (c,j) for j in l)
  N=n+2*len(sel)
  rx=sum(1<<j for j in readx);rz=sum(1<<j for j in readz)
  def trials():
   for j in range(N):yield 0,1<<j,0;yield 0,0,1<<j;yield 0,1<<j,1<<j
   for k,(a,b) in enumerate(gates):
    for t in range(1,16):yield k+1,((t&1)<<a)|(((t>>1)&1)<<b),(((t>>2)&1)<<a)|(((t>>3)&1)<<b)
   for j in readx:yield len(gates),0,1<<j
   for j in readz:yield len(gates),1<<j,0
  bad=[];c=Counter()
  for k,x,z in trials():
   for a,b in gates[k:]:
    x^=((x>>a)&1)<<b;z^=((z>>b)&1)<<a
   if x&rz or z&rx:c['reject']+=1;continue
   v=syndrome(x&mask,z&mask)
   if v not in good:bad.append((x&mask,z&mask))
   else:c['single' if v else 'clean']+=1
  return bad,c,gates,plus,readx,readz
 sel=[]
 while True:
  bad,c,*rest=test(sel)
  if not bad:break
  choices=[(a,r) for a,L in [('Z',gz),('X',gx)] for r in span(L)[1:]]
  def score(t):
   a,r=t;return (sum(par(r&(x if a=='Z' else z)) for x,z in bad),-r.bit_count())
  v=max(choices,key=score);assert score(v)[0]>0;sel.append(v)
 print(n,'pivots',p,'checks',sel,'CX',len(rest[0]),'faults',sum(c.values()),c)
 return n,sel,*rest
s7=verify(3);s15=verify(4)
# both directions use the same 15(control) ->7(target) interface
for m in (3,4):
 n=2**m-1;all1=2**n-1;S=span(code(m))
 assert min(i.bit_count() for i in range(1,all1+1) if par(i) and not syn(i,code(m)))==3
 assert min((i^all1).bit_count() for i in S)>=3
 cols=[syn(1<<i,code(m)) for i in range(n)]
 assert len(set(cols))==n and 0 not in cols
 for b in (0,1):
  for r in S:
   x=r^(b*all1)
   if m==4:
    assert (-x.bit_count())%8==b
    for c in (0,1):
     assert {(x&127)^t^(c*127) for t in span(code(3))}=={u^((c^b)*127) for u in span(code(3))}
   else: # H Walsh transform on both CSS words
    for y in range(128):
     v=sum((-1)**par((u^(b*127))&y) for u in S)
     assert v==(8*(-1)**(b*par(y)) if not syn(y,code(m)) else 0)
print('distance, transversal H,CX,Tdag and readout columns PASS')
w=cmath.exp(1j*math.pi/4)
for name in ['switch','inject']:
 for a,b in product(range(2),repeat=2):
  for u in (0,1):
   # a=Z measurement on first 7 (switch) or receiving 7 (inject); b=X on 15
   out=[0j,0j]
   for j in range(2):
    if u^j==a:out[j if name=='switch' else u]+=w**j*(-1)**(b*j)/2
   assert abs(sum(abs(v)**2 for v in out)-.25)<1e-10
   if not a:assert abs(out[u]*(-1)**(b*u)-w**u/2)<1e-10
print('both Kraus maps PASS. Keep a=0 and track Z^b')
root=base.parents[1]/'01_原件/新增'
def load(f):return list(csv.DictReader((root/f).open(encoding='utf-8-sig')))
sites={int(r['id49']):(float(r['x_um']),float(r['y_um'])) for r in load('第二阶段第三十五部分/sites.csv') if r['role']!='R'}
traps={(float(r['x']),float(r['y'])) for r in load('第二阶段第三十九部分/启动/mask.csv')}
assert len(traps)==192 and set(sites.values())<=traps
D=sorted([k for k,(x,y) in sites.items() if abs(y)<=24],key=lambda k:abs(sites[k][0]))
F=sorted(set(sites)-set(D),key=lambda k:-sites[k][1])
def save(f,head,rows):
 with (base/f).open('w',newline='') as h:
  wr=csv.writer(h);wr.writerow(head.split());wr.writerows(rows)
def schedule(mode):
 events=[];t=0;gates=[];motions=[];maps=[];readx=[];readz=[]
 def add(dt,op,q='',start='',end=''):
  nonlocal t
  events.append((round(t,4),round(t+dt,4),op,q,start,end));t+=dt
 def h(j):add(20,'H',j)
 def prep(tag,s,zero=False):
  n,sel,edges,plus,rx,rz=s
  K=len(sel);d=D[len(maps)-sum(r[1]=='flag' for r in maps):][:n+K]
  j=sum(r[1]=='flag' for r in maps)
  ids=d+F[j:j+K]
  for i,k in enumerate(ids):maps.append((tag,'data' if i<n else 'probe' if i<n+K else 'flag',i,k,*sites[k]))
  for i in plus:h(ids[i])
  for a,b in edges:cx(ids[a],ids[b])
  if zero:
   for k in ids[:n]:h(k)
  readx.extend(ids[i] for i in rx);readz.extend(ids[i] for i in rz)
  return ids[:n]
 def cx(a,b):
  # if a flag is involved, move it. otherwise move control
  u,v=(b,a) if b in F else (a,b)
  x,y=sites[u];X,Y=sites[v];assert v in D
  dest=X+(2.5 if X<0 else -2.5)
  y0=y+3 if u in F else y+6
  # between rows; x=0 is the central aisle
  path=[(x,y),(x,y0),(0,y0),(0,Y+6),(dest,Y+6),(dest,Y)]
  path=[p for i,p in enumerate(path) if i==0 or path[i-1]!=p]
  h(b);add(210,'pick',u)
  for go in (True,False):
   if not go:
    gates.append((t,a,b,u,v,dest,Y));add(10,'CZ_blank',str((a,b)))
   route=path if go else path[::-1]
   for p,q in zip(route,route[1:]):
    L=math.dist(p,q)
    dt=max(182,math.ceil(1.4*math.sqrt(10*L/math.sqrt(3)/.023186)))
    motions.append((p,q,sites[u],sites[v],dt));add(dt,'move',u,p,q)
  add(210,'release',u);h(b)
 def layer(c,d):
  for a,b in zip(c,d):cx(a,b)
 if mode=='direct':
  edges=[(25,1),(28,1),(0,25),(2,28),(25,1),(28,1)]
  for a,b in edges:cx(a,b)
  add(40,'pi0',1);add(40,'pi22.5',1)
  for a,b in reversed(edges):cx(a,b)
  save('direct.csv','start_us stop_us event site_id49 from_um to_um',events)
  print('direct only duration ms',t/1000)
  return
 A=prep('A',s7);R=prep('R',s15);B=prep('B',s7,True);C=prep('C',s7,True)
 if mode=='switch':layer(R,A)
 for k in R:add(40,'pi22.5',k);add(40,'pi0',k)
 layer(R,B)
 if mode=='inject':layer(A,B)
 O,M=(B,A) if mode=='switch' else (A,B)
 readz+=M;readx+=R
 layer(O,C)
 # H on each logical followed by Z readout = XX
 for k in O+C+readx:h(k)
 assert set(O+C+readx+readz)=={r[3] for r in maps} and len(maps)==len(set(r[3] for r in maps))
 pre=t
 for dt,key in [(5,'push'),(5000,'settle'),(10000,'arm'),(15000,'expose'),(10000,'drain')]:add(dt,key)
 save(mode+'.csv','start_us stop_us event site_id49 from_um to_um',events)
 save(mode+'_CZ.csv','time_us control target mobile fixed mobile_x mobile_y',gates)
 save('roles.csv','block role local id49 x y',maps)
 minsep=1e9;static=1e9
 for p,q,o,v,dt in set(motions):
  assert p[0]==q[0] or p[1]==q[1]
  for r in traps-{o}:
   ds=math.dist(r,[max(min(i,j),min(max(i,j),k)) for i,j,k in zip(p,q,r)])
   if r==v:assert ds>=2.5
   else:static=min(static,ds)
 for _,a,b,u,v,x,y in gates:
  assert math.dist((x,y),sites[v])==2.5
  minsep=min(minsep,min(math.dist((x,y),p) for k,p in sites.items() if k not in (u,v)))
 assert static>=3 and minsep>=9.5
 print(mode,'atoms,events,CZ,H,pre_ms,total_ms,other_static,gate_spectator',len(maps),len(events),len(gates),sum(e[2]=='H' for e in events),pre/1000,t/1000,static,minsep)
 print('no CZ fault proxy',[(1-q)**len(gates) for q in [.0106583161925569,.001825]],'36 survival',math.exp(-36*pre/6e7))
schedule('switch');schedule('inject')
# Strict independent cross-check of full expanded circuit. Pauli errors are
# relative to the ideal state; at Tdag inspect both terms of X,Y separately.
def audit(mode,ytest=False):
 maps=list(csv.DictReader((base/'roles.csv').open()))
 blocks={t:[int(r['id49']) for r in maps if r['block']==t and r['role']=='data'] for t in 'ARBC'}
 monitor=[int(r['id49']) for r in maps if r['role']!='data']
 gates=[];echo=[];times=[];counters=Counter()
 for e in csv.DictReader((base/(mode+'.csv')).open()):
  op=e['event'];q=e['site_id49'];s=float(e['start_us']);end=float(e['stop_us'])
  if op=='pick':start=s
  if op=='CZ_blank':
   mid=s;ids=tuple(map(int,q[1:-1].split(',')))
   gates.append(('CZ',ids))
  if op=='release':
   assert end-mid-10==mid-start
   for aa,bb,phi in [(start,mid,0),(mid+10,end,180)]:
    for f in [.25,.75]:
     center=round(aa+f*(bb-aa),1)
     assert min(center-aa,bb-center)>191
     echo.append((center-21,center+21,phi))
  if op in ('H','pi0'):gates.append(('H' if op=='H' else 'T',(int(q),)))
  if op in ('CZ_blank','H','pi0','pi22.5'):times.append((s,end))
 assert all(t1<=s or t0>=e for t0,t1,_ in echo for s,e in times)
 save(mode+'_echo.csv','start_us end_us degree',[(round(a,1),round(b,1),p) for a,b,p in echo])
 print('echo count,guard',len(echo),min(max(s-b,a-e) for a,b,_ in echo for s,e in times))
 if ytest:
  # S then H measures -Y on each physical site, i.e. logical +Y on seven
  last=len(gates)-1
  while gates[last][0]=='H':last-=1
  sitesY=blocks['B' if mode=='switch' else 'A']
  for j in sitesY:
   k=max(i for i in range(last+1,len(gates)) if gates[i]==('H',(j,)))
   gates[k]=('Ybasis',(j,))
  print('Ybasis instead of final H:',sitesY)
 def decode(L,x):
  m=4 if len(L)==15 else 3
  v=sum(((x>>k)&1)<<i for i,k in enumerate(L))
  return par(v)^bool(syn(v,code(m)))
 # Reduce modulo the stabilizer of each freshly verified block before
 # non-Clifford propagation. Keeping separate Pauli terms for a stabilizer
 # through T would discard their coherent cancellation.
 pre_end=next(k-1 for k,(t,qs) in enumerate(gates) if t=='CZ' and any(j in blocks['R'] for j in qs) and any(j in blocks['AB'[mode=='inject']] for j in qs))
 if mode=='inject':pre_end=next(k for k,(t,qs) in enumerate(gates) if t=='T')
 def canonical(x,z):
  for label,L in blocks.items():
   # plus code stabilized by X(span G,ones) and orthogonal Z
   if label in 'BC':x,z=z,x
   n=len(L);gx=code(4 if n==15 else 3)+[(1<<n)-1]
   ex,ez=[sum(((v>>j)&1)<<k for k,j in enumerate(L)) for v in (x,z)]
   for dx,dz in [(0,0)]+[(a<<j,b<<j) for j in range(n) for a,b in [(1,0),(0,1),(1,1)]]:
    if (ex^dx) in span(gx) and not syn(ez^dz,gx):
     for i in bits(ex^dx):x^=1<<L[i]
     for i in bits(ez^dz):z^=1<<L[i]
     break
   else:raise ValueError((label,ex,ez))
   if label in 'BC':x,z=z,x
  return x,z
 def classify(i,x,z):
  paths=[(x,z)]
  for gi,(op,qs) in enumerate(gates[i:],i):
   if gi==pre_end:
    x,z=paths[0]
    # flags checked in Z or X; need to account for deferred H
    if any((z if (('H',(j,)) in gates[pre_end:]) else x)>>j&1 for j in monitor):return 'reject'
    paths=[canonical(x,z)]
   a=qs[0];out=[]
   for x,z in paths:
    if op=='CZ':
     b=qs[1];z^=(((x>>b)&1)<<a)|(((x>>a)&1)<<b)
    elif op in ('H','Ybasis'):
     if op=='Ybasis':z^=x&(1<<a)
     u=((x^z)>>a)&1;x^=u<<a;z^=u<<a
    elif x>>a&1:out.append((x,z^(1<<a)))
    out.append((x,z))
   paths=out
  for x,z in paths:
   if any(x>>j&1 for j in monitor):continue
   assert not any(decode(L,x) for L in blocks.values()),(mode,i,x,z)
  return 'reject' if all(any(x>>j&1 for j in monitor) for x,z in paths) else 'clean_read'
 def record(i,qs,name):
  for err in product(range(4),repeat=len(qs)):
   if not any(err):continue
   x=sum((e&1)<<j for e,j in zip(err,qs))
   z=sum((e>>1)<<j for e,j in zip(err,qs))
   counters[name,classify(i,x,z)]+=1
 for j in monitor+sum(blocks.values(),[]):
  record(0,[j],'input')
  counters['read',classify(len(gates),1<<j,0)]+=1
 for i,(op,q) in enumerate(gates):record(i+1,q,op)
 print(mode,'faults',sum(counters.values()),counters)
audit('switch');audit('inject')
def flagrate():
 # Backwards Fourier characters for the final all-zero flag+probe test.
 maps=list(csv.DictReader((base/'roles.csv').open()))
 trace=list(csv.DictReader((base/'switch.csv').open()))
 for tag in 'RA':
  ids={int(r['id49']) for r in maps if r['block']==tag}
  sel=[int(r['id49']) for r in maps if r['block']==tag and r['role']!='data']
  actions=[]
  for row in trace:
   if row['event']=='H':
    k=int(row['site_id49'])
    if k in ids:actions.append([1<<k])
   if row['event']=='CZ_blank':
    i,j=map(int,row['site_id49'][1:-1].split(','))
    if {i,j}<=ids:actions.append([1<<i,1<<j])
  spectrum=Counter()
  for z0 in span([1<<j for j in sel]):
   x=0;z=z0;nh=nc=0
   for g in reversed(actions):
    a=g[0]
    if len(g)==1:
     nh+=bool((x|z)&a);v=(x^z)&a;x^=v;z^=v
    else:
     b=g[1];nc+=bool((x|z)&(a|b))
     if x&a:z^=b
     if x&b:z^=a
   assert not x
   spectrum[(z.bit_count(),nh,nc,z0.bit_count())]+=1
  def rate(p,h,c,r):
   return sum(n*(1-2*p)**i*(1-4*h/3)**j*(1-16*c/15)**k*(1-2*r)**l for (i,j,k,l),n in spectrum.items())/2**len(sel)
  assert rate(0,0,0,0)==1
  if tag=='R':rm=rate(.00495,.003816,.0106583161925569,0);rm2=rate(.0015,.0005,.001825,0)
  else:
   print('all 24 monitor pass, perfect readout (baseline / exploratory)',rm*rate(.00495,.003816,.0106583161925569,0)**3,rm2*rate(.0015,.0005,.001825,0)**3)
flagrate()
err=Counter()
for v in range(32768):
 if par(v)^bool(syn(v,code(4))):err[v.bit_count()]+=1
assert err[1]==0 and err[2]==105
for p in (.001,.01,.03):
 print('T-only Z fault, physical vs recovered',p,sum(n*p**k*(1-p)**(15-k) for k,n in err.items()))
audit('switch',True);audit('inject',True)
schedule('direct')
# Independent trajectory and buffer checks, including the five-site control
for name in ['direct','switch','inject']:
 table=list(csv.DictReader((base/(name+'.csv')).open()))
 pos=sites.copy();last=0;start=None
 for e in table:
  assert float(e['start_us'])==last
  last=float(e['stop_us']);op=e['event'];j=e['site_id49']
  if op=='pick':assert pos==sites;start=int(j)
  if op=='release':assert pos==sites and start==int(j);start=None
  if op=='move':
   assert int(j)==start
   p,q=[tuple(map(float,e[key][1:-1].split(','))) for key in ['from_um','to_um']]
   assert pos[start]==p
   pos[start]=q
   assert all(math.dist(q,l)>=2.5 for l in traps-{sites[start]})
  if op=='CZ_blank':
   i,k=map(int,j[1:-1].split(','))
   assert math.dist(pos[i],pos[k])==2.5 and start in (i,k)
  if op in ['pi0','pi22.5','H']:assert pos==sites and start==None
 assert pos==sites
 print(name,'waveform GB with two loading banks',5*(.4224825+last/1e6+.00005),'of',4*2**30/1e9)
print('common sign inversion: logical Tdag, XX and YX contrasts',w.real,-w.imag)
