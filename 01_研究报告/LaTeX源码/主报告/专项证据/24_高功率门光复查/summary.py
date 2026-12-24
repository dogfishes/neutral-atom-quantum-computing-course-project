import pandas as pd, numpy as np
t=pd.read_csv('cz.csv')
assert len(t)==72
s=t.groupby(['table','p2','axis','code']).sum()[['bad','n']]
p=(s.bad/s.n).unstack()
for j in ['d3','d5']:
 a,b=p[j],p.bare_compact
 p[j+'_gap']=a-b
 p[j+'_half95']=1.96*np.sqrt((a*(1-a)+b*(1-b))/4096)
print((100*p).round(2).to_string())
(100*p).to_csv('comparison.csv')
