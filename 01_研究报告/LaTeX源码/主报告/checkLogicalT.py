"""Python 3.10+, no dependencies. Faults inserted AFTER ideal CX or T."""
from itertools import product
from collections import Counter
import csv
from pathlib import Path
seq=[(25,1),(28,1),(0,25),(2,28),(25,1),(28,1)]
ops=seq+[(1,)]+seq[::-1]
def mask(s):return sum(1<<i for i in s)
aux=mask([25,28])
# D3 upper row support. Any nonzero X subset here trips a Z check.
Xchecks=[mask(g) for g in [(0,1),(1,2,5,6),(5,6,10,11),(11,12)]]
Zchecks=[mask(g) for g in [(0,1,5,6),(2,7),(5,10),(6,7,11,12)]]
def bits(v):return '.'.join(str(i) for i in range(29) if v>>i&1) or '-'
def test(i,p):
 x,z=[mask(k for k,a in zip(ops[i],p) if a in letters) for letters in ('XY','ZY')]
 # T X Tdag = (X+Y)/sqrt(2), T Y Tdag = (Y-X)/sqrt(2).
 # Both terms have identical X mask and leave a data X syndrome or nonidentity auxiliary support.
 split=False
 for g in ops[i+1:]:
  if len(g)==1:
   split=bool(x&2)
  else:
   a,b=g
   x^=((x>>a)&1)<<b
   z^=((z>>b)&1)<<a
 if split:
  assert x&aux or any((x&m).bit_count()%2 for m in Zchecks)
  return 'split',bits(x),'mixed'
 if (x|z)&aux:kind='aux'
 elif any((x&m).bit_count()%2 for m in Zchecks) or any((z&m).bit_count()%2 for m in Xchecks):kind='syndrome'
 else:
  assert x==0 and z==7
  kind='logicalZ'
 return kind,bits(x),bits(z)
rows=[]
for i,g in enumerate(ops):
 for p in product('IXYZ',repeat=len(g)):
  if set(p)=={'I'}:continue
  rows.append((i+1,str(g),''.join(p),*test(i,p)))
assert len(rows)==183 and test(6,'Z')[0]=='logicalZ'
for tag,n in [('CX',2),('T',1)]:
 print(tag,Counter(r[3] for r in rows if len(r[2])==n))
print([r[:3] for r in rows if r[3]=='logicalZ'])
with Path(__file__).with_name('T_faults.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['step','sites','Pauli','category','X_support','Z_support']);w.writerows(rows)
