import pandas as pd, numpy as np
from pathlib import Path
d=Path(__file__).resolve().parent
m=d.parent/'第二阶段第四十五部分'/'motion'
s=pd.read_csv(d.parent/'第二阶段第三十五部分'/'sites.csv').iloc[:98]
K=4.54*16.08
t=pd.read_csv(m/'0.0125_15.0.csv')
t=t[(t.method=='plain')&(t.swap==0)].copy()
t['T2_proxy_ms']=K/t.Teff
print(t[['axis','group','Teff','T2_proxy_ms']].to_string(index=False))
print('linear heating illustrative', K/((15+t.Teff.mean())/2))
def C(x,T):return (1+np.expm1(2/3)*(x/T)**2)**-1.5
for g in [0.27,1,3.572,5.194,9.226,29.388]:
 print('time, C for 2.95 3.8 4.54 and old exponential',g,*[round(C(g,T),6) for T in [2.95,3.8,4.54]],round(np.exp(-g/1300),6))
out=[]
for axis in 'XZ':
 a=pd.read_csv(m/('a'+axis+'.csv'))
 a=a[a.start_us<a[a.action=='push'].start_us.iloc[0]]
 ids=set(s.id45.astype(int))
 log=[0,5,10,15,20] if axis=='X' else [0,1,2,3,4]
 Z=set()
 for block in 'AB':
  Z.update(s[(s.role=='D')&(s.block==block)].iloc[log].id45.astype(int))
 X=set();end={};count=0
 for r in reversed(list(a.itertuples())):
  if r.resource not in ['Raman','trap_blank+gate']:continue
  js=[int(float(k)) for k in r.id45.split()]
  assert set(js)<=ids
  if r.resource=='Raman':
   for j in js:
    if (j in X)!=(j in Z):
     if j in X:out.append((axis,j,r.end_us,end.pop(j)))
     else:end[j]=r.start_us
     X^={j};Z^={j}
  else:
   for i,j in zip(js[::2],js[1::2]):
    count+=1
    if i in X:Z^={j}
    if j in X:Z^={i}
 assert not X and not end and count==285
raw=pd.DataFrame([r[:4] for r in out],columns=['axis','id45','start_us','end_us'])
raw['ms']=(raw.end_us-raw.start_us)/1000
raw['C_free_3p8']=C(raw.ms,3.8)
print(raw.groupby('axis').ms.agg(['size','sum','max']))
print(raw.groupby('axis').id45.nunique())
print(raw.nlargest(3,'ms'))
print(raw[raw.id45==101])
raw.to_csv(d/'原始奇偶敏感窗.csv',index=False,encoding='utf-8-sig')

