from pathlib import Path
from collections import Counter
import csv, math,ast
root=Path(__file__).resolve().parent
src=root.parent/'20_最后专项'
def load(path):return list(csv.DictReader(path.open(encoding='utf-8-sig')))
R=load(src/'roles.csv')
roles={k:[int(r['id49']) for r in R if r['block']==k] for k in 'ARBC'}
rows=load(root.parents[1]/'01_原件/新增/第二阶段第三十九部分/启动/mask.csv')
traps={(float(r['x']),float(r['y'])) for r in rows}
S=load(root.parents[1]/'01_原件/新增/第二阶段第三十五部分/sites.csv')
phys={(float(r['x_um']),float(r['y_um'])):r['id49'] for r in S}
xv=[-48,-36,-24,-12,12,24,36,48,-60,60]
xy={}
for j,q in enumerate('ABC'):
 for i,a in enumerate(roles[q][:9]):xy[a]=(xv[i],j*12)
for i,a in enumerate(roles['R'][:21]):xy[a]=(xv[i%10],-24+i//10*12) if i<20 else (60,0)
for r in R:
 a=int(r['id49'])
 if a not in xy:xy[a]=(float(r['x']),float(r['y']))
assert len(set(xy.values()))==60 and set(xy.values())<=traps
def save(name,head,table):
 with (root/name).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(head.split());w.writerows(table)
save('mapping.csv','wire block role index physical_id49 x y',[(i,r['block'],r['role'],r['local'],phys[xy[i]],*xy[i]) for r in R for i in [int(r['id49'])]])
ori=[]
for r in load(src/'switch.csv'):
 op=r['event']
 if op=='CZ_blank':ori.append(('CZ',*ast.literal_eval(r['site_id49'])))
 elif op in ('H','pi22.5','pi0'):ori.append((op,int(r['site_id49'])))
cz=[g[1:] for g in ori if g[0]=='CZ']
pre=[[],[],[],[]];post=[[],[],[],[]];k=0;odd=0
for i,(st,en) in enumerate([(0,21),(21,106),(106,127),(127,148)]):
 loc=[j for j,a in enumerate(ori) if a[0]=='CZ']
 # extract non-CX single gates by block
 first=loc[st];last=loc[en-1]
 for j,g in enumerate(ori):
  if g[0]!='H' or g[1] not in roles['ARBC'[i]]:continue
  if j<first-1:pre[i].append(g)
  if last+1<j<loc[148]-1:post[i].append(g)
gates=[];t=0;log=[];tasks=[];echo=[];layers=[]
def add(d,op,ids,pt=(),end=()):
 global t
 tasks.append((d,op,ids,pt,end))
 log.append((t,t+d,op,str(ids),str(pt),str(end)))
 t+=d
def single(g):
 gates.append(g);add(20 if g[0]=='H' else 40,g[0],g[1:])
def layer(pairs):
 assert len(set(sum(pairs,())))==2*len(pairs)
 for a,b in pairs:single(('H',b))
 move=[(b,a) if xy[b][1]<-50 else (a,b) for a,b in pairs]
 mob=tuple(a for a,b in move)
 orig=tuple(xy[a] for a,b in move)
 target=tuple(xy[b] for a,b in move)
 path=[]
 for (x,y),(X,Y) in zip(orig,target):
  # one translated row or column, no RF tone crossings
  dest=X+2.5
  if y==Y:p=[(x,y),(x,y+6),(dest,y+6),(dest,Y)]
  elif x==X:p=[(x,y),(X+6,y),(X+6,Y),(dest,Y)]
  else:p=[(x,y),(x,y+6),(X+6,y+6),(X+6,Y),(dest,Y)]
  path.append(p)
 P=list(zip(*path))
 assert all(len(p)==len(P) for p in path)
 for u,v in zip(P,P[1:]):
  assert len({(a-c,b-d) for (a,b),(c,d) in zip(u,v)})==1
  for point in (u,v):
   assert len(set(x for x,y in point))*len(set(y for x,y in point))==len(pairs)
  for j,(a,b) in enumerate(zip(u,v)):
   assert a[0]==b[0] or a[1]==b[1]
   for r in traps-{orig[j],target[j]}:
    assert math.dist(r,[min(max(m,n),max(min(m,n),z)) for m,n,z in zip(a,b,r)])>=3,(a,b,r)
  assert all(math.dist(a,b)>=12 for i,a in enumerate(u) for b in u[:i])
 for i,a in enumerate(P[-1]):
  assert math.dist(a,target[i])==2.5
  assert min(math.dist(a,c) for c in traps-{target[i]})>=9.5
 start=t;add(210,'pick',mob,orig,orig)
 for way in (P,P[::-1]):
  if way!=P:
   g=t
   for a,b in pairs:gates.append(('CZ',a,b))
   layers.append((len(layers)+1,t,len(pairs),str(pairs)))
   add(60,'gate',mob,P[-1],P[-1])
  for u,v in zip(way,way[1:]):
   L=math.dist(u[0],v[0])
   if L:add(max(186,math.ceil(1.875*L/.16),math.ceil(1.4*math.sqrt(10*L/math.sqrt(3)/.023186))),'move',mob,u,v)
 add(210,'release',mob,orig,orig)
 for a,b,p in [(start,g,0),(g+60,t,180)]:
  for f in [.25,.75]:
   c=round(a+f*(b-a),1);assert min(c-a,b-c)>191
   echo.append((c-21,c+21,p))
 for a,b in pairs:single(('H',b))
for a in pre:
 for v in a:single(v)
for i in range(21):
 pairs=[cz[j+i] for j in (0,106,127)]
 if any(xy[a][1]<-50 or xy[b][1]<-50 for a,b in pairs):
  for p in pairs:layer([p])
 else:layer(pairs)
for pair in cz[21:106]:layer([pair])
for a in post:
 for v in a:single(v)
layer(cz[148:155])
for g in ori:
 if g[0].startswith('pi'):single(g)
layer(cz[155:162]);layer(cz[162:])
for v in ori[loc[-1]+2:]:single(v)
for j in xy:assert [a for a in ori if j in a[1:]]==[a for a in gates if j in a[1:]],j
for dt,op in [(5,'push'),(5000,'settle'),(10000,'arm'),(15000,'PGC'),(10000,'drain')]:add(dt,op,())
save('events.csv','start_us stop_us op wires start_xy end_xy',log)
save('echo.csv','start_us stop_us degrees',echo)
save('layers.csv','layer start_us count pairs',layers)
print('layers',len(layers),Counter(v[2] for v in layers),'total us',t,'GB1bank',5*(t/1e6+.21124125+.00005),'GB2banks',5*(t/1e6+.4224825+.00005))

